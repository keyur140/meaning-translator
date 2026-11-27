# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Figures for the run report (static PNGs, light theme, colorblind-checked palette)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

# Validated categorical order (fixed, never cycled); text uses ink tokens, not series colours.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
from .authorship import AUTHOR  # noqa: E402

AUTHOR_META = f"{AUTHOR['name']} (ORCID {AUTHOR['orcid']})"
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e6e5e1", "#fcfcfb"


def _style(ax, title: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=10)
    ax.set_xlabel(xlabel, color=INK2, fontsize=9)
    ax.set_ylabel(ylabel, color=INK2, fontsize=9)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def _save(fig, path: Path) -> Path:
    fig.patch.set_facecolor(SURFACE)
    fig.tight_layout()
    fig.savefig(path, dpi=150, metadata={"Software": None, "CreationDate": None,
                                          "Author": AUTHOR_META})  # metadata-free -> stable hashes
    plt.close(fig)
    return path


def human_distributions(cfg, human: pd.DataFrame, ai: pd.DataFrame | None, domain: str, path: Path) -> Path:
    g = human[human["domain"] == domain]
    order = g.groupby("word")["value"].median().sort_values().index.tolist()
    fig, ax = plt.subplots(figsize=(8, 0.32 * len(order) + 1.6))
    data = [g[g["word"] == w]["value"].to_numpy() for w in order]
    orient = {"orientation": "horizontal"} if tuple(int(x) for x in matplotlib.__version__.split(".")[:2]) >= (3, 10) \
        else {"vert": False}
    ax.boxplot(data, **orient, widths=0.55, showfliers=False, patch_artist=True,
               boxprops=dict(facecolor="#dfe9f7", edgecolor=SERIES[0], linewidth=1),
               medianprops=dict(color=SERIES[0], linewidth=2), whiskerprops=dict(color=INK2, linewidth=0.8),
               capprops=dict(color=INK2, linewidth=0.8))
    rng = np.random.default_rng(0)
    for k, d in enumerate(data, 1):
        ax.scatter(d, k + rng.uniform(-0.18, 0.18, len(d)), s=7, color=INK2, alpha=0.35, linewidths=0)
    if ai is not None and len(ai):
        for m_i, (mid, gm) in enumerate(ai[ai["domain"] == domain].groupby("model_id")):
            ys = [order.index(w) + 1 for w in gm["word"] if w in order]
            xs = [v for w, v in zip(gm["word"], gm["model_value"]) if w in order]
            ax.scatter(xs, ys, marker="D", s=26, color=SERIES[(m_i + 1) % len(SERIES)], edgecolor=SURFACE,
                       linewidth=1, label=mid, zorder=5)
        ax.legend(fontsize=8, frameon=False, loc="lower right", title="model default answer", title_fontsize=8)
    ax.set_yticks(range(1, len(order) + 1), order)
    if cfg.domain(domain)["scale"]["transform"] != "identity":
        ax.set_xscale("log")
    _style(ax, f"How real people read {domain} words (each dot = one person)", cfg.domain(domain)["unit"])
    return _save(fig, path)


def mismatch_rates(words: pd.DataFrame, path: Path) -> Path:
    w = words.sort_values("mismatch_rate")
    fig, ax = plt.subplots(figsize=(8, 0.28 * len(w) + 1.6))
    labels = [f"{r.word} ({r.dataset})" for r in w.itertuples()]
    y = np.arange(len(w))
    ax.hlines(y, w["mismatch_rate_ci_lo"], w["mismatch_rate_ci_hi"], color=SERIES[0], linewidth=2)
    ax.scatter(w["mismatch_rate"], y, s=30, color=SERIES[0], zorder=3, edgecolor=SURFACE, linewidth=1)
    ax.axvline(0.5, color=INK2, linewidth=0.8, linestyle="--")
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 1)
    _style(ax, "Share of random pairs who mean different things (95% CI)", "pair mismatch rate")
    return _save(fig, path)


def dispersion(disp: pd.DataFrame, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7, 3.2))
    models = sorted(disp["model_id"].unique())
    for k, m in enumerate(models):
        r = disp[disp["model_id"] == m]["sd_ratio"].dropna()
        ax.scatter(r, np.full(len(r), k) + np.linspace(-0.15, 0.15, len(r)), s=14, color=SERIES[k % 8], alpha=0.8)
        ax.scatter([r.median()], [k], marker="|", s=400, color=INK, linewidth=2)
    ax.axvline(1.0, color=INK2, linewidth=0.8, linestyle="--")
    ax.set_yticks(range(len(models)), models)
    ax.set_xscale("log")
    _style(ax, "Diversity of simulated personas vs real people (1 = equal; per word, bar = median)",
           "SD ratio (LLM personas / humans)")
    return _save(fig, path)


def predictor_errors(summary: pd.DataFrame, path: Path) -> Path:
    doms = sorted(summary["domain"].unique())
    fig, axes = plt.subplots(1, len(doms), figsize=(5.2 * len(doms), 0.35 * summary["predictor"].nunique() + 1.8),
                             squeeze=False)
    for ax, dom in zip(axes[0], doms):
        s = summary[summary["domain"] == dom].sort_values("mae_std", ascending=False)
        y = np.arange(len(s))
        colors = [SERIES[1] if p.startswith("llm") else SERIES[0] for p in s["predictor"]]
        ax.hlines(y, s["mae_std_ci_lo"], s["mae_std_ci_hi"], color=colors, linewidth=2)
        ax.scatter(s["mae_std"], y, color=colors, s=30, zorder=3, edgecolor=SURFACE)
        ax.set_yticks(y, s["predictor"])
        _style(ax, f"{dom}: prediction error (lower is better)", "MAE in human-SD units (95% CI)")
    return _save(fig, path)


def arm_errors(df: pd.DataFrame, arms: list[str], path: Path) -> Path:
    models = sorted(df["model_id"].unique())
    fig, ax = plt.subplots(figsize=(8, 3.6))
    width = 0.8 / max(len(arms), 1)
    for a_i, arm in enumerate(arms):
        means, los, his = [], [], []
        for m in models:
            v = df[(df["model_id"] == m) & (df["arm"] == arm)]["abs_err_std"].dropna().to_numpy()
            mu = v.mean() if len(v) else np.nan
            se = v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else 0
            means.append(mu)
            los.append(1.96 * se)
            his.append(1.96 * se)
        x = np.arange(len(models)) + (a_i - (len(arms) - 1) / 2) * width
        ax.bar(x, means, width=width * 0.9, color=SERIES[a_i % 8], label=arm)
        ax.errorbar(x, means, yerr=[los, his], fmt="none", ecolor=INK2, elinewidth=0.8, capsize=0)
    ax.set_xticks(range(len(models)), models)
    ax.legend(fontsize=8, frameon=False, ncol=min(len(arms), 3))
    _style(ax, "Study 3: listener error by arm (mean, 95% CI)", "", "error in human-SD units")
    return _save(fig, path)


def gate_accuracy(summary: pd.DataFrame, pass_rate: float, path: Path) -> Path:
    """Known-answer gate: accuracy per model and game type (v0.2.0)."""
    kinds = [k for k in ("dictionary", "note", "speaker", "evidence") if f"acc_{k}" in summary]
    models = list(summary["model_id"])
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    width = 0.8 / max(len(kinds), 1)
    for k, kind in enumerate(kinds):
        vals = summary[f"acc_{kind}"].astype(float).to_numpy()
        ax.bar(np.arange(len(models)) + (k - (len(kinds) - 1) / 2) * width, vals, width=width * 0.92,
               color=SERIES[k % 8], label=kind)
    ax.axhline(pass_rate, color=INK2, linestyle="--", linewidth=0.9)
    ax.set_xticks(range(len(models)), [f"{m}\n{'PASS' if p else 'FAIL'}" for m, p in zip(models, summary["passed"])])
    ax.set_ylim(0, 1.08)
    ax.legend(fontsize=8, frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.08))
    _style(ax, f"Known-answer gate (dashed = pass line {pass_rate:.0%})", "", "share correct")
    return _save(fig, path)
