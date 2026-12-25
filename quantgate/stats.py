"""The statistics behind the gate. Exact or resampling methods, no normal approximations."""
import math

import numpy as np


def bootstrap_diff_ci(lost, gained, n, alpha=0.05, n_boot=100_000, seed=0):
    """Percentile interval for the paired accuracy drop (lost - gained) / n.

    Each paired difference is -1, 0 or +1, so resampling n items with replacement is
    exactly a multinomial draw of the three counts.
    """
    p = np.array([lost, gained, n - lost - gained]) / n
    draws = np.random.default_rng(seed).multinomial(n, p, size=n_boot)
    means = (draws[:, 0] - draws[:, 1]) / n
    low, high = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(low), float(high)


def binom_cdf(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p), summed in log space."""
    if k < 0:
        return 0.0
    if k >= n or p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    i = np.arange(k + 1)
    log_fact = np.concatenate(([0.0], np.cumsum(np.log(np.arange(1, n + 1)))))
    logs = log_fact[n] - log_fact[i] - log_fact[n - i] + i * math.log(p) + (n - i) * math.log1p(-p)
    peak = logs.max()
    return float(min(1.0, math.exp(peak) * np.exp(logs - peak).sum()))


def _bisect(f, target, decreasing):
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if (f(mid) > target) == decreasing:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k, n, alpha=0.05):
    """Exact two-sided interval for a binomial proportion."""
    low = 0.0 if k == 0 else _bisect(lambda p: 1 - binom_cdf(k - 1, n, p), alpha / 2, decreasing=False)
    high = 1.0 if k == n else _bisect(lambda p: binom_cdf(k, n, p), alpha / 2, decreasing=True)
    return low, high


def mcnemar_exact(lost, gained):
    """Two-sided exact p-value on the discordant pairs."""
    return min(1.0, 2 * binom_cdf(min(lost, gained), lost + gained, 0.5))


def holm(p_values):
    """Holm step-down adjusted p-values, in the input order."""
    order = sorted(range(len(p_values)), key=p_values.__getitem__)
    adjusted, running = [0.0] * len(p_values), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[i]))
        adjusted[i] = running
    return adjusted


def expected_calibration_error(confidence, correct, bins=10):
    """Gap between confidence and accuracy over equal-width bins, weighted by bin size."""
    confidence, correct = np.asarray(confidence, float), np.asarray(correct, float)
    index = np.minimum((confidence * bins).astype(int), bins - 1)
    return float(sum(abs(confidence[index == b].sum() - correct[index == b].sum())
                     for b in range(bins)) / len(confidence))
