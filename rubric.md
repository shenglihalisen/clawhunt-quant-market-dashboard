# 验收 Rubric · 潮汐量化多标的行情走势分析台（10748）

> 每项均为可判定「是 / 否」的达标条件；一键复验 `python tools/verify.py`。

## 视觉 V1–V5

| ID | 判定条件 | 验证位置 |
|---|---|---|
| V1 | 默认展示 6 张 KPI 卡、4 张图、6 行收益风险表，标题含「潮汐量化」 | verify.py DOM checks |
| V2 | K 线 `rect.candle[data-up]` × 60 + `polyline.ma5/.ma20` + `rect.vol-bar` × 60；净值 6 线 + 基准虚线；回撤面积与折线；6 根涨跌幅横条 | verify.py chart checks |
| V3 | 1440×900 整页截图与 `inputs/design/reference.png` 相似度 ≥ 0.99 | verify.py reference similarity |
| V4 | 390 / 768 / 1440 三档视口无横向溢出 | verify.py viewport checks |
| V5 | 中国习惯红涨绿跌（`#ef4b4b` / `#28b47a`）与 spec 一致 | spec.md、evidence/shot_1440.png 目检 |

## 功能 F1–F6

| ID | 判定条件 | 验证位置 |
|---|---|---|
| F1 | 默认 `win=60, code=ALL`，KPI 与 `metrics_py` 差 ≤ 1e-6 | verify.py parity checks |
| F2 | 点「近 120 日」→ `state().win=120` 且蜡烛数 120；标的选 JGS → `state().code=JGS` | verify.py interaction checks |
| F3 | 「重置筛选」回 60/ALL；「导出当前视图 CSV」含 `metric,value` 与 6 标的明细，`lastCsvRows=6`，`#exportStatus` 含「已导出」 | verify.py reset / CSV checks |
| F4 | URL `?win=30&code=HYN&diag=1` 初始化正确且诊断 JSON 可解析；非法参数回落默认 | verify.py URL / edge checks |
| F5 | 控制台错误 0；资源全部来自 `127.0.0.1` | verify.py console / resource checks |
| F6 | `<html lang>` + viewport meta、无内联 onclick、控件 tabIndex ≥ 0、CSS `:focus-visible` 与 `prefers-reduced-motion` | verify.py a11y / markup checks |

## 定量 Q1–Q6

| ID | 判定条件 | 验证位置 |
|---|---|---|
| Q1 | 8 个筛选状态（4 窗口 × ALL/SLK/JGS）的 `close, change, vol, mdd, turnover, sharpe` 与 Python 独立复算差 ≤ 1e-6 | verify.py parity |
| Q2 | 每个状态的净值序列与 Python 独立复算逐点差 ≤ 1e-9 | verify.py nav parity |
| Q3 | K 线 MA5 / MA20 仅由窗口内收盘价算术平均得出；最大回撤按峰值到谷值定义 | app.js `ma()`、`stats()` + Python 复算 |
| Q4 | 28 个窗口 × 标的组合 `close/vol/mdd/sharpe` 全有限 | verify.py stability |
| Q5 | 确定性：同一状态两次加载 1440×900 截图 SHA-256 相同 | verify.py determinism |
| Q6 | `python tools/verify.py` 末行 `ALL CHECKS PASSED (n/n)` | verification-evidence.json |

## 反向检查

- 若任一指标由硬编码常量而非日表计算得出，或口径与 `data_dictionary.md` 不符，判否。
- 若筛选后 KPI、四张图、表格未同步重算，判否。
- 若 K 线颜色采用欧美习惯（绿涨红跌），判否。
- 若页面依赖外链字体、CDN、图片或外部脚本，判否。
