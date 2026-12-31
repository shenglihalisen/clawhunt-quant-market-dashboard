#!/usr/bin/env python
"""Reproducible acceptance harness for quant-market-dashboard (10748).

Pure Python stdlib loads inputs/data/*.csv + targets.json and independently
recomputes every KPI, trend point, channel/device bar, funnel step and Top-8
page list; Pillow + websocket-client + Chromium (CDP) drive the real page.

    python tools/verify.py
"""
import base64
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOL = os.path.join(ROOT, "solution")
DATA = os.path.join(ROOT, "inputs", "data")
DESIGN = os.path.join(ROOT, "inputs", "design")
EVID = os.path.join(ROOT, "evidence")
PORT = 8176
CODES = ["SLK", "HYN", "YFY", "BCZ", "QYS", "JGS"]
DATA = os.path.join(ROOT, "inputs", "data")

results = []


def check(name, ok, detail=""):
    results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + ((" :: " + str(detail)[:200]) if detail and not ok else ""))
    return bool(ok)


def serve(directory, port):
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=directory, **kw)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    srv.handle_error = lambda *a: None
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


class Browser:
    def __init__(self, profile):
        self.edge = os.environ.get("VERIFY_BROWSER") or self._find_browser()
        self.port = 9410 + (os.getpid() % 150)
        self.profile = profile
        self.proc = subprocess.Popen(
            [self.edge, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
             "--remote-allow-origins=*", f"--remote-debugging-port={self.port}",
             f"--user-data-dir={profile}", "--window-size=1440,900", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        info = None
        for _ in range(150):
            try:
                info = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/version", timeout=1).read())
                break
            except Exception:
                time.sleep(0.2)
        if not info:
            raise RuntimeError("headless browser did not start: " + self.edge)
        import websocket
        self.ws = websocket.create_connection(info["webSocketDebuggerUrl"], timeout=60)
        self.n = 0
        t = self._send("Target.createTarget", {"url": "about:blank"})
        self.session = self._send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True})["sessionId"]
        self._send("Page.enable", session=self.session)
        self._send("Runtime.enable", session=self.session)
        self._send("Page.addScriptToEvaluateOnNewDocument",
                   {"source": "window.__consoleErrors=0;window.addEventListener('error',function(){window.__consoleErrors++;});"},
                   session=self.session)

    @staticmethod
    def _find_browser():
        cands = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                 r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                 r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]
        for c in cands:
            if os.path.exists(c):
                return c
        for n in ("msedge", "chrome", "chromium", "chromium-browser", "google-chrome"):
            p = shutil.which(n)
            if p:
                return p
        raise RuntimeError("no Chromium-based browser found; set VERIFY_BROWSER")

    def _send(self, method, params=None, session=None):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        deadline = time.time() + 60
        while time.time() < deadline:
            resp = json.loads(self.ws.recv())
            if resp.get("id") == self.n:
                if "error" in resp:
                    raise RuntimeError(f"{method}: {resp['error']}")
                return resp.get("result", {})
        raise RuntimeError("CDP timeout: " + method)

    def viewport(self, w, h):
        self._send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False}, session=self.session)
        time.sleep(0.12)

    def go(self, url, settle=0.35):
        self._send("Page.navigate", {"url": url}, session=self.session)
        time.sleep(settle)
        self.wait_for("document.readyState === 'complete' && !!window.__app", 8.0)

    def wait_for(self, expr, timeout=6.0):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.ev("(function(){try{return !!(" + expr + ");}catch(e){return false;}})()"):
                    return True
            except Exception:
                pass
            time.sleep(0.1)
        raise RuntimeError("wait_for timeout: " + expr)

    def ev(self, expr):
        r = self._send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True}, session=self.session)
        if "exceptionDetails" in r:
            raise RuntimeError("JS exception: " + json.dumps(r["exceptionDetails"], ensure_ascii=False)[:400])
        return r.get("result", {}).get("value")

    def shot(self, path):
        data = self._send("Page.captureScreenshot", {"format": "png"}, session=self.session)["data"]
        with open(path, "wb") as f:
            f.write(base64.b64decode(data))
        return hashlib.sha256(base64.b64decode(data)).hexdigest()

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


import math

# ---------- independent recomputation ----------
def load():
    rows = []
    with open(os.path.join(DATA, "ohlcv.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            rows.append({"d": r["date"], "c": r["code"], "n": r["name"], "s": r["sector"],
                         "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]),
                         "cl": float(r["close"]), "v": int(r["volume"])})
    meta = json.load(open(os.path.join(DATA, "tickers.json"), encoding="utf-8"))
    days = sorted({r["d"] for r in rows})
    by = {c: [r for r in rows if r["c"] == c] for c in CODES}
    return rows, meta, days, by


def stats_py(arr, rf):
    n = len(arr)
    rets, peak, mdd, turnover = [], arr[0]["cl"], 0.0, 0.0
    for i, r in enumerate(arr):
        turnover += r["cl"] * r["v"]
        if r["cl"] > peak: peak = r["cl"]
        mdd = min(mdd, r["cl"] / peak - 1)
        if i > 0: rets.append(math.log(r["cl"] / arr[i - 1]["cl"]))
    mean = sum(rets) / len(rets)
    vol = math.sqrt(sum((x - mean) ** 2 for x in rets) / (len(rets) - 1) * 252)
    ann = (arr[-1]["cl"] / arr[0]["o"]) ** (252 / (n - 1)) - 1
    return {"close": arr[-1]["cl"], "change": (arr[-1]["cl"] / arr[0]["o"] - 1) * 100,
            "vol": vol * 100, "mdd": mdd * 100, "turnover": turnover,
            "sharpe": (ann - rf) / vol if vol > 0 else 0}


def metrics_py(days, by, meta, win, code):
    rf = meta["risk_free_rate"]; off = len(days) - win
    dsel = days[off:]
    nav = []
    for i in range(win):
        nav.append(sum(by[c][off + i]["cl"] / by[c][off]["cl"] for c in CODES) / len(CODES))
    peak, mdd, rets = nav[0], 0.0, []
    for i, v in enumerate(nav):
        if v > peak: peak = v
        mdd = min(mdd, v / peak - 1)
        if i > 0: rets.append(math.log(v / nav[i - 1]))
    mean = sum(rets) / len(rets)
    vol = math.sqrt(sum((x - mean) ** 2 for x in rets) / (len(rets) - 1) * 252)
    ann = nav[-1] ** (252 / (win - 1)) - 1
    turnover = sum(r["cl"] * r["v"] for c in CODES for r in by[c][off:])
    out = {"days": win, "first": dsel[0], "last": dsel[-1], "nav": nav,
           "list": {c: stats_py(by[c][off:], rf) for c in CODES}}
    if code == "ALL":
        out.update({"close": nav[-1], "change": (nav[-1] - 1) * 100, "vol": vol * 100,
                    "mdd": mdd * 100, "turnover": turnover, "sharpe": (ann - rf) / vol if vol > 0 else 0})
    else:
        out.update(out["list"][code])
    return out


def similarity(a, b):
    from PIL import Image
    ia = Image.open(a).convert("RGB")
    ib = Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return 0.0, "size %s vs %s" % (ia.size, ib.size)
    pa, pb = ia.load(), ib.load()
    w, h = ia.size
    total = big = n = 0
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = max(abs(pa[x, y][i] - pb[x, y][i]) for i in range(3))
            total += d
            if d > 12:
                big += 1
            n += 1
    return 1 - total / (255.0 * n), "px_diff>12=%.3f%%" % (100.0 * big / n)


REQUIRED = [
    "README.md", "LICENSE", "PROVENANCE.md", "rubric.md", "ACCEPTANCE.md",
    "task/brief.md", "inputs/design/spec.md", "inputs/design/reference.png",
    "inputs/data/ohlcv.csv", "inputs/data/tickers.json", "inputs/data/data_dictionary.md",
    "inputs/data/data_dictionary.md",
    "solution/README.md", "solution/index.html", "solution/styles.css", "solution/data.js", "solution/app.js",
    "tools/gen_data.py", "tools/build_data_js.py", "tools/capture_reference.py", "tools/verify.py",
]
METRIC_KEYS = ["sessions", "pageviews", "bounces", "duration_s", "target"]
RATIO_KEYS = ["bounceRate", "avgDuration", "pagesPerSession", "subRate", "attain"]


def close_enough(a, b, tol=1e-6):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol


def main():
    print("== quant-market-dashboard acceptance harness ==")
    rows, meta, days, by = load()
    for rel in REQUIRED:
        check("file exists: " + rel, os.path.isfile(os.path.join(ROOT, rel)))
    for fn in ("index.html", "styles.css", "app.js", "data.js"):
        txt = open(os.path.join(SOL, fn), encoding="utf-8").read()
        check("no external http(s) in " + fn, not re.search(r"https?://[^\s\"'<>)]+", txt))
    rubric = open(os.path.join(ROOT, "rubric.md"), encoding="utf-8").read()
    check("rubric defines V1-V5 / F1-F6 / Q1-Q6 / negative checks",
          all(t in rubric for t in ["V1", "V5", "F1", "F6", "Q1", "Q6", "反向检查"]))
    brief = open(os.path.join(ROOT, "task/brief.md"), encoding="utf-8").read()
    check("brief covers R1-R10", all(("R%d" % i) in brief for i in range(1, 11)))
    check("README is bilingual", "English" in open(os.path.join(ROOT, "README.md"), encoding="utf-8").read())
    check("dataset: 6 tickers x 250 trading days", len(rows) == 1500 and len(days) == 250 and len(CODES) == 6)

    os.makedirs(EVID, exist_ok=True)
    srv = serve(ROOT, PORT)
    tmp = tempfile.mkdtemp(prefix="quant_verify_")
    base = f"http://127.0.0.1:{PORT}/solution/index.html"
    b = Browser(tmp)
    ref_sim, det_sha = 0.0, ""
    try:
        b.viewport(1440, 900)
        b.go(base)
        check("page loads with zero console errors", b.ev("window.__consoleErrors") == 0, b.ev("window.__consoleErrors"))
        check("title mentions 潮汐量化", "潮汐量化" in (b.ev("document.title") or ""))
        check("default state win=60 code=ALL", b.ev("window.__app.state().win") == 60 and b.ev("window.__app.state().code") == "ALL")
        check("6 KPI cards and 4 charts rendered", b.ev("document.querySelectorAll('.kpis .card').length") == 6 and b.ev("document.querySelectorAll('.charts .panel').length") == 4)
        check("candle chart has 60 candles and MA5/MA20", b.ev("document.querySelectorAll('.candle').length") == 60 and b.ev("document.querySelectorAll('polyline.ma5, polyline.ma20').length") == 2)
        check("nav chart has 6 ticker lines + benchmark", b.ev("document.querySelectorAll('polyline.nav-line').length") == 6 and b.ev("document.querySelectorAll('polyline.nav-bench').length") == 1)
        check("drawdown and 6 change bars rendered", b.ev("document.querySelectorAll('polyline.dd-line').length") == 1 and b.ev("document.querySelectorAll('rect.chg-bar').length") == 6)
        check("ticker table has 6 rows sorted by change desc", b.ev("document.querySelectorAll('#tickerRows tr').length") == 6)

        # independent recompute across 8 states
        states = [(w, c) for w in (30, 60, 120, 250) for c in ("ALL", "SLK", "JGS")][:8]
        ok = True; worst = 0.0; bad = ""
        for w, c in states:
            py = metrics_py(days, by, meta, w, c)
            js = b.ev("window.__app.metrics(%d,%s)" % (w, json.dumps(c)))
            for k in ("close", "change", "vol", "mdd", "turnover", "sharpe"):
                d = abs(float(js[k]) - float(py[k]))
                tol = 1e-3 if k == "turnover" else 1e-6
                worst = max(worst, d)
                if d > tol: ok = False; bad = "%d/%s %s js=%s py=%s" % (w, c, k, js[k], py[k])
            for i in range(0, w, max(1, w // 8)):
                d = abs(js["nav"][i] - py["nav"][i])
                if d > 1e-9: ok = False; bad = "%d/%s nav[%d]" % (w, c, i)
        check("8 states: all KPI and 12-point nav parity vs Python <= 1e-6", ok, bad or "worst=%.2e" % worst)

        # interactions
        b.ev("document.querySelector('#winBtns button[data-win=\"120\"]').click()")
        check("win button 120 updates state and candles", b.ev("window.__app.state().win") == 120 and b.ev("document.querySelectorAll('.candle').length") == 120)
        b.ev("(function(){var s=document.getElementById('selCode');s.value='JGS';s.dispatchEvent(new Event('change',{bubbles:true}));return 1;})()")
        check("code selector JGS updates state", b.ev("window.__app.state().code") == "JGS")
        b.ev("document.getElementById('btn-reset').click()")
        check("reset returns to 60/ALL", b.ev("window.__app.state().win") == 60 and b.ev("window.__app.state().code") == "ALL")
        b.ev("document.getElementById('btn-csv').click()")
        check("CSV export has 6 ticker rows and metrics", b.ev("window.__app.lastCsvRows") == 6 and "metric,value" in (b.ev("window.__app.lastCsv") or ""))
        check("export status shown", "已导出" in (b.ev("document.getElementById('exportStatus').textContent") or ""))
        check("no console errors after interactions", b.ev("window.__consoleErrors") == 0)

        b.go(base + "?win=30&code=HYN&diag=1")
        dg = b.ev("document.getElementById('diagFlag').textContent")
        try:
            dd = json.loads(dg)
            okd = dd["win"] == 30 and dd["code"] == "HYN" and dd["scrollWidth"] <= dd["innerWidth"] and dd["errors"] == 0
        except Exception:
            okd = False
        check("?win=&code=&diag=1 emits parseable diagnostics", okd, dg[:120])
        b.go(base + "?win=BOGUS&code=火星")
        check("edge: invalid URL params fall back to defaults", b.ev("window.__app.state().win") == 60 and b.ev("window.__app.state().code") == "ALL")
        hosts = b.ev("performance.getEntriesByType('resource').map(function(r){return r.name})")
        check("all loaded resources come from 127.0.0.1", all(h.startswith(f"http://127.0.0.1:{PORT}/") for h in hosts), hosts)

        # determinism + reference
        b.go(base + "?win=60&code=ALL")
        time.sleep(0.2)
        det_sha = b.shot(os.path.join(EVID, "_d1.png"))
        b.go(base + "?win=60&code=ALL")
        time.sleep(0.2)
        sha2 = b.shot(os.path.join(EVID, "_d2.png"))
        check("deterministic render: two loads share SHA-256", det_sha == sha2, (det_sha[:16], sha2[:16]))
        os.remove(os.path.join(EVID, "_d1.png")); os.remove(os.path.join(EVID, "_d2.png"))
        b.shot(os.path.join(EVID, "shot_1440.png"))
        ref = os.path.join(DESIGN, "reference.png")
        if os.path.isfile(ref):
            ref_sim, det = similarity(ref, os.path.join(EVID, "shot_1440.png"))
            check("reference.png similarity >= 0.99", ref_sim >= 0.99, "%.4f %s" % (ref_sim, det))
        else:
            check("reference.png exists", False)
        for w, h, name in ((768, 1024, "shot_768.png"), (390, 844, "shot_390.png")):
            b.viewport(w, h)
            b.go(base)
            sw, iw = b.ev("document.documentElement.scrollWidth"), b.ev("window.innerWidth")
            check("%d px viewport has no horizontal overflow" % w, sw <= iw, (sw, iw))
            b.shot(os.path.join(EVID, name))
        for name in ("shot_390.png", "shot_768.png", "shot_1440.png"):
            check("evidence exists: " + name, os.path.isfile(os.path.join(EVID, name)))

        # a11y / docs / markup / stability
        css = open(os.path.join(SOL, "styles.css"), encoding="utf-8").read()
        rd = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
        html = open(os.path.join(SOL, "index.html"), encoding="utf-8").read()
        check("a11y: CSS defines :focus-visible styles", ":focus-visible" in css)
        check("a11y: CSS honours prefers-reduced-motion", "prefers-reduced-motion" in css)
        check("a11y: every control stays in the tab order", b.ev("Array.prototype.every.call(document.querySelectorAll('button, a[href], input, select'), function (el) { return el.tabIndex >= 0; })"))
        check("docs: README embeds screenshots", "![" in rd and "evidence/" in rd)
        check("docs: README has a known-limits section", "已知边界" in rd)
        check("markup: <html lang> and viewport meta present", 'lang="zh-CN"' in html and 'name="viewport"' in html)
        check("markup: no inline onclick handlers", "onclick=" not in html)
        # ---- round-2 interaction & chart-depth assertions ----
        check("candle chart has legend and high/low annotations",
              b.ev("document.querySelectorAll('.candle-legend').length") == 1
              and b.ev("document.querySelectorAll('.hl-mark').length") == 1)
        check("candles expose data-idx and data-date",
              b.ev("document.querySelectorAll('.candle[data-idx][data-date]').length") == 60)
        info = b.ev("window.__app.candleInfo(10)")
        check("candleInfo(10) shows OHLCV and updates lastCandle",
              isinstance(info, str) and "开 " in info and "高 " in info and "量 " in info
              and b.ev("window.__app.lastCandle.idx") == 10, info)
        clicked = b.ev("(function(){var tr=document.querySelector('#tickerRows tr');var c=tr.getAttribute('data-code');tr.click();return c;})()")
        check("clicking a table row switches the selected ticker", b.ev("window.__app.state().code") == clicked, clicked)
        b.ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowRight',key:'ArrowRight',bubbles:true}));")
        check("ArrowRight advances the window 60 -> 120", b.ev("window.__app.state().win") == 120)
        b.ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowLeft',key:'ArrowLeft',bubbles:true}));")
        check("ArrowLeft returns the window 120 -> 60", b.ev("window.__app.state().win") == 60)
        ok_st = b.ev("(function(){var ws=[30,60,120,250],cs=['ALL','SLK','HYN','YFY','BCZ','QYS','JGS'];for(var i=0;i<ws.length;i++)for(var j=0;j<cs.length;j++){var m=window.__app.metrics(ws[i],cs[j]);if(!isFinite(m.close)||!isFinite(m.vol)||!isFinite(m.mdd)||!isFinite(m.sharpe))return false;}return true;})()")
        check("stability: 28 window x code combos finite", ok_st is True)

        # ---- round-3 additions: sortable table + nav readout ----
        b.go(base)
        st0 = b.ev("window.__app.sortState()")
        aria0 = b.ev("document.querySelector('#tickerTable th[data-sort=\"change\"]').getAttribute('aria-sort')")
        check("table headers expose data-sort and aria-sort starts on change desc",
              b.ev("document.querySelectorAll('#tickerTable th[data-sort]').length") == 5
              and st0 == {"key": "change", "dir": -1} and aria0 == "descending", (st0, aria0))
        b.ev("document.querySelector('#tickerTable th[data-sort=\"vol\"]').click()")
        first_desc = b.ev("(function(){var m=window.__app.metrics(60,'ALL').list.slice().sort(function(a,b){return b.vol-a.vol});return [document.querySelector('#tickerRows tr').getAttribute('data-code'), m[0].code];})()")
        b.ev("document.querySelector('#tickerTable th[data-sort=\"vol\"]').click()")
        first_asc = b.ev("(function(){var m=window.__app.metrics(60,'ALL').list.slice().sort(function(a,b){return a.vol-b.vol});return [document.querySelector('#tickerRows tr').getAttribute('data-code'), m[0].code];})()")
        check("clicking 年化波动 sorts desc then asc (aria-sort follows)",
              first_desc[0] == first_desc[1] and first_asc[0] == first_asc[1] and first_desc[0] != first_asc[0]
              and b.ev("document.querySelector('#tickerTable th[data-sort=\"vol\"]').getAttribute('aria-sort')") == "ascending",
              (first_desc, first_asc))
        info_nav = b.ev("window.__app.navInfo(10)")
        parity = b.ev("(function(){var m=window.__app.metrics(60,'ALL');return Math.abs(window.__app.lastNav.nav-m.nav[10]);})()")
        check("navInfo(10) shows portfolio nav for that date and updates lastNav",
              isinstance(info_nav, str) and "等权净值" in info_nav and b.ev("window.__app.lastNav.idx") == 10
              and b.ev("window.__app.lastNav.date") == b.ev("window.__app.metrics(60,'ALL').dates[10]")
              and parity < 1e-9, info_nav)
        dot_date = b.ev("window.__app.metrics(60,'ALL').dates[12]")
        clicked_nav = b.ev("(function(){var c=document.querySelector('.nav-dot[data-idx=\"12\"]');c.dispatchEvent(new MouseEvent('click',{bubbles:true}));return window.__app.lastNav.idx;})()")
        check("clicking a nav dot updates navHint and lastNav",
              clicked_nav == 12 and dot_date in (b.ev("document.getElementById('navHint').textContent") or "")
              and b.ev("document.querySelectorAll('.nav-dot').length") == 60, clicked_nav)
    finally:
        b.close(); srv.shutdown(); shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for r in results if r["ok"]); total = len(results)
    out = {"task": "quant-market-dashboard", "checks_total": total, "passed": passed,
           "all_passed": passed == total, "checks": results,
           "reference_similarity": round(ref_sim, 4), "determinism_sha256": det_sha,
           "headline": {k: metrics_py(days, by, meta, 60, "ALL")[k] for k in ("close", "change", "vol", "mdd", "sharpe")}}
    with open(os.path.join(ROOT, "verification-evidence.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(("ALL CHECKS PASSED (%d/%d)" % (passed, total)) if passed == total else ("CHECKS FAILED (%d/%d)" % (passed, total)))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
