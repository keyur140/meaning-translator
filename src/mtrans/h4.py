# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""H4 (v0.3.0, researcher's decision 23, 2026-11-14): do open models read NEGATIVE
probability words ("probably not", "unlikely", ...) higher than people do?

The pilot on synthetic people (2026-11-07) showed this pattern, so H4 must be tested
only on model answers that nobody saw before registration. The *seen ledger*
(osf/SEEN_REQUESTS.sha256) lists the SHA-256 of every model request made before
registration; H4 uses only answers whose request is not in it.

Gap g = model reading - human median for that word (percentage points); the human
median pools all kept respondents of every probability dataset.

Each word is summarised by the MEDIAN gap of its answers (v0.3.0, after the synthetic validation: a mean
is pulled up near the 0% floor when answers are more spread out, e.g. as a persona, which would fake H4b).

H4a  per model: mean over the negative words of the word-median gap > SESOI
     (one-sided exact sign-flip test over words on g_w - SESOI; Holm across models).
H4b  per model: word-median gap is larger in persona mode than in neutral mode at the same
     temperature (neutral repeats >= 1), paired by word (one-sided exact sign-flip; Holm).
"""
from __future__ import annotations

import itertools
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import stats as S

LEDGER_NAME = "SEEN_REQUESTS.sha256"


# ---------------------------------------------------------------- seen ledger
def ledger_path(root: Path) -> Path:
    return Path(root) / "osf" / LEDGER_NAME


def collect_seen(paths: list[Path]) -> set[str]:
    """Request hashes from cache folders (<hash[:2]>/<hash>.json) and llm/calls.jsonl files."""
    import json
    seen: set[str] = set()
    for base in paths:
        base = Path(base)
        files = [base] if base.is_file() else sorted(base.rglob("*"))
        for f in files:
            if f.name == "calls.jsonl":
                for line in f.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        h = json.loads(line).get("request_sha256")
                        if h:
                            seen.add(h)
            elif f.suffix == ".json" and len(f.stem) == 64 and f.parent.name == f.stem[:2]:
                seen.add(f.stem)
    return seen


def write_ledger(root: Path, seen: set[str], path: Path | None = None) -> dict[str, Any]:
    from .hashing import sha256_file
    p = Path(path) if path else ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(f"{h}\n" for h in sorted(seen)), encoding="utf-8")
    return {"path": str(p), "n_requests": len(seen), "sha256": sha256_file(p)}


def load_ledger(root: Path, path: Path | None = None) -> set[str] | None:
    p = Path(path) if path else ledger_path(root)
    if not p.exists():
        return None
    return {line.strip() for line in p.read_text(encoding="utf-8").splitlines() if line.strip()}


# ---------------------------------------------------------------- tests
def exact_sign_flip(d: np.ndarray, alternative: str = "greater") -> float:
    """Exact one-sided sign-flip p-value (all 2^n sign patterns; n <= 16)."""
    d = np.asarray(d, dtype=float)
    d = d[~np.isnan(d)]
    n = len(d)
    if n == 0:
        return float("nan")
    if n > 16:
        return S.sign_flip_test(d, 20000, np.random.default_rng(0), alternative)
    obs = d.mean()
    signs = np.array(list(itertools.product([-1.0, 1.0], repeat=n)))
    null = (signs * np.abs(d)).mean(axis=1)
    if alternative == "greater":
        return float(np.mean(null >= obs - 1e-12))
    return float(np.mean(null <= obs + 1e-12))


def words_by_polarity(cfg) -> tuple[list[str], list[str]]:
    neg = [w.word for w in cfg.words if w.domain == "probability" and w.polarity == -1]
    pos = [w.word for w in cfg.words if w.domain == "probability" and w.polarity == 1]
    return neg, pos


def human_medians(human: pd.DataFrame, words: list[str]) -> dict[str, float]:
    h = human[(human["domain"] == "probability") & human["word"].isin(words)]
    return {w: float(g["value"].median()) for w, g in h.groupby("word")}


def unseen_answers(llm: pd.DataFrame, ledger: set[str] | None) -> pd.DataFrame:
    a = llm[(llm["domain"] == "probability") & (llm["context"] == "none") & llm["valid"]
            & llm["value"].notna()].copy()
    if ledger is not None and "request_sha256" in a:
        a = a[~a["request_sha256"].isin(ledger)]
    return a


def run_h4(cfg, llm: pd.DataFrame, human: pd.DataFrame, ledger: set[str] | None) -> dict[str, pd.DataFrame]:
    h4 = cfg.raw["study1"].get("h4", {})
    sesoi = float(h4.get("sesoi_points", 10))
    alpha = float(h4.get("alpha", 0.05))
    min_words = int(h4.get("min_words", 6))
    neg, pos = words_by_polarity(cfg)
    med = human_medians(human, neg + pos)
    a = unseen_answers(llm, ledger)
    a = a[a["word"].isin(med)]
    a["gap"] = a["value"] - a["word"].map(med)
    a["polarity"] = np.where(a["word"].isin(neg), "negative", "positive")
    # neutral answers at the persona temperature only (repeat >= 1), so H4b compares like with like
    a["mode_t"] = np.where(a["mode"] == "persona", "persona",
                           np.where(a["repeat"] >= 1, "neutral_sampled", "neutral_t0"))
    words = (a.groupby(["model_id", "polarity", "word", "mode_t"])
             .agg(n=("gap", "size"), median_value=("value", "median"), median_gap=("gap", "median"),
                  mean_gap=("gap", "mean")).reset_index())
    words["human_median"] = words["word"].map(med)
    rows = []
    for mid, g in a.groupby("model_id"):
        gn = g[g["polarity"] == "negative"]
        gp = g[g["polarity"] == "positive"]
        wn = gn.groupby("word")["gap"].median()
        wp = gp.groupby("word")["gap"].median()
        p_a = exact_sign_flip(wn.to_numpy() - sesoi, "greater") if len(wn) >= min_words else float("nan")
        pers = gn[gn["mode_t"] == "persona"].groupby("word")["gap"].median()
        neut = gn[gn["mode_t"] == "neutral_sampled"].groupby("word")["gap"].median()
        paired = (pers - neut).dropna()
        p_b = exact_sign_flip(paired.to_numpy(), "greater") if len(paired) >= min_words else float("nan")
        rows.append({"model_id": mid, "n_unseen_answers_negative": len(gn), "n_words_negative": len(wn),
                     "mean_word_median_gap_negative": float(wn.mean()) if len(wn) else np.nan,
                     "mean_word_median_gap_positive": float(wp.mean()) if len(wp) else np.nan,
                     "share_negative_answers_above_50": float((gn["value"] > 50).mean()) if len(gn) else np.nan,
                     "sesoi_points": sesoi, "H4a_p": p_a,
                     "H4b_n_words_paired": len(paired),
                     "H4b_mean_persona_minus_neutral": float(paired.mean()) if len(paired) else np.nan,
                     "H4b_p": p_b})
    res = pd.DataFrame(rows)
    if len(res):
        for h in ("H4a", "H4b"):
            ps = res[f"{h}_p"].to_numpy()
            ok = ~np.isnan(ps)
            adj = np.full(len(ps), np.nan)
            if ok.any():
                adj[ok] = S.holm(ps[ok])
            res[f"{h}_p_holm"] = adj
            res[f"{h}_verdict"] = [("uninformative (too few unseen words)" if np.isnan(p) else
                                    "supported" if p < alpha else "not supported") for p in adj]
    status = {"ledger_used": ledger is not None, "n_ledger_requests": len(ledger) if ledger is not None else 0,
              "negative_words": neg, "positive_words": pos, "human_medians": med, "sesoi_points": sesoi,
              "confirmatory": ledger is not None,
              "note": ("H4 used only answers whose request SHA-256 is not in osf/SEEN_REQUESTS.sha256"
                       if ledger is not None else
                       "NO SEEN LEDGER: H4 used every answer and is exploratory, not confirmatory")}
    return {"tests": res, "words": words, "status": status}
