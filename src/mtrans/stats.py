# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Statistics used across studies. Deliberately plain numpy/scipy so every step
can be read and checked: resampling CIs, permutation tests, Holm correction."""
from __future__ import annotations

from typing import Callable

import numpy as np
from scipy import stats as sps


def rng_for(seed: int, *keys) -> np.random.Generator:
    """Independent reproducible stream for a named component."""
    material = [seed] + [int.from_bytes(str(k).encode()[:8].ljust(8, b"\0"), "little") for k in keys]
    return np.random.default_rng(np.random.SeedSequence(material))


# ---------------------------------------------------------------- pairwise gaps
def pairwise_gaps(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    i, j = np.triu_indices(len(x), k=1)
    return np.abs(x[i] - x[j])


def pair_stats(x: np.ndarray, threshold: float) -> dict[str, float]:
    g = pairwise_gaps(x)
    if len(g) == 0:
        return {"n_people": len(x), "n_pairs": 0, "median_gap": np.nan, "mean_gap": np.nan,
                "p75_gap": np.nan, "mismatch_rate": np.nan}
    return {"n_people": len(x), "n_pairs": len(g), "median_gap": float(np.median(g)),
            "mean_gap": float(np.mean(g)), "p75_gap": float(np.percentile(g, 75)),
            "mismatch_rate": float(np.mean(g >= threshold))}


def bootstrap_pair_stat(x: np.ndarray, threshold: float, stat: str, n_boot: int,
                        rng: np.random.Generator) -> np.ndarray:
    """Respondent-level bootstrap of a pairwise statistic. Pairs of the same original
    respondent (duplicates from resampling) are excluded."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    out = np.empty(n_boot)
    i, j = np.triu_indices(n, k=1)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        keep = idx[i] != idx[j]
        g = np.abs(x[idx[i][keep]] - x[idx[j][keep]])
        if stat == "mismatch_rate":
            out[b] = np.mean(g >= threshold)
        elif stat == "median_gap":
            out[b] = np.median(g)
        else:
            out[b] = np.mean(g)
    return out


def percentile_ci(samples: np.ndarray, level: float = 0.95) -> tuple[float, float]:
    a = (1 - level) / 2
    s = samples[~np.isnan(samples)]
    if len(s) == 0:
        return (np.nan, np.nan)
    return float(np.percentile(s, 100 * a)), float(np.percentile(s, 100 * (1 - a)))


def bootstrap_p_greater(samples: np.ndarray, null_value: float) -> float:
    """One-sided percentile-bootstrap p-value for H1: parameter > null_value."""
    s = samples[~np.isnan(samples)]
    return float((1 + np.sum(s <= null_value)) / (len(s) + 1))


# ---------------------------------------------------------------- paired tests
def sign_flip_test(d: np.ndarray, n_perm: int, rng: np.random.Generator,
                   alternative: str = "less") -> float:
    """Permutation test on paired differences d (e.g. error_treatment - error_control).
    alternative='less': H1 mean(d) < 0 (treatment reduces error)."""
    d = np.asarray(d, dtype=float)
    d = d[~np.isnan(d)]
    if len(d) == 0:
        return np.nan
    obs = d.mean()
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(d)))
    null = (signs * np.abs(d)).mean(axis=1)
    if alternative == "less":
        return float((1 + np.sum(null <= obs)) / (n_perm + 1))
    if alternative == "greater":
        return float((1 + np.sum(null >= obs)) / (n_perm + 1))
    return float((1 + np.sum(np.abs(null) >= abs(obs))) / (n_perm + 1))


def cluster_bootstrap_mean(d: np.ndarray, clusters: np.ndarray, n_boot: int,
                           rng: np.random.Generator) -> np.ndarray:
    """Bootstrap the mean of d resampling whole clusters (e.g. speaker profiles)."""
    d = np.asarray(d, dtype=float)
    clusters = np.asarray(clusters)
    uniq = np.unique(clusters)
    groups = [d[clusters == c] for c in uniq]
    out = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(groups), len(groups))
        vals = np.concatenate([groups[k] for k in pick])
        out[b] = np.nanmean(vals)
    return out


def cohens_dz(d: np.ndarray) -> float:
    d = np.asarray(d, dtype=float)
    d = d[~np.isnan(d)]
    sd = d.std(ddof=1) if len(d) > 1 else np.nan
    return float(d.mean() / sd) if sd and sd > 0 else np.nan


def tost_paired(d: np.ndarray, bound_dz: float) -> float:
    """Two one-sided t-tests for equivalence of paired differences within +-bound (in dz units).
    Returns the TOST p-value (max of the two one-sided p-values)."""
    d = np.asarray(d, dtype=float)
    d = d[~np.isnan(d)]
    n = len(d)
    if n < 3:
        return np.nan
    sd = d.std(ddof=1)
    if sd == 0:
        return 0.0 if abs(d.mean()) < bound_dz * 1e-9 else 1.0
    bound = bound_dz * sd
    se = sd / np.sqrt(n)
    p_low = 1 - sps.t.cdf((d.mean() + bound) / se, n - 1)
    p_up = sps.t.cdf((d.mean() - bound) / se, n - 1)
    return float(max(p_low, p_up))


def holm(pvals: list[float]) -> list[float]:
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * p[idx])
        running = max(running, val)
        adj[idx] = running
    return adj.tolist()


def spearman(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = ~(np.isnan(x) | np.isnan(y))
    if m.sum() < 3 or np.ptp(x[m]) == 0 or np.ptp(y[m]) == 0:
        return np.nan
    return float(sps.spearmanr(x[m], y[m]).statistic)


def auc(scores, labels) -> float:
    """Area under ROC curve (Mann-Whitney formulation)."""
    s, l = np.asarray(scores, float), np.asarray(labels, bool)
    m = ~np.isnan(s)
    s, l = s[m], l[m]
    pos, neg = s[l], s[~l]
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    ranks = sps.rankdata(np.concatenate([pos, neg]))
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def summarize_with_ci(values: np.ndarray, fn: Callable[[np.ndarray], float], n_boot: int,
                      rng: np.random.Generator) -> tuple[float, float, float]:
    v = np.asarray(values, float)
    v = v[~np.isnan(v)]
    if len(v) == 0:
        return (np.nan, np.nan, np.nan)
    boots = np.array([fn(v[rng.integers(0, len(v), len(v))]) for _ in range(n_boot)])
    lo, hi = percentile_ci(boots)
    return float(fn(v)), lo, hi


def shrunk_person_map(x, y, lam: float = 2.0) -> tuple[float, float]:
    """A person's private dictionary as a linear map of population meanings:
    y_word ~ a + b * popmean_word. Fitted on the words we have evidence for,
    shrunk toward 'average person' (a=0, b=1) with strength lam (in observations).
    Returns (a, b) so that prediction = a + b * popmean."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    if n == 0:
        return 0.0, 1.0
    xm, ym = x.mean(), y.mean()
    sxx = float(np.sum((x - xm) ** 2))
    sxy = float(np.sum((x - xm) * (y - ym)))
    prior_w = lam * (sxx / n if n else 0.0)
    b = (sxy + prior_w * 1.0) / (sxx + prior_w) if (sxx + prior_w) > 0 else 1.0
    mu = (n * ym + lam * xm) / (n + lam)  # person's level, shrunk toward the population level
    return float(mu - b * xm), float(b)


# ---------------------------------------------------------------- power / MDE (v0.2.0)
def power_paired(n: int, dz: float, alpha: float = 0.05, alternative: str = "less") -> float:
    """Power of a paired t-test with n pairs for true effect |dz| (noncentral t)."""
    if n < 3 or not np.isfinite(dz):
        return np.nan
    df = n - 1
    ncp = abs(dz) * np.sqrt(n)
    if alternative in ("less", "greater"):
        return float(1 - sps.nct.cdf(sps.t.ppf(1 - alpha, df), df, ncp))
    tc = sps.t.ppf(1 - alpha / 2, df)
    return float(1 - sps.nct.cdf(tc, df, ncp) + sps.nct.cdf(-tc, df, ncp))


def mde_dz(n: int, alpha: float = 0.05, power: float = 0.80, alternative: str = "less") -> float:
    """Minimum detectable effect (|dz|) with the given n, alpha and power.
    Reported next to every null so a non-significant result can be read."""
    if n is None or n < 3:
        return np.nan
    lo, hi = 0.0, 5.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if power_paired(n, mid, alpha, alternative) >= power:
            hi = mid
        else:
            lo = mid
    return float(hi)
