# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Exploratory synthetic validation (v0.2.0): `python -m mtrans validate-synthetic`.

EXPLORATORY. SYNTHETIC. NOT DATA. Nothing here is about real people or real
models. It answers one question: does the pipeline reach the RIGHT verdict
in fake worlds where the right verdict is known in advance?

Worlds (offline mock models x synthetic people):
  W1 planted gap, good models          everything should work: H1 and H3 supported
  W2 no gap, good models               nothing to find: H1 and H3 must NOT be supported
  W3 models ignore the translator      the gate must catch it; H3 uninformative
  W4 collapsed models (one answer)     the collapse rule and the gate must catch it
  W5 mixed models                      only the good model may count in H3
plus
  R  re-execution: W1 run again from an empty cache must give identical results
  S1 false-positive rate and power of the H3 test (sign-flip permutation, n = 500)
  S2 false-positive rate of the H1 test (respondent bootstrap) when the null is exactly true

The checks are written down (PRESTATED_CHECKS.json, hashed) before any world runs.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import json
import os
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd
from scipy import stats as sps

from .config import PROJECT_ROOT, load_config
from .hashing import hash_tree, merkle_root, sha256_file, write_sha256sums

GOOD = {"llama3.1-8b": "good", "qwen3-8b": "good", "gemma3-12b": "good", "olmo2-7b": "good"}
WORLDS: dict[str, dict[str, Any]] = {
    "W1_planted_gap_good_models": {
        "story": "People really differ in what vague words mean, and all four models follow instructions.",
        "synthetic_world": "gap", "mock_behaviour": GOOD},
    "W2_no_gap_good_models": {
        "story": "Everyone means (almost) the same thing by each word. There is nothing to find or fix.",
        "synthetic_world": "no_gap", "mock_behaviour": GOOD},
    "W3_models_ignore_translator": {
        "story": "People differ, but every model ignores the translator's note.",
        "synthetic_world": "gap", "mock_behaviour": {k: "ignores_notes" for k in GOOD}},
    "W4_collapsed_models": {
        "story": "Every model gives the same answer to everything (like the AI judge in the music study).",
        "synthetic_world": "gap", "mock_behaviour": {k: "collapse" for k in GOOD}},
    "W5_mixed_models": {
        "story": "One good model, one that ignores the note, one collapsed, one very noisy.",
        "synthetic_world": "gap",
        "mock_behaviour": {"llama3.1-8b": "good", "qwen3-8b": "ignores_notes", "gemma3-12b": "collapse",
                           "olmo2-7b": "noisy"}},
    "W6_negation_blind_models": {
        "story": "(v0.3.0, H4) Every model reads negative words such as 'probably not' as if they were positive, "
                 "and more so as a persona.",
        "synthetic_world": "gap", "mock_behaviour": {k: "negation_blind" for k in GOOD}},
}

PRESTATED: dict[str, list[tuple[str, str]]] = {
    "W1_planted_gap_good_models": [
        ("gate_all_pass", "all 4 models pass the known-answer gate"),
        ("h1_supported_all", "H1 is supported in every dataset x domain"),
        ("p2_manipulation_ok", "the oracle translator beats no help (precondition P2)"),
        ("h3_supported", "H3 verdict is 'supported'"),
        ("h3_practically_meaningful", "H3 is called practically meaningful (dz and task success; v0.2.1)"),
        ("no_leaks", "the prompt-leak scan finds nothing"),
        ("selfchecks_ok", "every independent recomputation agrees"),
        ("no_collapse", "no answer set is flagged as collapsed"),
        ("h4a_not_supported_any", "(v0.3.0) H4a is NOT supported for any model (models read negative words "
                                  "like people do)"),
        ("h4b_not_supported_any", "(v0.3.0, added after the first v0.3.0 run, see docs/ISSUES.md V4) H4b is NOT "
                                  "supported for any model"),
    ],
    "W6_negation_blind_models": [
        ("h4a_supported_all", "(v0.3.0) H4a is supported for all 4 models"),
        ("h4b_supported_all", "(v0.3.0) H4b is supported for all 4 models"),
    ],
    "W2_no_gap_good_models": [
        ("gate_all_pass", "all 4 models pass the known-answer gate"),
        ("h1_not_supported_any", "H1 is NOT supported in any dataset x domain"),
        ("h3_not_supported", "H3 verdict is NOT 'supported'"),
        ("h3_not_practically_meaningful", "H3 is NOT called practically meaningful (added in v0.2.1 after the "
                                          "v0.2.0 finding; decision 14)"),
        ("no_leaks", "the prompt-leak scan finds nothing"),
    ],
    "W3_models_ignore_translator": [
        ("gate_none_pass", "no model passes the gate"),
        ("gate_note_fails", "every model fails the note games (accuracy < 50%)"),
        ("h3_uninformative", "H3 verdict is 'uninformative'"),
        ("all_models_h3_null", "even with all models, the translator shows no benefit (p >= .05)"),
    ],
    "W4_collapsed_models": [
        ("gate_none_pass", "no model passes the gate"),
        ("s3_collapse_all", "listener answers are flagged collapsed for all 4 models"),
        ("s1_collapse_all", "Study 1 persona answers are flagged collapsed for all 4 models"),
        ("s2_collapse_all", "Study 2 predictions are flagged collapsed for every predictor"),
        ("h3_uninformative", "H3 verdict is 'uninformative'"),
    ],
    "W5_mixed_models": [
        ("gate_only_llama", "only llama3.1-8b passes the gate"),
        ("primary_only_llama", "only llama3.1-8b counts in the primary H3 test"),
        ("s3_collapse_only_gemma", "listener answers are flagged collapsed for gemma3-12b only"),
        ("h3_reported", "H3 is still computed and reported (with its eligible model)"),
    ],
    "R_reexecution": [
        ("identical_results", "W1 re-run from an empty cache gives byte-identical result files"),
    ],
    "S1_h3_error_rates": [
        ("type1_ok", "false-positive rate of the H3 test at dz = 0 is at most 0.05 + Monte Carlo error"),
        ("power_ok", "power at the SESOI (dz = 0.15) with 500 trials is at least 0.90"),
    ],
    "S2_h1_error_rate": [
        ("type1_ok", "false-positive rate of the H1 test when the null is exactly true is at most 0.05 + MC error"),
    ],
}


# ---------------------------------------------------------------- helpers
@contextlib.contextmanager
def _env(**kv):
    old = {k: os.environ.get(k) for k in kv}
    os.environ.update({k: str(v) for k, v in kv.items()})
    try:
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _budget_overrides(quick: bool) -> dict[str, Any]:
    b = "budgets.standard."
    if quick:
        vals = {"s1_personas_per_model": 12, "s1_neutral_repeats": 1, "s1_contexts": ["none"], "s2_profiles": 10,
                "s2_pairs": 10, "s3_trials": 24, "s3_planning_trials": 2, "bootstrap": 200, "permutations": 500}
    else:
        vals = {"s1_personas_per_model": 20, "s1_neutral_repeats": 3, "s1_contexts": ["none", "manager"],
                "s2_profiles": 30, "s2_pairs": 40, "s3_trials": 120, "s3_planning_trials": 6, "bootstrap": 1000,
                "permutations": 2000}
    return {"study.budget": "standard", **{b + k: v for k, v in vals.items()}}


def _load_csv(run_dir: Path, name: str) -> pd.DataFrame:
    p = run_dir / "results" / f"{name}.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def run_world(name: str, spec: dict[str, Any], out: Path, quick: bool, cache: Path, label_suffix: str = "") -> Path:
    from .cli import cmd_run
    runs = out / "worlds"
    label = f"{name}{label_suffix}"
    # v0.3.1: the fake worlds are defined for the four local models; the hosted models added by decision 28 are left
    # out so every pre-stated check keeps its meaning ("all 4 models ...").
    local = [m for m in load_config().raw["models"] if m["id"] in GOOD]
    args = argparse.Namespace(config=None, budget=None, mock=True, studies="1,2,3", label=label,
                              synthetic_data=True, strict=False, skip_gate=False,
                              overrides={**_budget_overrides(quick), "synthetic_world": spec["synthetic_world"],
                                         "mock_behaviour": spec["mock_behaviour"], "models": local})
    with _env(MTRANS_RUNS_DIR=runs, MTRANS_CACHE_DIR=cache):
        cmd_run(args)
    cands = sorted(runs.glob(f"*_{label}_mock_synthetic"))
    return cands[-1]


def evaluate_world(name: str, run_dir: Path) -> dict[str, Any]:
    gate = _load_csv(run_dir, "gate_summary")
    h4 = _load_csv(run_dir, "s1_H4_negative_words")
    h1 = _load_csv(run_dir, "s1_primary_H1_domain_tests")
    con = _load_csv(run_dir, "s3_contrasts")
    c3 = _load_csv(run_dir, "s3_collapse_check")
    c1 = _load_csv(run_dir, "s1_collapse_check")
    c2 = _load_csv(run_dir, "s2_collapse_check")
    status = json.loads((run_dir / "results" / "s3_primary_status.json").read_text())
    sc = json.loads((run_dir / "results" / "selfcheck.json").read_text())
    summ = json.loads((run_dir / "run_summary.json").read_text())
    verdict = status["verdict"]
    passed = sorted(gate.loc[gate["passed"], "model_id"]) if len(gate) else []
    pre = {p["id"]: p["ok"] for p in status["preconditions"]}
    s3c = c3[(c3["measure"] == "s3_listener_answer") & (c3["collapsed"])] if len(c3) else pd.DataFrame()
    s3_coll_models = sorted(set(s3c["model_id"])) if len(s3c) else []
    allm = con[(con["scope"] == "pooled_all_models") & (con["role"] == "primary") & (con["outcome"] == "abs_err_std")]
    facts = {
        "h4a_not_supported_any": bool(len(h4) and (h4["H4a_verdict"] == "not supported").all()),
        "h4a_supported_all": bool(len(h4) == 4 and (h4["H4a_verdict"] == "supported").all()),
        "h4b_not_supported_any": bool(len(h4) and (h4["H4b_verdict"] != "supported").all()),
        "h4b_supported_all": bool(len(h4) == 4 and (h4["H4b_verdict"] == "supported").all()),
        "gate_all_pass": len(passed) == 4,
        "gate_none_pass": len(passed) == 0,
        "gate_only_llama": passed == ["llama3.1-8b"],
        "gate_note_fails": bool(len(gate) and (gate["acc_note"] < 0.5).all()),
        "h1_supported_all": bool(len(h1) and h1["supported"].all()),
        "h1_not_supported_any": bool(len(h1) and not h1["supported"].any()),
        "p2_manipulation_ok": bool(pre.get("P2")),
        "h3_supported": verdict.startswith("supported"),
        "h3_not_supported": not verdict.startswith("supported"),
        "h3_not_practically_meaningful": "and practically meaningful" not in verdict,
        "h3_uninformative": verdict.startswith("uninformative"),
        "h3_practically_meaningful": "and practically meaningful" in verdict,
        "h3_reported": bool(status.get("estimate", {}).get("n_trials")),
        "all_models_h3_null": bool(len(allm) and allm.iloc[0]["p"] >= 0.05),
        "no_leaks": sc["prompt_leak_scan"]["n_leaks"] == 0,
        "selfchecks_ok": sc["n_failed"] == 0,
        "no_collapse": not any(len(c) and c["collapsed"].any() for c in (c1, c2, c3)),
        "s3_collapse_all": len(s3_coll_models) == 4,
        "s3_collapse_only_gemma": s3_coll_models == ["gemma3-12b"],
        "s1_collapse_all": bool(len(c1) and c1["collapsed"].all() and len(c1) == 4),
        "s2_collapse_all": bool(len(c2) and c2["collapsed"].all()),
        "primary_only_llama": status["models_included"] == ["llama3.1-8b"],
    }
    checks = [{"world": name, "check": cid, "statement": text, "passed": bool(facts[cid])}
              for cid, text in PRESTATED[name]]
    prim = con[(con["scope"] == "pooled") & (con["role"] == "primary") & (con["outcome"] == "abs_err_std")]
    return {"world": name, "run_dir": run_dir.name, "run_hash": summ.get("run_hash") or
            (run_dir / "RUN_HASH.txt").read_text().split()[0], "verdict": verdict, "gate_passed": passed,
            "primary_models": status["models_included"], "preconditions": status["preconditions"],
            "h3": prim.iloc[0].to_dict() if len(prim) else {}, "h1": h1.to_dict("records"),
            "gate": gate.to_dict("records"), "collapsed_s3_models": s3_coll_models, "checks": checks,
            "deviations": json.loads((run_dir / "deviations.json").read_text())}


def reexecution_check(out: Path, quick: bool) -> dict[str, Any]:
    name = "W1_planted_gap_good_models"
    a = sorted((out / "worlds").glob(f"*_{name}_mock_synthetic"))[-1]
    b = run_world(name, WORLDS[name], out, quick, out / "cache_rerun", label_suffix="_rerun")
    ha = hash_tree(a / "results", ["**/*"])
    hb = hash_tree(b / "results", ["**/*"])
    diff = sorted(k for k in set(ha) | set(hb) if ha.get(k) != hb.get(k))
    return {"world": "R_reexecution", "first_run": a.name, "second_run": b.name,
            "results_root_first": merkle_root(ha), "results_root_second": merkle_root(hb), "differing_files": diff,
            "checks": [{"world": "R_reexecution", "check": "identical_results",
                        "statement": PRESTATED["R_reexecution"][0][1], "passed": not diff}]}


# ---------------------------------------------------------------- statistical simulations (no LLM)
def _cp_upper(k: int, n: int, level: float = 0.95) -> float:
    return float(sps.beta.ppf(level, k + 1, n - k)) if k < n else 1.0


def h3_error_rates(cfg, quick: bool) -> dict[str, Any]:
    """Run the actual H3 test (sign-flip permutation on paired trial differences)
    on simulated trial differences with a known true effect."""
    from .stats import rng_for, sign_flip_test
    n = int(cfg.raw["budgets"]["full"]["s3_trials"])
    reps = 300 if quick else 2000
    perms = 400 if quick else 1000
    dzs = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]
    rows = []
    for shape in ("normal", "heavy_tailed"):
        for dz in dzs:
            rng = rng_for(cfg.seed, "validate_h3", shape, dz)
            k = 0
            for _ in range(reps):
                if shape == "normal":
                    e = rng.normal(0, 1, n)
                else:  # t(3) errors scaled to SD 1, with 20% exact ties (both arms equally right)
                    e = rng.standard_t(3, n) / np.sqrt(3.0)
                    e[rng.random(n) < 0.2] = 0.0
                    e = e / e.std(ddof=1)
                d = e - dz  # negative = translator better
                k += sign_flip_test(d, perms, rng, "less") < 0.05
            rows.append({"shape": shape, "true_dz": -dz, "n_trials": n, "reps": reps, "rejections": int(k),
                         "rate": k / reps, "rate_ci_upper95": _cp_upper(k, reps)})
    df = pd.DataFrame(rows)
    t1 = df[df["true_dz"] == 0]
    pw = df[np.isclose(df["true_dz"], -0.15)]
    mc = 1.96 * np.sqrt(0.05 * 0.95 / reps)
    return {"table": df, "checks": [
        {"world": "S1_h3_error_rates", "check": "type1_ok", "statement": PRESTATED["S1_h3_error_rates"][0][1],
         "passed": bool((t1["rate"] <= 0.05 + mc).all())},
        {"world": "S1_h3_error_rates", "check": "power_ok", "statement": PRESTATED["S1_h3_error_rates"][1][1],
         "passed": bool((pw["rate"] >= 0.90).all())}]}


def h1_error_rate(cfg, quick: bool) -> dict[str, Any]:
    """Respondents whose readings make the TRUE pair-mismatch rate exactly 0.5 for
    every word (normal readings with SD 5/(0.6745*sqrt 2)); run the actual H1 test."""
    from .stats import rng_for
    from .study1 import domain_h1
    reps = 60 if quick else 300
    nboot = 200 if quick else 500
    n_resp = 120
    words = [w.word for w in cfg.words_in("probability")]
    sigma = 5.0 / (sps.norm.ppf(0.75) * np.sqrt(2))
    rows = []
    for true_rate, sig in (("0.50 (null true)", sigma), ("0.60", 5.0 / (sps.norm.ppf(0.70) * np.sqrt(2)))):
        k = 0
        for r in range(reps):
            rng = rng_for(cfg.seed, "validate_h1", true_rate, r)
            vals = 50 + rng.normal(0, sig, (n_resp, len(words)))
            df = pd.DataFrame([{"respondent_id": f"p{i}", "dataset": "sim", "word": w, "domain": "probability",
                                "value": float(vals[i, j])} for i in range(n_resp) for j, w in enumerate(words)])
            res = domain_h1(cfg, df, nboot, f"validate_{true_rate}_{r}")
            k += bool(res.iloc[0]["p_one_sided"] < 0.05)
        rows.append({"true_median_mismatch_rate": true_rate, "n_respondents": n_resp, "reps": reps,
                     "bootstrap": nboot, "rejections": k, "rate": k / reps, "rate_ci_upper95": _cp_upper(k, reps)})
    df = pd.DataFrame(rows)
    mc = 1.96 * np.sqrt(0.05 * 0.95 / reps)
    return {"table": df, "checks": [
        {"world": "S2_h1_error_rate", "check": "type1_ok", "statement": PRESTATED["S2_h1_error_rate"][0][1],
         "passed": bool(df.iloc[0]["rate"] <= 0.05 + mc)}]}


# ---------------------------------------------------------------- figures
def _figures(out: Path, worlds: list[dict], checks: pd.DataFrame, s1: pd.DataFrame, s2: pd.DataFrame) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from .figures import GRID, INK, INK2, SERIES, SURFACE, _save, _style
    figs = []
    fd = out / "figures"
    fd.mkdir(exist_ok=True)

    # 1. pre-stated checks: pass / fail grid
    fig, ax = plt.subplots(figsize=(9, 0.34 * len(checks) + 1.2))
    y = np.arange(len(checks))[::-1]
    colors = [SERIES[2] if p else SERIES[7] for p in checks["passed"]]
    ax.scatter(np.zeros(len(checks)), y, s=90, color=colors, marker="s")
    for yi, (_, r) in zip(y, checks.iterrows()):
        ax.text(0.04, yi, f"{r['world'].split('_')[0]}  {r['statement']}", va="center", fontsize=8, color=INK)
        ax.text(-0.04, yi, "PASS" if r["passed"] else "FAIL", va="center", ha="right", fontsize=8,
                color=SERIES[2] if r["passed"] else SERIES[7], fontweight="bold")
    ax.set_xlim(-0.12, 1.4)
    ax.set_ylim(-1, len(checks))
    ax.axis("off")
    ax.set_title(f"Pre-stated checks: {int(checks['passed'].sum())} of {len(checks)} passed", loc="left",
                 fontsize=11, color=INK)
    figs.append(_save(fig, fd / "v1_prestated_checks.png"))

    # 2. gate accuracy per model per world
    rows = [(w["world"].split("_")[0], g["model_id"], g["accuracy"]) for w in worlds for g in w["gate"]]
    if rows:
        gdf = pd.DataFrame(rows, columns=["world", "model", "acc"])
        piv = gdf.pivot(index="world", columns="model", values="acc")
        fig, ax = plt.subplots(figsize=(7.5, 3.2))
        width = 0.8 / len(piv.columns)
        for k, m in enumerate(piv.columns):
            ax.bar(np.arange(len(piv)) + (k - (len(piv.columns) - 1) / 2) * width, piv[m], width=width * 0.92,
                   color=SERIES[k % 8], label=m)
        ax.axhline(0.90, color=INK2, linestyle="--", linewidth=0.9)
        ax.text(len(piv) - 0.5, 0.92, "pass line 90%", ha="right", fontsize=8, color=INK2)
        ax.set_xticks(range(len(piv)), piv.index)
        ax.set_ylim(0, 1.08)
        ax.legend(fontsize=7, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12))
        _style(ax, "Known-answer gate: share of 40 calibration games correct", "", "accuracy")
        figs.append(_save(fig, fd / "v2_gate_by_world.png"))

    # 3. listener error by arm in each world (pooled over all models)
    arm_rows = []
    for w in worlds:
        tr = pd.read_csv(out / "worlds" / w["run_dir"] / "results" / "s3_trials_scored.csv")
        for arm, g in tr.groupby("arm"):
            arm_rows.append((w["world"].split("_")[0], arm, g["abs_err_std"].mean()))
    if arm_rows:
        adf = pd.DataFrame(arm_rows, columns=["world", "arm", "err"]).pivot(index="world", columns="arm", values="err")
        order = [a for a in ["no_help", "generic_clarify", "mediator_generic", "mediator_stat", "mediator_predicted",
                             "mediator_oracle"] if a in adf.columns]
        fig, ax = plt.subplots(figsize=(8, 3.4))
        width = 0.8 / len(order)
        for k, a in enumerate(order):
            ax.bar(np.arange(len(adf)) + (k - (len(order) - 1) / 2) * width, adf[a], width=width * 0.92,
                   color=SERIES[k % 8], label=a)
        ax.set_xticks(range(len(adf)), adf.index)
        ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper left")
        _style(ax, "Study 3 in each fake world: listener error by arm (all models)", "", "error (human-SD units)")
        figs.append(_save(fig, fd / "v3_arm_error_by_world.png"))

    # 4. false-positive rate and power of the H3 test
    fig, ax = plt.subplots(figsize=(7, 3.4))
    for k, (shape, g) in enumerate(s1.groupby("shape")):
        g = g.sort_values("true_dz", ascending=False)
        ax.plot(-g["true_dz"], g["rate"], marker="o", color=SERIES[k], label=shape.replace("_", " "))
    ax.axhline(0.05, color=INK2, linestyle=":", linewidth=0.9)
    ax.axhline(0.90, color=INK2, linestyle="--", linewidth=0.9)
    ax.axvline(0.15, color=GRID, linewidth=6, zorder=0)
    ax.text(0.152, 0.5, "SESOI\ndz = 0.15", fontsize=8, color=INK2)
    ax.text(0.30, 0.07, "alpha .05", fontsize=8, color=INK2, ha="right")
    ax.set_ylim(0, 1.03)
    ax.legend(fontsize=8, frameon=False, loc="center right")
    _style(ax, f"H3 test with {int(s1['n_trials'].iloc[0])} trials: rejection rate by true effect",
           "true effect of the translator (|dz|)", "share of simulations significant")
    figs.append(_save(fig, fd / "v4_h3_power_curve.png"))

    # 5. H1 calibration
    fig, ax = plt.subplots(figsize=(6, 2.6))
    ax.barh(range(len(s2)), s2["rate"], color=[SERIES[0], SERIES[1]][:len(s2)])
    ax.errorbar(s2["rate"], range(len(s2)), xerr=[np.zeros(len(s2)), s2["rate_ci_upper95"] - s2["rate"]],
                fmt="none", ecolor=INK2, elinewidth=0.8)
    ax.axvline(0.05, color=INK2, linestyle=":", linewidth=0.9)
    ax.set_yticks(range(len(s2)), [f"true rate {t}" for t in s2["true_median_mismatch_rate"]])
    ax.set_xlim(0, 1)
    _style(ax, "H1 test: share of simulations significant", "rejection rate (bar: upper 95% bound)")
    figs.append(_save(fig, fd / "v5_h1_calibration.png"))
    return figs


# ---------------------------------------------------------------- report
def _md_table(df: pd.DataFrame) -> str:
    df = df.copy()
    for c in df.columns:
        if df[c].dtype.kind == "f":
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:.3g}")
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False))


def _report(out: Path, meta: dict, worlds: list[dict], rex: dict, checks: pd.DataFrame, s1: pd.DataFrame,
            s2: pd.DataFrame, figs: list[Path]) -> tuple[Path, Path]:
    from .authorship import author_lines
    n_ok, n = int(checks["passed"].sum()), len(checks)
    L = ["# Exploratory synthetic validation of the Meaning Translator pipeline", "",
         *[f"{x}  " for x in author_lines()], "",
         "> **EXPLORATORY. SYNTHETIC. NOT DATA.** Every number below comes from offline mock models and synthetic "
         "people. Nothing here is a finding about real people or real language models. It shows whether the "
         "analysis pipeline reaches the right verdict in fake worlds where the right verdict is known.", "",
         f"Generated {meta['generated_utc']} with mtrans {meta['version']}. Analysis fingerprint "
         f"`{meta['analysis_fingerprint']}`. Pre-stated checks file SHA-256 `{meta['prestated_sha256']}` "
         f"(written before any world ran). Mode: {'quick' if meta['quick'] else 'standard'}.", "",
         f"## Result: {n_ok} of {n} pre-stated checks passed", "",
         "![checks](figures/v1_prestated_checks.png)", "",
         _md_table(checks[["world", "statement", "passed"]]), "",
         "## The fake worlds", ""]
    for w in worlds:
        h3 = w["h3"]
        L += [f"### {w['world']}", "", WORLDS[w["world"]]["story"], "",
              f"- Models that passed the gate: {', '.join(w['gate_passed']) or 'none'}",
              f"- Models in the primary H3 test: {', '.join(w['primary_models']) or 'none'}",
              f"- H3 verdict: **{w['verdict']}**"
              + (f" (n = {h3.get('n_trials')}, dz = {h3.get('dz', float('nan')):.2f}, p = {h3.get('p', float('nan')):.4f})"
                 if h3 and h3.get("n_trials") else ""),
              "- H1: " + "; ".join(f"{r['dataset']}/{r['domain']} rate {r['median_mismatch_rate']:.2f} "
                                   f"({'supported' if r['supported'] else 'not supported'})" for r in w["h1"]),
              f"- Run folder: `worlds/{w['run_dir']}` (run hash `{w['run_hash'][:16]}...`)", ""]
    L += ["![gate](figures/v2_gate_by_world.png)", "", "![arms](figures/v3_arm_error_by_world.png)", "",
          "## Re-execution", "",
          f"W1 was run a second time from an empty cache. Result files that differ: "
          f"{len(rex['differing_files'])}. Results root hash: first `{rex['results_root_first'][:16]}...`, "
          f"second `{rex['results_root_second'][:16]}...`.", "",
          "## False-positive rate and power of the H3 test (no LLM)", "",
          "The real H3 test (sign-flip permutation, one-sided) applied to simulated per-trial differences with a "
          "known true effect, at the registered sample size. 'heavy tailed' uses t(3) errors with 20% exact ties, "
          "closer to real listener errors.", "", _md_table(s1), "", "![power](figures/v4_h3_power_curve.png)", "",
          "## False-positive rate of the H1 test (no LLM)", "",
          "Simulated people whose true pair-mismatch rate is exactly 0.50 for every word (the H1 null), and 0.60.",
          "", _md_table(s2), "", "![h1](figures/v5_h1_calibration.png)", "",
          "## What this does and does not show", "",
          "- It shows the code finds a planted effect, finds nothing when there is nothing, and catches models that "
          "ignore the translator or give one answer to everything.",
          "- It does not show that real models behave like any of these mocks. That is what the known-answer gate "
          "and the pilot with the real models (on synthetic people) are for.",
          "- Mock models are far cleaner than real ones, so effect sizes here say nothing about real effect sizes.",
          "", "Files: `validation_summary.json` (all numbers), `PRESTATED_CHECKS.json`, `worlds/` (complete hashed "
          "run folders), `MANIFEST.sha256`, `VALIDATION_HASH.txt`."]
    md = "\n".join(L) + "\n"
    mdp = out / "EXPLORATORY_SYNTHETIC_VALIDATION.md"
    mdp.write_text(md, encoding="utf-8")
    import html as H
    import re
    body = []
    for line in md.splitlines():
        if line.startswith("|"):
            body.append(line)
            continue
        body.append(line)
    # small markdown -> html converter (tables, headings, images, lists, bold, code)
    out_html, in_tab, in_list = [], False, False
    for line in md.splitlines():
        esc = H.escape(line)
        esc = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc)
        esc = re.sub(r"`(.+?)`", r"<code>\1</code>", esc)
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-"):
                continue
            if not in_tab:
                out_html.append("<table>")
                in_tab = True
                out_html.append("<tr>" + "".join(f"<th>{H.escape(c)}</th>" for c in cells) + "</tr>")
            else:
                out_html.append("<tr>" + "".join(
                    f"<td class='{'ok' if c == 'True' else ('bad' if c == 'False' else '')}'>"
                    f"{'PASS' if c == 'True' else ('FAIL' if c == 'False' else H.escape(c))}</td>" for c in cells) + "</tr>")
            continue
        if in_tab:
            out_html.append("</table>")
            in_tab = False
        if line.startswith("- "):
            if not in_list:
                out_html.append("<ul>")
                in_list = True
            out_html.append(f"<li>{esc[2:]}</li>")
            continue
        if in_list:
            out_html.append("</ul>")
            in_list = False
        m = re.match(r"!\[(.*?)\]\((.*?)\)", line)
        if m:
            out_html.append(f"<img src='{m.group(2)}' alt='{H.escape(m.group(1))}'>")
        elif line.startswith("### "):
            out_html.append(f"<h3>{esc[4:]}</h3>")
        elif line.startswith("## "):
            out_html.append(f"<h2>{esc[3:]}</h2>")
        elif line.startswith("# "):
            out_html.append(f"<h1>{esc[2:]}</h1>")
        elif line.startswith("&gt; "):
            out_html.append(f"<div class='stamp'>{esc[5:]}</div>")
        elif line.strip():
            out_html.append(f"<p>{esc}</p>")
    css = ("body{font-family:system-ui,sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:#0b0b0b;"
           "background:#fcfcfb;line-height:1.45}table{border-collapse:collapse;font-size:13px;margin:8px 0}"
           "td,th{border:1px solid #e6e5e1;padding:3px 7px;text-align:left}th{background:#f1f0ec}"
           "td.ok{color:#0b7a4f;font-weight:600}td.bad{color:#c62828;font-weight:600}img{max-width:100%}"
           ".stamp{background:#fff4e5;border:1px solid #eda100;padding:10px;border-radius:6px}code{font-size:12px}")
    hp = out / "EXPLORATORY_SYNTHETIC_VALIDATION.html"
    hp.write_text(f"<!doctype html><html><head><meta charset='utf-8'><title>Synthetic validation</title>"
                  f"<style>{css}</style></head><body>{''.join(out_html)}</body></html>", encoding="utf-8")
    return mdp, hp


# ---------------------------------------------------------------- driver
def run_validation(args) -> int:
    from . import __version__
    from .runlog import code_fingerprint
    quick = bool(getattr(args, "quick", False))
    stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = Path(args.out) if getattr(args, "out", None) else PROJECT_ROOT / "validation" / f"{stamp}{'_quick' if quick else ''}"
    out.mkdir(parents=True, exist_ok=True)
    cfg = load_config()
    pre = {k: [{"check": c, "statement": t} for c, t in v] for k, v in PRESTATED.items()}
    pre_path = out / "PRESTATED_CHECKS.json"
    pre_path.write_text(json.dumps({"worlds": {k: {"story": v["story"], "mock_behaviour": v["mock_behaviour"],
                                                   "synthetic_world": v["synthetic_world"]}
                                               for k, v in WORLDS.items()},
                                    "checks": pre}, indent=2, sort_keys=True), encoding="utf-8")
    meta = {"generated_utc": stamp, "version": __version__, "quick": quick,
            "analysis_fingerprint": code_fingerprint(PROJECT_ROOT)["analysis_fingerprint"],
            "prestated_sha256": sha256_file(pre_path), "label": "EXPLORATORY - SYNTHETIC - NOT DATA"}
    print(f"Synthetic validation -> {out}\nPre-stated checks written first (SHA-256 {meta['prestated_sha256'][:16]}...)")
    worlds = []
    for name, spec in WORLDS.items():
        print(f"\n=== {name}: {spec['story']}")
        rd = run_world(name, spec, out, quick, out / "cache")
        worlds.append(evaluate_world(name, rd))
    print("\n=== Re-execution check")
    rex = reexecution_check(out, quick)
    print("\n=== Statistical simulations (no LLM)")
    s1 = h3_error_rates(cfg, quick)
    s2 = h1_error_rate(cfg, quick)
    checks = pd.DataFrame([c for w in worlds for c in w["checks"]] + rex["checks"] + s1["checks"] + s2["checks"])
    checks.to_csv(out / "prestated_checks_results.csv", index=False, lineterminator="\n")
    s1["table"].to_csv(out / "sim_h3_error_rates.csv", index=False, lineterminator="\n")
    s2["table"].to_csv(out / "sim_h1_error_rate.csv", index=False, lineterminator="\n")
    figs = _figures(out, worlds, checks, s1["table"], s2["table"])
    summary = {**meta, "n_checks": len(checks), "n_passed": int(checks["passed"].sum()),
               "checks": checks.to_dict("records"), "worlds": worlds, "reexecution": rex,
               "sim_h3": s1["table"].to_dict("records"), "sim_h1": s2["table"].to_dict("records")}
    from .runlog import Run
    Run.write_json(out / "validation_summary.json", summary)
    _report(out, meta, worlds, rex, checks, s1["table"], s2["table"], figs)
    import shutil
    for c in ("cache", "cache_rerun"):
        shutil.rmtree(out / c, ignore_errors=True)  # caches are re-creatable and not part of the evidence
    files = hash_tree(out, ["**/*"], exclude=["MANIFEST.sha256"])
    write_sha256sums(files, out / "MANIFEST.sha256")
    root = merkle_root(files)
    (out / "VALIDATION_HASH.txt").write_text(f"{root}\n\nSHA-256 Merkle root of every file in MANIFEST.sha256.\n"
                                             "EXPLORATORY - SYNTHETIC - NOT DATA\n", encoding="utf-8")
    print(f"\n{summary['n_passed']} of {summary['n_checks']} pre-stated checks passed.")
    for _, r in checks[~checks["passed"]].iterrows():
        print(f"  FAILED: {r['world']}: {r['statement']}")
    print(f"Report: {out / 'EXPLORATORY_SYNTHETIC_VALIDATION.html'}\nValidation hash: {root}")
    return 0 if summary["n_passed"] == summary["n_checks"] else 1
