"""统计基础：置信区间与非参数检验。

全部使用 Python 标准库实现，便于在任何环境复现（零依赖）。
"""
from __future__ import annotations

import math
import random
from typing import Callable, Sequence


def normal_quantile(p: float) -> float:
    """标准正态分布分位数（Acklam 近似，精度约 1e-9）。"""
    if not 0.0 < p < 1.0:
        raise ValueError("p 必须在 (0, 1) 内")
    a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
         1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00]
    b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
         6.680131188771972e01, -1.328068155288572e01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
         -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
         3.754408661907416e00]
    plow, phigh = 0.02425, 1.0 - 0.02425
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
    if p <= phigh:
        q = p - 0.5
        r = q * q
        return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
               (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
    q = math.sqrt(-2.0 * math.log(1.0 - p))
    return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)


def mean(values: Sequence[float]) -> float:
    if not values:
        raise ValueError("mean 需要非空序列")
    return sum(values) / len(values)


def median(values: Sequence[float]) -> float:
    if not values:
        raise ValueError("median 需要非空序列")
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2:
        return float(s[mid])
    return (s[mid - 1] + s[mid]) / 2.0


def stdev(values: Sequence[float]) -> float:
    """样本标准差（ddof=1）。"""
    if len(values) < 2:
        raise ValueError("stdev 至少需要 2 个样本")
    m = mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def wilson_interval(successes: int, trials: int, confidence: float = 0.95) -> tuple[float, float]:
    """Wilson score 区间：小样本下优于正态近似，适合胜率/命中率报告。"""
    if trials <= 0:
        raise ValueError("trials 必须为正")
    if not 0 <= successes <= trials:
        raise ValueError("successes 必须在 [0, trials] 内")
    z = normal_quantile((1.0 + confidence) / 2.0)
    phat = successes / trials
    denom = 1.0 + z * z / trials
    centre = (phat + z * z / (2.0 * trials)) / denom
    half = z * math.sqrt(phat * (1.0 - phat) / trials + z * z / (4.0 * trials * trials)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def bootstrap_ci(values: Sequence[float], statistic: Callable[[Sequence[float]], float] = mean,
                 n_resamples: int = 2000, confidence: float = 0.95, seed: int = 42) -> tuple[float, float, float]:
    """百分位 bootstrap 置信区间，返回 (low, high, point_estimate)。"""
    if len(values) < 2:
        raise ValueError("bootstrap 至少需要 2 个样本")
    if n_resamples < 10:
        raise ValueError("n_resamples 至少为 10")
    rng = random.Random(seed)
    point = statistic(list(values))
    boots = sorted(statistic(rng.choices(list(values), k=len(values))) for _ in range(n_resamples))
    alpha = 1.0 - confidence
    lo_idx = max(0, int(math.floor(alpha / 2.0 * n_resamples)))
    hi_idx = min(n_resamples - 1, int(math.ceil((1.0 - alpha / 2.0) * n_resamples)) - 1)
    return boots[lo_idx], boots[hi_idx], point


def sign_test(wins: int, losses: int) -> float:
    """符号检验：忽略平局，在 H0（胜负等概率）下的双侧精确 p 值。"""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, 2.0 * tail)
