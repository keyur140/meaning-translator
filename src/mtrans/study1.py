# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Study 1: measure the gap.

Part A (confirmatory, real humans): every unique pair of respondents within a
public dataset is a "pseudo-pair". For each word we compute how far apart the
two people's meanings are, and how often the gap exceeds the pre-registered
mismatch threshold.

Part B (LLM populations): open models answer the same items (i) as themselves
and (ii) as sampled personas. We measure the human-vs-AI gap and whether a
simulated population is as diverse as real people.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from . import stats as S
from .data import transform, wide_profiles
from .llm.ask import ask_value, run_parallel
from .prompts import render


# ====================================================================== Part A
def _threshold(cfg, domain: str) -> float:
    return float(cfg.raw["study1"]["mismatch_threshold"][domain])


def word_gap_table(cfg, df: pd.DataFrame, n_boot: int, seed_key: str) -> pd.DataFrame:
    rows = []
    for (ds, word), g in df.groupby(["dataset", "word"], sort=True):
        dom = g["domain"].iloc[0]
        tf = cfg.domain(dom)["scale"]["transform"]
        x = transform(g["value"].to_numpy(), tf)
        thr = _threshold(cfg, dom)
        st = S.pair_stats(x, thr)
        rng = S.rng_for(cfg.seed, "s1_word", seed_key, ds, word)
        mr = S.bootstrap_pair_stat(x, thr, "mismatch_rate", n_boot, rng)
        mg = S.bootstrap_pair_stat(x, thr, "median_gap", n_boot, rng)
        rows.append({
            "dataset": ds, "word": word, "domain": dom, "transform": tf, "threshold": thr,
            "median_value": float(np.median(g["value"])),
            "q25_value": float(np.percentile(g["value"], 25)),
            "q75_value": float(np.percentile(g["value"], 75)),
            **st,
            "mismatch_rate_ci_lo": S.percentile_ci(mr)[0], "mismatch_rate_ci_hi": S.percentile_ci(mr)[1],
            "median_gap_ci_lo": S.percentile_ci(mg)[0], "median_gap_ci_hi": S.percentile_ci(mg)[1],
            "median_gap_raw_units": _gap_in_raw_units(st["median_gap"], tf),
        })
    return pd.DataFrame(rows)


def _gap_in_raw_units(gap: float, tf: str) -> str:
    if np.isnan(gap):
        return ""
    if tf == "identity":
        return f"{gap:.1f} points"
    return f"factor {10 ** gap:.2f}"


def domain_h1(cfg, df: pd.DataFrame, n_boot: int, seed_key: str,
              thresholds: dict[str, float] | None = None) -> pd.DataFrame:
    """H1 per dataset x domain: the median (across words) pair-mismatch rate exceeds
    h1_null_mismatch_rate. Respondents are resampled as whole rows, so the
    dependence between a person's answers to different words is kept."""
    null = float(cfg.raw["study1"]["h1_null_mismatch_rate"])
    rows = []
    for (ds, dom), g in df.groupby(["dataset", "domain"], sort=True):
        tf = cfg.domain(dom)["scale"]["transform"]
        thr = float(thresholds[dom]) if thresholds and dom in thresholds else _threshold(cfg, dom)
        W = wide_profiles(g)
        X = transform(W.to_numpy(), tf)
        n = X.shape[0]

        def stat(idx):
            rates = []
            i, j = np.triu_indices(len(idx), k=1)
            keep = idx[i] != idx[j]
            for c in range(X.shape[1]):
                a, b = X[idx[i][keep], c], X[idx[j][keep], c]
                m = ~(np.isnan(a) | np.isnan(b))
                if m.sum():
                    rates.append(np.mean(np.abs(a[m] - b[m]) >= thr))
            return float(np.median(rates)) if rates else np.nan

        obs = stat(np.arange(n))
        rng = S.rng_for(cfg.seed, "s1_h1", seed_key, ds, dom, thr)
        boots = np.array([stat(rng.integers(0, n, n)) for _ in range(n_boot)])
        lo, hi = S.percentile_ci(boots)
        rows.append({"dataset": ds, "domain": dom, "n_respondents": n, "n_words": X.shape[1],
                     "threshold": thr, "median_mismatch_rate": obs, "ci_lo": lo, "ci_hi": hi,
                     "null": null, "p_one_sided": S.bootstrap_p_greater(boots, null),
                     "chance_mismatch_rate_random_answers": chance_mismatch_rate(cfg, dom, thr)})
    out = pd.DataFrame(rows)
    if len(out):
        out["p_holm"] = S.holm(out["p_one_sided"].tolist())
        out["supported"] = out["p_holm"] < 0.05
    return out


def chance_mismatch_rate(cfg, dom: str, thr: float, n: int = 20000) -> float:
    """Reference level (v0.2.0): the mismatch rate if people answered at random on
    the scale (probability: uniform 0-100 in steps of 5, as people answer; quantity:
    log-uniform 0.1-1000). Shows how much of a high mismatch rate a threshold
    produces by itself. Not a hypothesis test."""
    rng = S.rng_for(cfg.seed, "s1_chance", dom, thr)
    tf = cfg.domain(dom)["scale"]["transform"]
    if tf == "identity":
        a, b = rng.integers(0, 21, n) * 5.0, rng.integers(0, 21, n) * 5.0
    else:
        a, b = rng.uniform(-1, 3, n), rng.uniform(-1, 3, n)
    return float(np.mean(np.abs(a - b) >= thr - 1e-12))


def direction_check(cfg, llm: pd.DataFrame) -> pd.DataFrame:
    """Known-answer check for Study 1 (v0.2.0): a model's default reading of a word
    the lexicon marks as HIGH (polarity +1) must exceed its reading of a word marked
    LOW (polarity -1). Uses no human data. Pass = at least gate.pass_rate of pairs."""
    pol = {w.word: w.polarity for w in cfg.words}
    rate = float(cfg.raw.get("gate", {}).get("pass_rate", 0.9))
    neutral = llm[(llm["mode"] == "neutral") & (llm["repeat"] == 0) & (llm["context"] == "none") & llm["valid"]]
    rows = []
    for (mid, dom), g in neutral.groupby(["model_id", "domain"]):
        v = g.set_index("word")["value"].to_dict()
        hi = [w for w in v if pol.get(w) == 1]
        lo = [w for w in v if pol.get(w) == -1]
        pairs = [(a, b) for a in hi for b in lo]
        if not pairs:
            continue
        ok = float(np.mean([v[a] > v[b] for a, b in pairs]))
        rows.append({"model_id": mid, "domain": dom, "n_pairs": len(pairs), "share_correct_order": ok,
                     "pass_rate_required": rate, "passed": ok >= rate - 1e-12})
    return pd.DataFrame(rows)


def person_consistency(cfg, df: pd.DataFrame, n_boot: int, seed_key: str) -> pd.DataFrame:
    """Is a person's private dictionary systematic? Leave-one-word-out: predict a
    held-out word from (a) the population mean, (b) the person's own linear map
    of population means fitted on their other words. If (b) beats (a), private
    meanings are learnable, which is what Study 2 and the translator rely on."""
    rows = []
    for (ds, dom), g in df.groupby(["dataset", "domain"], sort=True):
        tf = cfg.domain(dom)["scale"]["transform"]
        W = wide_profiles(g)
        X = transform(W.to_numpy(), tf)
        n, k = X.shape
        err_pop = np.full((n, k), np.nan)
        err_person = np.full((n, k), np.nan)
        for p in range(n):
            others = np.delete(np.arange(n), p)
            mu = np.nanmean(X[others], axis=0)  # population means without this person
            for w in range(k):
                if np.isnan(X[p, w]):
                    continue
                train = [c for c in range(k) if c != w and not np.isnan(X[p, c])]
                err_pop[p, w] = abs(X[p, w] - mu[w])
                if len(train) >= 3:
                    a, b = S.shrunk_person_map(mu[train], X[p, train])
                    err_person[p, w] = abs(X[p, w] - (a + b * mu[w]))
        per_person = np.nanmean(err_pop - err_person, axis=1)
        rng = S.rng_for(cfg.seed, "s1_consistency", seed_key, ds, dom)
        est, lo, hi = S.summarize_with_ci(per_person, np.mean, n_boot, rng)
        rows.append({"dataset": ds, "domain": dom, "n_respondents": n,
                     "mae_population_mean": float(np.nanmean(err_pop)),
                     "mae_person_map": float(np.nanmean(err_person)),
                     "improvement": est, "improvement_ci_lo": lo, "improvement_ci_hi": hi,
                     "share_people_improved": float(np.nanmean(per_person > 0))})
    return pd.DataFrame(rows)


def replication(cfg, words: pd.DataFrame) -> pd.DataFrame:
    """Compare the two probability datasets word by word."""
    p = words[words["domain"] == "probability"]
    if p["dataset"].nunique() < 2:
        return pd.DataFrame()
    wide = p.pivot_table(index="word", columns="dataset", values=["median_value", "mismatch_rate", "median_gap"])
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    wide = wide.reset_index()
    return wide


def replication_summary(rep: pd.DataFrame) -> dict[str, Any]:
    if rep.empty:
        return {}
    ds = sorted({c.split("_")[-1] for c in rep.columns if c.startswith("median_value_")})
    a, b = ds[0], ds[1]
    return {
        "datasets": ds,
        "spearman_median_value": S.spearman(rep[f"median_value_{a}"], rep[f"median_value_{b}"]),
        "spearman_mismatch_rate": S.spearman(rep[f"mismatch_rate_{a}"], rep[f"mismatch_rate_{b}"]),
        "mean_abs_diff_median_value": float(np.mean(np.abs(rep[f"median_value_{a}"] - rep[f"median_value_{b}"]))),
    }


# ====================================================================== Part B
def sample_personas(cfg, n: int) -> list[dict[str, str]]:
    attrs = cfg.raw["study1"]["llm_population"]["persona_attributes"]
    rng = S.rng_for(cfg.seed, "personas")
    out = []
    for k in range(n):
        p = {a: str(rng.choice(v)) for a, v in attrs.items()}
        p["persona_id"] = f"P{k:03d}"
        out.append(p)
    return out


def llm_jobs(cfg) -> list[dict[str, Any]]:
    b = cfg.budget
    contexts = b["s1_contexts"]
    jobs = []
    personas = sample_personas(cfg, int(b["s1_personas_per_model"]))
    for m in cfg.models:
        for w in cfg.words:
            dom = cfg.domain(w.domain)
            word_contexts = contexts if dom["status"] == "exploratory" else ["none"]
            for ctx in word_contexts:
                for r in range(int(b["s1_neutral_repeats"])):
                    jobs.append({"model": m, "word": w.word, "domain": w.domain, "context": ctx,
                                 "mode": "neutral", "repeat": r, "persona": None})
                for p in personas:
                    jobs.append({"model": m, "word": w.word, "domain": w.domain, "context": ctx,
                                 "mode": "persona", "repeat": 0, "persona": p})
    return jobs


def run_llm_population(cfg, run, client) -> pd.DataFrame:
    jobs = llm_jobs(cfg)
    gen = cfg.raw["generation"]
    ctx_text = cfg.lexicon["contexts"]
    run.log.info("Study 1B: %d LLM survey questions", len(jobs))

    def do(job):
        dom = cfg.domain(job["domain"])
        question = dom["question"].format(word=job["word"])
        context = (ctx_text[job["context"]] + " ") if ctx_text.get(job["context"]) else ""
        if job["mode"] == "neutral":
            msgs = render("rate_word_neutral", context=context, question=question, unit=dom["unit"])
            temp = gen["temperature"] if job["repeat"] == 0 else gen["persona_temperature"]
        else:
            p = job["persona"]
            msgs = render("rate_word_persona", context=context, question=question, unit=dom["unit"], **{
                k: p[k] for k in ("age", "gender", "english", "occupation", "education")})
            temp = gen["persona_temperature"]
        meta = {"word": job["word"], "domain": job["domain"], "context": job["context"], "mode": job["mode"],
                "persona": job["persona"]["persona_id"] if job["persona"] else None}
        r = ask_value(client, job["model"], msgs, task="rate_word", meta=meta, temperature=temp,
                      sample_index=job["repeat"])
        return {"model_id": job["model"]["id"], "family": job["model"]["family"], "word": job["word"],
                "domain": job["domain"], "context": job["context"], "mode": job["mode"], "repeat": job["repeat"],
                "persona_id": meta["persona"], **({k: job["persona"][k] for k in
                                                   ("age", "gender", "english", "occupation", "education")}
                                                  if job["persona"] else {}),
                "value": r["value"], "parse": r["parse"], "request_sha256": r["request_sha256"],
                "response_sha256": r["response_sha256"]}

    rows = run_parallel(do, jobs, gen.get("concurrency", 1), run.log, "S1 LLM survey")
    out = pd.DataFrame(rows)
    # out-of-scale answers are recorded but set to missing for analysis (same rule as humans)
    out["valid"] = out["value"].notna()
    for dom in out["domain"].unique():
        sc = cfg.domain(dom)["scale"]
        m = (out["domain"] == dom) & ((out["value"] < sc["min"]) | (out["value"] > sc["max"]))
        out.loc[m, "valid"] = False
    return out


def ai_vs_human(cfg, llm: pd.DataFrame, human: pd.DataFrame) -> pd.DataFrame:
    """For each model's default answer (neutral, repeat 0, no context): where does it fall
    in the human distribution, and what share of people would mismatch with it?"""
    neutral = llm[(llm["mode"] == "neutral") & (llm["repeat"] == 0) & (llm["context"] == "none") & llm["valid"]]
    rows = []
    for (mid, word), g in neutral.groupby(["model_id", "word"]):
        h = human[human["word"] == word]
        if h.empty:
            continue
        dom = g["domain"].iloc[0]
        tf = cfg.domain(dom)["scale"]["transform"]
        thr = _threshold(cfg, dom)
        v = float(g["value"].iloc[0])
        hx = transform(h["value"].to_numpy(), tf)
        vx = float(transform([v], tf)[0])
        gaps = np.abs(hx - vx)
        rows.append({"model_id": mid, "word": word, "domain": dom, "model_value": v,
                     "human_median": float(np.median(h["value"])),
                     "human_percentile_of_model": float(np.mean(hx < vx) * 100 + np.mean(hx == vx) * 50),
                     "abs_gap_to_human_median": float(abs(vx - np.median(hx))),
                     "human_ai_mismatch_rate": float(np.mean(gaps >= thr)),
                     "human_human_mismatch_rate": S.pair_stats(hx, thr)["mismatch_rate"]})
    return pd.DataFrame(rows)


def dispersion_comparison(cfg, llm: pd.DataFrame, human: pd.DataFrame, n_boot: int) -> pd.DataFrame:
    """Is a persona-simulated population as diverse as real people? Ratio of
    pair-mismatch rates (LLM personas / humans) per word, then the median ratio."""
    pers = llm[(llm["mode"] == "persona") & (llm["context"] == "none") & llm["valid"]]
    rows = []
    for (mid, word), g in pers.groupby(["model_id", "word"]):
        h = human[human["word"] == word]
        if h.empty or len(g) < 3:
            continue
        dom = g["domain"].iloc[0]
        tf = cfg.domain(dom)["scale"]["transform"]
        thr = _threshold(cfg, dom)
        lx = transform(g["value"].to_numpy(), tf)
        hx = transform(h["value"].to_numpy(), tf)
        rows.append({"model_id": mid, "word": word, "domain": dom,
                     "llm_sd": float(np.std(lx, ddof=1)), "human_sd": float(np.std(hx, ddof=1)),
                     "llm_mismatch_rate": S.pair_stats(lx, thr)["mismatch_rate"],
                     "human_mismatch_rate": S.pair_stats(hx, thr)["mismatch_rate"],
                     "llm_median": float(np.median(g["value"])), "human_median": float(np.median(h["value"]))})
    out = pd.DataFrame(rows)
    if len(out):
        out["sd_ratio"] = out["llm_sd"] / out["human_sd"]
    return out


def exploratory_words(cfg, llm: pd.DataFrame) -> pd.DataFrame:
    expl = [w.word for w in cfg.words if cfg.domain(w.domain)["status"] == "exploratory"]
    pers = llm[(llm["mode"] == "persona") & llm["word"].isin(expl) & llm["valid"]]
    rows = []
    for (mid, word, ctx), g in pers.groupby(["model_id", "word", "context"]):
        dom = g["domain"].iloc[0]
        tf = cfg.domain(dom)["scale"]["transform"]
        thr = _threshold(cfg, dom)
        x = transform(g["value"].to_numpy(), tf)
        st = S.pair_stats(x, thr)
        rows.append({"model_id": mid, "word": word, "domain": dom, "context": ctx,
                     "unit": cfg.domain(dom)["unit"], "median_value": float(np.median(g["value"])),
                     "q25_value": float(np.percentile(g["value"], 25)),
                     "q75_value": float(np.percentile(g["value"], 75)), **st})
    return pd.DataFrame(rows)


# ====================================================================== driver
def run_study1(cfg, run, client, human_kept: pd.DataFrame, human_raw: pd.DataFrame) -> dict[str, Any]:
    nb = int(cfg.budget["bootstrap"])
    res: dict[str, Any] = {}
    for label, df in [("primary", human_kept), ("robustness_no_exclusions", human_raw)]:
        if label != "primary" and not cfg.raw["data"].get("robustness_without_exclusions"):
            continue
        run.log.info("Study 1A (%s): human pseudo-pair gaps", label)
        words = word_gap_table(cfg, df, nb, label)
        h1 = domain_h1(cfg, df, nb, label)
        cons = person_consistency(cfg, df, nb, label)
        run.save_df(words, f"s1_{label}_word_gaps")
        run.save_df(h1, f"s1_{label}_H1_domain_tests")
        run.save_df(cons, f"s1_{label}_person_consistency")
        res[label] = {"words": words, "h1": h1, "consistency": cons}
        if label == "primary":
            sens = cfg.raw["study1"].get("sensitivity_thresholds", {})
            n_levels = max((len(v) for v in sens.values()), default=0)
            frames = []
            for k in range(n_levels):
                thr_k = {d: v[k] for d, v in sens.items() if k < len(v)}
                frames.append(domain_h1(cfg, df, nb, f"sens{k}", thr_k).assign(sensitivity_level=k + 1))
            if frames:
                sdf = pd.concat(frames, ignore_index=True)
                run.save_df(sdf, "s1_primary_H1_sensitivity")
        if label == "primary":
            rep = replication(cfg, words)
            if not rep.empty:
                run.save_df(rep, "s1_primary_replication_across_datasets")
            res["replication"] = replication_summary(rep)
    # Multiverse: every combination of threshold level x exclusion rule, so the
    # reader sees whether the H1 conclusion depends on any single analytic choice.
    sens = cfg.raw["study1"].get("sensitivity_thresholds", {})
    levels = [None] + list(range(max((len(v) for v in sens.values()), default=0)))
    mv = []
    for excl_label, df in [("with_exclusions", human_kept), ("no_exclusions", human_raw)]:
        for k in levels:
            thr_k = None if k is None else {d: v[k] for d, v in sens.items() if k < len(v)}
            key = "primary" if k is None else f"sens{k}"
            h = res["primary"]["h1"] if (k is None and excl_label == "with_exclusions") else \
                domain_h1(cfg, df, nb, f"mv_{excl_label}_{key}", thr_k)
            mv.append(h.assign(exclusions=excl_label, threshold_level=key))
    mvdf = pd.concat(mv, ignore_index=True)
    run.save_df(mvdf, "s1_multiverse")
    res["multiverse"] = mvdf
    if cfg.raw["study1"]["llm_population"]["enabled"]:
        llm = run_llm_population(cfg, run, client)
        run.save_df(llm, "s1_llm_population_raw")
        res["llm_raw"] = llm
        res["parse_failure_rate"] = float((llm["parse"] == "failed").mean()) if len(llm) else np.nan
        lim = float(cfg.raw["generation"].get("max_parse_failure_rate", 0.1))
        for mid, rate in llm.groupby("model_id")["parse"].apply(lambda s: (s == "failed").mean()).items():
            if rate > lim:
                run.deviation("parse_failures", f"Study 1: {mid} unreadable answers {rate:.1%} > {lim:.0%}")
        from . import quality as Q
        dirc = direction_check(cfg, llm)
        run.save_df(dirc, "s1_direction_check")
        for _, r in dirc[~dirc["passed"]].iterrows() if len(dirc) else []:
            run.deviation("s1_direction_check_failed", f"{r['model_id']} {r['domain']}: only "
                          f"{r['share_correct_order']:.0%} of high/low word pairs in the right order; its Study 1 "
                          "AI readings are labelled uninformative")
        conf = [w.word for w in cfg.words if cfg.domain(w.domain)["status"] == "confirmatory"]
        pers = llm[(llm["mode"] == "persona") & (llm["context"] == "none") & llm["word"].isin(conf) & llm["valid"]]
        coll = Q.collapse_across_items(cfg, pers, "value", "model_id", "word", "s1_persona_population")
        run.save_df(coll, "s1_collapse_check")
        for _, r in coll[coll["collapsed"]].iterrows() if len(coll) else []:
            run.deviation("answer_collapse", f"Study 1 personas {r['model_id']}: {r['share_items_collapsed']:.0%} "
                          f"of words got > {r['limit']:.0%} identical answers")
        res.update({"direction_check": dirc, "collapse": coll})
        aih = ai_vs_human(cfg, llm, human_kept)
        disp = dispersion_comparison(cfg, llm, human_kept, nb)
        expl = exploratory_words(cfg, llm)
        run.save_df(aih, "s1_ai_vs_human")
        run.save_df(disp, "s1_llm_vs_human_dispersion")
        run.save_df(expl, "s1_exploratory_words")
        res.update({"ai_vs_human": aih, "dispersion": disp, "exploratory": expl})
        if cfg.raw["study1"].get("h4", {}).get("enabled", False):
            from . import h4 as H4
            ledger = H4.load_ledger(cfg.root)
            h4r = H4.run_h4(cfg, llm, human_kept, ledger)
            run.save_df(h4r["tests"], "s1_H4_negative_words")
            run.save_df(h4r["words"], "s1_H4_word_gaps")
            run.write_json(run.path("results", "s1_H4_status.json"), h4r["status"])
            if ledger is None:
                run.deviation("h4_no_ledger", "no osf/SEEN_REQUESTS.sha256: H4 used every answer and is exploratory")
            res["h4"] = h4r
    return res
