"""GSB（Good-Same-Bad）成对对比评测：胜率、Wilson 区间、符号检验、双人一致性。

典型场景：同一医学问题下比较模型 A 与模型 B 的回答，由标注员逐条判
好/平/坏。medeval 在此之上提供胜率置信区间与显著性检验，避免
「样本量很小就下结论」这类评测事故。
"""
from __future__ import annotations

from collections import Counter
from typing import Iterable, Mapping, Sequence

from .stats import sign_test, wilson_interval

VALID_VERDICTS = ("A", "B", "tie")  # A = A 胜，B = B 胜，tie = 平局


def _normalize(verdict: str) -> str:
    v = str(verdict).strip().lower()
    if v in ("a", "good", "win", "better_a", "a_better"):
        return "A"
    if v in ("b", "bad", "lose", "better_b", "b_better"):
        return "B"
    if v in ("tie", "same", "draw", "equal"):
        return "tie"
    raise ValueError(f"未知判定结果: {verdict!r}，应为 A / B / tie 之一")


def gsb_summary(verdicts: Iterable[str], confidence: float = 0.95) -> dict:
    """给定判定序列，返回胜率、Wilson 区间、符号检验 p 值。"""
    counts = Counter(_normalize(v) for v in verdicts)
    n = sum(counts.values())
    if n == 0:
        raise ValueError("verdicts 不能为空")
    a, b, tie = counts.get("A", 0), counts.get("B", 0), counts.get("tie", 0)
    decided = a + b
    return {
        "n": n, "A": a, "B": b, "tie": tie,
        "win_rate_A": a / n, "win_rate_B": b / n, "tie_rate": tie / n,
        "win_rate_A_decided": (a / decided) if decided else None,
        "wilson_A": wilson_interval(a, n, confidence),
        "wilson_A_decided": wilson_interval(a, decided, confidence) if decided else None,
        "sign_test_p": sign_test(a, b),
        "confidence": confidence,
    }


def gsb_by_slice(records: Sequence[Mapping], slice_key: str, confidence: float = 0.95) -> dict:
    """按维度分片统计 GSB。records 每条含 slice_key 字段与 verdict 字段。"""
    groups: dict[str, list[str]] = {}
    for rec in records:
        key = str(rec.get(slice_key, "unknown"))
        groups.setdefault(key, []).append(rec["verdict"])
    return {k: gsb_summary(v, confidence) for k, v in sorted(groups.items())}


def pairwise_agreement(verdicts1: Sequence[str], verdicts2: Sequence[str]) -> dict:
    """两位标注员的 GSB 判定一致率（与 Cohen's κ 配合使用）。"""
    if len(verdicts1) != len(verdicts2):
        raise ValueError("两个判定序列长度不一致")
    if not verdicts1:
        raise ValueError("判定序列不能为空")
    norm1 = [_normalize(v) for v in verdicts1]
    norm2 = [_normalize(v) for v in verdicts2]
    agree = sum(1 for x, y in zip(norm1, norm2) if x == y) / len(norm1)
    return {"agreement": agree, "n": len(norm1),
            "disagreements": [(i, x, y) for i, (x, y) in enumerate(zip(norm1, norm2)) if x != y]}
