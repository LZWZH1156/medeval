"""检索评测指标：Recall@k、Precision@k、Hit@k、MRR、NDCG@k。

适用于医学指南 / 文献检索评测：给定 retrieved 列表与人工标注的
relevant（相关文档 id 集合）或分级相关性 relevance（doc_id -> 0/1/2/3）。
"""
from __future__ import annotations

import math
from typing import Iterable, Mapping, Sequence


def _as_set(relevant: Iterable) -> set:
    return set(relevant)


def recall_at_k(retrieved: Sequence, relevant: Iterable, k: int) -> float:
    if k <= 0:
        raise ValueError("k 必须为正")
    rel = _as_set(relevant)
    if not rel:
        return 0.0
    return len(set(retrieved[:k]) & rel) / len(rel)


def precision_at_k(retrieved: Sequence, relevant: Iterable, k: int) -> float:
    if k <= 0:
        raise ValueError("k 必须为正")
    rel = _as_set(relevant)
    top = list(retrieved[:k])
    if not top:
        return 0.0
    return len(set(top) & rel) / len(top)


def hit_at_k(retrieved: Sequence, relevant: Iterable, k: int) -> float:
    if k <= 0:
        raise ValueError("k 必须为正")
    rel = _as_set(relevant)
    return 1.0 if set(retrieved[:k]) & rel else 0.0


def reciprocal_rank(retrieved: Sequence, relevant: Iterable) -> float:
    rel = _as_set(relevant)
    for i, doc_id in enumerate(retrieved, start=1):
        if doc_id in rel:
            return 1.0 / i
    return 0.0


def _dcg(grades: Sequence[float]) -> float:
    return sum((2.0 ** g - 1.0) / math.log2(i + 2) for i, g in enumerate(grades))


def ndcg_at_k(retrieved: Sequence, relevance: Mapping, k: int) -> float:
    """relevance: doc_id -> 分级相关度（0 表示不相关）。"""
    if k <= 0:
        raise ValueError("k 必须为正")
    actual = [float(relevance.get(doc_id, 0)) for doc_id in retrieved[:k]]
    ideal = sorted((float(g) for g in relevance.values() if g > 0), reverse=True)[:k]
    if not ideal:
        return 0.0
    ideal_dcg = _dcg(ideal)
    if ideal_dcg == 0:
        return 0.0
    return _dcg(actual) / ideal_dcg


def evaluate_retrieval(queries: Sequence[Mapping], ks: Sequence[int] = (1, 3, 5, 10)) -> dict:
    """批量评测。

    每条 query 形如：
      {"query": "...", "retrieved": [doc_id, ...],
       "relevant": [doc_id, ...]}                      # 二值相关
    或
      {"query": "...", "retrieved": [...],
       "relevance": {"doc_id": 3, ...}}                # 分级相关（用于 NDCG）
    """
    if not queries:
        raise ValueError("queries 不能为空")
    per_query = []
    for q in queries:
        retrieved = list(q.get("retrieved", []))
        if "relevance" in q:
            relevance = dict(q["relevance"])
            relevant = {d for d, g in relevance.items() if g > 0}
        else:
            relevance = {d: 1 for d in q.get("relevant", [])}
            relevant = set(q.get("relevant", []))
        row: dict = {"query": q.get("query", "")}
        for k in ks:
            row[f"recall@{k}"] = recall_at_k(retrieved, relevant, k)
            row[f"precision@{k}"] = precision_at_k(retrieved, relevant, k)
            row[f"hit@{k}"] = hit_at_k(retrieved, relevant, k)
            row[f"ndcg@{k}"] = ndcg_at_k(retrieved, relevance, k)
        row["mrr"] = reciprocal_rank(retrieved, relevant)
        per_query.append(row)
    means = {}
    for k in ks:
        for prefix in ("recall", "precision", "hit", "ndcg"):
            key = f"{prefix}@{k}"
            means[key] = sum(r[key] for r in per_query) / len(per_query)
    means["mrr"] = sum(r["mrr"] for r in per_query) / len(per_query)
    return {"ks": list(ks), "n_queries": len(per_query), "mean": means, "per_query": per_query}
