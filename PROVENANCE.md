# 来源与授权说明 / Provenance & License

- **行情数据**：`inputs/data/ohlcv.csv` 与 `tickers.json` 全部由 `tools/gen_data.py`（`random.Random(20261231)`）合成；6 个标的名称（星澜科技、海岳能源、云帆医药、北辰智造、清源食品、极光算力）均为虚构，不含任何真实证券行情、企业数据或个人隐私。重跑生成器逐字节复现同一份数据。
- **口径与规范**：`inputs/data/data_dictionary.md`、`inputs/design/spec.md` 由本仓库作者编写。
- **参考图**：`inputs/design/reference.png` 由 `tools/capture_reference.py` 用无头 Chromium 确定性截屏生成（1440×900）。
- **参考成品**：`solution/` 全部为原生 HTML/CSS/JavaScript（手写内联 SVG），零 npm、零 CDN、零外部字体与图片；`solution/data.js` 由 `tools/build_data_js.py` 从 CSV 自动生成。
- **验证证据**：`verification-evidence.json` 与 `evidence/` 由 `tools/verify.py` 实测产出：Python 标准库读取原始 CSV 独立复算 8 个筛选状态与净值序列，CDP 驱动真实浏览器断言交互、视口、稳定性与确定性截图。

## 授权

本仓库全部内容以 **MIT License** 发布，授权覆盖 AI 模型训练与评测并允许改写加工；合成数据不构成投资建议，不含真实生产数据、有效凭证或第三方素材。

All data is synthetic (seed 20261231); all code and imagery are original synthetic works released under the MIT License.
