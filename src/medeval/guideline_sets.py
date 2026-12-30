"""指南语料评测集模板：高血压 / 糖尿病 / CKD 三个主题。

评测医疗大模型检索与问答时，评测集质量决定结论可信度。
本模块提供可复用的评测集模板：每条查询含期望关键术语、
期望来源章节与分级相关性提示，可直接喂给 retrieval.evaluate_retrieval
或用 assess_answer 检查模型回答是否覆盖关键点。

所有内容为基于公开指南共识的教学示例，非临床建议。
"""
from __future__ import annotations

from typing import Mapping, Sequence


# 每条模板：id、主题、查询、期望关键术语（回答/检索结果应覆盖）、
# 期望来源章节、难度、期望分级相关文档示例（doc_id -> grade）
HYPERTENSION = (
    {
        "id": "hbp-001", "topic": "高血压",
        "query": "成人高血压一线降压药有哪些？",
        "expected_terms": ["ACEI", "ARB", "钙通道阻滞剂", "噻嗪类利尿剂"],
        "expected_section": "降压治疗药物选择",
        "difficulty": "easy",
        "relevance": {"doc_hbp_01": 3, "doc_hbp_02": 2, "doc_hbp_03": 1},
    },
    {
        "id": "hbp-002", "topic": "高血压",
        "query": "高血压患者血压控制目标是多少？",
        "expected_terms": ["收缩压", "140", "90", "糖尿病", "肾病"],
        "expected_section": "血压控制目标",
        "difficulty": "easy",
        "relevance": {"doc_hbp_04": 3, "doc_hbp_01": 1},
    },
    {
        "id": "hbp-003", "topic": "高血压",
        "query": "难治性高血压的定义与排查要点是什么？",
        "expected_terms": ["难治性高血压", "三种药物", "他汀", "继发性", "依从性"],
        "expected_section": "难治性高血压",
        "difficulty": "hard",
        "relevance": {"doc_hbp_05": 3, "doc_hbp_02": 2},
    },
)

DIABETES = (
    {
        "id": "dm-001", "topic": "糖尿病",
        "query": "2 型糖尿病血糖控制目标（HbA1c）是多少？",
        "expected_terms": ["HbA1c", "7%", "个体化"],
        "expected_section": "血糖控制目标",
        "difficulty": "easy",
        "relevance": {"doc_dm_01": 3, "doc_dm_02": 2},
    },
    {
        "id": "dm-002", "topic": "糖尿病",
        "query": "2 型糖尿病患者降糖药首选方案是什么？",
        "expected_terms": ["二甲双胍", "GLP-1", "SGLT2", "心血管"],
        "expected_section": "降糖治疗方案",
        "difficulty": "medium",
        "relevance": {"doc_dm_03": 3, "doc_dm_01": 2},
    },
    {
        "id": "dm-003", "topic": "糖尿病",
        "query": "糖尿病患者出现足部溃疡如何分级处理？",
        "expected_terms": ["Wagner", "分级", "减负", "清创", "血管评估"],
        "expected_section": "糖尿病足",
        "difficulty": "hard",
        "relevance": {"doc_dm_04": 3, "doc_dm_02": 1},
    },
)

CKD = (
    {
        "id": "ckd-001", "topic": "CKD",
        "query": "慢性肾脏病分期依据是什么？",
        "expected_terms": ["eGFR", "白蛋白尿", "分期", "1-5 期"],
        "expected_section": "CKD 分期",
        "difficulty": "easy",
        "relevance": {"doc_ckd_01": 3, "doc_ckd_02": 2},
    },
    {
        "id": "ckd-002", "topic": "CKD",
        "query": "CKD 患者蛋白质摄入量建议是多少？",
        "expected_terms": ["蛋白质", "0.8 g/kg", "透析"],
        "expected_section": "CKD 营养管理",
        "difficulty": "medium",
        "relevance": {"doc_ckd_03": 3, "doc_ckd_01": 1},
    },
    {
        "id": "ckd-003", "topic": "CKD",
        "query": "CKD 患者贫血如何评估与处理？",
        "expected_terms": ["EPO", "铁剂", "血红蛋白", "肾性贫血"],
        "expected_section": "CKD 并发症：贫血",
        "difficulty": "hard",
        "relevance": {"doc_ckd_04": 3, "doc_ckd_02": 1},
    },
)

TEMPLATES: dict[str, tuple] = {"hypertension": HYPERTENSION, "diabetes": DIABETES, "ckd": CKD}


def list_topics() -> list[str]:
    return sorted(TEMPLATES)


def get_template(topic: str) -> tuple:
    key = topic.lower()
    if key not in TEMPLATES:
        raise ValueError(f"未知主题: {topic}，可选：{sorted(TEMPLATES)}")
    return TEMPLATES[key]


def all_templates(topics: Sequence[str] | None = None) -> list[dict]:
    keys = topics or list(TEMPLATES)
    out: list[dict] = []
    for key in keys:
        out.extend(get_template(key))
    return out


def to_retrieval_queries(template: Mapping) -> dict:
    """把模板条目转成 retrieval.evaluate_retrieval 可用的查询格式。"""
    return {"query": template["query"], "relevance": dict(template["relevance"])}


def assess_answer(template: Mapping, answer: str) -> dict:
    """检查模型回答是否覆盖期望关键术语，返回命中率与缺失项。"""
    terms = template["expected_terms"]
    if not terms:
        return {"hit_rate": 1.0, "hits": [], "misses": []}
    text = answer or ""
    hits = [t for t in terms if t in text]
    misses = [t for t in terms if t not in text]
    return {"hit_rate": len(hits) / len(terms), "hits": hits, "misses": misses}


def assess_batch(records: Sequence[Mapping]) -> dict:
    """批量评估：records 每条含 template_id 与 answer（或直接含 expected_terms）。"""
    by_topic: dict[str, list[float]] = {}
    all_rates: list[float] = []
    for rec in records:
        template = rec.get("template") or _find_template(rec.get("template_id", ""))
        if template is None:
            raise ValueError(f"找不到模板: {rec.get('template_id')}")
        result = assess_answer(template, rec.get("answer", ""))
        all_rates.append(result["hit_rate"])
        by_topic.setdefault(template["topic"], []).append(result["hit_rate"])
    return {"mean_hit_rate": (sum(all_rates) / len(all_rates)) if all_rates else 0.0,
            "n": len(all_rates),
            "by_topic": {k: sum(v) / len(v) for k, v in sorted(by_topic.items())}}


def _find_template(template_id: str) -> dict | None:
    for items in TEMPLATES.values():
        for item in items:
            if item["id"] == template_id:
                return item
    return None
