# 需求书 · 潮汐量化 2025 多标的行情走势分析台（数据看板 · 行情走势 · 困难）

「潮汐量化」研究组要复盘 2025 年自选的 6 只标的：一段行情下来，谁涨得多、谁回撤深、波动和夏普怎么样，K 线形态和均线关系如何。他们手上只有一份 OHLCV 日表，希望做一套纯前端、离线可开、能按区间和标的切的分析台，页面上任何一个数字都能从原始日表复算出来。

下面按三轮沟通记，编号 R1–R10 对应评分表。数据与口径见 `inputs/data/data_dictionary.md`，界面规格见 `inputs/design/spec.md`。

## 第一轮：指标与筛选

- **R1 数据装载**：从 `inputs/data/ohlcv.csv` 与 `tickers.json` 计算全部指标（页面以 `solution/data.js` 内嵌同一份数据，`file://` 可跑）。
- **R2 筛选**：窗口（近 30 / 60 / 120 / 全部 250 交易日）、标的（等权组合 / 6 个单标的）；默认 `60 / ALL`；支持 `?win=&code=` 初始化；筛选变化后 KPI、四张图与表格同步重算。
- **R3 六张 KPI 卡**：期末价或组合净值、区间涨跌幅（红涨绿跌）、年化波动率、最大回撤、累计成交额、夏普比率（无风险利率 2%）。口径严格按数据字典，不许硬编码。

## 第二轮：K 线与风险图

- **R4 K 线与成交量**：内联 SVG 蜡烛图（收盘 ≥ 开盘为红，否则为绿），含上影线与下影线、MA5 青色 / MA20 琥珀双均线、下方成交量柱与 4 条价格网格线；单标的时画该标的，等权组合时画基准标的 SLK。
- **R5 归一化净值曲线**：6 个标的各自以窗口首日收盘归一到 100，叠加等权组合虚线基准；当前选中标的加粗，其余变淡。
- **R6 回撤水下与涨跌幅横条**：等权组合相对历史峰值的回撤面积图；6 标的区间涨跌幅横条按涨跌着色。

## 第三轮：表格、导出、可复现、交付

- **R7 收益风险表**：6 行按涨跌幅降序，列 `# / 标的 / 行业 / 期末价 / 涨跌幅 / 年化波动 / 最大回撤 / 夏普`。
- **R8 交互与导出**：「重置筛选」回默认；「导出当前视图 CSV」写入 `window.__app.lastCsv` / `lastCsvRows`，`#exportStatus` 显示「已导出 6 个标的 + 6 项指标（CSV）」。
- **R9 可复现与自检**：`?diag=1` 输出诊断 JSON；暴露 `window.__app`（`state / setState / metrics / stats / sliceOf / ma / exportCsv`）；同一状态两次加载截图逐像素一致。
- **R10 交付**：公开仓库含中英 `README.md`、`LICENSE`、`PROVENANCE.md`、`ACCEPTANCE.md`、`task/brief.md`、`inputs/`（数据 + 口径 + 规格 + 参考图）、`solution/`（含对照表）、`rubric.md`、`tools/gen_data.py`、`tools/build_data_js.py`、`tools/capture_reference.py`、`tools/verify.py`、`evidence/`、`verification-evidence.json`。零依赖、无外链、无外部字体与图片；合成数据，MIT 授权（覆盖 AI 训练与评测，允许改写）。

## 验收对照

| 验收要求 | 对应文件 |
|---|---|
| 四部分齐全，放一个目录/仓库 | `task/brief.md`、`inputs/`、`solution/`、`rubric.md` |
| 参考成品干净环境可运行，与需求逐条对应 | `solution/index.html`（双击或静态服务），对应关系见 `solution/README.md` |
| rubric 对视觉、功能、定量各有可判定条件 | `rubric.md` 的 V1–V5 / F1–F6 / Q1–Q6 |
| 附素材来源与授权说明 | `PROVENANCE.md`、`LICENSE` |
| 属指定场景与题型，不与其他单重复 | 「行情走势」多标的 OHLCV 分析台（K 线 + 双均线 + 回撤 + 夏普），编号 #02026；与 SaaS/零售/流量看板在指标、图表与数据上均不重复 |
