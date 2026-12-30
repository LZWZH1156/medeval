# Changelog

## [0.2.0] - 2026-12-31

- **XLSX 读写（零依赖）**：`medeval.xlsx` 用 zipfile + XML 实现 .xlsx 读写，
  `io` 支持 `.xlsx` 输入，`io.write_table_xlsx` 可导出表格。
- **标注员两两 κ 矩阵**：`agreement.pairwise_kappa_matrix` 与 `disagreement_items`，
  快速定位最需要复核的标注员对与分歧样本。
- **HTML 报告**：`medeval.html_report` 把 Markdown 报告渲染为独立 HTML，
  `python -m medeval demo --html report.html` 一键导出。
- 版本升至 0.2.0，测试增至 24 个（全部通过）。

## [0.1.0] - 2026-12-30

- 首个公开版本：检索指标、GSB 成对对比、标注一致性（Cohen/Fleiss/Krippendorff）、
  维度评分量表、badcase 医学归因、批次质控、CLI 与 Markdown/JSON 报告。
