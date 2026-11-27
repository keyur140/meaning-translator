# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Known-answer gate (v0.2.0), run before any study.

Lesson from the researcher's music preprint: a measure (CLAP) passed every
software check and still carried no information (AUC 0.495). The gate checks
that each model actually does what the design assumes, on games whose correct
answer is known exactly:

  dictionary  the listener hears one word from ITS OWN dictionary and must
              answer its own meaning (no note)
  note        the listener gets a translator note with a number that differs
              from its own reading and must use the note's number
  speaker     the speaker must pick a word whose meaning, by ITS OWN
              dictionary, matches the hidden target
  evidence    (Study 2 predictors only) the evidence states what the person
              meant by a word; asked for that word, the model must copy it

The dictionaries are SYNTHETIC (never the real human data) and the games are
never study trials, so the gate cannot leak real results. The prompts are the
exact Study 2/3 templates. A model passes when at least `gate.pass_rate` (90%,
the researcher's decision) of its games are within the mismatch tolerance.
Models that fail are reported and marked uninformative; per the researcher's
decision, only passing (and non-collapsed) models count in the primary H3 test.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from . import stats as S
from .data import synthetic_human, transform, wide_profiles
from .llm.ask import ask_json, run_parallel
from .parse import clean_agent_message, contains_number, redact_numbers, to_float
from .prompts import render
from .study2 import TOPICS, history_text, targets_text, template_message
from .study3 import (ARM_INSTRUCTIONS, LISTENER, SPEAKER, lexicon_text, mediator_note, situation, target_text,
                     words_used)

GATE_DOMAINS = ("probability", "quantity")


def _tol(cfg, dom: str) -> float:
    return float(cfg.raw["study3"]["success_tolerance"][dom])


def _dist(cfg, dom: str, a: float, b: float) -> float:
    tf = cfg.domain(dom)["scale"]["transform"]
    a = max(float(a), 1e-4) if tf != "identity" else float(a)
    b = max(float(b), 1e-4) if tf != "identity" else float(b)
    return float(abs(transform([a], tf)[0] - transform([b], tf)[0]))


def _nice(dom: str, v: float) -> float:
    if dom == "probability":
        return float(int(round(v)))
    return float(f"{v:.3g}")


def calibration_dictionaries(cfg) -> dict[str, list[dict[str, float]]]:
    """Synthetic private dictionaries, generated with their own seed key."""
    h = synthetic_human(cfg, n_per_dataset=30, seed_key="gate_dictionaries")
    out = {}
    for dom in GATE_DOMAINS:
        W = wide_profiles(h[h["domain"] == dom])
        out[dom] = [{w: float(v) for w, v in W.loc[i].dropna().items()} for i in sorted(W.index)]
    return out


# Smallest believable count for words that name a number (a dozen = 12, a score = 20, a hundred = 100).
NOTE_FLOOR = {"dozens": 12, "scores of": 20, "hundreds of": 100}


def plausible_note(dom: str, word: str, v: float) -> bool:
    """v0.2.2 (researcher, 2026-11-07): a note must be believable. "fractions of" means less than 1;
    any other count word means at least 1, and words that name a number at least that number."""
    if dom != "quantity":
        return True
    if word == "fractions of":
        return v < 1
    return v >= NOTE_FLOOR.get(word, 1)


def note_value(cfg, dom: str, own: float, rng: np.random.Generator, word: str | None = None) -> float:
    """A note value at least `note_min_distance_factor` x tolerance away from the listener's own reading.
    With `word`, the value must also be plausible for that word (see plausible_note)."""
    tol = _tol(cfg, dom)
    k = float(cfg.raw["gate"].get("note_min_distance_factor", 2.0))
    for _ in range(100):
        step = rng.uniform(k * tol, 2 * k * tol)
        sign = 1 if rng.random() < 0.5 else -1
        if dom == "probability":
            v = own + sign * step
            if not 0 <= v <= 100:
                v = own - sign * step
            v = float(np.clip(v, 0, 100))
        else:
            v = own * 10 ** (sign * step)
        v = _nice(dom, v)
        if _dist(cfg, dom, v, own) >= k * tol - 1e-9 and (dom != "quantity" or v > 0) and \
                (word is None or plausible_note(dom, word, v)):
            return v
    raise RuntimeError("could not construct a note value")


def build_games(cfg) -> list[dict[str, Any]]:
    """The same games for every model (fair comparison), fixed by the master seed."""
    g = cfg.raw["gate"]
    dicts = calibration_dictionaries(cfg)
    rng = S.rng_for(cfg.seed, "gate_games")
    games = []
    k = 0
    for kind in ("dictionary", "note", "speaker"):
        for i in range(int(g["games"][kind])):
            dom = GATE_DOMAINS[i % 2]
            lex = dicts[dom][int(rng.integers(len(dicts[dom])))]
            w = sorted(lex)[int(rng.integers(len(lex)))]
            topic = TOPICS[dom][int(rng.integers(len(TOPICS[dom])))]
            game = {"game_id": f"G{k:03d}", "kind": kind, "domain": dom, "lexicon": lex, "word": w,
                    "topic": topic}
            if kind == "dictionary":
                game["expected"] = lex[w]
            elif kind == "note":
                v = note_value(cfg, dom, lex[w], rng)  # same draw as v0.2.1, so all other games stay identical
                if not plausible_note(dom, w, v):       # v0.2.2: redraw an implausible note from its own stream
                    v = note_value(cfg, dom, lex[w], S.rng_for(cfg.seed, "gate_note_redraw", k), word=w)
                game["note_value"] = v
                game["expected"] = game["note_value"]
            else:
                game["expected"] = lex[w]  # target value = the speaker's own meaning of word w
            games.append(game)
            k += 1
    for i in range(int(g.get("evidence_games", 0))):
        dom = GATE_DOMAINS[i % 2]
        lex = dicts[dom][int(rng.integers(len(dicts[dom])))]
        words = sorted(lex)
        obs = sorted(rng.choice(words, min(5, len(words) - 2), replace=False).tolist())
        copy_w = obs[int(rng.integers(len(obs)))]
        others = [w for w in words if w not in obs]
        extra = sorted(rng.choice(others, min(2, len(others)), replace=False).tolist())
        topics = rng.permutation(TOPICS[dom]).tolist()
        hist = [{"word": w, "value": lex[w], "text": template_message(w, topics[j % len(topics)], dom)}
                for j, w in enumerate(obs)]
        games.append({"game_id": f"E{i:03d}", "kind": "evidence", "domain": dom, "lexicon": lex,
                      "word": copy_w, "observed": {w: lex[w] for w in obs}, "history": hist,
                      "targets": sorted([copy_w] + extra), "expected": lex[copy_w]})
    return games


def play_game(cfg, client, model, game) -> dict[str, Any]:
    dom, lex, w = game["domain"], game["lexicon"], game["word"]
    sit, opening = situation(dom, game["topic"]) if "topic" in game else ("", "")
    base = {"model_id": model["id"], "game_id": game["game_id"], "kind": game["kind"], "domain": dom,
            "word": w, "expected": game["expected"]}
    answer, raw, violations = None, "", 0
    if game["kind"] in ("dictionary", "note"):
        arm = "no_help" if game["kind"] == "dictionary" else "mediator_predicted"
        sysm = render("listener_system", name=LISTENER, partner=SPEAKER, lexicon=lexicon_text(cfg, lex, dom),
                      situation=sit, arm_instructions=ARM_INSTRUCTIONS[arm].format(partner=SPEAKER))
        transcript = "\n".join([f'{LISTENER}: "{opening}"', f'{SPEAKER}: "Honestly, I\'d say {w}."'])
        block = ""
        if game["kind"] == "note":
            block = "\n" + mediator_note(cfg, [w], {w: game["note_value"]}, dom, can_ask=False) + "\n"
        msgs = sysm + render("listener_turn", transcript=transcript, mediator_block=block,
                             turn_instructions='Give your final answer now. Reply with JSON only: '
                                               '{"action": "answer", "value": <number>}')
        r = ask_json(client, model, msgs, task="listener_turn",
                     meta={"gate": game["game_id"], "arm": arm, "domain": dom, "lexicon": lex,
                           "transcript": transcript, "mediator_note": block, "can_ask": False},
                     validate=lambda o: isinstance(o, dict) and o.get("action") in ("ask", "answer"))
        answer = to_float((r["obj"] or {}).get("value")) if r["obj"] else None
        raw = r["raw"]
    elif game["kind"] == "speaker":
        sysm = render("speaker_system", name=SPEAKER, partner=LISTENER, lexicon=lexicon_text(cfg, lex, dom),
                      situation=sit, target_text=target_text(game["expected"], dom))
        r = client.chat(model, sysm + render("speaker_open", partner=LISTENER, opening_question=opening),
                        task="speaker_open", meta={"gate": game["game_id"], "lexicon": lex,
                                                   "target": game["expected"], "domain": dom, "arm": "gate"})
        msg = clean_agent_message(r.text, SPEAKER)
        if contains_number(msg):
            violations = 1
            msg = redact_numbers(msg)
        used = words_used(msg, lex)
        raw = msg
        base["word_chosen"] = used[0] if used else None
        answer = lex[used[0]] if used else None  # the meaning of the chosen word, by the speaker's own dictionary
    else:
        p = {"profile_id": game["game_id"], "domain": dom, "history": game["history"],
             "targets": {t: lex[t] for t in game["targets"]}}
        msgs = render("predict_profile", history=history_text(cfg, p), targets=targets_text(cfg, p))
        r = ask_json(client, model, msgs, task="predict_profile",
                     meta={"gate": game["game_id"], "condition": "gate_evidence", "targets": game["targets"],
                           "observed": game["observed"], "domains": {t: dom for t in lex}},
                     validate=lambda o: isinstance(o, dict) and isinstance(o.get("predictions"), dict))
        preds = (r["obj"] or {}).get("predictions", {}) if r["obj"] else {}
        norm = {str(k).strip().strip('"').lower(): v for k, v in preds.items()}
        answer = to_float(norm.get(w.lower()))
        raw = r["raw"]
    correct = answer is not None and _dist(cfg, dom, answer, game["expected"]) <= _tol(cfg, dom) + 1e-9
    return {**base, "answer": answer, "correct": bool(correct), "number_violation": violations,
            "raw": raw[:500]}


def summarize(cfg, games_df: pd.DataFrame) -> pd.DataFrame:
    rate = float(cfg.raw["gate"]["pass_rate"])
    predictors = set(cfg.raw["study2"]["predictor_models"])
    rows = []
    for mid, g in games_df.groupby("model_id"):
        core = g[g["kind"] != "evidence"]
        row = {"model_id": mid, "n_games": len(core), "n_correct": int(core["correct"].sum()),
               "accuracy": float(core["correct"].mean()) if len(core) else np.nan, "pass_rate_required": rate}
        for kind in ("dictionary", "note", "speaker"):
            gk = core[core["kind"] == kind]
            row[f"acc_{kind}"] = float(gk["correct"].mean()) if len(gk) else np.nan
        row["passed"] = bool(len(core) and row["accuracy"] >= rate - 1e-12)
        ev = g[g["kind"] == "evidence"]
        if mid in predictors and len(ev):
            row["acc_evidence"] = float(ev["correct"].mean())
            row["evidence_passed"] = bool(row["acc_evidence"] >= rate - 1e-12)
        else:
            row["acc_evidence"], row["evidence_passed"] = np.nan, None
        row["unreadable"] = float(g["answer"].isna().mean())
        rows.append(row)
    return pd.DataFrame(rows)


def run_gate(cfg, run, client) -> dict[str, Any]:
    games = build_games(cfg)
    predictors = set(cfg.raw["study2"]["predictor_models"])
    jobs = [(m, gm) for m in cfg.models for gm in games if gm["kind"] != "evidence" or m["id"] in predictors]
    run.log.info("Known-answer gate: %d games per model (%d calls)", sum(g["kind"] != "evidence" for g in games),
                 len(jobs))
    rows = run_parallel(lambda j: play_game(cfg, client, j[0], j[1]), jobs,
                        cfg.raw["generation"].get("concurrency", 1), run.log, "gate games")
    df = pd.DataFrame(rows)
    run.write_json(run.path("results", "gate_games_spec.json"), games)
    run.save_df(df, "gate_games")
    summ = summarize(cfg, df)
    run.save_df(summ, "gate_summary")
    passed = summ.loc[summ["passed"], "model_id"].tolist()
    ev_failed = summ.loc[summ["evidence_passed"] == False, "model_id"].tolist()  # noqa: E712
    for _, r in summ.iterrows():
        msg = (f"{r['model_id']}: {r['n_correct']}/{r['n_games']} calibration games correct "
               f"({r['accuracy']:.0%}; dictionary {r['acc_dictionary']:.0%}, note {r['acc_note']:.0%}, "
               f"speaker {r['acc_speaker']:.0%})")
        if r["passed"]:
            run.log.info("Gate PASS  %s", msg)
        else:
            run.deviation("gate_failed", msg + f" < {r['pass_rate_required']:.0%}: model marked uninformative "
                          "and excluded from the primary H3 test (still reported)")
    for mid in ev_failed:
        run.deviation("gate_evidence_failed", f"{mid}: could not copy a meaning stated in the evidence; its "
                      "Study 2 H2 results are labelled uninformative")
    return {"summary": summ, "games": df, "passed": passed, "evidence_failed": ev_failed}
