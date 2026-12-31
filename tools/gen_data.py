#!/usr/bin/env python
"""Generate deterministic synthetic OHLCV market data for 6 fictional tickers (250 trading days)."""
import csv
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "inputs", "data")
os.makedirs(DATA, exist_ok=True)

RNG = random.Random(20261231)
TICKERS = [
    {"code": "SLK", "name": "星澜科技", "sector": "半导体", "start": 48.6, "drift": 0.00055, "vol": 0.0185},
    {"code": "HYN", "name": "海岳能源", "sector": "新能源", "start": 31.2, "drift": 0.00025, "vol": 0.0150},
    {"code": "YFY", "name": "云帆医药", "sector": "医药", "start": 62.4, "drift": 0.00035, "vol": 0.0135},
    {"code": "BCZ", "name": "北辰智造", "sector": "工业", "start": 24.8, "drift": 0.00015, "vol": 0.0165},
    {"code": "QYS", "name": "清源食品", "sector": "消费", "start": 18.9, "drift": 0.00010, "vol": 0.0105},
    {"code": "JGS", "name": "极光算力", "sector": "算力", "start": 85.0, "drift": 0.00065, "vol": 0.0240},
]


def trading_days(n=250):
    days = []
    d = 2  # 2025-01-02
    import datetime
    cur = datetime.date(2025, 1, 2)
    while len(days) < n:
        if cur.weekday() < 5:
            days.append(cur.isoformat())
        cur += datetime.timedelta(days=1)
    return days


def main():
    days = trading_days()
    rows = []
    meta = {}
    for t in TICKERS:
        price = t["start"]
        closes = []
        for i, day in enumerate(days):
            shock = RNG.gauss(0, t["vol"])
            # deterministic mild regime wave, shared market factor
            market = 0.004 * math.sin(i / 21.0)
            ret = t["drift"] + shock + market
            o = round(price * (1 + RNG.gauss(0, 0.004)), 2)
            c = round(max(1.0, price * (1 + ret)), 2)
            hi = round(max(o, c) * (1 + abs(RNG.gauss(0, 0.006))), 2)
            lo = round(min(o, c) * (1 - abs(RNG.gauss(0, 0.006))), 2)
            vol = int(120000 + abs(ret) * 18000000 + RNG.randint(0, 90000))
            rows.append([day, t["code"], t["name"], t["sector"], "%.2f" % o, "%.2f" % hi,
                         "%.2f" % lo, "%.2f" % c, vol])
            closes.append(c)
            price = c
        meta[t["code"]] = {"name": t["name"], "sector": t["sector"], "start": t["start"], "last": closes[-1]}
    with open(os.path.join(DATA, "ohlcv.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "code", "name", "sector", "open", "high", "low", "close", "volume"])
        w.writerows(rows)
    with open(os.path.join(DATA, "tickers.json"), "w", encoding="utf-8") as f:
        json.dump({"seed": 20261231, "trading_days": len(days), "first": days[0], "last": days[-1],
                   "tickers": meta, "risk_free_rate": 0.02}, f, ensure_ascii=False, indent=1)
    print("generated", len(rows), "rows; days", len(days), days[0], "..", days[-1])


if __name__ == "__main__":
    main()
