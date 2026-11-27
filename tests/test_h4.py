# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""H4 (decision 23) and the seen ledger."""
import json

import numpy as np
import pandas as pd

from mtrans import h4 as H4
from mtrans.config import load_config


def _fake(cfg, inflate_neg: float, persona_extra: float, seen_offset: float = 0.0):
    neg, pos = H4.words_by_polarity(cfg)
    rng = np.random.default_rng(1)
    human = pd.DataFrame([{"domain": "probability", "word": w, "value": v}
                          for w in neg + pos for v in rng.normal(20 if w in neg else 80, 5, 40)])
    med = H4.human_medians(human, neg + pos)
    rows = []
    for m in ("a", "b"):
        for w in neg + pos:
            for k in range(30):
                mode, rep = ("persona", 0) if k < 15 else ("neutral", 1 + k % 3)
                shift = (inflate_neg + (persona_extra if mode == "persona" else 0)) if w in neg else 0
                h = f"{m}{w}{k}".encode().hex()[:64].ljust(64, "0")
                rows.append({"model_id": m, "word": w, "domain": "probability", "context": "none",
                             "mode": mode, "repeat": rep, "valid": True, "request_sha256": h,
                             "value": float(np.clip(med[w] + shift + rng.normal(0, 3), 0, 100))})
    return pd.DataFrame(rows), human


def test_exact_sign_flip():
    assert H4.exact_sign_flip(np.full(8, 5.0)) == 1 / 256
    assert H4.exact_sign_flip(np.full(8, -5.0)) == 1.0


def test_h4_detects_planted_gap_and_null():
    cfg = load_config()
    llm, human = _fake(cfg, inflate_neg=30, persona_extra=15)
    t = H4.run_h4(cfg, llm, human, ledger=set())["tests"]
    assert (t["H4a_verdict"] == "supported").all() and (t["H4b_verdict"] == "supported").all()
    llm, human = _fake(cfg, inflate_neg=0, persona_extra=0)
    t = H4.run_h4(cfg, llm, human, ledger=set())["tests"]
    assert (t["H4a_verdict"] == "not supported").all() and (t["H4b_verdict"] == "not supported").all()
    # a gap smaller than the 10-point SESOI is not "supported"
    llm, human = _fake(cfg, inflate_neg=5, persona_extra=0)
    assert (H4.run_h4(cfg, llm, human, ledger=set())["tests"]["H4a_verdict"] == "not supported").all()


def test_h4_excludes_seen_answers(tmp_path):
    cfg = load_config()
    llm, human = _fake(cfg, inflate_neg=30, persona_extra=15)
    seen = set(llm["request_sha256"])
    r = H4.run_h4(cfg, llm, human, ledger=seen)
    assert len(r["tests"]) == 0 and r["status"]["confirmatory"]          # nothing unseen -> nothing tested
    r = H4.run_h4(cfg, llm, human, ledger=None)
    assert not r["status"]["confirmatory"]                               # no ledger -> exploratory only
    # ledger round trip from a cache folder and a calls.jsonl file
    h1, h2 = "ab" + "1" * 62, "cd" + "2" * 62
    (tmp_path / "cache" / "ab").mkdir(parents=True)
    (tmp_path / "cache" / "ab" / f"{h1}.json").write_text("{}")
    (tmp_path / "run" / "llm").mkdir(parents=True)
    (tmp_path / "run" / "llm" / "calls.jsonl").write_text(json.dumps({"request_sha256": h2}) + "\n")
    seen = H4.collect_seen([tmp_path / "cache", tmp_path / "run"])
    assert seen == {h1, h2}
    info = H4.write_ledger(tmp_path, seen)
    assert H4.load_ledger(tmp_path) == seen and info["n_requests"] == 2
