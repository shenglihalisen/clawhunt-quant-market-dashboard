#!/usr/bin/env python
"""Pack inputs/data into solution/data.js so the page also runs over file://."""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "inputs", "data")
SOL = os.path.join(ROOT, "solution")


def main():
    rows = []
    with open(os.path.join(DATA, "ohlcv.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "d": r["date"], "c": r["code"], "n": r["name"], "s": r["sector"],
                "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]),
                "cl": float(r["close"]), "v": int(r["volume"]),
            })
    meta = json.load(open(os.path.join(DATA, "tickers.json"), encoding="utf-8"))
    days = sorted({r["d"] for r in rows})
    out = {"days": days, "rows": rows, "meta": meta}
    with open(os.path.join(SOL, "data.js"), "w", encoding="utf-8") as f:
        f.write("window.MARKET_DATA = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("packed", len(rows), "rows into solution/data.js")


if __name__ == "__main__":
    main()
