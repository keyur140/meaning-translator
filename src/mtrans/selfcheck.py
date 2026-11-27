# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Self-checks (v0.2.0).

1. Prompt-leak scan: proves that no listener prompt contains the hidden target
   or the speaker's dictionary, except inside a translator note in a mediator
   arm (where giving the speaker's meaning is the treatment).
2. Independent recomputation: key numbers are recomputed a second, simpler way
   (plain loops instead of vectorised code) and must agree.
Results go to results/selfcheck.json; any failure is an error-level deviation.
"""
from __future__ import annotations

import itertools
from typing import Any

import numpy as np
import pandas as pd

from .parse import contains_number


# ---------------------------------------------------------------- 1. prompt-leak scan
def listener_leaks(cfg, messages: list[dict[str, str]], note_block: str, trial: dict[str, Any], arm: str) -> list[str]:
    """Leak types found in one listener prompt (empty list = clean)."""
    from .study3 import target_text
    text = "\n".join(m["content"] for m in messages)
    note = note_block.strip()
    if note:
        text = text.replace(note, "")
    leaks = []
    dom = trial["domain"]
    # v0.2.2 (researcher, 2026-11-07): the listener cannot leak a number to itself by guessing it, so its own
    # chat lines ("Alex: ...") are left out of the target-phrase check (pilot issue P4).
    from .study3 import LISTENER
    hidden = "\n".join(line for line in text.splitlines() if not line.startswith(f"{LISTENER}: "))
    if "the true value, which is" in hidden or (dom == "probability" and target_text(trial["target"], dom) in hidden):
        leaks.append("target_phrase")
    s_lex, l_lex = trial["speaker_lex"], trial["listener_lex"]
    for w, v in s_lex.items():
        if l_lex.get(w) is not None and float(l_lex[w]) == float(v):
            continue  # identical line is the listener's own dictionary, not a leak
        if f'"{w}" = about {v:g} (' in text:
            leaks.append(f"speaker_dictionary:{w}")
    if "Translator note" in text or (note and not arm.startswith("mediator")):
        leaks.append("note_outside_mediator_arm")
    if not cfg.raw["study3"].get("allow_numbers_in_chat"):
        for line in text.splitlines():
            if line.startswith("Sam: ") and contains_number(line[5:]):
                leaks.append("number_in_speaker_line")
                break
    return leaks


# ---------------------------------------------------------------- 2. recomputation
def _mismatch_rate_loop(x: list[float], thr: float) -> float:
    n = 0
    k = 0
    for a, b in itertools.combinations(x, 2):
        n += 1
        k += abs(a - b) >= thr - 1e-12
    return k / n if n else float("nan")


def recompute_s1(cfg, words: pd.DataFrame, human: pd.DataFrame) -> list[dict[str, Any]]:
    """Mismatch rate per word, recomputed with a plain double loop."""
    from .data import transform
    from .study1 import _threshold
    out = []
    for _, r in words.iterrows():
        g = human[(human["word"] == r["word"]) & (human["dataset"] == r["dataset"])]
        tf = cfg.domain(r["domain"])["scale"]["transform"]
        x = [float(v) for v in transform(g["value"].to_numpy(dtype=float), tf)]
        alt = _mismatch_rate_loop(x, _threshold(cfg, r["domain"]))
        out.append({"check": f"s1_mismatch_rate:{r['dataset']}:{r['word']}", "pipeline": float(r["mismatch_rate"]),
                    "recomputed": alt, "ok": bool(abs(alt - float(r["mismatch_rate"])) < 1e-9)})
    return out


def recompute_s3(cfg, scored: pd.DataFrame, contrasts: pd.DataFrame) -> list[dict[str, Any]]:
    """Errors re-scored with a scalar formula; pooled primary mean difference re-derived by loops."""
    import math
    out = []
    bad = 0
    for r in scored.itertuples():
        if r.answer is None or pd.isna(r.answer):
            continue
        tf = cfg.domain(r.domain)["scale"]["transform"]
        if tf == "identity":
            e = abs(float(r.answer) - float(r.target))
        else:
            e = abs(math.log10(max(float(r.answer), 1e-4)) - math.log10(max(float(r.target), 1e-4)))
        bad += abs(e - float(r.abs_err_x)) > 1e-9
    out.append({"check": "s3_abs_error_rescored", "pipeline": 0, "recomputed": int(bad), "ok": bad == 0})
    s3 = cfg.raw["study3"]
    t, c = s3["primary_contrast"][0], s3["primary_contrast"][1]
    for scope in ("pooled", "pooled_all_models"):
        row = contrasts[(contrasts["scope"] == scope) & (contrasts["contrast"] == f"{t} - {c}")
                        & (contrasts["outcome"] == "abs_err_std")]
        if not len(row):
            continue
        models = row.iloc[0].get("models_included")
        sub = scored if scope == "pooled_all_models" or not isinstance(models, str) else \
            scored[scored["model_id"].isin(models.split("|"))]
        per_trial: dict[str, list[float]] = {}
        for tid, g in sub.groupby("trial_id"):
            for mid, gm in g.groupby("model_id"):
                a = gm[gm["arm"] == t]["abs_err_std"]
                b = gm[gm["arm"] == c]["abs_err_std"]
                if len(a) and len(b) and not (pd.isna(a.iloc[0]) or pd.isna(b.iloc[0])):
                    per_trial.setdefault(tid, []).append(float(a.iloc[0]) - float(b.iloc[0]))
        vals = [sum(v) / len(v) for v in per_trial.values()]
        alt = sum(vals) / len(vals) if vals else float("nan")
        pipe = float(row.iloc[0]["mean_diff"])
        out.append({"check": f"s3_primary_mean_diff:{scope}", "pipeline": pipe, "recomputed": alt,
                    "ok": bool((np.isnan(pipe) and np.isnan(alt)) or abs(pipe - alt) < 1e-9)})
    return out


def recompute_s2(scored: pd.DataFrame, summary: pd.DataFrame) -> list[dict[str, Any]]:
    out = []
    for r in summary.itertuples():
        g = scored[(scored["domain"] == r.domain) & (scored["predictor"] == r.predictor)]
        per: dict[str, list[float]] = {}
        for pid, e in zip(g["profile_id"], g["abs_err_std"]):
            if not pd.isna(e):
                per.setdefault(pid, []).append(float(e))
        vals = [sum(v) / len(v) for v in per.values()]
        alt = sum(vals) / len(vals) if vals else float("nan")
        pipe = float(r.mae_std)
        out.append({"check": f"s2_mae:{r.domain}:{r.predictor}", "pipeline": pipe, "recomputed": alt,
                    "ok": bool((np.isnan(pipe) and np.isnan(alt)) or abs(pipe - alt) < 1e-9)})
    return out


def write_selfcheck(run, checks: list[dict[str, Any]], leak_summary: dict[str, Any]) -> dict[str, Any]:
    failed = [c for c in checks if not c["ok"]]
    res = {"n_checks": len(checks), "n_failed": len(failed), "failed": failed,
           "prompt_leak_scan": leak_summary, "all_ok": not failed and leak_summary.get("n_leaks", 0) == 0,
           "checks": checks}
    run.write_json(run.path("results", "selfcheck.json"), res)
    if failed:
        run.deviation("selfcheck_failed", f"{len(failed)} of {len(checks)} recomputation checks disagree "
                      f"(first: {failed[0]['check']})", "error")
    if leak_summary.get("n_leaks", 0):
        run.deviation("prompt_leak", f"{leak_summary['n_leaks']} listener prompts leaked hidden information: "
                      f"{leak_summary.get('types')}", "error")
    return res
