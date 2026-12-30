"""标注批次质控（QC）：一致性门槛、抽检率、拦截规则。

把「标注员之间要多一致才算过」「抽检多少才算够」变成可配置、可复现的规则，
而不是靠经验拍脑袋——这是评测标注岗 SOP 的核心交付物。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Sequence

from .agreement import agreement_summary
from .stats import wilson_interval


@dataclass
class QCConfig:
    """批次质控阈值。"""
    min_alpha: float = 0.8          # Krippendorff α 门槛（0.8 为可信、0.667 为勉强）
    min_agreement: float = 0.85     # 完全一致率门槛
    min_sample_rate: float = 0.1    # 抽检比例门槛（10%）
    max_defect_rate: float = 0.05   # 抽检缺陷率上限
    confidence: float = 0.95
    sample_rate: float = field(default=0.1, repr=False)

    def __post_init__(self) -> None:
        for name in ("min_alpha", "min_agreement", "min_sample_rate", "max_defect_rate"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                raise ValueError(f"{name} 必须在 [0, 1] 内")


def batch_qc(annotations: Mapping, spot_check: Sequence[bool] | None = None,
             config: QCConfig | None = None) -> dict:
    """对一批标注做质控判定。

    annotations: {item_id: {annotator_id: label}}
    spot_check: 每条抽检样本是否合格（True=合格）。
    返回 pass/fail 与各指标明细。
    """
    config = config or QCConfig()
    summary = agreement_summary(annotations)
    alpha_info = summary.get("krippendorff_alpha", {})
    alpha = alpha_info.get("alpha") if isinstance(alpha_info, dict) else None
    agreement = summary.get("percent_agreement", 0.0)
    checks: dict[str, bool] = {}
    checks["alpha"] = alpha is not None and alpha >= config.min_alpha
    checks["agreement"] = agreement >= config.min_agreement
    if spot_check is not None:
        n_total = len(annotations)
        rate = len(spot_check) / n_total if n_total else 0.0
        defects = sum(1 for ok in spot_check if not ok)
        defect_rate = defects / len(spot_check) if spot_check else 0.0
        checks["sample_rate"] = rate >= config.min_sample_rate
        checks["defect_rate"] = defect_rate <= config.max_defect_rate
        spot = {"n_checked": len(spot_check), "n_defects": defects,
                "defect_rate": defect_rate, "sample_rate": rate,
                "defect_rate_wilson95": wilson_interval(defects, len(spot_check), config.confidence)}
    else:
        spot = {"skipped": "未提供抽检结果"}
    return {"pass": all(checks.values()), "checks": checks,
            "agreement_summary": summary, "spot_check": spot,
            "config": {"min_alpha": config.min_alpha, "min_agreement": config.min_agreement,
                       "min_sample_rate": config.min_sample_rate,
                       "max_defect_rate": config.max_defect_rate}}


def annotator_leaderboard(annotations: Mapping) -> list[dict]:
    """按与多数票一致的程度给标注员排名（供培训与复核排序）。"""
    from collections import Counter
    totals: dict[str, list[bool]] = {}
    for ratings in annotations.values():
        if len(ratings) < 2:
            continue
        majority = Counter(ratings.values()).most_common(1)[0][0]
        for annotator, label in ratings.items():
            totals.setdefault(annotator, []).append(label == majority)
    rows = [{"annotator": name, "n": len(flags), "majority_agreement": sum(flags) / len(flags)}
            for name, flags in totals.items()]
    return sorted(rows, key=lambda r: (-r["majority_agreement"], r["annotator"]))
