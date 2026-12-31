(function () {
  "use strict";
  var D = window.MARKET_DATA;
  var DAYS = D.days, ROWS = D.rows, META = D.meta;
  var CODES = Object.keys(META.tickers);
  var RF = META.risk_free_rate;
  var BY = {};
  CODES.forEach(function (c) { BY[c] = ROWS.filter(function (r) { return r.c === c; }); });
  var NDAY = DAYS.length;

  function $(id) { return document.getElementById(id); }
  function fmt(n, d) { return Number(n).toLocaleString("zh-CN", { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function pct(n) { return (n >= 0 ? "+" : "") + n.toFixed(2) + "%"; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // ---------- pure recompute (mirrors tools/verify.py) ----------
  function sliceOf(code, win) {
    var arr = BY[code];
    return arr.slice(Math.max(0, arr.length - win));
  }
  function stats(arr) {
    var n = arr.length, first = arr[0], last = arr[n - 1];
    var rets = [], closes = [], peak = arr[0].cl, mdd = 0, turnover = 0;
    for (var i = 0; i < n; i++) {
      closes.push(arr[i].cl);
      turnover += arr[i].cl * arr[i].v;
      if (arr[i].cl > peak) peak = arr[i].cl;
      var dd = arr[i].cl / peak - 1;
      if (dd < mdd) mdd = dd;
      if (i > 0) rets.push(Math.log(arr[i].cl / arr[i - 1].cl));
    }
    var mean = rets.reduce(function (a, b) { return a + b; }, 0) / rets.length;
    var va = rets.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / (rets.length - 1);
    var vol = Math.sqrt(va * 252);
    var ann = Math.pow(last.cl / first.o, 252 / (n - 1)) - 1;
    var sharpe = vol > 0 ? (ann - RF) / vol : 0;
    return {
      code: first.c, name: first.n, sector: first.s, first: first.d, last: last.d,
      open0: first.o, close: last.cl, change: (last.cl / first.o - 1) * 100,
      vol: vol * 100, mdd: mdd * 100, turnover: turnover, sharpe: sharpe,
      closes: closes, rets: rets
    };
  }
  function portfolio(win) {
    var m = {}, i, c, arr, s;
    for (i = 0; i < CODES.length; i++) m[CODES[i]] = {};
    var dates = DAYS.slice(Math.max(0, NDAY - win));
    dates.forEach(function (d, idx) {
      CODES.forEach(function (c) {
        var r = BY[c][Math.max(0, NDAY - win) + idx];
        m[c][d] = r.cl;
      });
    });
    var nav = dates.map(function (d) {
      var sum = 0;
      CODES.forEach(function (c) { sum += m[c][d] / BY[c][Math.max(0, NDAY - win)].cl; });
      return sum / CODES.length;
    });
    return { dates: dates, nav: nav, byCode: m };
  }
  function metrics(win, code) {
    var list = CODES.map(function (c) { return stats(sliceOf(c, win)); });
    var sel = code === "ALL" ? null : list.filter(function (x) { return x.code === code; })[0];
    var p = portfolio(win), nav = p.nav, n = nav.length;
    var rets = [], peak = nav[0], mdd = 0, turnover = 0, i, c, arr;
    for (i = 0; i < n; i++) {
      if (nav[i] > peak) peak = nav[i];
      var dd = nav[i] / peak - 1;
      if (dd < mdd) mdd = dd;
      if (i > 0) rets.push(Math.log(nav[i] / nav[i - 1]));
    }
    for (i = 0; i < CODES.length; i++) {
      arr = sliceOf(CODES[i], win);
      for (var j = 0; j < arr.length; j++) turnover += arr[j].cl * arr[j].v;
    }
    var mean = rets.reduce(function (a, b) { return a + b; }, 0) / rets.length;
    var vol = Math.sqrt(rets.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / (rets.length - 1) * 252);
    var ann = Math.pow(nav[n - 1], 252 / (n - 1)) - 1;
    return {
      win: win, code: code, days: n, first: p.dates[0], last: p.dates[n - 1],
      nav: nav, dates: p.dates, byCode: p.byCode, list: list,
      sel: sel, close: sel ? sel.close : nav[n - 1],
      change: sel ? sel.change : (nav[n - 1] - 1) * 100,
      vol: sel ? sel.vol : vol * 100,
      mdd: sel ? sel.mdd : mdd * 100,
      turnover: sel ? sel.turnover : turnover,
      sharpe: sel ? sel.sharpe : (vol > 0 ? (ann - RF) / vol : 0),
      ann: ann * 100
    };
  }
  function ma(arr, k, key) {
    return arr.map(function (_, i) {
      if (i < k - 1) return null;
      var s = 0;
      for (var j = i - k + 1; j <= i; j++) s += arr[j][key];
      return s / k;
    });
  }

  // ---------- charts (hand-written inline SVG) ----------
  function chartCandle(m) {
    var arr = sliceOf(m.code === "ALL" ? "SLK" : m.code, m.win);
    var W = 1160, H = 300, l = 56, r = 20, top = 18, bot = 44;
    var iw = W - l - r, ih = H - top - bot - 84, vh = 68;
    var hi = Math.max.apply(null, arr.map(function (x) { return x.h; }));
    var lo = Math.min.apply(null, arr.map(function (x) { return x.l; }));
    var pad = (hi - lo) * 0.06 || 1;
    hi += pad; lo -= pad;
    var maxv = Math.max.apply(null, arr.map(function (x) { return x.v; }));
    var n = arr.length, step = iw / n, bw = Math.max(2, Math.min(10, step * 0.62));
    var Y = function (v) { return top + ih * (hi - v) / (hi - lo); };
    var s = '<svg viewBox="0 0 1160 300" role="img" aria-label="K 线与成交量">';
    for (var g = 0; g <= 4; g++) {
      var y = top + ih * g / 4, val = hi - (hi - lo) * g / 4;
      s += '<line x1="' + l + '" y1="' + y.toFixed(1) + '" x2="' + (W - r) + '" y2="' + y.toFixed(1) + '" stroke="#1d2b42" stroke-width="1"/>';
      s += '<text x="' + (l - 8) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end" font-size="10" fill="#8aa0b8">' + val.toFixed(2) + '</text>';
    }
    var ma5 = ma(arr, 5, "cl"), ma20 = ma(arr, 20, "cl");
    function poly(vals) {
      var out = [];
      for (var i = 0; i < vals.length; i++) if (vals[i] !== null) out.push((l + (i + 0.5) * step).toFixed(1) + "," + Y(vals[i]).toFixed(1));
      return out.join(" ");
    }
    s += '<polyline class="ma20" points="' + poly(ma20) + '" fill="none" stroke="#f0b35a" stroke-width="1.6"/>';
    s += '<polyline class="ma5" points="' + poly(ma5) + '" fill="none" stroke="#3dd6c6" stroke-width="1.6"/>';
    for (var i = 0; i < n; i++) {
      var x = l + (i + 0.5) * step, up = arr[i].cl >= arr[i].o;
      var col = up ? "#ef4b4b" : "#28b47a";
      s += '<line x1="' + x.toFixed(1) + '" y1="' + Y(arr[i].h).toFixed(1) + '" x2="' + x.toFixed(1) + '" y2="' + Y(arr[i].l).toFixed(1) + '" stroke="' + col + '" stroke-width="1"/>';
      var y1 = Y(Math.max(arr[i].o, arr[i].cl)), y2 = Y(Math.min(arr[i].o, arr[i].cl));
      s += '<rect class="candle" data-idx="' + i + '" data-date="' + arr[i].d + '" data-up="' + (up ? "1" : "0") + '" x="' + (x - bw / 2).toFixed(1) + '" y="' + y1.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(1, y2 - y1).toFixed(1) + '" fill="' + col + '"/>';
      var vy = top + ih + 84 - (arr[i].v / maxv) * vh;
      s += '<rect class="vol-bar" x="' + (x - bw / 2).toFixed(1) + '" y="' + vy.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + (top + ih + 84 - vy).toFixed(1) + '" fill="' + col + '" opacity="0.55"/>';
    }
    var hiIdx = 0, loIdx = 0;
    for (var z = 1; z < n; z++) { if (arr[z].h > arr[hiIdx].h) hiIdx = z; if (arr[z].l < arr[loIdx].l) loIdx = z; }
    s += '<text x="' + l + '" y="' + (top + ih + 18) + '" font-size="11" fill="#8aa0b8">成交量 · MA5 青 / MA20 琥珀 · 红涨绿跌</text>';
    s += '<g class="candle-legend"><line x1="' + (l + 220) + '" y1="' + (top + ih + 14) + '" x2="' + (l + 240) + '" y2="' + (top + ih + 14) + '" stroke="#3dd6c6" stroke-width="2"/>' +
         '<text x="' + (l + 246) + '" y="' + (top + ih + 18) + '" font-size="10" fill="#8aa0b8">MA5</text>' +
         '<line x1="' + (l + 290) + '" y1="' + (top + ih + 14) + '" x2="' + (l + 310) + '" y2="' + (top + ih + 14) + '" stroke="#f0b35a" stroke-width="2"/>' +
         '<text x="' + (l + 316) + '" y="' + (top + ih + 18) + '" font-size="10" fill="#8aa0b8">MA20</text></g>';
    s += '<text class="hl-mark" x="' + (l + iw).toFixed(1) + '" y="' + (top - 4) + '" text-anchor="end" font-size="10" fill="#ef4b4b">区间高 ' + arr[hiIdx].h.toFixed(2) + ' · 区间低 ' + arr[loIdx].l.toFixed(2) + '</text>';
    for (var k = 0; k <= 4; k++) {
      var idx = Math.round((n - 1) * k / 4);
      s += '<text x="' + (l + (idx + 0.5) * step).toFixed(1) + '" y="' + (H - 12) + '" text-anchor="middle" font-size="10" fill="#8aa0b8">' + arr[idx].d.slice(5) + '</text>';
    }
    return s + "</svg>";
  }
  function chartNav(m) {
    var W = 1160, H = 230, l = 56, r = 20, t = 18, b = 30, iw = W - l - r, ih = H - t - b;
    var all = [], i, c, d;
    CODES.forEach(function (c) {
      var b0 = BY[c][Math.max(0, NDAY - m.win)].cl;
      BY[c].slice(Math.max(0, NDAY - m.win)).forEach(function (r) { all.push(r.cl / b0 * 100); });
    });
    m.nav.forEach(function (v) { all.push(v * 100); });
    var hi = Math.max.apply(null, all) * 1.02, lo = Math.min.apply(null, all) * 0.98;
    var X = function (i) { return l + iw * i / (m.dates.length - 1); };
    var Y = function (v) { return t + ih * (hi - v) / (hi - lo); };
    var s = '<svg viewBox="0 0 1160 230" role="img" aria-label="归一化净值曲线">';
    for (var g = 0; g <= 4; g++) {
      var y = t + ih * g / 4, val = hi - (hi - lo) * g / 4;
      s += '<line x1="' + l + '" y1="' + y.toFixed(1) + '" x2="' + (W - r) + '" y2="' + y.toFixed(1) + '" stroke="#1d2b42"/>';
      s += '<text x="' + (l - 8) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end" font-size="10" fill="#8aa0b8">' + val.toFixed(0) + '</text>';
    }
    var cols = ["#5b8cff", "#3dd6c6", "#f0b35a", "#a78bfa", "#f472b6", "#fb923c"];
    CODES.forEach(function (c, ci) {
      var b0 = BY[c][Math.max(0, NDAY - m.win)].cl, pts = [];
      for (i = 0; i < m.dates.length; i++) pts.push(X(i).toFixed(1) + "," + Y(m.byCode[c][m.dates[i]] / b0 * 100).toFixed(1));
      s += '<polyline class="nav-line" data-code="' + c + '" points="' + pts.join(" ") + '" fill="none" stroke="' + cols[ci] + '" stroke-width="' + (m.code === c ? 2.6 : 1.3) + '" opacity="' + (m.code === "ALL" || m.code === c ? 0.95 : 0.32) + '"/>';
    });
    var bpts = m.nav.map(function (v, i) { return X(i).toFixed(1) + "," + Y(v * 100).toFixed(1); });
    s += '<polyline class="nav-bench" points="' + bpts.join(" ") + '" fill="none" stroke="#e6f1fb" stroke-width="2" stroke-dasharray="6 4"/>';
    for (var z = 0; z < m.nav.length; z++) {
      s += '<circle class="nav-dot" data-idx="' + z + '" data-date="' + m.dates[z] + '" cx="' + X(z).toFixed(1) + '" cy="' + Y(m.nav[z] * 100).toFixed(1) + '" r="7" fill="transparent"/>';
    }
    for (var k = 0; k <= 4; k++) {
      var idx = Math.round((m.dates.length - 1) * k / 4);
      s += '<text x="' + X(idx).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" font-size="10" fill="#8aa0b8">' + m.dates[idx].slice(5) + '</text>';
    }
    return s + "</svg>";
  }
  function chartDrawdown(m) {
    var W = 360, H = 220, l = 44, r = 14, t = 16, b = 30, iw = W - l - r, ih = H - t - b;
    var peak = m.nav[0], dds = m.nav.map(function (v) { if (v > peak) peak = v; return (v / peak - 1) * 100; });
    var lo = Math.min.apply(null, dds) * 1.08 || -1;
    var X = function (i) { return l + iw * i / (dds.length - 1); };
    var Y = function (v) { return t + ih * (0 - v) / (0 - lo); };
    var pts = dds.map(function (v, i) { return X(i).toFixed(1) + "," + Y(v).toFixed(1); });
    var s = '<svg viewBox="0 0 360 220" role="img" aria-label="等权组合回撤">';
    for (var g = 0; g <= 4; g++) {
      var y = t + ih * g / 4, val = -(0 - lo) * g / 4;
      s += '<line x1="' + l + '" y1="' + y.toFixed(1) + '" x2="' + (W - r) + '" y2="' + y.toFixed(1) + '" stroke="#1d2b42"/>';
      s += '<text x="' + (l - 6) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end" font-size="10" fill="#8aa0b8">' + val.toFixed(1) + '%</text>';
    }
    s += '<polygon class="dd-area" points="' + l + ',' + t + ' ' + pts.join(" ") + ' ' + (l + iw) + ',' + t + '" fill="#28b47a" opacity="0.22"/>';
    s += '<polyline class="dd-line" points="' + pts.join(" ") + '" fill="none" stroke="#28b47a" stroke-width="1.8"/>';
    return s + "</svg>";
  }
  function chartBars(list) {
    var W = 360, H = 220, l = 62, r = 54, t = 16, bh = 24, gap = 14;
    var mx = Math.max.apply(null, list.map(function (x) { return Math.abs(x.change); })) || 1;
    var iw = W - l - r;
    var s = '<svg viewBox="0 0 360 220" role="img" aria-label="标的区间涨跌幅">';
    list.forEach(function (x, i) {
      var y = t + i * (bh + gap), w = Math.abs(x.change) / mx * iw;
      s += '<text x="' + (l - 8) + '" y="' + (y + 16) + '" text-anchor="end" font-size="11" fill="#8aa0b8">' + x.code + '</text>';
      s += '<rect class="chg-bar" data-code="' + x.code + '" x="' + (x.change >= 0 ? l : l + iw - w).toFixed(1) + '" y="' + y + '" width="' + w.toFixed(1) + '" height="' + bh + '" rx="4" fill="' + (x.change >= 0 ? "#ef4b4b" : "#28b47a") + '"/>';
      s += '<text x="' + (W - 8) + '" y="' + (y + 16) + '" text-anchor="end" font-size="11" fill="' + (x.change >= 0 ? "#ef4b4b" : "#28b47a") + '">' + pct(x.change) + '</text>';
    });
    return s + "</svg>";
  }

  // ---------- state / render ----------
  var q = new URLSearchParams(location.search);
  var S = { win: 60, code: "ALL", sort: { key: "change", dir: -1 } };
  var SORT_LABEL = { close: "期末价", change: "涨跌幅", vol: "年化波动", mdd: "最大回撤", sharpe: "夏普" };
  if (q.get("win") && ["30", "60", "120", "ALL"].indexOf(q.get("win")) >= 0) S.win = q.get("win") === "ALL" ? NDAY : parseInt(q.get("win"), 10);
  if (q.get("code") && CODES.indexOf(q.get("code")) >= 0) S.code = q.get("code");
  var LAST = null;

  function sortList(list) {
    var k = S.sort.key, d = S.sort.dir;
    return list.slice().sort(function (a, b) { return (a[k] - b[k]) * d || (a.code < b.code ? -1 : 1); });
  }

  function exportCsv() {
    var m = LAST, lines = ["metric,value"];
    lines.push("window," + m.win + ",code," + m.code);
    lines.push("first," + m.first + ",last," + m.last);
    lines.push("close," + m.close.toFixed(2) + ",change_pct," + m.change.toFixed(2));
    lines.push("vol_annual_pct," + m.vol.toFixed(2) + ",mdd_pct," + m.mdd.toFixed(2));
    lines.push("turnover," + m.turnover.toFixed(0) + ",sharpe," + m.sharpe.toFixed(3));
    lines.push("", "code,name,sector,close,change_pct,vol_pct,mdd_pct,sharpe,turnover");
    m.list.forEach(function (x) {
      lines.push([x.code, x.name, x.sector, x.close.toFixed(2), x.change.toFixed(2), x.vol.toFixed(2), x.mdd.toFixed(2), x.sharpe.toFixed(3), x.turnover.toFixed(0)].join(","));
    });
    window.__app.lastCsv = lines.join("\n");
    window.__app.lastCsvRows = m.list.length;
    $("exportStatus").textContent = "已导出 " + m.list.length + " 个标的 + 6 项指标（CSV）";
  }
  function render() {
    var m = metrics(S.win, S.code);
    LAST = m;
    $("kpi-close").textContent = fmt(m.close, 2);
    $("kpi-change").textContent = pct(m.change);
    $("kpi-change").style.color = m.change >= 0 ? "#ef4b4b" : "#28b47a";
    $("kpi-vol").textContent = m.vol.toFixed(2) + "%";
    $("kpi-mdd").textContent = m.mdd.toFixed(2) + "%";
    $("kpi-turnover").textContent = "¥" + (m.turnover / 1e8).toFixed(2) + " 亿";
    $("kpi-sharpe").textContent = m.sharpe.toFixed(2);
    $("periodLabel").textContent = m.first + " .. " + m.last + " · " + m.days + " 交易日";
    $("candleHint").textContent = "K 线：" + (m.code === "ALL" ? "SLK（基准标的）" : m.code);
    $("navHint").textContent = "6 标的归一化净值（起点 100）+ 等权基准虚线";
    $("ddHint").textContent = "等权组合最大回撤 " + m.mdd.toFixed(2) + "%";
    $("chgHint").textContent = "按区间涨跌幅降序 · 红涨绿跌";
    $("chart-candle").innerHTML = chartCandle(m);
    $("chart-nav").innerHTML = chartNav(m);
    $("chart-dd").innerHTML = chartDrawdown(m);
    $("chart-bars").innerHTML = chartBars(m.list.slice().sort(function (a, b) { return b.change - a.change; }));
    var sorted = sortList(m.list);
    $("tickerTitle").textContent = "六标的收益风险表（按" + SORT_LABEL[S.sort.key] + (S.sort.dir < 0 ? "降序" : "升序") + "）";
    Array.prototype.forEach.call(document.querySelectorAll("#tickerTable thead th"), function (th) {
      var k = th.getAttribute("data-sort");
      if (!k) return;
      if (k === S.sort.key) th.setAttribute("aria-sort", S.sort.dir < 0 ? "descending" : "ascending");
      else th.removeAttribute("aria-sort");
    });
    $("tickerRows").innerHTML = sorted.map(function (x, i) {
      return '<tr data-code="' + x.code + '"><td>' + (i + 1) + '</td><td>' + x.code + ' ' + esc(x.name) + '</td><td>' + esc(x.sector) +
        '</td><td class="num">' + x.close.toFixed(2) + '</td><td class="num" style="color:' + (x.change >= 0 ? "#ef4b4b" : "#28b47a") + '">' + pct(x.change) +
        '</td><td class="num">' + x.vol.toFixed(2) + '%</td><td class="num">' + x.mdd.toFixed(2) + '%</td><td class="num">' + x.sharpe.toFixed(2) + '</td></tr>';
    }).join("");
    document.querySelectorAll("#winBtns button").forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-win") === String(S.win)); });
    $("selCode").value = S.code;
    var dg = q.get("diag") === "1" ? {
      win: S.win, code: S.code, close: m.close, change: m.change, vol: m.vol, mdd: m.mdd,
      sharpe: m.sharpe, scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth, errors: window.__consoleErrors
    } : null;
    $("diagFlag").textContent = dg ? JSON.stringify(dg) : "";
  }
  function setState(patch) {
    if (patch.win !== undefined) S.win = patch.win === "ALL" ? NDAY : parseInt(patch.win, 10);
    if (patch.code !== undefined) S.code = patch.code;
    render();
  }

  $("winBtns").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-win]");
    if (b) setState({ win: b.getAttribute("data-win") });
  });
  $("selCode").addEventListener("change", function () { setState({ code: this.value }); });
  $("btn-reset").addEventListener("click", function () { setState({ win: 60, code: "ALL" }); $("exportStatus").textContent = ""; });
  $("btn-csv").addEventListener("click", exportCsv);
  function candleInfo(idx) {
    var code = S.code === "ALL" ? "SLK" : S.code;
    var r = sliceOf(code, S.win)[idx];
    if (!r) return "";
    var txt = r.d + " · " + code + "  开 " + r.o.toFixed(2) + " / 高 " + r.h.toFixed(2) +
      " / 低 " + r.l.toFixed(2) + " / 收 " + r.cl.toFixed(2) + " · 量 " + fmt(r.v) +
      " · 涨跌 " + pct((r.cl / r.o - 1) * 100);
    $("candleTip").textContent = txt;
    window.__app.lastCandle = { idx: idx, date: r.d, close: r.cl, volume: r.v };
    return txt;
  }
  $("chart-candle").addEventListener("mousemove", function (e) {
    var el = e.target.closest(".candle");
    if (el) candleInfo(parseInt(el.getAttribute("data-idx"), 10));
  });
  $("chart-candle").addEventListener("click", function (e) {
    var el = e.target.closest(".candle");
    if (el) candleInfo(parseInt(el.getAttribute("data-idx"), 10));
  });
  $("tickerRows").addEventListener("click", function (e) {
    var tr = e.target.closest("tr[data-code]");
    if (tr) setState({ code: tr.getAttribute("data-code") });
  });
  document.querySelector("#tickerTable thead").addEventListener("click", function (e) {
    var th = e.target.closest("th[data-sort]");
    if (!th) return;
    var k = th.getAttribute("data-sort");
    S.sort = S.sort.key === k ? { key: k, dir: -S.sort.dir } : { key: k, dir: -1 };
    render();
    window.__app.lastSort = { key: S.sort.key, dir: S.sort.dir };
  });
  function navInfo(idx) {
    var m = LAST;
    if (!m || idx < 0 || idx >= m.nav.length) return "";
    var v = m.nav[idx], prev = idx > 0 ? m.nav[idx - 1] : v;
    var txt = m.dates[idx] + " · 等权净值 " + (v * 100).toFixed(2) + " · 当日 " + pct((v / prev - 1) * 100) +
      " · 区间累计 " + pct((v - 1) * 100);
    $("navHint").textContent = txt;
    window.__app.lastNav = { idx: idx, date: m.dates[idx], nav: v };
    return txt;
  }
  $("chart-nav").addEventListener("mousemove", function (e) {
    var el = e.target.closest(".nav-dot");
    if (el) navInfo(parseInt(el.getAttribute("data-idx"), 10));
  });
  $("chart-nav").addEventListener("click", function (e) {
    var el = e.target.closest(".nav-dot");
    if (el) navInfo(parseInt(el.getAttribute("data-idx"), 10));
  });
  window.addEventListener("keydown", function (e) {
    if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    var wins = [30, 60, 120, 250], i = wins.indexOf(S.win);
    if (e.code === "ArrowLeft" && i > 0) setState({ win: wins[i - 1] });
    if (e.code === "ArrowRight" && i < wins.length - 1) setState({ win: wins[i + 1] });
  });
  window.__app = {
    DAYS: DAYS, CODES: CODES, state: function () { return { win: S.win, code: S.code }; }, setState: setState,
    metrics: metrics, stats: stats, sliceOf: sliceOf, ma: ma, candleInfo: candleInfo, exportCsv: exportCsv,
    navInfo: navInfo, sortState: function () { return { key: S.sort.key, dir: S.sort.dir }; },
    lastCandle: null, lastNav: null, lastSort: null, lastCsv: "", lastCsvRows: 0, ready: true
  };
  render();
})();
