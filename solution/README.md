# 参考成品实现对照 / Reference Implementation Map

| 原始需求 | 实现位置 |
|---|---|
| R1 数据装载 | `data.js` `window.MARKET_DATA`；`app.js` `DAYS/ROWS/BY/META` |
| R2 窗口与标的筛选、URL 初始化 | `app.js` `S`、`setState()`、`URLSearchParams`、`#winBtns` / `#selCode` |
| R3 六张 KPI 卡 | `metrics()`、`render()` → `#kpi-close` `#kpi-change` `#kpi-vol` `#kpi-mdd` `#kpi-turnover` `#kpi-sharpe` |
| R4 K 线与成交量（红涨绿跌、MA5/MA20） | `chartCandle()` → `#chart-candle`；`ma()` |
| R5 归一化净值曲线 | `portfolio()`、`chartNav()` → `#chart-nav` |
| R6 回撤水下与涨跌幅横条 | `chartDrawdown()` → `#chart-dd`；`chartBars()` → `#chart-bars` |
| R7 六标的收益风险表 | `stats()`、`#tickerRows` 渲染 |
| R8 重置与 CSV 导出 | `#btn-reset`、`exportCsv()`、`#exportStatus`、`window.__app.lastCsv` |
| R9 诊断与自检接口 | `diag()`、`#diagFlag`、`window.__app` |
| R10 交付结构 / 授权 | 仓库根 `README.md`、`rubric.md`、`PROVENANCE.md`、`ACCEPTANCE.md`、`LICENSE`、`tools/`、`evidence/` |

## 运行

直接双击打开 `index.html`，或在 `solution/` 下 `python -m http.server 8000`。
URL：`?win=120&code=JGS` 初始化筛选；`?diag=1` 页脚输出诊断 JSON。
