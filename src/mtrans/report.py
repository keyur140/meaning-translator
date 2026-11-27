# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Run report: Markdown + self-contained HTML, generated from the saved results.
Every number in the report comes from a CSV in results/, so the report can be
regenerated (`python -m mtrans report <run_dir>`) and checked against the data."""
from __future__ import annotations

import base64
import html
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


class Doc:
    def __init__(self):
        self.blocks: list[tuple[str, Any]] = []

    def h(self, level: int, text: str):
        self.blocks.append(("h", (level, text)))

    def p(self, text: str):
        self.blocks.append(("p", text))

    def bullets(self, items: list[str]):
        self.blocks.append(("ul", items))

    def table(self, df: pd.DataFrame, max_rows: int = 40, caption: str = ""):
        self.blocks.append(("table", (df.head(max_rows), caption, len(df) > max_rows, len(df))))

    def fig(self, path: Path | None, caption: str):
        if path and Path(path).exists():
            self.blocks.append(("fig", (Path(path), caption)))

    # ------------------------------------------------------------------
    @staticmethod
    def _fmt(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for c in out.columns:
            if pd.api.types.is_float_dtype(out[c]):
                out[c] = out[c].map(lambda v: "" if pd.isna(v) else (f"{v:.3g}" if abs(v) < 1000 else f"{v:,.0f}"))
        return out

    def markdown(self, run_dir: Path) -> str:
        lines = []
        for kind, val in self.blocks:
            if kind == "h":
                lines.append("#" * val[0] + " " + val[1])
            elif kind == "p":
                lines.append(val)
            elif kind == "ul":
                lines.extend(f"- {x}" for x in val)
            elif kind == "table":
                df, cap, trunc, n = val
                if cap:
                    lines.append(f"*{cap}*")
                f = self._fmt(df)
                lines.append("| " + " | ".join(map(str, f.columns)) + " |")
                lines.append("|" + "---|" * len(f.columns))
                for row in f.itertuples(index=False):
                    lines.append("| " + " | ".join(str(x) for x in row) + " |")
                if trunc:
                    lines.append(f"*(first {len(df)} of {n} rows; full table in results/)*")
            elif kind == "fig":
                p, cap = val
                lines.append(f"![{cap}]({p.relative_to(run_dir).as_posix()})")
                lines.append(f"*{cap}*")
            lines.append("")
        return "\n".join(lines)

    def html(self, title: str, stamp: str) -> str:
        body = []
        for kind, val in self.blocks:
            if kind == "h":
                body.append(f"<h{val[0]}>{html.escape(val[1])}</h{val[0]}>")
            elif kind == "p":
                body.append(f"<p>{html.escape(val)}</p>")
            elif kind == "ul":
                body.append("<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in val) + "</ul>")
            elif kind == "table":
                df, cap, trunc, n = val
                cap_html = f"<caption>{html.escape(cap)}</caption>" if cap else ""
                t = self._fmt(df).to_html(index=False, border=0, classes="t", escape=True)
                t = t.replace('<table border="0" class="dataframe t">', f'<table class="t">{cap_html}', 1)
                note = f'<p class="note">First {len(df)} of {n} rows; full table in results/.</p>' if trunc else ""
                body.append(f'<div class="tw">{t}</div>{note}')
            elif kind == "fig":
                p, cap = val
                b64 = base64.b64encode(p.read_bytes()).decode()
                body.append(f'<figure><img alt="{html.escape(cap)}" src="data:image/png;base64,{b64}">'
                            f"<figcaption>{html.escape(cap)}</figcaption></figure>")
        stamp_html = f'<div class="stamp">{html.escape(stamp)}</div>' if stamp else ""
        return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<style>
:root{{--bg:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--line:#e6e5e1;--accent:#2a78d6;--warn:#b54708}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--line:#3a3a37;--accent:#3987e5}}}}
body{{background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;margin:0}}
main{{max-width:980px;margin:0 auto;padding:24px 16px 64px}}
h1{{font-size:26px;margin:.2em 0}} h2{{font-size:20px;margin-top:2em;border-bottom:1px solid var(--line);padding-bottom:4px}}
h3{{font-size:16px;margin-top:1.4em}} p,li{{color:var(--ink)}} .note,caption,figcaption{{color:var(--ink2);font-size:13px}}
.tw{{overflow-x:auto}} table.t{{border-collapse:collapse;font-size:12.5px;margin:8px 0}}
table.t th,table.t td{{padding:4px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
table.t th{{color:var(--ink2);font-weight:600}} caption{{text-align:left;padding-bottom:4px}}
figure{{margin:16px 0}} img{{max-width:100%;border:1px solid var(--line);border-radius:6px;background:#fcfcfb}}
.stamp{{background:var(--warn);color:#fff;padding:10px 14px;border-radius:6px;font-weight:700;margin:12px 0}}
</style></head><body><main>{stamp_html}{''.join(body)}</main></body></html>"""


def _load(run_dir: Path, name: str) -> pd.DataFrame | None:
    p = run_dir / "results" / f"{name}.csv"
    if not p.exists():
        return None
    try:
        return pd.read_csv(p)
    except pd.errors.EmptyDataError:  # an empty table (e.g. H4 with no unseen answers)
        return pd.DataFrame()


def _worked_example(d, run_dir: Path, cfg) -> None:
    """One trial shown in every arm, so a reader can see exactly what was measured."""
    tr = _load(run_dir, "s3_trials_scored")
    if tr is None or not len(tr):
        return
    st_path = run_dir / "results" / "s3_primary_status.json"
    models = json.loads(st_path.read_text())["models_included"] if st_path.exists() else []
    mid = models[0] if models else sorted(tr["model_id"].unique())[0]
    g = tr[tr["model_id"] == mid]
    tid = sorted(g["trial_id"].unique())[0]
    g = g[g["trial_id"] == tid]
    first = g.iloc[0]
    d.h(3, "Worked example: one trial in every arm")
    d.p(f"Trial {tid}, model {mid}, domain {first['domain']}. The speaker's hidden value is {first['target']:g} "
        f"(their own meaning of \"{first['anchor_word']}\"). Error is |answer - hidden value| on the analysis scale.")
    rows = []
    for arm in cfg.raw["study3"]["arms"]:
        r = g[g["arm"] == arm]
        if not len(r):
            continue
        r = r.iloc[0]
        rows.append({"arm": arm, "conversation": str(r["transcript"]).replace("\n", " / "),
                     "translator_note": "" if pd.isna(r["mediator_notes"]) else str(r["mediator_notes"])[:160],
                     "answer": r["answer"], "error": r["abs_err_x"]})
    d.table(pd.DataFrame(rows))


def build_report(cfg, run_dir: Path, mode_flags: dict[str, bool], summary: dict | None = None,
                 deviations: list | None = None, suffix: str = "") -> tuple[Path, Path]:
    from . import figures as F

    run_dir = Path(run_dir)
    summ = summary if summary is not None else (
        json.loads((run_dir / "run_summary.json").read_text()) if (run_dir / "run_summary.json").exists() else {})
    dev = deviations if deviations is not None else (
        json.loads((run_dir / "deviations.json").read_text()) if (run_dir / "deviations.json").exists() else [])
    digests = json.loads((run_dir / "inputs" / "model_digests.json").read_text()) \
        if (run_dir / "inputs" / "model_digests.json").exists() else []
    figdir = run_dir / "figures"
    stamp_parts = []
    if mode_flags.get("mock"):
        stamp_parts.append("MOCK MODELS: these are not real model outputs")
    if mode_flags.get("synthetic"):
        stamp_parts.append("SYNTHETIC HUMAN DATA: not the real datasets")
    if cfg.budget_name == "pilot":
        stamp_parts.append("PILOT BUDGET: plumbing check only, not for inference")
    stamp = " | ".join(stamp_parts)

    d = Doc()
    d.h(1, cfg.raw["study"]["title"])
    from .authorship import author_lines
    for line in author_lines():
        d.p(line)
    d.p(f"Run {run_dir.name}. Budget: {cfg.budget_name}. Master seed {cfg.seed}. "
        f"Config SHA-256 {cfg.hash()[:16]}... Analysis fingerprint "
        f"{summ.get('analysis_fingerprint', '')[:16]}...")
    if stamp:
        d.p("WARNING: " + stamp)
    d.p("All human data are pre-existing, public and anonymous; no human participants were recruited. "
        "Every number below is read from a CSV in results/. Files are listed with SHA-256 hashes in "
        "MANIFEST.sha256; RUN_HASH.txt is the single hash of the whole run.")

    # ---------------- status at a glance (v0.2.0)
    d.h(2, "Status at a glance")
    glance = []
    gate = _load(run_dir, "gate_summary")
    if gate is not None and len(gate):
        npass = int(gate["passed"].sum())
        glance.append(f"Known-answer gate: {npass} of {len(gate)} models passed "
                      f"(pass line {cfg.raw['gate']['pass_rate']:.0%} of calibration games).")
    st_path = run_dir / "results" / "s3_primary_status.json"
    status = json.loads(st_path.read_text()) if st_path.exists() else None
    if status:
        glance.append(f"H3 (primary): {status['verdict']}. Models counted: "
                      f"{', '.join(status['models_included']) or 'none'}.")
    sc_path = run_dir / "results" / "selfcheck.json"
    if sc_path.exists():
        sc = json.loads(sc_path.read_text())
        glance.append(f"Self-checks: {sc['n_checks'] - sc['n_failed']} of {sc['n_checks']} independent recomputations "
                      f"agree; prompt-leak scan: {sc['prompt_leak_scan']['n_leaks']} leaks in "
                      f"{sc['prompt_leak_scan']['listener_prompts_scanned']} listener prompts.")
    colls = [c for c in (_load(run_dir, "s1_collapse_check"), _load(run_dir, "s2_collapse_check"),
                         _load(run_dir, "s3_collapse_check")) if c is not None and len(c)]
    if colls:
        n_coll = sum(int(c["collapsed"].sum()) for c in colls)
        glance.append(f"Answer-collapse rule (> {cfg.raw['quality']['collapse_max_identical_share']:.0%} identical): "
                      f"{n_coll} answer sets flagged.")
    if glance:
        d.bullets(glance)
    if gate is not None and len(gate):
        d.h(3, "Known-answer gate")
        d.p("Before the studies, each model played calibration games built from synthetic dictionaries, where the "
            "correct answer is known: answer its own meaning of a word it hears (dictionary), use the number in a "
            "translator note (note), and choose a word that matches a hidden value (speaker). Study 2 predictors "
            "also had to copy a meaning stated in the evidence (evidence). A model that fails is reported and "
            "marked uninformative; only passing models count in the primary H3 test.")
        d.table(gate)
        d.fig(F.gate_accuracy(gate, float(cfg.raw["gate"]["pass_rate"]), figdir / "gate_accuracy.png"),
              "Share of calibration games answered correctly, by model and game type.")
    if status:
        d.h(3, "Pre-registered preconditions for H3")
        d.table(pd.DataFrame(status["preconditions"]))
    for name, label in (("s1_direction_check", "Study 1 known-answer check: high words read higher than low words"),
                        ("s1_collapse_check", "Study 1 answer-collapse check (persona populations)"),
                        ("s2_collapse_check", "Study 2 answer-collapse check (predictions across people)")):
        t = _load(run_dir, name)
        if t is not None and len(t):
            d.h(3, label)
            d.table(t)
    c3 = _load(run_dir, "s3_collapse_check")
    if c3 is not None and len(c3) and c3["collapsed"].any():
        d.h(3, "Study 3 answer sets flagged as collapsed")
        d.table(c3[c3["collapsed"]])

    # ---------------- Study 1
    d.h(2, "Study 1: measure the gap")
    h1 = _load(run_dir, "s1_primary_H1_domain_tests")
    words = _load(run_dir, "s1_primary_word_gaps")
    if h1 is not None:
        d.h(3, "H1: do random pairs of people disagree on what vague words mean?")
        d.p("For each dataset and domain: the median (across words) share of person pairs whose readings differ "
            "by at least the pre-registered threshold, with a 95% respondent-bootstrap CI and a one-sided test "
            "against the pre-registered null rate (Holm-corrected).")
        d.p("Reference: chance_mismatch_rate_random_answers is the rate if people answered at random on the scale "
            "(not a test). A rate near it means the threshold, not the people, drives the result.")
        d.table(h1)
    if words is not None:
        d.table(words[["dataset", "word", "domain", "n_people", "median_value", "q25_value", "q75_value",
                       "median_gap", "median_gap_raw_units", "mismatch_rate", "mismatch_rate_ci_lo",
                       "mismatch_rate_ci_hi"]].sort_values(["domain", "dataset", "mismatch_rate"]),
                max_rows=60, caption="Per word: human readings and pair gaps")
        human_long = None
        hp = run_dir / "inputs" / "human_data_used.csv"
        if hp.exists():
            human_long = pd.read_csv(hp)
        ai = _load(run_dir, "s1_ai_vs_human")
        if human_long is not None:
            for dom in sorted(human_long["domain"].unique()):
                d.fig(F.human_distributions(cfg, human_long, ai, dom, figdir / f"s1_{dom}_distributions.png"),
                      f"Human readings of {dom} words; diamonds are each model's default answer.")
        d.fig(F.mismatch_rates(words, figdir / "s1_mismatch_rates.png"),
              "Pair mismatch rate per word (dashed line = pre-registered null).")
    cons = _load(run_dir, "s1_primary_person_consistency")
    if cons is not None:
        d.h(3, "Are private dictionaries systematic?")
        d.p("Leave-one-word-out: error predicting a held-out word from the population mean vs from the person's "
            "own shrunk linear map. Positive improvement = a person's other answers carry information.")
        d.table(cons)
    rep = run_dir / "results" / "s1_primary_replication_across_datasets.csv"
    if rep.exists():
        d.h(3, "Replication across the two probability datasets")
        d.table(pd.read_csv(rep), max_rows=20)
    mv = _load(run_dir, "s1_multiverse")
    if mv is not None and len(mv):
        d.h(3, "Multiverse: does H1 depend on the threshold or the exclusion rule?")
        share = mv.groupby(["dataset", "domain"])["supported"].mean().reset_index()
        share.columns = ["dataset", "domain", "share_of_specifications_supporting_H1"]
        d.table(share)
        d.table(mv[["dataset", "domain", "exclusions", "threshold_level", "threshold", "median_mismatch_rate",
                    "ci_lo", "ci_hi", "p_holm", "supported"]], max_rows=60, caption="All specifications")
    rob = _load(run_dir, "s1_robustness_no_exclusions_H1_domain_tests")
    if rob is not None:
        d.h(3, "Robustness: H1 without exclusions")
        d.table(rob)
    h4t = _load(run_dir, "s1_H4_negative_words")
    if h4t is not None and len(h4t):
        import json as _json
        stp = run_dir / "results" / "s1_H4_status.json"
        st4 = _json.loads(stp.read_text(encoding="utf-8")) if stp.exists() else {}
        d.h(3, "H4: do models read negative probability words higher than people do?")
        d.p("Gap = model reading minus the human median for that word (percentage points); each word is summarised "
            "by the median gap of its answers. H4a: the mean word gap over "
            f"the negative words exceeds {st4.get('sesoi_points', 10):g} points (one-sided exact sign-flip test "
            "over words, Holm across models). H4b: the gap is larger as a persona than when answering neutrally "
            "at the same temperature (paired by word). " + st4.get("note", ""))
        d.table(h4t)
        h4w = _load(run_dir, "s1_H4_word_gaps")
        if h4w is not None and len(h4w):
            d.table(h4w, max_rows=80, caption="H4 per word and answer mode (unseen answers only)")
    ai = _load(run_dir, "s1_ai_vs_human")
    if ai is not None and len(ai):
        d.h(3, "Human vs AI readings (exploratory)")
        d.p("Each model's default reading of each word: its percentile in the human distribution, and the share "
            "of people who would mismatch with the model (vs the human-human pair mismatch rate).")
        agg = ai.groupby(["model_id", "domain"]).agg(mean_abs_gap=("abs_gap_to_human_median", "mean"),
                                                     human_ai_mismatch=("human_ai_mismatch_rate", "mean"),
                                                     human_human_mismatch=("human_human_mismatch_rate", "mean"),
                                                     words=("word", "count")).reset_index()
        d.table(agg)
    disp = _load(run_dir, "s1_llm_vs_human_dispersion")
    if disp is not None and len(disp):
        d.h(3, "Are simulated personas as diverse as real people? (exploratory)")
        d.table(disp.groupby(["model_id", "domain"]).agg(median_sd_ratio=("sd_ratio", "median"),
                                                         llm_mismatch=("llm_mismatch_rate", "mean"),
                                                         human_mismatch=("human_mismatch_rate", "mean")).reset_index())
        d.fig(F.dispersion(disp, figdir / "s1_dispersion.png"), "SD ratio < 1 means personas are too uniform.")
    expl = _load(run_dir, "s1_exploratory_words")
    if expl is not None and len(expl):
        d.h(3, "Exploratory words (LLM personas only: no human benchmark exists)")
        d.table(expl[["model_id", "word", "context", "unit", "median_value", "q25_value", "q75_value",
                      "mismatch_rate"]], max_rows=80)

    # ---------------- Study 2
    s2 = _load(run_dir, "s2_predictor_summary")
    if s2 is not None:
        d.h(2, "Study 2: predict the gap")
        d.p("Each simulated person is one real respondent. Predictors saw some of the person's words with the "
            "values they meant and predicted the held-out words. Error is in units of the word's human SD.")
        d.table(s2)
        d.fig(F.predictor_errors(s2, figdir / "s2_predictor_errors.png"), "Prediction error by predictor.")
        t2 = _load(run_dir, "s2_hypothesis_tests")
        if t2 is not None and len(t2):
            d.h(3, "H2 tests (unit = profile; sign-flip permutation; Holm within hypothesis)")
            d.table(t2)
        g2 = _load(run_dir, "s2_gap_prediction_summary")
        if g2 is not None and len(g2):
            d.h(3, "Predicting the pair gap")
            d.p("Does the predicted gap between two people track their true gap? AUC for detecting a mismatch "
                "(0.5 = chance; population mean always predicts no gap, so its AUC is uninformative).")
            d.table(g2)

    # ---------------- Study 3
    s3 = _load(run_dir, "s3_contrasts")
    if s3 is not None:
        d.h(2, "Study 3: fix the gap")
        d.p("Paired design: every trial is played in every arm. Contrast = treatment minus control on the "
            "listener's error (negative = treatment helps). CI: bootstrap over speaker profiles. p: sign-flip "
            "permutation over trials. The primary contrast is tested alone; secondary contrasts are Holm-corrected.")
        prim = s3[(s3["outcome"] == "abs_err_std")]
        d.table(prim, max_rows=60)
        d.p("mde_dz_80pct_power = the smallest effect this test could detect with 80% power at this sample size. "
            "Read every non-significant contrast against it. Scope 'pooled' = models that passed the gate and did not "
            "collapse (primary); 'pooled_all_models' = every model (sensitivity).")
        if status:
            d.p(f"H3 VERDICT: {status['verdict']}")
        _worked_example(d, run_dir, cfg)
        sm = _load(run_dir, "s3_arm_summary")
        if sm is not None:
            d.table(sm, max_rows=60, caption="Per model, domain and arm")
        tr = _load(run_dir, "s3_trials_scored")
        if tr is not None and len(tr):
            d.fig(F.arm_errors(tr, cfg.raw["study3"]["arms"], figdir / "s3_arm_errors.png"),
                  "Listener error by arm and model.")
        mc = _load(run_dir, "s3_monte_carlo_bounds")
        if mc is not None and len(mc):
            d.h(3, "Theoretical bounds (no LLM)")
            d.p("If the listener simply used their own reading (no_help), adopted the translator's number, or guessed "
                "at random on the scale (chance_uniform_guess = chance level).")
            d.table(mc.groupby(["domain", "arm"])["abs_err_x"].agg(["mean", "median", "count"]).reset_index())
        pl = _load(run_dir, "s3_planning_summary")
        if pl is not None and len(pl):
            d.h(3, "Planning task (exploratory)")
            d.table(pl)
        pw = _load(run_dir, "s3_power_table")
        if pw is not None:
            d.h(3, "Power (trials per model needed)")
            d.table(pw)

    # ---------------- provenance
    d.h(2, "Provenance and integrity")
    if digests:
        d.table(pd.DataFrame(digests).drop(columns=[c for c in ("details",) if c in pd.DataFrame(digests)]),
                caption="Model identities (Ollama digests pin exact weights)")
    calls = summ.get("notes", {}).get("llm_calls")
    if calls is not None:
        d.p(f"LLM calls: {calls} (of which answered from cache: {summ['notes'].get('llm_cached')}). Every call is in "
            f"llm/calls.jsonl with request and response SHA-256.")
    if dev:
        d.h(3, "Deviations and warnings")
        d.table(pd.DataFrame(dev))
    else:
        d.p("No deviations recorded.")

    md = d.markdown(run_dir)
    md_path = run_dir / f"report{suffix}.md"
    md_path.write_text(md, encoding="utf-8")
    html_path = run_dir / f"report{suffix}.html"
    html_path.write_text(d.html(cfg.raw["study"]["title"], stamp), encoding="utf-8")
    return md_path, html_path
