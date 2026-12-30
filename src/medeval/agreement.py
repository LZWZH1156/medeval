"""标注一致性：Cohen's κ、Fleiss' κ、Krippendorff's α、一致率。

数据结构：annotations 为 {item_id: {annotator_id: label}}。
Krippendorff α 支持 nominal / ordinal / interval 三种测量水平，
可处理缺失标注与不同标注员数量（Cohen/Fleiss 要求结构更规整）。
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Mapping, Sequence


def _require_equal_length(a: Sequence, b: Sequence) -> None:
    if len(a) != len(b):
        raise ValueError("两个标注序列长度不一致")
    if not a:
        raise ValueError("标注序列不能为空")


def cohens_kappa(ratings1: Sequence, ratings2: Sequence) -> dict:
    """两位标注员的 Cohen's κ。"""
    _require_equal_length(ratings1, ratings2)
    n = len(ratings1)
    po = sum(1 for x, y in zip(ratings1, ratings2) if x == y) / n
    c1, c2 = Counter(ratings1), Counter(ratings2)
    pe = sum((c1.get(cat, 0) / n) * (c2.get(cat, 0) / n)
             for cat in set(c1) | set(c2))
    if pe >= 1.0:
        kappa = 1.0 if po >= 1.0 else 0.0
    else:
        kappa = (po - pe) / (1.0 - pe)
    return {"kappa": kappa, "observed_agreement": po,
            "expected_agreement": pe, "n": n}


def fleiss_kappa(counts: Sequence[Sequence[int]]) -> dict:
    """Fleiss' κ。counts[i][j] = 第 i 条样本被标注为第 j 类的人数。

    要求每条样本的标注人数相同（这是 Fleiss 设定的前提）。
    """
    if not counts:
        raise ValueError("counts 不能为空")
    n_raters = sum(counts[0])
    if n_raters < 2:
        raise ValueError("每条样本至少需要 2 位标注员")
    if any(sum(row) != n_raters for row in counts):
        raise ValueError("每条样本的标注人数必须相同")
    n_items = len(counts)
    p_i = [sum(c * (c - 1) for c in row) / (n_raters * (n_raters - 1)) for row in counts]
    p_bar = sum(p_i) / n_items
    n_categories = len(counts[0])
    p_j = [sum(row[j] for row in counts) / (n_items * n_raters) for j in range(n_categories)]
    pe = sum(p * p for p in p_j)
    if pe >= 1.0:
        kappa = 1.0 if p_bar >= 1.0 else 0.0
    else:
        kappa = (p_bar - pe) / (1.0 - pe)
    return {"kappa": kappa, "observed_agreement": p_bar,
            "expected_agreement": pe, "n_items": n_items, "n_raters": n_raters}


def _distance_factory(values, level: str):
    if level == "nominal":
        return lambda a, b: 0.0 if a == b else 1.0
    if level == "ordinal":
        rank = {v: i for i, v in enumerate(sorted(values))}
        return lambda a, b: float(rank[a] - rank[b]) ** 2
    if level == "interval":
        return lambda a, b: (float(a) - float(b)) ** 2
    raise ValueError(f"未知测量水平: {level}")


def krippendorff_alpha(annotations: Mapping, level: str = "nominal") -> dict:
    """Krippendorff's α（配对一致矩阵法，可处理缺失值）。

    annotations: {item_id: {annotator_id: value}}
    level: 'nominal' | 'ordinal' | 'interval'（后两者要求数值型标注）。
    """
    if level not in ("nominal", "ordinal", "interval"):
        raise ValueError("level 必须是 nominal / ordinal / interval")
    units = {item: dict(r) for item, r in annotations.items() if len(r) >= 2}
    if not units:
        raise ValueError("至少需要一条有 2 位以上标注员的样本")
    values = sorted({v for r in units.values() for v in r.values()},
                    key=lambda x: (str(type(x)), x))
    delta = _distance_factory(values, level)
    # 配对一致矩阵 o_ck：同一条样本内有序标注对（不含自配对）
    coincidence: dict[tuple, float] = defaultdict(float)
    for ratings in units.values():
        vals = list(ratings.values())
        for i in range(len(vals)):
            for j in range(len(vals)):
                if i != j:
                    coincidence[(vals[i], vals[j])] += 1.0
    total_pairs = sum(coincidence.values())
    if total_pairs == 0:
        raise ValueError("没有可配对的标注")
    do = sum(cnt * delta(c, k) for (c, k), cnt in coincidence.items()) / total_pairs
    marginals = {v: sum(cnt for (c, _), cnt in coincidence.items() if c == v) for v in values}
    n = sum(marginals.values())
    de = 0.0
    for c in values:
        for k in values:
            if c == k:
                e_ck = marginals[c] * (marginals[c] - 1.0) / (n - 1.0) if n > 1 else 0.0
            else:
                e_ck = marginals[c] * marginals[k] / (n - 1.0) if n > 1 else 0.0
            de += e_ck * delta(c, k)
    de /= n
    if de == 0.0:
        alpha = 1.0 if do == 0.0 else float("nan")
    else:
        alpha = 1.0 - do / de
    return {"alpha": alpha, "level": level, "n_units": len(units),
            "n_values": len(values), "observed_disagreement": do,
            "expected_disagreement": de}


def percent_agreement(annotations: Mapping) -> float:
    """所有标注员完全一致的样本占比。"""
    if not annotations:
        raise ValueError("annotations 不能为空")
    full = sum(1 for r in annotations.values() if len(set(r.values())) <= 1)
    return full / len(annotations)


def agreement_summary(annotations: Mapping, categories: Sequence | None = None) -> dict:
    """汇总：一致率 + Krippendorff α（nominal）+ Fleiss' κ（若结构规整）。"""
    summary: dict = {"n_items": len(annotations),
                     "percent_agreement": percent_agreement(annotations)}
    try:
        summary["krippendorff_alpha"] = krippendorff_alpha(annotations, level="nominal")
    except ValueError as exc:
        summary["krippendorff_alpha"] = {"error": str(exc)}
    # Fleiss 要求每条样本标注人数相同
    counts_per_item = [len(r) for r in annotations.values()]
    if counts_per_item and len(set(counts_per_item)) == 1 and counts_per_item[0] >= 2:
        cats = list(categories) if categories else sorted(
            {v for r in annotations.values() for v in r.values()},
            key=lambda x: (str(type(x)), x))
        matrix = []
        for ratings in annotations.values():
            counter = Counter(ratings.values())
            matrix.append([counter.get(cat, 0) for cat in cats])
        try:
            summary["fleiss_kappa"] = fleiss_kappa(matrix)
        except ValueError as exc:
            summary["fleiss_kappa"] = {"error": str(exc)}
    else:
        summary["fleiss_kappa"] = {"skipped": "每条样本标注人数不一致，Fleiss' κ 不适用"}
    return summary


def pairwise_kappa_matrix(annotations: Mapping) -> dict:
    """标注员两两 Cohen's κ 矩阵，找出最需要复核的一对。

    只比较两人在同一条样本上都有标注的样本。返回：
      {"annotators": [...], "matrix": [[κ, ...], ...], "lowest": {...}}
    """
    annotators = sorted({a for r in annotations.values() for a in r}, key=str)
    if len(annotators) < 2:
        raise ValueError("至少需要两位标注员")
    matrix = []
    pairs = []
    for a in annotators:
        row = []
        for b in annotators:
            if a == b:
                row.append(1.0)
                continue
            common = [item for item, r in annotations.items() if a in r and b in r]
            if len(common) < 2:
                row.append(None)
                continue
            kappa = cohens_kappa([annotations[i][a] for i in common],
                                 [annotations[i][b] for i in common])["kappa"]
            row.append(kappa)
            if a < b:
                pairs.append((a, b, kappa))
        matrix.append(row)
    lowest = min(pairs, key=lambda t: t[2]) if pairs else None
    return {"annotators": annotators, "matrix": matrix,
            "lowest": {"pair": [lowest[0], lowest[1]], "kappa": lowest[2]} if lowest else None}


def disagreement_items(annotations: Mapping) -> list[dict]:
    """列出标注员意见不一致的样本，按分歧程度排序（分歧人数多的在前）。"""
    out = []
    for item_id, ratings in annotations.items():
        if len(set(ratings.values())) > 1:
            out.append({"item_id": item_id, "ratings": dict(ratings),
                        "n_disagreeing": len(set(ratings.values())) - 1})
    return sorted(out, key=lambda r: (-r["n_disagreeing"], str(r["item_id"])))
