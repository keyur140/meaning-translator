# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Offline mock model. It lets you test the whole pipeline with no GPU, no
network and no API key. Its answers are deterministic pseudo-random values
around rough typical meanings. NEVER use mock output as scientific results:
reports generated from mock runs are stamped "MOCK - NOT DATA".
"""
from __future__ import annotations

import json
import math
import random
import re
import hashlib
from typing import Any

TYPICAL = {
    "almost certainly": 95, "highly likely": 88, "very good chance": 80, "probable": 70, "likely": 70,
    "probably": 72, "we believe": 70, "better than even": 60, "about even": 50, "we doubt": 22,
    "improbable": 12, "unlikely": 18, "probably not": 25, "little chance": 10, "almost no chance": 3,
    "highly unlikely": 6, "chances are slight": 10,
    "a couple": 2, "a few": 3, "some": 5, "several": 7, "many": 25, "a lot": 30, "dozens": 36,
    "scores of": 60, "hundreds of": 300, "fractions of": 0.4,
    "soon": 72, "in a bit": 1, "shortly": 4, "urgent": 4, "asap": 6, "when you get a chance": 72,
    "i'm fine": 60, "no worries": 70, "let's see": 35, "i'll try": 55, "maybe": 40,
}
LOG_DOMAINS = {"quantity", "time", "urgency"}


def _typical(word: str) -> float:
    return float(TYPICAL.get(word.lower(), 50))


def _jitter(value: float, domain: str, rng: random.Random, sd: float = 0.15) -> float:
    if domain in LOG_DOMAINS:
        return round(max(0.01, value * math.exp(rng.gauss(0, sd * 2.5))), 2)
    return round(min(100.0, max(0.0, value + rng.gauss(0, sd * 60))), 1)


BEHAVIOURS = ("good", "ignores_notes", "ignores_dictionary", "collapse", "noisy", "negation_blind")
# v0.3.0 (H4): the negative probability words of the lexicon (polarity -1)
NEGATIVE = {"we doubt", "improbable", "unlikely", "probably not", "little chance", "almost no chance",
            "highly unlikely", "chances are slight"}


def behaviour_of(cfg, model: dict[str, Any]) -> str:
    """Synthetic-validation behaviour of a mock model (default "good")."""
    b = (cfg.raw.get("mock_behaviour") or {}).get(model["id"], "good")
    if b not in BEHAVIOURS:
        raise ValueError(f"unknown mock behaviour {b!r} for {model['id']}; use one of {BEHAVIOURS}")
    return b


class MockModel:
    """Behaviours (synthetic validation worlds only):
      good               follows its dictionary and the translator note
      ignores_notes      listener never uses the translator note
      ignores_dictionary listener answers a typical meaning, not its own dictionary
      collapse           every numeric answer is the same (50 / 10), like a degenerate judge
      noisy              large random noise on every numeric answer
      negation_blind     (v0.3.0, H4) reads a negative probability word as its mirror (100 - typical),
                         and 10 points higher again when answering as a persona
    """

    def __init__(self, cfg):
        self.cfg = cfg

    def respond(self, model: dict[str, Any], messages: list[dict[str, str]], *, seed: int, task: str,
                meta: dict[str, Any]) -> str:
        rng = random.Random(seed)
        beh = behaviour_of(self.cfg, model)
        out = self._respond(model, messages, rng=rng, task=task, meta=meta, beh=beh)
        return out

    def _respond(self, model, messages, *, rng, task, meta, beh) -> str:
        if beh == "collapse" and task in ("rate_word", "predict_profile", "listener_turn", "rapport",
                                          "planning_listener"):
            if task == "rate_word":
                return json.dumps({"value": 50})
            if task == "predict_profile":
                return json.dumps({"predictions": {w: 50 for w in meta["targets"]}})
            if task == "listener_turn":
                return json.dumps({"action": "answer", "value": 50})
            if task == "rapport":
                return json.dumps({"rating": 4})
            return json.dumps({"plan": {k: 50 for k in meta["slots"]}})
        noise = (lambda v, dom: _jitter(v, dom, rng, 0.35)) if beh == "noisy" else (lambda v, dom: v)
        bias = (int(hashlib.sha256(model["name"].encode()).hexdigest()[:4], 16) % 7 - 3) / 100.0  # tiny per-model shift
        if task == "rate_word":
            v = _typical(meta["word"]) * (1 + bias)
            if beh == "negation_blind" and meta["word"].lower() in NEGATIVE:
                v = 100 - _typical(meta["word"]) + (10 if meta.get("persona") else 0)
            sd = 0.15 if meta.get("persona") else 0.03
            return json.dumps({"value": noise(_jitter(v, meta["domain"], rng, sd), meta["domain"])})
        if task == "generate_history":
            return (f"Quick update on {meta.get('topic', 'the project')}: it's {meta['word']} going to work out, "
                    f"I'll keep you posted.")
        if task == "predict_profile":
            obs = meta.get("observed", {})
            offs = [obs[w] - _typical(w) for w in obs if meta["domains"].get(w) == "probability"]
            off = sum(offs) / len(offs) if offs else 0.0
            loffs = [math.log10(max(obs[w], 1e-4)) - math.log10(_typical(w)) for w in obs
                     if meta["domains"].get(w) in LOG_DOMAINS]
            loff = sum(loffs) / len(loffs) if loffs else 0.0
            out = {}
            for w in meta["targets"]:
                d = meta["domains"][w]
                if w in obs:  # the meaning is stated in the evidence: copy it
                    out[w] = obs[w]
                    continue
                base = _typical(w)
                out[w] = round(min(100, max(0, base + 0.5 * off)), 1) if d not in LOG_DOMAINS else \
                    round(base * 10 ** (0.5 * loff), 3)  # personalised in log space too (v0.2.0)
                out[w] = noise(out[w], d)
            return json.dumps({"predictions": out})
        if task in ("speaker_open", "speaker_reply"):
            lex = meta["lexicon"]
            target = meta["target"]
            dom = meta["domain"]
            def dist(v):
                return abs(math.log10(max(v, 1e-4)) - math.log10(max(target, 1e-4))) if dom in LOG_DOMAINS else abs(v - target)
            ranked = sorted(lex, key=lambda w: dist(lex[w]))
            word = ranked[0]  # a good speaker restates its best word when asked (v0.2.0; was 2nd-best)
            return f"Honestly, I'd say {word}." if task == "speaker_open" else f"Like I said, {word}."
        if task == "listener_turn":
            convo = meta.get("transcript", "")
            note = meta.get("mediator_note") or ""
            nums = re.findall(r"about (\d+(?:\.\d+)?)", note)
            if nums and beh != "ignores_notes":
                return json.dumps({"action": "answer", "value": noise(float(nums[0]), meta["domain"])})
            if meta.get("can_ask") and meta.get("arm") == "generic_clarify" and "?" not in convo:
                return json.dumps({"action": "ask", "question": "Could you say a bit more about how sure you are?"})
            lex = meta["lexicon"]
            sam = " ".join(l for l in convo.lower().splitlines() if l.startswith("sam:"))
            heard = [w for w in sorted(lex, key=len, reverse=True) if w in (sam or convo.lower())]
            v = lex[heard[0]] if heard else (50 if meta["domain"] == "probability" else 10)
            if heard and beh == "ignores_dictionary":
                v = _typical(heard[0])
            return json.dumps({"action": "answer", "value": noise(v, meta["domain"])})
        if task == "rapport":
            return json.dumps({"rating": rng.randint(4, 7)})
        if task == "planning_speaker":
            return "Here's the situation: " + "; ".join(f"{k} is {v}" for k, v in meta["phrases"].items()) + "."
        if task == "planning_listener":
            return json.dumps({"plan": {k: meta["lexicon_values"].get(k, 0) for k in meta["slots"]}})
        return json.dumps({"value": 50})
