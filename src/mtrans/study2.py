# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Study 2: predict the gap.

Each simulated person carries ONE REAL human's ratings (their private
dictionary). The predictor sees a short history: messages in which the person
used some words, each followed by the value they actually meant. It must
predict what the person means by words it has NOT seen them use, and from
that, the size of the mismatch with a partner.

Predictors: open LLMs (with and without the history), and three statistical
baselines (population mean, shrunk person map, k-nearest neighbours).
Ground truth is always the real human number.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from . import stats as S
from .data import inverse_transform, transform, wide_profiles
from .llm.ask import ask_json, run_parallel
from .prompts import render

TOPICS = {
    "probability": ["the client signs the contract this week", "the shipment arrives on time",
                    "the server migration finishes without problems", "the budget gets approved",
                    "it rains during the team picnic", "the new hire accepts the offer",
                    "the bug is fixed before the release", "the meeting gets moved",
                    "the supplier lowers the price", "the demo works on the first try"],
    "quantity": ["people who will come to the workshop", "bugs left in the release", "customer complaints this week",
                 "boxes we need to order", "slides in the presentation", "emails still to answer",
                 "chairs needed for the event", "tasks left on the board", "pages in the report",
                 "meetings on my calendar tomorrow"],
}


# ---------------------------------------------------------------- setup
def build_profiles(cfg, human: pd.DataFrame) -> list[dict[str, Any]]:
    """Pick profiles and, for each, the observed (evidence) words and held-out target words."""
    b = cfg.budget
    n_req = b["s2_profiles"]
    k_obs = cfg.raw["study2"]["observed_words_per_profile"]
    profiles = []
    for dom in ("probability", "quantity"):
        g = human[human["domain"] == dom]
        W = wide_profiles(g)
        ids = sorted(W.index)
        rng = S.rng_for(cfg.seed, "s2_profiles", dom)
        if n_req != "all" and int(n_req) < len(ids):
            ids = sorted(rng.choice(ids, int(n_req), replace=False).tolist())
        for rid in ids:
            row = W.loc[rid].dropna()
            words = sorted(row.index)
            k = min(int(k_obs[dom]), len(words) - 2)
            if k < 3:
                continue
            prng = S.rng_for(cfg.seed, "s2_split", rid)
            obs = sorted(prng.choice(words, k, replace=False).tolist())
            targets = [w for w in words if w not in obs]
            profiles.append({"profile_id": rid, "domain": dom, "observed": {w: float(row[w]) for w in obs},
                             "targets": {w: float(row[w]) for w in targets}})
    return profiles


def _unit(cfg, dom: str) -> str:
    return cfg.domain(dom)["unit"]


def template_message(word: str, topic: str, dom: str) -> str:
    if dom == "probability":
        return f'About whether {topic}: "{word}".'
    return f'About the number of {topic}: "{word}".'


def build_histories(cfg, run, client, profiles: list[dict[str, Any]]) -> None:
    style = cfg.raw["study2"]["history_style"]
    gen_model = cfg.model(cfg.raw["study2"]["generator_model"])
    jobs = []
    for p in profiles:
        rng = S.rng_for(cfg.seed, "s2_topics", p["profile_id"])
        topics = rng.permutation(TOPICS[p["domain"]]).tolist()
        for k, (w, v) in enumerate(p["observed"].items()):
            jobs.append({"profile": p, "word": w, "value": v, "topic": topics[k % len(topics)]})

    def do(job):
        p, w, topic = job["profile"], job["word"], job["topic"]
        if style == "template":
            return {"text": template_message(w, topic, p["domain"]), "source": "template"}
        about = f"whether {topic}" if p["domain"] == "probability" else f"the number of {topic}"
        for attempt in range(2):
            msgs = render("history_message", topic=about, word=w)
            r = client.chat(gen_model, msgs, temperature=cfg.raw["generation"]["persona_temperature"],
                            task="generate_history", meta={"word": w, "topic": topic, "domain": p["domain"]},
                            sample_index=attempt)
            text = r.text.strip().strip('"')
            if w.lower() in text.lower() and len(text) < 600:
                return {"text": text, "source": f"llm_attempt{attempt}", "request_sha256": r.request_sha256}
        return {"text": template_message(w, topic, p["domain"]), "source": "template_fallback"}

    results = run_parallel(do, jobs, cfg.raw["generation"].get("concurrency", 1), run.log, "S2 histories")
    for p in profiles:
        p["history"] = []
    for job, res in zip(jobs, results):
        job["profile"]["history"].append({"word": job["word"], "value": job["value"], **res})


def history_text(cfg, p: dict[str, Any], values: dict[str, float] | None = None) -> str:
    """values overrides the revealed numbers (used by the shuffled-history control)."""
    unit = _unit(cfg, p["domain"])
    lines = []
    for k, h in enumerate(p["history"], 1):
        v = values.get(h["word"], h["value"]) if values else h["value"]
        lines.append(f'Message {k}: "{h["text"]}"\n  -> What they meant by "{h["word"]}": {v:g} ({unit})')
    return "\n".join(lines)


def assign_donors(cfg, human: pd.DataFrame, profiles: list[dict[str, Any]]) -> None:
    """Shuffled-history control: each profile gets a donor (another real person, same
    domain). The control shows the SAME messages and words, but with the donor's
    numbers. If the LLM does better with the true history than with the donor's,
    it is using person-specific information, not just generic knowledge."""
    for dom in ("probability", "quantity"):
        W = wide_profiles(human[human["domain"] == dom])
        ps = [p for p in profiles if p["domain"] == dom]
        rng = S.rng_for(cfg.seed, "s2_donors", dom)
        for p in ps:
            cand = [i for i in W.index if i != p["profile_id"]]
            for _ in range(50):
                donor = cand[int(rng.integers(len(cand)))]
                vals = W.loc[donor]
                if all(not pd.isna(vals.get(w)) for w in p["observed"]):
                    break
            p["donor_id"] = donor
            p["donor_values"] = {w: float(vals[w]) if not pd.isna(vals.get(w)) else p["observed"][w]
                                 for w in p["observed"]}


def targets_text(cfg, p: dict[str, Any]) -> str:
    unit = _unit(cfg, p["domain"])
    return "\n".join(f'- "{w}" ({unit})' for w in p["targets"])


# ---------------------------------------------------------------- predictors
def _baseline_for(cfg, p: dict[str, Any], X: pd.DataFrame, exclude: set[str]) -> dict[str, dict[str, float]]:
    """Baseline predictions (transformed scale) for one profile's targets, with the
    population built from everyone except `exclude` (always includes the profile)."""
    k_nn = int(cfg.raw["study2"]["knn_k"])
    tf = cfg.domain(p["domain"])["scale"]["transform"]
    others = X.drop(index=[i for i in exclude if i in X.index])
    mu = others.mean(axis=0, skipna=True)
    obs_w = list(p["observed"])
    obs_x = transform([p["observed"][w] for w in obs_w], tf)
    a, b = S.shrunk_person_map(mu[obs_w].to_numpy(), obs_x)
    O = others[obs_w].to_numpy()
    with np.errstate(all="ignore"):
        d = np.sqrt(np.nanmean((O - obs_x) ** 2, axis=1))
    order = np.argsort(d)
    out: dict[str, dict[str, float]] = {}
    for w in p["targets"]:
        nn_vals = others[w].to_numpy()[order]
        nn_vals = nn_vals[~np.isnan(nn_vals)][:k_nn]
        out[w] = {"population_mean": float(mu[w]), "person_offset": float(a + b * mu[w]),
                  "knn": float(np.mean(nn_vals)) if len(nn_vals) else float(mu[w])}
    return out


def _transformed_matrix(cfg, human: pd.DataFrame, dom: str) -> pd.DataFrame:
    tf = cfg.domain(dom)["scale"]["transform"]
    W = wide_profiles(human[human["domain"] == dom])
    return pd.DataFrame(transform(W.to_numpy(), tf), index=W.index, columns=W.columns)


def baseline_predictions(cfg, human: pd.DataFrame, profiles: list[dict[str, Any]]) -> pd.DataFrame:
    """Population mean, shrunk person map, kNN. Population statistics always
    exclude the target profile (leave-one-out)."""
    rows = []
    for dom in ("probability", "quantity"):
        tf = cfg.domain(dom)["scale"]["transform"]
        X = _transformed_matrix(cfg, human, dom)
        for p in [q for q in profiles if q["domain"] == dom]:
            for w, preds in _baseline_for(cfg, p, X, {p["profile_id"]}).items():
                for name, px in preds.items():
                    rows.append({"profile_id": p["profile_id"], "domain": dom, "word": w, "predictor": name,
                                 "kind": "baseline", "pred_x": px,
                                 "pred_value": float(inverse_transform([px], tf)[0])})
    return pd.DataFrame(rows)


def llm_predictions(cfg, run, client, profiles: list[dict[str, Any]]) -> pd.DataFrame:
    s2 = cfg.raw["study2"]
    conditions = ["history"] + (["no_history"] if s2.get("include_no_history_control") else []) \
        + (["shuffled_history"] if s2.get("include_shuffled_history_control") else [])
    gen_family = cfg.model(s2["generator_model"])["family"]
    jobs = []
    for mid in s2["predictor_models"]:
        m = cfg.model(mid)
        if m["family"] == gen_family:
            run.deviation("predictor_same_family", f"{mid} shares family with the generator; kept but flagged")
        for p in profiles:
            for cond in conditions:
                jobs.append({"model": m, "profile": p, "cond": cond})

    def do(job):
        p, cond = job["profile"], job["cond"]
        if cond == "history":
            hist = history_text(cfg, p)
        elif cond == "shuffled_history":
            hist = history_text(cfg, p, p.get("donor_values"))
        else:
            hist = "(No past messages are available for this person.)"
        msgs = render("predict_profile", history=hist, targets=targets_text(cfg, p))
        domains = {w: p["domain"] for w in list(p["targets"]) + list(p["observed"])}
        r = ask_json(client, job["model"], msgs, task="predict_profile",
                     meta={"profile_id": p["profile_id"], "condition": cond, "targets": list(p["targets"]),
                           "observed": p["observed"] if cond == "history" else
                           (p.get("donor_values", {}) if cond == "shuffled_history" else {}), "domains": domains},
                     validate=lambda o: isinstance(o, dict) and isinstance(o.get("predictions"), dict))
        preds = (r["obj"] or {}).get("predictions", {}) if r["obj"] else {}
        norm = {str(k).strip().strip('"').lower(): v for k, v in preds.items()}
        out = []
        tf = cfg.domain(p["domain"])["scale"]["transform"]
        for w in p["targets"]:
            from .parse import to_float
            v = to_float(norm.get(w.lower()))
            out.append({"profile_id": p["profile_id"], "domain": p["domain"], "word": w,
                        "predictor": f"llm:{job['model']['id']}:{cond}", "kind": "llm",
                        "pred_value": v, "pred_x": float(transform([v], tf)[0]) if v is not None else np.nan,
                        "parse": r["parse"] if v is not None else "missing", "request_sha256": r["request_sha256"]})
        return {"rows": out}

    res = run_parallel(do, jobs, cfg.raw["generation"].get("concurrency", 1), run.log, "S2 predictions")
    return pd.DataFrame([row for r in res for row in r["rows"]])


# ---------------------------------------------------------------- evaluation
def minimum_spread_sd(cfg, human: pd.DataFrame) -> dict[str, float]:
    """Human SD of each word (transformed scale), used to standardise errors.
    Decision 27 (2026-11-20, found on the 20% explore part): if everyone gave the same answer the SD is 0
    and the error would be infinite, so each word's SD is at least the smallest non-zero word SD in its domain."""
    raw: dict[tuple[str, str], float] = {}
    for (dom, w), g in human.groupby(["domain", "word"]):
        x = transform(g["value"].to_numpy(), cfg.domain(dom)["scale"]["transform"])
        raw[(dom, w)] = float(np.std(x, ddof=1)) if len(x) > 1 else float("nan")
    sd = {}
    for dom in {d for d, _ in raw}:
        pos = [v for (d, _), v in raw.items() if d == dom and np.isfinite(v) and v > 0]
        floor = min(pos) if pos else float("nan")
        for (d, w), v in raw.items():
            if d == dom:
                sd[w] = v if (np.isfinite(v) and v >= floor) else floor
    return sd


def score(cfg, human: pd.DataFrame, profiles, preds: pd.DataFrame) -> pd.DataFrame:
    truth = []
    for p in profiles:
        tf = cfg.domain(p["domain"])["scale"]["transform"]
        for w, v in p["targets"].items():
            truth.append({"profile_id": p["profile_id"], "word": w, "true_value": v,
                          "true_x": float(transform([v], tf)[0])})
    truth = pd.DataFrame(truth)
    sd = minimum_spread_sd(cfg, human)
    df = preds.merge(truth, on=["profile_id", "word"], how="left")
    df["abs_err_x"] = (df["pred_x"] - df["true_x"]).abs()
    df["abs_err_std"] = df["abs_err_x"] / df["word"].map(sd)
    return df


def summarize_predictors(cfg, scored: pd.DataFrame, n_boot: int) -> pd.DataFrame:
    rows = []
    for (dom, pred), g in scored.groupby(["domain", "predictor"]):
        per_profile = g.groupby("profile_id")["abs_err_std"].mean()
        rng = S.rng_for(cfg.seed, "s2_summary", dom, pred)
        est, lo, hi = S.summarize_with_ci(per_profile.to_numpy(), np.mean, n_boot, rng)
        rows.append({"domain": dom, "predictor": pred, "n_profiles": int(per_profile.notna().sum()),
                     "missing_rate": float(g["pred_x"].isna().mean()),
                     "mae_std": est, "mae_std_ci_lo": lo, "mae_std_ci_hi": hi,
                     "mae_raw_scale": float(g["abs_err_x"].mean())})
    return pd.DataFrame(rows).sort_values(["domain", "mae_std"])


def hypothesis_tests(cfg, scored: pd.DataFrame) -> pd.DataFrame:
    """H2a: each LLM (with history) beats the population mean (one-sided).
    H2b: each LLM (with history) vs the shrunk person map (two-sided + TOST).
    H2c: each LLM uses the evidence: with-history beats no-history (one-sided).
    H2d: each LLM uses PERSON-SPECIFIC evidence: true history beats a history with
         another person's numbers (one-sided).
    Unit of analysis: the profile (mean standardized error across its held-out words)."""
    n_perm = int(cfg.budget["permutations"])
    s2 = cfg.raw["study2"]
    rows = []
    for dom in sorted(scored["domain"].unique()):
        g = scored[scored["domain"] == dom]
        per = g.pivot_table(index="profile_id", columns="predictor", values="abs_err_std", aggfunc="mean")
        for mid in s2["predictor_models"]:
            llm = f"llm:{mid}:history"
            if llm not in per:
                continue
            tests = [("H2a", "population_mean", "less"), ("H2b", "person_offset", "two-sided")]
            if f"llm:{mid}:no_history" in per:
                tests.append(("H2c", f"llm:{mid}:no_history", "less"))
            if f"llm:{mid}:shuffled_history" in per:
                tests.append(("H2d", f"llm:{mid}:shuffled_history", "less"))
            for hyp, comp, alt in tests:
                if comp not in per:
                    continue
                d = (per[llm] - per[comp]).to_numpy()
                d = d[~np.isnan(d)]
                rng = S.rng_for(cfg.seed, "s2_test", dom, mid, hyp)
                row = {"domain": dom, "hypothesis": hyp, "model": mid, "comparison": f"{llm} vs {comp}",
                       "n_profiles": len(d), "mean_diff_std_err": float(np.mean(d)) if len(d) else np.nan,
                       "dz": S.cohens_dz(d), "alternative": alt,
                       "mde_dz_80pct_power": S.mde_dz(len(d), 0.05, 0.80, alt),
                       "p": S.sign_flip_test(d, n_perm, rng, alt) if len(d) else np.nan}
                if hyp == "H2b":
                    row["tost_p"] = S.tost_paired(d, float(s2.get("h2b_equivalence_bound_dz", 0.2)))
                rows.append(row)
    out = pd.DataFrame(rows)
    if len(out):
        out["p_holm"] = np.nan
        for hyp in out["hypothesis"].unique():
            m = out["hypothesis"] == hyp
            out.loc[m, "p_holm"] = S.holm(out.loc[m, "p"].fillna(1.0).tolist())
    return out


def gap_prediction(cfg, profiles, scored: pd.DataFrame, human: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pairs of profiles (same domain): predicted vs true gap on words held out for BOTH.
    Baselines are recomputed leaving BOTH members out of the population: with a
    leave-one-out mean, the two members' population means would differ by
    (x_a - x_b)/(n-1), which leaks the true gap into the prediction."""
    n_pairs = int(cfg.budget["s2_pairs"])
    rows = []
    by_dom: dict[str, list] = {}
    for p in profiles:
        by_dom.setdefault(p["domain"], []).append(p)
    piv = scored.pivot_table(index=["profile_id", "word"], columns="predictor", values="pred_x", aggfunc="first")
    truth = scored.drop_duplicates(["profile_id", "word"]).set_index(["profile_id", "word"])["true_x"]
    baseline_names = ("population_mean", "person_offset", "knn")
    for dom, ps in by_dom.items():
        X = _transformed_matrix(cfg, human, dom)
        thr = float(cfg.raw["study1"]["mismatch_threshold"][dom])
        rng = S.rng_for(cfg.seed, "s2_pairs", dom)
        all_pairs = [(i, j) for i in range(len(ps)) for j in range(i + 1, len(ps))]
        if not all_pairs:
            continue
        pick = rng.choice(len(all_pairs), min(n_pairs, len(all_pairs)), replace=False)
        for k in sorted(pick):
            a, b = ps[all_pairs[k][0]], ps[all_pairs[k][1]]
            common = sorted(set(a["targets"]) & set(b["targets"]))
            excl = {a["profile_id"], b["profile_id"]}
            ba, bb = _baseline_for(cfg, a, X, excl), _baseline_for(cfg, b, X, excl)
            for w in common:
                ka, kb = (a["profile_id"], w), (b["profile_id"], w)
                tg = abs(truth[ka] - truth[kb])
                row = {"domain": dom, "pair": f"{a['profile_id']}|{b['profile_id']}", "word": w,
                       "true_gap": tg, "true_mismatch": tg >= thr}
                for pred in piv.columns:
                    if pred in baseline_names:
                        pa, pb = ba[w][pred], bb[w][pred]
                    else:
                        pa, pb = piv.loc[ka, pred], piv.loc[kb, pred]
                    row[f"pred_gap::{pred}"] = abs(pa - pb) if not (np.isnan(pa) or np.isnan(pb)) else np.nan
                rows.append(row)
    pairs = pd.DataFrame(rows)
    summ = []
    if len(pairs):
        for dom, g in pairs.groupby("domain"):
            for c in [c for c in pairs.columns if c.startswith("pred_gap::")]:
                pred = c.split("::", 1)[1]
                summ.append({"domain": dom, "predictor": pred, "n_pair_words": int(g[c].notna().sum()),
                             "spearman_gap": S.spearman(g[c], g["true_gap"]),
                             "auc_mismatch": S.auc(g[c], g["true_mismatch"]),
                             "base_rate_mismatch": float(g["true_mismatch"].mean())})
    return pairs, pd.DataFrame(summ)


def generic_lexicons(cfg, human: pd.DataFrame, profiles) -> dict[str, dict[str, float]]:
    """A dictionary, not a person: the median human reading of each word, computed
    without the speaker (leave-one-out). Same for everyone, so it carries no
    personal information."""
    out = {}
    for p in profiles:
        h = human[(human["domain"] == p["domain"]) & (human["respondent_id"] != p["profile_id"])]
        out[p["profile_id"]] = h.groupby("word")["value"].median().astype(float).to_dict()
    return out


def placebo_lexicons(cfg, human: pd.DataFrame, profiles) -> dict[str, dict[str, float]]:
    """Wrong-person translator: another random real person's true meanings."""
    out = {}
    for dom in ("probability", "quantity"):
        W = wide_profiles(human[human["domain"] == dom])
        rng = S.rng_for(cfg.seed, "s3_placebo", dom)
        for p in [q for q in profiles if q["domain"] == dom]:
            cand = [i for i in W.index if i != p["profile_id"]]
            other = cand[int(rng.integers(len(cand)))]
            out[p["profile_id"]] = {w: float(v) for w, v in W.loc[other].dropna().items()}
    return out


def predicted_lexicons(cfg, profiles, scored: pd.DataFrame, source: str,
                       human: pd.DataFrame | None = None) -> dict[str, dict[str, float]]:
    """What the translator believes each person means by each word: observed values
    where it has evidence, predictions elsewhere. Used by the Study 3 mediator.
    Special sources: population_median (generic dictionary), placebo_other_person."""
    if source == "population_median":
        return generic_lexicons(cfg, human, profiles)
    if source == "placebo_other_person":
        return placebo_lexicons(cfg, human, profiles)
    if source.startswith("llm:") and not source.endswith((":history", ":no_history")):
        source = source + ":history"
    sub = scored[scored["predictor"] == source]
    fallback = scored[scored["predictor"] == "person_offset"]
    out: dict[str, dict[str, float]] = {}
    for p in profiles:
        lex = dict(p["observed"])
        for w in p["targets"]:
            v = sub[(sub["profile_id"] == p["profile_id"]) & (sub["word"] == w)]["pred_value"]
            if len(v) == 0 or pd.isna(v.iloc[0]):
                v = fallback[(fallback["profile_id"] == p["profile_id"]) & (fallback["word"] == w)]["pred_value"]
            if len(v):
                lex[w] = float(v.iloc[0])
        out[p["profile_id"]] = lex
    return out


# ---------------------------------------------------------------- driver
def run_study2(cfg, run, client, human: pd.DataFrame, evidence_failed: list[str] | None = None) -> dict[str, Any]:
    profiles = build_profiles(cfg, human)
    run.log.info("Study 2: %d profiles", len(profiles))
    build_histories(cfg, run, client, profiles)
    assign_donors(cfg, human, profiles)
    run.write_json(run.path("results", "s2_profiles_and_histories.json"), profiles)
    base = baseline_predictions(cfg, human, profiles)
    llm = llm_predictions(cfg, run, client, profiles)
    preds = pd.concat([base, llm], ignore_index=True)
    scored = score(cfg, human, profiles, preds)
    run.save_df(scored, "s2_predictions_scored")
    summary = summarize_predictors(cfg, scored, int(cfg.budget["bootstrap"]))
    tests = hypothesis_tests(cfg, scored)
    if len(tests):
        # known-answer gate label (v0.2.0): a predictor that cannot copy a stated meaning is uninformative
        tests["gate_evidence_passed"] = ~tests["model"].isin(evidence_failed or [])
    pairs, gap_summary = gap_prediction(cfg, profiles, scored, human)
    from . import quality as Q
    # no_history predictions are identical across people by design (same prompt), so they are not judged
    llm_rows = scored[(scored["kind"] == "llm") & ~scored["predictor"].str.endswith(":no_history")].copy()
    if len(llm_rows):
        llm_rows["model_condition"] = llm_rows["predictor"]
        coll = Q.collapse_across_items(cfg, llm_rows, "pred_value", "model_condition", "word",
                                       "s2_predictions_across_people")
        run.save_df(coll, "s2_collapse_check")
        for _, r in coll[coll["collapsed"]].iterrows() if len(coll) else []:
            run.deviation("answer_collapse", f"Study 2 {r['model_condition']}: the same prediction for > "
                          f"{r['limit']:.0%} of people on {r['share_items_collapsed']:.0%} of words")
    run.save_df(summary, "s2_predictor_summary")
    run.save_df(tests, "s2_hypothesis_tests")
    run.save_df(pairs, "s2_pair_gaps")
    run.save_df(gap_summary, "s2_gap_prediction_summary")
    hist_sources = pd.Series([h["source"] for p in profiles for h in p["history"]]).value_counts().to_dict()
    llm_missing = float(llm["pred_x"].isna().mean()) if len(llm) else np.nan
    return {"profiles": profiles, "scored": scored, "summary": summary, "tests": tests,
            "gap_summary": gap_summary, "history_sources": hist_sources, "llm_missing_rate": llm_missing}
