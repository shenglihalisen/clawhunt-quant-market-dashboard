# 设计规范 · 潮汐量化多标的行情走势分析台（10748）

## 1. 配色与布局

| Token | 值 | 用途 |
|---|---|---|
| bg / panel / panel2 / line | `#0a101c` / `#101827` / `#16223a` / `#223250` | 底 / 面板 / 次级 / 网格 |
| text / muted | `#e6f1fb` / `#8aa0b8` | 正文 / 辅助 |
| accent | `#5b8cff` | 主色、均线 |
| MA5 / MA20 | `#3dd6c6` / `#f0b35a` | 短期 / 长期均线 |
| 涨 / 跌 | `#ef4b4b` / `#28b47a` | 红涨绿跌（中国习惯） |

桌面：KPI 6 列、趋势与净值各整行、回撤与涨跌幅各半行；≤1100：KPI 3 列、图表 2 列；≤760：KPI 2 列、图表 1 列；三档视口无横向滚动。

## 2. 筛选与 URL

`win ∈ {30,60,120,250}`（默认 60）、`code ∈ {ALL,SLK,HYN,YFY,BCZ,QYS,JGS}`（默认 ALL）；URL `?win=120&code=JGS&diag=1` 初始化，非法值回落默认；`?diag=1` 页脚输出诊断 JSON。

## 3. KPI 与图表

| 区域 | id | 规格 |
|---|---|---|
| 6 KPI | `#kpi-close` `#kpi-change` `#kpi-vol` `#kpi-mdd` `#kpi-turnover` `#kpi-sharpe` | 期末价/净值、涨跌幅、年化波动、最大回撤、累计成交额、夏普 |
| K 线 + 成交量 | `#chart-candle` | `viewBox 0 0 1160 300`；`rect.candle[data-up]` × win；`polyline.ma5/.ma20`；`rect.vol-bar` × win；4 条网格线 |
| 净值曲线 | `#chart-nav` | `viewBox 0 0 1160 230`；6 条 `polyline.nav-line[data-code]` + 1 条 `polyline.nav-bench` 虚线 |
| 回撤水下 | `#chart-dd` | `viewBox 0 0 360 220`；`polygon.dd-area` + `polyline.dd-line` |
| 涨跌幅横条 | `#chart-bars` | `viewBox 0 0 360 220`；6 根 `rect.chg-bar[data-code]`，红涨绿跌 |
| 收益风险表 | `#tickerRows` | 6 行，按涨跌幅降序，列 `#/标的/行业/期末价/涨跌幅/年化波动/最大回撤/夏普` |

## 4. 交互与自检

`#btn-reset` 重置；`#btn-csv` 写入 `window.__app.lastCsv`（6 项指标 + 6 标的明细）与 `lastCsvRows=6`，`#exportStatus` 显示「已导出 6 个标的 + 6 项指标（CSV）」；`window.__app` 暴露 `DAYS / CODES / state / setState / metrics / stats / sliceOf / ma / exportCsv / lastCsv / lastCsvRows`。
