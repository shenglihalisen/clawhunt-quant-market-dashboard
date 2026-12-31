# 打磨记录 / Improvement log

## 首发（2026-12-31，对应 10748 首轮交付）

- 自带 a11y（`:focus-visible`、`prefers-reduced-motion`、tab 序）、README 截图与已知边界、`ACCEPTANCE.md`、边界与稳定性断言。
- 视觉复核：K 线遵循中国习惯红涨绿跌，短柱标签与窄屏 KPI 副文案均已检查可读性。

## Round 2 · 交互与图表深度

- K 线图增加 MA5/MA20 图例、区间最高/最低标注、蜡烛 `data-idx` 与悬停/点击 OHLCV 读数条；点击收益风险表行切换标的，`←/→` 切换窗口。
- verify 追加 6 条断言（62 → 68）；重拍参考图并复验通过。
