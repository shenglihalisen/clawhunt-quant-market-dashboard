# 验收自查 / Acceptance checklist · 潮汐量化多标的行情走势分析台

场景：数据看板 · 行情走势 · 困难（#02026） · 参考成品入口：`solution/index.html`

## 五条验收标准逐条对照

| 验收标准 | 对应物 | 自检方式 |
|---|---|---|
| 1. 四部分齐全，放一个目录/仓库 | `task/brief.md` · `inputs/` · `solution/` · `rubric.md` | 见 README 结构说明 |
| 2. 参考成品干净环境可运行、与需求逐条对应 | `solution/index.html`（零依赖、无外链、无外部字体/图片） | 双击打开，或 `cd solution && python -m http.server 8000` |
| 3. rubric 视觉/功能/定量各有可判定条件 | `rubric.md` 的 V1–V5 / F1–F6 / Q1–Q6 + 反向检查 | 每条对应 verify.py 断言名 |
| 4. 素材来源与授权（覆盖训练、允许改写） | `PROVENANCE.md` · `LICENSE`（MIT） | 合成数据 seed 20261231 |
| 5. 属指定场景与题型，不与其他单重复 | `task/brief.md` 首段写明场景与编号 | K 线/双均线/回撤/夏普，与 SaaS/零售/流量看板不重 |

## 一键复验

```bash
python tools/verify.py    # 末行 ALL CHECKS PASSED (62/62)
```

## 内容深度（可核对的事实）

- 1,500 行 OHLCV（6 虚构标的 × 250 交易日）；Python 独立复算 8 个筛选状态的 6 项 KPI 与净值序列，误差 ≤ 1e-6
- 年化波动率（`std(ln 收益) × √252`）、最大回撤（峰值到谷值）、夏普（无风险利率 2%）均从日表计算，无硬编码
- 4 张手写内联 SVG：K 线蜡烛 + MA5/MA20 + 成交量（红涨绿跌）、6 标的归一化净值 + 等权基准、回撤水下、涨跌幅横条
- 28 个窗口 × 标的组合稳定性扫描；CSV 导出 6 项指标 + 6 标的明细

## 已知边界

- 参考图只拍默认缩放下 1440×900 整页。
- 浏览器验证基于 Chromium 内核；未在 Safari / Firefox 上逐像素比对。
- 数据为合成示例，不构成投资建议；不接实时行情源。
