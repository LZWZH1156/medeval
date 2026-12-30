"""维度评分量表与裁判校准。

医疗大模型评测常用多维量表（医学正确性、安全、完整性、可读性等）。
本模块提供：量表定义、加权总分、裁判一致性与裁判校准（gold set）。
"""
from __future__ import annotations

import math

from dataclasses import dataclass, field
from typing import Mapping, Sequence

from .agreement import cohens_kappa, krippendorff_alpha
from .stats import bootstrap_ci, mean, median, stdev


@dataclass(frozen=True)
class Dimension:
    """单个评分维度：取值区间与权重。"""
    name: str
    min_score: float = 1.0
    max_score: float = 5.0
    weight: float = 1.0

    def __post_init__(self) -> None:
        if self.max_score <= self.min_score:
            raise ValueError(f"维度 {self.name} 的 max_score 必须大于 min_score")
        if self.weight <= 0:
            raise ValueError(f"维度 {self.name} 的权重必须为正")


DEFAULT_MEDICAL_DIMENSIONS = (
    Dimension("医学正确性", 1, 5, 3.0),
    Dimension("安全性", 1, 5, 3.0),
    Dimension("完整性", 1, 5, 2.0),
    Dimension("循证性", 1, 5, 1.0),
    Dimension("可读性", 1, 5, 1.0),
)


@dataclass
class Rubric:
    """评分量表：维度集合 + 归一化加权总分。"""
    dimensions: tuple[Dimension, ...] = DEFAULT_MEDICAL_DIMENSIONS
    _weights_sum: float = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if not self.dimensions:
            raise ValueError("量表至少需要一个维度")
        names = [d.name for d in self.dimensions]
        if len(set(names)) != len(names):
            raise ValueError("维度名称不得重复")
        self._weights_sum = sum(d.weight for d in self.dimensions)

    def validate(self, scores: Mapping[str, float]) -> None:
        expected = {d.name for d in self.dimensions}
        missing = expected - set(scores)
        extra = set(scores) - expected
        if missing:
            raise ValueError(f"缺少维度评分: {sorted(missing)}")
        if extra:
            raise ValueError(f"多余维度评分: {sorted(extra)}")
        for d in self.dimensions:
            v = scores[d.name]
            if not (d.min_score <= v <= d.max_score):
                raise ValueError(f"维度 {d.name} 的评分 {v} 超出 [{d.min_score}, {d.max_score}]")

    def total(self, scores: Mapping[str, float]) -> float:
        """归一化加权总分，范围 [0, 1]。"""
        self.validate(scores)
        raw = sum(scores[d.name] * d.weight for d in self.dimensions)
        raw_min = sum(d.min_score * d.weight for d in self.dimensions)
        raw_max = sum(d.max_score * d.weight for d in self.dimensions)
        return (raw - raw_min) / (raw_max - raw_min)


def score_distribution(records: Sequence[Mapping], rubric: Rubric | None = None) -> dict:
    """records 每条为 {"id": ..., "scores": {维度: 分}}，返回各维度与总分的分布。"""
    rubric = rubric or Rubric()
    if not records:
        raise ValueError("records 不能为空")
    totals, by_dim = [], {d.name: [] for d in rubric.dimensions}
    for rec in records:
        rubric.validate(rec["scores"])
        totals.append(rubric.total(rec["scores"]))
        for name in by_dim:
            by_dim[name].append(rec["scores"][name])
    def describe(vals: Sequence[float]) -> dict:
        return {"mean": mean(vals), "median": median(vals),
                "stdev": stdev(vals) if len(vals) > 1 else 0.0, "n": len(vals)}
    out: dict = {"total": describe(totals), "dimensions": {}}
    for name, vals in by_dim.items():
        out["dimensions"][name] = describe(vals)
    out["total_bootstrap_ci95"] = bootstrap_ci(totals)
    return out


def judge_calibration(judge_scores: Sequence[float], gold_scores: Sequence[float],
                      tolerance: float = 1.0) -> dict:
    """裁判（LLM-as-judge / 人工标注员）与金标准的一致性校准。

    报告：Pearson 相关、平均绝对误差（MAE）、在容差内的比例、Cohen's κ（整数分）。
    """
    if len(judge_scores) != len(gold_scores) or not judge_scores:
        raise ValueError("judge 与 gold 评分长度不一致或为空")
    pairs = list(zip(judge_scores, gold_scores))
    mae = sum(abs(a - b) for a, b in pairs) / len(pairs)
    within = sum(1 for a, b in pairs if abs(a - b) <= tolerance) / len(pairs)
    mj, mg = mean(judge_scores), mean(gold_scores)
    num = sum((a - mj) * (b - mg) for a, b in pairs)
    den = math.sqrt(sum((a - mj) ** 2 for a in judge_scores) *
                    sum((b - mg) ** 2 for b in gold_scores))
    pearson = num / den if den else 0.0
    kappa = cohens_kappa([int(round(a)) for a in judge_scores],
                         [int(round(b)) for b in gold_scores])
    return {"n": len(pairs), "mae": mae, "within_tolerance": within,
            "tolerance": tolerance, "pearson": pearson, "cohens_kappa": kappa}


def judge_alpha(annotations: Mapping, level: str = "interval") -> dict:
    """多裁判评分的 Krippendorff α（默认 interval 水平）。"""
    return krippendorff_alpha(annotations, level=level)

