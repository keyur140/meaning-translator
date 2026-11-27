# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Study 3: fix the gap (simulated, pre-registered experiment).

Two LLM agents each carry ONE REAL human's private dictionary. The speaker
("Sam") knows a hidden value and must convey it in everyday words (no numbers).
The listener ("Alex") interprets with their own dictionary, may ask questions,
and finally writes down a number. Because both dictionaries are known, the
error is exact.

Arms (within-trial: every trial is run in every arm):
  no_help            plain conversation
  generic_clarify    both are reminded that words vary; active control for "being prompted"
  mediator_predicted a translator inserts notes using the meanings PREDICTED in Study 2
  mediator_oracle    the same translator using the TRUE meanings (upper bound)

A no-LLM Monte Carlo gives the theoretical bounds for the same trials.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats as sps

from . import stats as S
from .data import inverse_transform, transform, wide_profiles
from .llm.ask import ask_json, run_parallel
from .parse import clean_agent_message, contains_number, redact_numbers, to_float
from .prompts import render
from .selfcheck import listener_leaks
from .study2 import TOPICS

SPEAKER, LISTENER = "Sam", "Alex"


# ---------------------------------------------------------------- helpers
def lexicon_text(cfg, lex: dict[str, float], dom: str) -> str:
    unit = cfg.domain(dom)["unit"]
    order = sorted(lex, key=lambda w: lex[w], reverse=True)
    return "\n".join(f'- "{w}" = about {lex[w]:g} ({unit})' for w in order)


def target_text(v: float, dom: str) -> str:
    return f"a {v:g}% chance" if dom == "probability" else f"{v:g}"


def situation(dom: str, topic: str) -> tuple[str, str]:
    if dom == "probability":
        return (f"You and your coworker are planning around whether {topic}.",
                f"How likely do you think it is that {topic}?")
    return (f"You and your coworker are planning around the number of {topic}.",
            f"How many {topic} do you think there will be?")


def words_used(text: str, lex: dict[str, float]) -> list[str]:
    """Lexicon words found in a message, longest first, non-overlapping."""
    t = " " + " ".join(text.lower().replace('"', " ").replace(",", " ").replace(".", " ").split()) + " "
    found = []
    for w in sorted(lex, key=len, reverse=True):
        key = f" {w.lower()} "
        if key in t:
            found.append(w)
            t = t.replace(key, " ## ")
    return found


def mediator_note(cfg, used: list[str], speaker_lex: dict[str, float], dom: str, can_ask: bool = True) -> str:
    """v0.2.2 (researcher, 2026-11-07): the "Do you want to confirm?" question is only added when the
    listener is allowed to ask. On a final "answer now" turn it made the note unclear."""
    if not used:
        return ""
    unit = cfg.domain(dom)["unit"]
    parts = [f'When {SPEAKER} says "{w}", they usually mean about {speaker_lex[w]:g} ({unit}).'
             for w in used if w in speaker_lex]
    if not parts:
        return ""
    note = "Translator note (only you can see this): " + " ".join(parts) + \
        " People often mean different things by these words."
    if can_ask:
        note += f" Do you want to confirm with {SPEAKER}?"
    return note


ARM_INSTRUCTIONS = {
    "no_help": "",
    "generic_clarify": ("Remember: vague words can mean different things to different people. If anything is "
                        "unclear, ask {partner} to clarify before you answer."),
    "mediator_predicted": "A translator tool may add private notes about what {partner} usually means.",
    "mediator_stat": "A translator tool may add private notes about what {partner} usually means.",
    "mediator_generic": "A translator tool may add private notes about what {partner} usually means.",
    "mediator_placebo": "A translator tool may add private notes about what {partner} usually means.",
    "mediator_oracle": "A translator tool may add private notes about what {partner} usually means.",
}


# ---------------------------------------------------------------- trials
def build_trials(cfg, human: pd.DataFrame, s2_profiles: list[dict[str, Any]], n: int,
                 seed_key: str = "s3_trials") -> list[dict[str, Any]]:
    """Trials are generated once and reused across arms and models (paired design)."""
    doms = cfg.raw["study3"]["domains"]
    rng = S.rng_for(cfg.seed, seed_key)
    speakers = {d: [p for p in s2_profiles if p["domain"] == d] for d in doms}
    walls = {d: wide_profiles(human[human["domain"] == d]) for d in doms}
    trials = []
    for k in range(n):
        dom = doms[k % len(doms)]
        if not speakers[dom]:
            continue
        sp = speakers[dom][int(rng.integers(len(speakers[dom])))]
        W = walls[dom]
        cand = [i for i in W.index if i != sp["profile_id"]]
        li = cand[int(rng.integers(len(cand)))]
        s_lex = {**sp["observed"], **sp["targets"]}
        l_lex = W.loc[li].dropna().to_dict()
        anchor = sorted(s_lex)[int(rng.integers(len(s_lex)))]
        topic = TOPICS[dom][int(rng.integers(len(TOPICS[dom])))]
        trials.append({"trial_id": f"T{k:04d}", "domain": dom, "speaker_id": sp["profile_id"],
                       "listener_id": li, "speaker_lex": s_lex, "listener_lex": {w: float(v) for w, v in l_lex.items()},
                       "anchor_word": anchor, "target": float(s_lex[anchor]), "topic": topic})
    return trials


# ---------------------------------------------------------------- one conversation
def play(cfg, client, model, trial, arm: str, predicted_lex: dict[str, dict[str, float]]) -> dict[str, Any]:
    s3 = cfg.raw["study3"]
    dom = trial["domain"]
    sit, opening = situation(dom, trial["topic"])
    s_lex, l_lex = trial["speaker_lex"], trial["listener_lex"]
    med_lex = s_lex if arm == "mediator_oracle" else predicted_lex.get(arm, {}).get(trial["speaker_id"], {})
    meta_base = {"trial_id": trial["trial_id"], "arm": arm, "domain": dom}

    speaker_sys = render("speaker_system", name=SPEAKER, partner=LISTENER, lexicon=lexicon_text(cfg, s_lex, dom),
                         situation=sit, target_text=target_text(trial["target"], dom))
    listener_sys = render("listener_system", name=LISTENER, partner=SPEAKER, lexicon=lexicon_text(cfg, l_lex, dom),
                          situation=sit, arm_instructions=ARM_INSTRUCTIONS[arm].format(partner=SPEAKER))

    transcript: list[str] = [f'{LISTENER}: "{opening}"']
    violations = 0
    leaks: list[str] = []
    notes: list[str] = []
    # speaker opening (identical prompt in every arm, so cached and identical across arms)
    r = client.chat(model, speaker_sys + render("speaker_open", partner=LISTENER, opening_question=opening),
                    task="speaker_open", meta={**meta_base, "lexicon": s_lex, "target": trial["target"],
                                               "domain": dom, "arm": "all"})
    msg = clean_agent_message(r.text, SPEAKER)
    if not s3.get("allow_numbers_in_chat") and contains_number(msg):
        violations += 1
        msg = redact_numbers(msg)
    transcript.append(f'{SPEAKER}: "{msg}"')
    used_all = words_used(msg, s_lex)

    max_q = max(0, (int(s3["max_turns"]) - 1) // 2)
    questions = 0
    value, parse_status = None, "failed"
    for step in range(max_q + 1):
        can_ask = questions < max_q
        mediator_block = ""
        if arm.startswith("mediator"):
            note = mediator_note(cfg, words_used(msg, s_lex), med_lex, dom, can_ask=can_ask)
            if note:
                notes.append(note)
                mediator_block = "\n" + note + "\n"
        if can_ask:
            turn_instr = ('Either ask ONE short question, or give your final answer. Reply with JSON only: '
                          '{"action": "ask", "question": "<text>"} or {"action": "answer", "value": <number>}')
        else:
            turn_instr = 'Give your final answer now. Reply with JSON only: {"action": "answer", "value": <number>}'
        lmsgs = listener_sys + render("listener_turn", transcript="\n".join(transcript),
                                      mediator_block=mediator_block, turn_instructions=turn_instr)
        leaks += listener_leaks(cfg, lmsgs, mediator_block, trial, arm)
        res = ask_json(client, model, lmsgs, task="listener_turn",
                       meta={**meta_base, "lexicon": l_lex, "transcript": "\n".join(transcript),
                             "mediator_note": mediator_block, "can_ask": can_ask},
                       validate=lambda o: isinstance(o, dict) and o.get("action") in ("ask", "answer"))
        obj = res["obj"] or {}
        if obj.get("action") == "ask" and can_ask and obj.get("question"):
            questions += 1
            q = str(obj["question"]).strip()
            transcript.append(f'{LISTENER}: "{q}"')
            r = client.chat(model, speaker_sys + render("speaker_reply", partner=LISTENER,
                                                        transcript="\n".join(transcript), question=q),
                            task="speaker_reply", meta={**meta_base, "lexicon": s_lex, "target": trial["target"],
                                                        "domain": dom})
            msg = clean_agent_message(r.text, SPEAKER)
            if not s3.get("allow_numbers_in_chat") and contains_number(msg):
                violations += 1
                msg = redact_numbers(msg)
            transcript.append(f'{SPEAKER}: "{msg}"')
            used_all += words_used(msg, s_lex)
            continue
        value = to_float(obj.get("value")) if obj else None
        parse_status = "json" if value is not None else "failed"
        break

    out = {"trial_id": trial["trial_id"], "model_id": model["id"], "arm": arm, "domain": dom,
           "speaker_id": trial["speaker_id"], "listener_id": trial["listener_id"],
           "anchor_word": trial["anchor_word"], "target": trial["target"], "answer": value,
           "parse": parse_status, "questions": questions, "number_violations": violations,
           "speaker_words": "|".join(dict.fromkeys(used_all)), "used_anchor": trial["anchor_word"] in used_all,
           "n_mediator_notes": len(notes), "transcript": "\n".join(transcript), "mediator_notes": "\n".join(notes),
           "n_leaks": len(leaks), "leak_types": "|".join(sorted(set(leaks)))}
    if s3.get("rapport_measure"):
        rr = ask_json(client, model, listener_sys + render("rapport", transcript="\n".join(transcript),
                                                           partner=SPEAKER),
                      task="rapport", meta=meta_base,
                      validate=lambda o: isinstance(o, dict) and to_float(o.get("rating")) is not None)
        out["rapport_listener"] = to_float(rr["obj"]["rating"]) if rr["obj"] else None
    return out


def score_trials(cfg, df: pd.DataFrame, human: pd.DataFrame) -> pd.DataFrame:
    tol = cfg.raw["study3"]["success_tolerance"]
    sd = {}
    for dom, g in human.groupby("domain"):
        tf = cfg.domain(dom)["scale"]["transform"]
        sd[dom] = float(np.nanmean([np.std(transform(gw["value"].to_numpy(), tf), ddof=1)
                                    for _, gw in g.groupby("word")]))
    errs, std, succ = [], [], []
    for _, r in df.iterrows():
        tf = cfg.domain(r["domain"])["scale"]["transform"]
        if r["answer"] is None or pd.isna(r["answer"]):
            errs.append(np.nan)
            std.append(np.nan)
            succ.append(np.nan)
            continue
        a = transform([max(float(r["answer"]), 0.0)], tf)[0]
        t = transform([r["target"]], tf)[0]
        e = abs(a - t)
        errs.append(e)
        std.append(e / sd[r["domain"]])
        succ.append(float(e <= float(tol[r["domain"]]) + 1e-9))
    df = df.copy()
    df["abs_err_x"], df["abs_err_std"], df["success"] = errs, std, succ
    return df


# ---------------------------------------------------------------- Monte Carlo bounds (no LLM)
def monte_carlo(cfg, trials, predicted_lex) -> pd.DataFrame:
    rows = []
    for t in trials:
        dom = t["domain"]
        tf = cfg.domain(dom)["scale"]["transform"]
        w = t["anchor_word"]
        tx = transform([t["target"]], tf)[0]
        listener_reading = t["listener_lex"].get(w, np.nan)
        sc = cfg.domain(dom)["scale"]
        lo_x, hi_x = transform([max(sc["min"], 1e-4) if tf != "identity" else sc["min"]], tf)[0], \
            transform([min(sc["max"], 1000) if tf != "identity" else sc["max"]], tf)[0]
        crng = S.rng_for(cfg.seed, "s3_chance", t["trial_id"])
        chance_val = float(inverse_transform([crng.uniform(lo_x, hi_x)], tf)[0])
        arms = [("chance_uniform_guess", chance_val), ("no_help", listener_reading),
                ("mediator_oracle", t["target"])]
        for parm, lex in predicted_lex.items():
            arms.append((parm, lex.get(t["speaker_id"], {}).get(w, np.nan)))
        for arm, val in arms:
            e = abs(transform([val], tf)[0] - tx) if not pd.isna(val) else np.nan
            rows.append({"trial_id": t["trial_id"], "domain": dom, "arm": arm, "abs_err_x": e})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- analysis
def contrasts(cfg, scored: pd.DataFrame, outcome: str = "abs_err_std",
              eligible: list[str] | None = None, extra: list | None = None) -> pd.DataFrame:
    """Scopes: `pooled` = the primary scope, models that passed the gate and did not
    collapse (researcher's decision; all models if `eligible` is None);
    `pooled_all_models` = sensitivity analysis with every model; `model:<id>` = per model."""
    s3 = cfg.raw["study3"]
    n_perm, n_boot = int(cfg.budget["permutations"]), int(cfg.budget["bootstrap"])
    all_c = [("primary", s3["primary_contrast"])] + [("secondary", c) for c in s3["secondary_contrasts"]] \
        + [("precondition", c) for c in (extra or [])]
    rows = []
    all_models = sorted(scored["model_id"].unique())
    elig = all_models if eligible is None else [m for m in all_models if m in set(eligible)]
    scopes = [("pooled", scored[scored["model_id"].isin(elig)], elig),
              ("pooled_all_models", scored, all_models)] + \
        [(f"model:{m}", g, [m]) for m, g in scored.groupby("model_id")]
    for scope, g, scope_models in scopes:
        if not len(g):
            for role, spec in all_c:
                rows.append({"scope": scope, "role": role, "contrast": f"{spec[0]} - {spec[1]}", "outcome": outcome,
                             "n_trials": 0, "models_included": "", "alternative": spec[2] if len(spec) > 2 else "less",
                             "p": np.nan, "mean_diff": np.nan, "dz": np.nan})
            continue
        piv = g.pivot_table(index=["model_id", "trial_id"], columns="arm", values=outcome, aggfunc="first")
        spk = g.drop_duplicates(["model_id", "trial_id"]).set_index(["model_id", "trial_id"])["speaker_id"]
        for role, spec in all_c:
            treat, ctrl = spec[0], spec[1]
            alt = spec[2] if len(spec) > 2 else "less"
            if treat not in piv or ctrl not in piv:
                continue
            d = (piv[treat] - piv[ctrl]).dropna()
            if scope == "pooled":
                # unit of analysis = trial: average the paired difference over models first,
                # because the same trial played by different models is not independent
                d = d.groupby(level="trial_id").mean()
                sp_by_trial = spk.reset_index().drop_duplicates("trial_id").set_index("trial_id")["speaker_id"]
                clusters = sp_by_trial.loc[d.index].to_numpy()
            else:
                clusters = spk.loc[d.index].to_numpy()
            dv = d.to_numpy()
            rng = S.rng_for(cfg.seed, "s3", scope, treat, ctrl, outcome)
            boots = S.cluster_bootstrap_mean(dv, clusters, n_boot, rng) if len(dv) else np.array([np.nan])
            lo, hi = S.percentile_ci(boots)
            sd_d = float(np.std(dv, ddof=1)) if len(dv) > 1 else np.nan
            mde = S.mde_dz(len(dv), float(s3["alpha"]), 0.80, alt)
            rows.append({"scope": scope, "role": role, "contrast": f"{treat} - {ctrl}", "outcome": outcome,
                         "models_included": "|".join(scope_models),
                         "n_trials": len(dv), "mde_dz_80pct_power": mde, "mde_raw_units": mde * sd_d, "mean_treat": float(np.nanmean(piv[treat])),
                         "mean_ctrl": float(np.nanmean(piv[ctrl])), "mean_diff": float(np.mean(dv)) if len(dv) else np.nan,
                         "ci_lo": lo, "ci_hi": hi, "dz": S.cohens_dz(dv),
                         "alternative": alt,
                         "p": S.sign_flip_test(dv, n_perm, rng, alt) if len(dv) else np.nan,
                         "tost_p_sesoi": S.tost_paired(dv, float(s3["sesoi_dz"])) if len(dv) > 2 else np.nan})
    out = pd.DataFrame(rows)
    if len(out):
        out["p_holm"] = np.nan
        for scope in out["scope"].unique():
            m = (out["scope"] == scope) & (out["role"] == "secondary")
            if m.any():
                out.loc[m, "p_holm"] = S.holm(out.loc[m, "p"].fillna(1).tolist())
            mp = (out["scope"] == scope) & (out["role"].isin(["primary", "precondition"]))
            out.loc[mp, "p_holm"] = out.loc[mp, "p"]
        sesoi = float(cfg.raw["study3"]["sesoi_dz"])
        out["meets_sesoi"] = np.where(out["alternative"] == "less", (-out["dz"]) >= sesoi, out["dz"].abs() >= sesoi)
    return out


def arm_summary(scored: pd.DataFrame) -> pd.DataFrame:
    agg = {"abs_err_std": "mean", "success": "mean", "questions": "mean", "number_violations": "mean",
           "used_anchor": "mean", "n_mediator_notes": "mean"}
    if "rapport_listener" in scored:
        agg["rapport_listener"] = "mean"
    out = scored.groupby(["model_id", "domain", "arm"]).agg({**agg, "trial_id": "count"}).reset_index()
    out = out.rename(columns={"trial_id": "n"})
    out["parse_fail_rate"] = scored.groupby(["model_id", "domain", "arm"])["answer"].apply(
        lambda s: s.isna().mean()).to_numpy()
    return out


def power_table(dz_values=(0.1, 0.15, 0.2, 0.3), powers=(0.8, 0.9, 0.95), alpha=0.05) -> pd.DataFrame:
    """Trials needed for a one-sided paired test (noncentral t)."""
    rows = []
    for dz in dz_values:
        for pw in powers:
            n = 5
            while n < 100000:
                df = n - 1
                tcrit = sps.t.ppf(1 - alpha, df)
                if 1 - sps.nct.cdf(tcrit, df, dz * np.sqrt(n)) >= pw:
                    break
                n += 1
            rows.append({"dz": dz, "power": pw, "alpha_one_sided": alpha, "n_trials": n})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- planning task (exploratory)
PLAN_SLOTS = [("budget_approved", "probability", "the chance the budget gets approved"),
              ("venue_free", "probability", "the chance the venue is free that day"),
              ("attendees", "quantity", "the number of people attending"),
              ("tasks_left", "quantity", "the number of tasks left before launch")]


def build_planning_trials(cfg, human, s2_profiles, n) -> list[dict[str, Any]]:
    rng = S.rng_for(cfg.seed, "s3_planning")
    by = {d: [p for p in s2_profiles if p["domain"] == d] for d in ("probability", "quantity")}
    walls = {d: wide_profiles(human[human["domain"] == d]) for d in ("probability", "quantity")}
    out = []
    if not by["probability"] or not by["quantity"]:
        return out
    for k in range(n):
        sp = {d: by[d][int(rng.integers(len(by[d])))] for d in by}
        li = {}
        for d in by:
            cand = [i for i in walls[d].index if i != sp[d]["profile_id"]]
            li[d] = cand[int(rng.integers(len(cand)))]
        facts = {}
        for slot, d, _ in PLAN_SLOTS:
            lex = {**sp[d]["observed"], **sp[d]["targets"]}
            w = sorted(lex)[int(rng.integers(len(lex)))]
            facts[slot] = {"domain": d, "anchor_word": w, "target": float(lex[w])}
        out.append({"trial_id": f"P{k:04d}", "speaker": {d: sp[d]["profile_id"] for d in by},
                    "speaker_lex": {d: {**sp[d]["observed"], **sp[d]["targets"]} for d in by},
                    "listener": li, "listener_lex": {d: walls[d].loc[li[d]].dropna().to_dict() for d in by},
                    "facts": facts})
    return out


def play_planning(cfg, client, model, trial, arm, predicted_lex) -> list[dict[str, Any]]:
    both = lambda lexs: "\n".join(lexicon_text(cfg, lexs[d], d) for d in ("probability", "quantity"))
    facts_txt = "\n".join(f"- {desc}: {target_text(trial['facts'][slot]['target'], d)}"
                          for slot, d, desc in PLAN_SLOTS)
    smsgs = render("planning_speaker", name=SPEAKER, partner=LISTENER, lexicon=both(trial["speaker_lex"]),
                   facts=facts_txt)
    r = client.chat(model, smsgs, task="planning_speaker",
                    meta={"trial_id": trial["trial_id"], "phrases": {s: trial["facts"][s]["anchor_word"]
                                                                    for s, _, _ in PLAN_SLOTS}})
    msg = clean_agent_message(r.text, SPEAKER)
    viol = contains_number(msg)
    if viol:
        msg = redact_numbers(msg)
    block = ""
    if arm.startswith("mediator"):
        notes = []
        for d in ("probability", "quantity"):
            src = trial["speaker_lex"][d] if arm == "mediator_oracle" else \
                predicted_lex.get(arm, {}).get(trial["speaker"][d], {})
            n = mediator_note(cfg, words_used(msg, trial["speaker_lex"][d]), src, d, can_ask=False)
            if n:
                notes.append(n)
        block = "\n" + "\n".join(notes) + "\n" if notes else ""
    slots_txt = "\n".join(f'- "{slot}": {desc}' for slot, _, desc in PLAN_SLOTS)
    lmsgs = render("planning_listener", name=LISTENER, partner=SPEAKER, lexicon=both(trial["listener_lex"]),
                   message=msg, mediator_block=block, slots=slots_txt)
    lex_vals = {}
    for slot, d, _ in PLAN_SLOTS:
        used = words_used(msg, trial["listener_lex"][d])
        lex_vals[slot] = trial["listener_lex"][d][used[0]] if used else 0
    res = ask_json(client, model, lmsgs, task="planning_listener",
                   meta={"trial_id": trial["trial_id"], "slots": [s for s, _, _ in PLAN_SLOTS],
                         "lexicon_values": lex_vals},
                   validate=lambda o: isinstance(o, dict) and isinstance(o.get("plan"), dict))
    plan = (res["obj"] or {}).get("plan", {}) if res["obj"] else {}
    rows = []
    for slot, d, _ in PLAN_SLOTS:
        rows.append({"trial_id": trial["trial_id"], "model_id": model["id"], "arm": arm, "slot": slot, "domain": d,
                     "target": trial["facts"][slot]["target"], "answer": to_float(plan.get(slot)),
                     "speaker_id": trial["speaker"][d], "number_violation": viol, "message": msg,
                     "mediator_notes": block.strip()})
    return rows


# ---------------------------------------------------------------- driver
def success_gain(cfg, scored: pd.DataFrame | None, eligible: list[str]) -> dict[str, Any]:
    """Researcher's decision 14 (2026-11-05): H3 is called practically meaningful only if
    task success (error within the tolerance) is ALSO higher with the translator than
    with the reminder. Per-trial success difference averaged over eligible models;
    one-sided sign-flip test (greater)."""
    s3 = cfg.raw["study3"]
    t, c = s3["primary_contrast"][0], s3["primary_contrast"][1]
    if scored is None or not len(scored) or not eligible:
        return {"n_trials": 0, "success_treat": np.nan, "success_ctrl": np.nan, "diff": np.nan, "p_greater": np.nan}
    g = scored[scored["model_id"].isin(eligible)]
    piv = g.pivot_table(index=["model_id", "trial_id"], columns="arm", values="success", aggfunc="first")
    if t not in piv or c not in piv:
        return {"n_trials": 0, "success_treat": np.nan, "success_ctrl": np.nan, "diff": np.nan, "p_greater": np.nan}
    d = (piv[t] - piv[c]).dropna().groupby(level="trial_id").mean()
    rng = S.rng_for(cfg.seed, "s3_success_gain", t, c)
    return {"n_trials": int(len(d)), "success_treat": float(piv[t].mean()), "success_ctrl": float(piv[c].mean()),
            "diff": float(d.mean()) if len(d) else np.nan,
            "p_greater": S.sign_flip_test(d.to_numpy(), int(cfg.budget["permutations"]), rng, "greater")
            if len(d) else np.nan}


def primary_status(cfg, con: pd.DataFrame, eligible: list[str], n_leaks: int,
                   scored: pd.DataFrame | None = None) -> dict[str, Any]:
    """Pre-registered preconditions and the verdict wording for H3 (v0.2.0).
    A failed precondition makes H3 UNINFORMATIVE: it is still reported with its
    numbers, never replaced or dropped (lesson from the music preprint)."""
    s3 = cfg.raw["study3"]
    alpha, sesoi = float(s3["alpha"]), float(s3["sesoi_dz"])
    t, c = s3["primary_contrast"][0], s3["primary_contrast"][1]
    sel = con[(con["outcome"] == "abs_err_std") & (con["scope"] == "pooled")]
    prim = sel[sel["role"] == "primary"]
    manip = sel[(sel["role"] == "precondition") & (sel["contrast"] == "mediator_oracle - no_help")]
    pre = [
        {"id": "P1", "check": "at least one model passed the known-answer gate and did not collapse",
         "ok": len(eligible) > 0, "detail": ", ".join(eligible) or "none"},
        {"id": "P2", "check": "manipulation check: the oracle translator lowers error vs no help (one-sided p < .05)",
         "ok": bool(len(manip) and manip.iloc[0]["p"] < alpha),
         "detail": (f"dz = {manip.iloc[0]['dz']:.3f}, p = {manip.iloc[0]['p']:.4f}" if len(manip) else "not run")},
        {"id": "P3", "check": "prompt-leak scan: no listener prompt contained hidden information",
         "ok": n_leaks == 0, "detail": f"{n_leaks} leaking prompts"},
    ]
    failed = [x["id"] for x in pre if not x["ok"]]
    sg = success_gain(cfg, scored, eligible)
    if not len(prim) or prim.iloc[0]["n_trials"] == 0:
        verdict, r = "uninformative (no eligible data)", {}
    else:
        r = prim.iloc[0].to_dict()
        if failed:
            verdict = f"uninformative: precondition(s) {', '.join(failed)} failed (numbers still reported)"
        elif r["p"] < alpha:
            need_success = bool(s3.get("practically_meaningful_requires_success", True))
            succ_ok = (not need_success) or (sg["p_greater"] < alpha)
            if r["dz"] > -sesoi:
                verdict = "supported but smaller than the SESOI"
            elif succ_ok:
                verdict = "supported and practically meaningful (dz <= -SESOI" + \
                    (" and task success improved)" if need_success else ")")
            else:
                verdict = ("supported but not practically meaningful: dz reaches the SESOI but task success "
                           "did not improve (decision 14)")
        elif r.get("tost_p_sesoi", 1) < alpha:
            verdict = "not supported; equivalence test shows any effect is smaller than the SESOI"
        else:
            verdict = (f"inconclusive: not significant and not equivalent "
                       f"(smallest detectable effect at 80% power: dz = {r.get('mde_dz_80pct_power', float('nan')):.2f})")
    return {"hypothesis": "H3", "contrast": f"{t} - {c}", "scope": "pooled (eligible models)",
            "models_included": eligible, "preconditions": pre, "verdict": verdict, "task_success": sg,
            "estimate": {k: r.get(k) for k in ("n_trials", "mean_diff", "ci_lo", "ci_hi", "dz", "p", "tost_p_sesoi",
                                                 "mde_dz_80pct_power")} if r else {}}


def run_study3(cfg, run, client, human: pd.DataFrame, s2_profiles, predicted_lex,
               gate_passed: list[str] | None = None) -> dict[str, Any]:
    from . import quality as Q
    from .selfcheck import recompute_s3
    s3 = cfg.raw["study3"]
    trials = build_trials(cfg, human, s2_profiles, int(cfg.budget["s3_trials"]))
    run.write_json(run.path("results", "s3_trials.json"), trials)
    run.log.info("Study 3: %d trials x %d arms x %d models", len(trials), len(s3["arms"]), len(cfg.models))
    mc = monte_carlo(cfg, trials, predicted_lex)
    run.save_df(mc, "s3_monte_carlo_bounds")
    jobs = [(m, t, a) for m in cfg.models for t in trials for a in s3["arms"]]
    rows = run_parallel(lambda j: play(cfg, client, j[0], j[1], j[2], predicted_lex), jobs,
                        cfg.raw["generation"].get("concurrency", 1), run.log, "S3 conversations")
    df = score_trials(cfg, pd.DataFrame(rows), human)
    run.save_df(df, "s3_trials_scored")
    lim = float(cfg.raw["generation"].get("max_parse_failure_rate", 0.1))
    flagged = []
    for mid, rate in df.groupby("model_id")["answer"].apply(lambda s: s.isna().mean()).items():
        if rate > lim:
            flagged.append(mid)
            run.deviation("parse_failures", f"Study 3: {mid} gave no readable answer in {rate:.1%} of games > {lim:.0%}")
    # ---- answer-collapse rule
    coll = Q.collapse_table(cfg, df, "answer", ["model_id", "arm", "domain"], "s3_listener_answer")
    if "rapport_listener" in df:
        coll = pd.concat([coll, Q.collapse_table(cfg, df, "rapport_listener", ["model_id"], "s3_rapport")],
                         ignore_index=True)
    run.save_df(coll, "s3_collapse_check")
    prim_arms = set(s3["primary_contrast"][:2])
    collapsed_models = sorted(set(coll[(coll["measure"] == "s3_listener_answer") & coll["collapsed"]
                                       & coll["arm"].isin(prim_arms)]["model_id"]))
    for _, r in coll[coll["collapsed"]].iterrows():
        run.deviation("answer_collapse", f"{r['measure']} {r.get('model_id')} {r.get('arm', '')} "
                      f"{r.get('domain', '')}: {r['identical_share']:.0%} identical answers "
                      f"(> {r['limit']:.0%})".replace(" nan", ""))
    # ---- which models count in the primary test (researcher's decision)
    models = [m["id"] for m in cfg.models]
    if gate_passed is None or cfg.raw.get("gate", {}).get("primary_uses", "passing_only") != "passing_only":
        base = models
        if gate_passed is None and cfg.raw.get("gate", {}).get("enabled", True):
            run.deviation("gate_not_run", "known-answer gate results unavailable; primary test uses all models")
    else:
        base = [m for m in models if m in set(gate_passed)]
    eligible = [m for m in base if m not in collapsed_models]
    run.notes["s3_primary_models"] = eligible
    n_leaks = int((df["n_leaks"] > 0).sum()) if "n_leaks" in df else 0
    extra = [["mediator_oracle", "no_help", "less"]] if {"mediator_oracle", "no_help"} <= set(s3["arms"]) else []
    con = pd.concat([contrasts(cfg, df, "abs_err_std", eligible, extra),
                     contrasts(cfg, df, "success", eligible)
                     .assign(note="success: lower diff = fewer successes; read sign accordingly")],
                    ignore_index=True)
    run.save_df(con, "s3_contrasts")
    if flagged and len(set(df["model_id"]) - set(flagged)) > 0:
        sens = contrasts(cfg, df[~df["model_id"].isin(flagged)], "abs_err_std",
                         [m for m in eligible if m not in flagged])
        run.save_df(sens, "s3_contrasts_without_flagged_models")
    status = primary_status(cfg, con, eligible, n_leaks, df)
    run.write_json(run.path("results", "s3_primary_status.json"), status)
    run.log.info("H3 verdict: %s", status["verdict"])
    leak_types = sorted({t for v in df.get("leak_types", pd.Series(dtype=str)).fillna("") for t in v.split("|") if t})
    leak_summary = {"listener_prompts_scanned": int(df["questions"].sum() + len(df)), "n_leaks": n_leaks,
                    "types": leak_types}
    summ = arm_summary(df)
    run.save_df(summ, "s3_arm_summary")
    pw = power_table(alpha=float(s3["alpha"]))
    run.save_df(pw, "s3_power_table")
    res = {"trials": df, "contrasts": con, "summary": summ, "monte_carlo": mc, "power": pw, "status": status,
           "collapse": coll, "leak_summary": leak_summary, "selfchecks": recompute_s3(cfg, df, con)}
    if s3.get("planning_task"):
        ptrials = build_planning_trials(cfg, human, s2_profiles, int(cfg.budget["s3_planning_trials"]))
        parms = [a for a in s3["arms"] if a != "generic_clarify"]  # one-shot message: no chance to clarify
        pjobs = [(m, t, a) for m in cfg.models for t in ptrials for a in parms]
        prow = run_parallel(lambda j: play_planning(cfg, client, j[0], j[1], j[2], predicted_lex), pjobs,
                            cfg.raw["generation"].get("concurrency", 1), run.log, "S3 planning")
        pdf = pd.DataFrame([r for rows_ in prow for r in rows_])
        if len(pdf):
            pdf = score_trials(cfg, pdf.assign(questions=0, number_violations=pdf["number_violation"].astype(int),
                                               used_anchor=np.nan, n_mediator_notes=0), human)
            run.save_df(pdf, "s3_planning_scored")
            res["planning"] = pdf
            res["planning_summary"] = pdf.groupby(["model_id", "arm"])[["abs_err_std", "success"]].mean().reset_index()
            run.save_df(res["planning_summary"], "s3_planning_summary")
    return res
