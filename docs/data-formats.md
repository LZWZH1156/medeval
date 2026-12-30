# 数据格式约定

所有输入支持 `.csv` / `.jsonl` / `.json`。字段命名以本文件为准，CLI 与库函数共用。

## GSB 记录

每行：`{"id": "q001", "verdict": "A|B|tie", ...}`

- `verdict`：`A` = A 胜，`B` = B 胜，`tie` = 平局（也接受 good/bad/same 等别名）。
- 其余字段可作为分片维度：`--slice topic` 按 `topic` 分片统计。

## 标注记录

每行：`{"item_id": "q001", "annotator": "ann1", "label": "correct"}`

转为 `{item_id: {annotator: label}}` 后计算一致性与质控。

## 检索记录

每行：`{"query": "...", "retrieved": ["d1", "d2"], "relevant": ["d1"]}`

CSV 中列表用逗号分隔并加引号：`"d1,d2"`。分级相关可用 `relevance` 字段：
`{"d1": 3, "d2": 1}`（3=高度相关，1=相关，0=不相关），用于 NDCG。

## Badcase 记录

每行：`{"id": "bc001", "category": "fact_error", "severity": "major", ...}`

- `category`：见 `medeval.badcase.TAXONOMY`（fact_error / reasoning_error / safety_risk / omission / hallucination / expression / format）。
- `severity`：`critical`（危及安全）> `major`（影响决策）> `minor`（表达问题）。

## 抽检结果（QC）

纯文本文件，每行一个 `1`（合格）或 `0`（缺陷），顺序对应抽检样本。
