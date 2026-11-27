# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Unit tests for hashing, parsing and statistics."""
import numpy as np

from mtrans import stats as S
from mtrans.hashing import canonical_json, merkle_root, sha256_json, sha256_text
from mtrans.parse import clean_agent_message, contains_number, parse_value, redact_numbers


def test_sha256_known_vector():
    assert sha256_text("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_canonical_json_is_order_independent():
    assert sha256_json({"a": 1, "b": [1, 2]}) == sha256_json({"b": [1, 2], "a": 1})
    assert canonical_json({"x": float("nan")}) == '{"x":null}'


def test_merkle_root_changes_when_any_file_changes():
    a = {"f1": "00", "f2": "11"}
    b = {"f1": "00", "f2": "12"}
    assert merkle_root(a) != merkle_root(b)


def test_parse_value():
    assert parse_value('{"value": 75}') == (75.0, "json")
    assert parse_value('<think>maybe 3</think>```json\n{"value": "80%"}\n```') == (80.0, "json")
    assert parse_value("I'd say 60") == (60.0, "regex")
    assert parse_value("between 60 and 70")[1] == "failed"


def test_number_rules():
    assert contains_number("about 70%")
    assert contains_number("seventy percent")
    assert not contains_number("probably, a couple of days, hundreds of people")
    assert "70" not in redact_numbers("maybe 70% honestly")
    assert clean_agent_message("**Sam:** \"Probably.\"", "Sam") == "Probably."


def test_pair_stats():
    st = S.pair_stats(np.array([0, 10, 20]), threshold=10)
    assert st["n_pairs"] == 3
    assert st["median_gap"] == 10
    assert abs(st["mismatch_rate"] - 1.0) < 1e-12


def test_holm():
    adj = S.holm([0.01, 0.04, 0.03])
    assert np.allclose(adj, [0.03, 0.06, 0.06])


def test_sign_flip_detects_effect_and_null():
    rng = np.random.default_rng(1)
    d = rng.normal(-0.5, 1, 200)
    assert S.sign_flip_test(d, 2000, np.random.default_rng(2), "less") < 0.01
    z = rng.normal(0, 1, 200)
    assert S.sign_flip_test(z, 2000, np.random.default_rng(3), "less") > 0.01


def test_shrunk_person_map_recovers_and_shrinks():
    x = np.array([10, 30, 50, 70, 90.0])
    a, b = S.shrunk_person_map(x, x + 5, lam=0.0)
    assert abs(a - 5) < 1e-9 and abs(b - 1) < 1e-9
    a2, b2 = S.shrunk_person_map(x, x + 5, lam=5.0)
    assert 0 < a2 < 5  # shrunk toward "average person"


def test_rng_streams_are_reproducible_and_independent():
    a = S.rng_for(1, "x").random(3)
    b = S.rng_for(1, "x").random(3)
    c = S.rng_for(1, "y").random(3)
    assert np.allclose(a, b) and not np.allclose(a, c)


def test_auc():
    assert S.auc([0.1, 0.2, 0.8, 0.9], [0, 0, 1, 1]) == 1.0
