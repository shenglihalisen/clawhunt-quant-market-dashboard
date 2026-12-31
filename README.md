# 潮汐量化 · 2025 多标的行情走势分析台

![首屏截图](evidence/shot_1440.png)

![768px](evidence/shot_768.png) · ![390px](evidence/shot_390.png)

> 逐条验收自查：[ACCEPTANCE.md](ACCEPTANCE.md)

一套纯前端的行情复盘台：6 个虚构标的、250 个交易日的 OHLCV 日表，按区间（30/60/120/全部）和标的（等权组合 / 单标的）切换，看 K 线、双均线、成交量、归一化净值、回撤水下、波动率与夏普比率。页面上每个数字都能从原始 CSV 复算出来。

## 怎么跑

双击 `solution/index.html`，或 `cd solution && python -m http.server 8000`。

- `?win=120&code=JGS`：设定初始区间与标的
- `?diag=1`：页脚输出诊断 JSON

## 里面有什么

- `task/brief.md` —— 需求书（三轮：指标与筛选 → K 线与风险图 → 表格与交付）
- `inputs/data/` —— `ohlcv.csv`（1,500 行）、`tickers.json`、`data_dictionary.md`；`inputs/design/spec.md` 界面规格、`reference.png` 参考截图
- `solution/` —— `index.html` / `styles.css` / `data.js` / `app.js` / `README.md`
- `rubric.md`、`tools/verify.py`

## 指标口径（一句话版）

- 区间涨跌幅 = 末日 close / 首日 open − 1；年化波动率 = `std(日对数收益) × √252`；最大回撤 = 相对区间峰值最大跌幅；夏普 = (年化收益 − 2%) / 年化波动率。
- 等权组合 Daily 净值 = 6 标的各自 `close / 窗口首日 close` 的算术平均；组合指标在同一净值序列上计算。
- K 线按国内习惯红涨绿跌（收盘 ≥ 开盘为红）。

## 实测

| 项 | 结果 |
|---|---|
| `python tools/verify.py` | ALL CHECKS PASSED (68/68) |
| 8 个筛选状态 KPI 与 Python 独立复算 | 差 ≤ 1e-6；净值序列逐点差 ≤ 1e-9 |
| 稳定性 | 28 个窗口 × 标的组合全有限 |
| 确定性截图 | 两次加载 1440×900 SHA-256 一致（见 `verification-evidence.json`） |
| 视口 | 390 / 768 / 1440 无横向滚动 |

## 几个取舍

- K 线用价格两位小数直接算，成交量柱按窗口内最大量归一，不把 250 天全铺在一屏——默认 60 日可读，想看全貌用 250 日。
- 组合指标在等权净值序列上算，不把 6 个标的的成交额与单标的收盘价混算；表格与 K 线图因此分工明确。
- 蜡烛支持悬停/点击读数，点击表格行切换标的，`←/→` 切换窗口；所有读数都来自同一份 CSV，不额外缓存计算结果。

## 几个取舍

- K 线用价格两位小数直接算，成交量柱按窗口内最大量归一，不把 250 天全铺在一屏——默认 60 日可读，想看全貌用 250 日。
- 组合指标在等权净值序列上算，不把 6 个标的的成交额与单标的收盘价混算；表格与 K 线图因此分工明确。
- 蜡烛支持悬停/点击读数，点击表格行切换标的，`←/→` 切换窗口；所有读数都来自同一份 CSV，不额外缓存计算结果。

## 说明

- 数据由 `tools/gen_data.py` 用固定种子（20261231）合成，标的名称与行情均为虚构，不构成投资建议。
- 图表是手写内联 SVG，没有图表库；`solution/data.js` 由 `tools/build_data_js.py` 从 CSV 生成，保证 `file://` 也能跑。
- 改完数据要跑 `tools/build_data_js.py` 重新打包。

## 已知边界

- 参考图只拍默认缩放下 1440×900 整页。
- 浏览器验证基于 Chromium 内核；未在 Safari / Firefox 上逐像素比对。
- 数据为合成示例，不构成投资建议；不接实时行情源。

## 授权

MIT。合成数据，无真实证券行情。详见 `PROVENANCE.md`。

---

**English.** A zero-dependency market-review dashboard for six fictional tickers over 250 trading days (1,500 OHLCV rows). Filters by window (30/60/120/all) and ticker (equal-weight portfolio or single name); six KPI cards (close, change, annualised volatility, max drawdown, turnover, Sharpe), hand-written inline SVG candlesticks with MA5/MA20 and volume (red up / green down per Chinese market convention), normalised net-value curves, an underwater drawdown chart, a change bar chart, a six-row risk/return table and CSV export. `tools/verify.py` recomputes every metric independently from the raw CSV and checks the live page in headless Chromium. All data is synthetic (seed 20261231); MIT.
