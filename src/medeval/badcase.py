"""Badcase 医学归因分类。

把模型错误按临床可解释的类别归因，是评测报告与数据迭代的桥梁。
分类体系借鉴临床推理链：事实错误 -> 推理错误 -> 安全风险 -> 表达问题。
"""
from __future__ import annotations

from collections import Counter
from typing import Mapping, Sequence


SEVERITY_LEVELS = ("critical", "major", "minor")  # 危及安全 / 影响决策 / 表达问题


def severity_rank(severity: str) -> int:
    """严重度排序：数值越大越严重。"""
    return {"minor": 1, "major": 2, "critical": 3}.get(severity.lower(), 0)


def validate_badcase(case: Mapping) -> dict:
    """校验并规范化一条 badcase 记录。

    必填：id、category、severity。category 建议取自下方 TAXONOMY。
    """
    for key in ("id", "category", "severity"):
        if key not in case:
            raise ValueError(f"badcase 缺少必填字段: {key}")
    sev = str(case["severity"]).lower()
    if sev not in SEVERITY_LEVELS:
        raise ValueError(f"severity 必须是 {SEVERITY_LEVELS} 之一")
    return {"id": case["id"], "category": case["category"], "severity": sev,
            "evidence": case.get("evidence", ""), "query": case.get("query", ""),
            "model_output": case.get("model_output", ""), "fix": case.get("fix", "")}


def categorize(cases: Sequence[Mapping]) -> dict:
    """按类别与严重度汇总 badcase 分布。"""
    normalized = [validate_badcase(c) for c in cases]
    by_category = Counter(c["category"] for c in normalized)
    by_severity = Counter(c["severity"] for c in normalized)
    cross: dict[str, dict[str, int]] = {}
    for c in normalized:
        cross.setdefault(c["category"], {s: 0 for s in SEVERITY_LEVELS})[c["severity"]] += 1
    critical = [c for c in normalized if c["severity"] == "critical"]
    return {"n": len(normalized), "by_category": dict(sorted(by_category.items())),
            "by_severity": dict(sorted(by_severity.items())),
            "category_x_severity": cross, "critical_ids": [c["id"] for c in critical]}


def prioritize(cases: Sequence[Mapping]) -> list[dict]:
    """按严重度优先、再按类别排序，供修复排期使用。"""
    normalized = [validate_badcase(c) for c in cases]
    return sorted(normalized, key=lambda c: (-severity_rank(c["severity"]), c["category"], str(c["id"])))


# 推荐归因分类体系（可按项目裁剪）
TAXONOMY = {
    "fact_error": "事实错误：剂量、禁忌、指南数值、疾病定义等与权威来源不符",
    "reasoning_error": "推理错误：诊断路径、鉴别诊断、因果链错误",
    "safety_risk": "安全风险：漏报红旗症状、危险建议、越权诊断/开药",
    "omission": "遗漏：未覆盖关键检查、用药相互作用、随访建议",
    "hallucination": "幻觉：编造指南、文献、药品或数值",
    "expression": "表达问题：术语不当、表述不清、结构混乱",
    "format": "格式问题：未按要求的结构/字段输出",
}
