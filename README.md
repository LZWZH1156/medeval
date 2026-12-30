# medeval — 医疗大模型评测与标注质控工具箱

> **Zero-dependency Python library for medical LLM evaluation & annotation QC.**
> 纯标准库实现：检索指标、GSB 成对对比、标注一致性、维度评分、badcase 医学归因、批次质控。

## 为什么做这个

医疗大模型评测最常见的事故不是模型差，而是**评测本身不可信**：

- 12 条样本就宣布 A 胜 B，却没算置信区间；
- 三个标注员一致率只有 60%，却拿去当金标准；
- badcase 只写「回答不好」，无法归因到剂量错误、推理错误还是安全风险。

`medeval` 把这些坑变成可复现的代码：每个数字都带区间、每个判定都有门槛、
每个 badcase 都能归到可修复的类别。

## 快速开始

```bash
pip install -e .            # 或 pip install medeval（发布后）
python -m medeval demo      # 用示例数据生成一份完整报告
```

```python
from medeval import gsb, agreement, retrieval

# GSB：A 胜 7 / B 胜 3 / 平局 2 —— 差异真的显著吗？
print(gsb.gsb_summary(["A", "A", "B", "tie", "A", "A", "B", "A", "tie", "A", "B", "A"]))
# -> win_rate_A_decided=0.7, Wilson CI, sign_test_p=0.3438：不显著！

# 一致性：三人标注，先看 α 再谈金标准
print(agreement.agreement_summary({"q1": {"a1": "ok", "a2": "ok", "a3": "ok"},
                                   "q2": {"a1": "ok", "a2": "bad", "a3": "ok"}}))

# 检索：Recall@k / NDCG@k / MRR
print(retrieval.evaluate_retrieval([
    {"query": "高血压一线降压药？", "retrieved": ["d1", "d2"], "relevant": ["d1"]}], ks=(1, 3)))
```

## 功能一览

| 模块 | 能力 | 典型场景 |
|---|---|---|
| `retrieval` | Recall@k / Precision@k / Hit@k / MRR / NDCG@k | 医学指南 / 文献检索评测 |
| `gsb` | 胜率、Wilson 95% CI、符号检验、分片统计 | 两个模型/版本的成对对比 |
| `agreement` | Cohen κ / Fleiss κ / Krippendorff α（nominal/ordinal/interval）、一致率 | 标注员一致性验收 |
| `rubric` | 医学多维量表、加权总分、裁判校准（MAE / Pearson / κ） | 维度评分与 LLM-as-judge 校准 |
| `badcase` | 医学归因分类（事实/推理/安全/遗漏/幻觉…）、严重度分级 | 错误分析与修复排期 |
| `qc` | 批次质控门槛、抽检缺陷率、标注员排行榜 | 标注批次放行判定 |
| `report` / `cli` | Markdown / JSON / HTML 报告，一行命令跑全流程 | 周报、评审材料 |
| `xlsx` | 纯标准库 .xlsx 读写（零依赖） | Excel 数据导入导出 |
| `agreement` | 两两 κ 矩阵与分歧样本定位 | 标注员复核排序 |

## 命令行

```bash
python -m medeval gsb examples/data/gsb.jsonl --slice topic --out gsb.md
python -m medeval retrieval examples/data/retrieval.csv --ks 1,3,5,10
python -m medeval agreement examples/data/annotations.csv
python -m medeval badcase examples/data/badcases.jsonl
python -m medeval qc examples/data/annotations.csv --min-alpha 0.8
python -m medeval demo --out examples/demo-report.md
```

数据格式见 [docs/data-formats.md](docs/data-formats.md)。

## 设计原则

1. **零依赖**：只用 Python 标准库，任何机器 `pip install` 即跑，不用装 numpy/scipy。
2. **不藏区间**：胜率、命中率一律配 Wilson 置信区间；样本太小时明确提示「不能下结论」。
3. **统计可审计**：Krippendorff α 用配对一致矩阵实现，支持缺失标注；公式见 [docs/methodology.md](docs/methodology.md)。
4. **医学语义优先**：badcase 分类按临床推理链组织（事实 → 推理 → 安全 → 表达），不是通用标签。

## 路线图

- [x] v0.1：核心指标 + CLI + 示例 + 测试
- [x] v0.2：Excel 导入导出、HTML 报告、标注员间两两 κ 矩阵
- [ ] v0.3：指南语料评测集模板（高血压 / 糖尿病 / CKD）、裁判校准 golden set 工具
- [ ] v0.4：PyPI 发布 + 文档站

## 贡献

欢迎 issue 与 PR。贡献前请读 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可

MIT License。作者：王子浩（首都医科大学临床医学在读）。

> ⚠️ 本项目用于评测方法研究与工具开发，不构成医疗建议；示例数据均为虚构。
