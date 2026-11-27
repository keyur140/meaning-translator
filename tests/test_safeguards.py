# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""v0.2.0 safeguards: known-answer gate, answer-collapse rule, prompt-leak scan,
MDE, strict mode, drift check and the deterministic package."""
import json

import numpy as np
import pytest

from mtrans import cli
from mtrans.config import PROJECT_ROOT, load_config
from mtrans.gate import build_games, run_gate
from mtrans.llm.client import LLMClient
from mtrans.prompts import render
from mtrans.quality import judge
from mtrans.runlog import Run
from mtrans.selfcheck import listener_leaks
from mtrans.stats import mde_dz, power_paired
from mtrans.study3 import ARM_INSTRUCTIONS, lexicon_text, mediator_note


def _cfg(**ov):
    return load_config(None, {"use_mock_models": True, **ov})


def test_collapse_rule_threshold():
    cfg = _cfg()
    assert judge(cfg, [50] * 96 + [40] * 4)["collapsed"]          # 96% identical > 95%
    assert not judge(cfg, [50] * 95 + [40] * 5)["collapsed"]      # exactly 95% is not "more than"
    assert not judge(cfg, [50] * 5)["judged"]                     # too few answers to judge


def test_mde_matches_registered_power():
    # the registration: dz = 0.15 needs 483 trials for 95% power, one-sided alpha .05
    assert abs(power_paired(483, 0.15, 0.05, "less") - 0.95) < 0.003
    assert abs(mde_dz(483, 0.05, 0.95, "less") - 0.15) < 0.002
    assert mde_dz(500, 0.05, 0.80) < 0.15


def _trial():
    return {"trial_id": "T", "domain": "probability", "target": 72.0, "anchor_word": "likely",
            "speaker_lex": {"likely": 72.0, "probably": 66.0}, "listener_lex": {"likely": 60.0, "probably": 66.0}}


def test_leak_scan_detects_and_passes():
    cfg = _cfg()
    t = _trial()
    sysm = render("listener_system", name="Alex", partner="Sam", lexicon=lexicon_text(cfg, t["listener_lex"], "probability"),
                  situation="x", arm_instructions=ARM_INSTRUCTIONS["no_help"])
    clean = sysm + render("listener_turn", transcript='Alex: "?"\nSam: "Honestly, likely."', mediator_block="",
                          turn_instructions="answer")
    assert listener_leaks(cfg, clean, "", t, "no_help") == []
    # a note is allowed in a mediator arm, even though it contains the speaker's meaning
    note = "\n" + mediator_note(cfg, ["likely"], t["speaker_lex"], "probability") + "\n"
    med = sysm + render("listener_turn", transcript='Alex: "?"\nSam: "Honestly, likely."', mediator_block=note,
                        turn_instructions="answer")
    assert listener_leaks(cfg, med, note, t, "mediator_oracle") == []
    # ... but not in a control arm
    assert "note_outside_mediator_arm" in listener_leaks(cfg, med, note, t, "no_help")
    # the speaker's dictionary or target must never reach the listener
    leaky = clean + [{"role": "user", "content": '"likely" = about 72 (percent chance (0-100)) and a 72% chance'}]
    found = listener_leaks(cfg, leaky, "", t, "no_help")
    assert "target_phrase" in found and "speaker_dictionary:likely" in found
    # numbers in the speaker's chat line are a leak
    num = sysm + render("listener_turn", transcript='Sam: "about 72 percent"', mediator_block="", turn_instructions="a")
    assert "number_in_speaker_line" in listener_leaks(cfg, num, "", t, "no_help")


def test_gate_games_are_fixed_and_synthetic():
    cfg = _cfg()
    g1, g2 = build_games(cfg), build_games(cfg)
    assert json.dumps(g1, sort_keys=True) == json.dumps(g2, sort_keys=True)
    core = [g for g in g1 if g["kind"] != "evidence"]
    assert len(core) == 40
    tol = cfg.raw["study3"]["success_tolerance"]["probability"]
    for g in g1:
        if g["kind"] == "note" and g["domain"] == "probability":
            assert abs(g["note_value"] - g["lexicon"][g["word"]]) >= 2 * tol - 1e-9


@pytest.mark.parametrize("behaviour,should_pass", [("good", True), ("ignores_notes", False), ("collapse", False),
                                                   ("noisy", False), ("ignores_dictionary", False)])
def test_gate_catches_bad_models(tmp_path, monkeypatch, behaviour, should_pass):
    monkeypatch.setenv("MTRANS_CACHE_DIR", str(tmp_path / "cache"))
    cfg = _cfg(mock_behaviour={"llama3.1-8b": behaviour})
    run = Run(cfg, runs_dir=tmp_path / "runs", label="g")
    res = run_gate(cfg, run, LLMClient(cfg, run))
    assert ("llama3.1-8b" in res["passed"]) is should_pass
    assert {"qwen3-8b", "gemma3-12b", "olmo2-7b"} <= set(res["passed"])


def test_strict_mode_refuses(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "_freeze_path", lambda: tmp_path / "FREEZE.json")
    cfg = _cfg()
    probs = cli.strict_problems(cfg)
    assert probs and "FREEZE.json" in probs[0]
    assert cli.main(["freeze", "--mock", "--budget", "full"]) == 0
    probs = cli.strict_problems(load_config(None, {"use_mock_models": True, "study.budget": "full"}))
    assert any("mock" in p for p in probs)                         # mock models are never confirmatory
    unpinned = load_config(None, {"use_mock_models": True, "study.budget": "full"})
    unpinned.registry["illinois"]["files"]["probability"]["expected_sha256"] = None
    assert any("illinois" in p for p in cli.strict_problems(unpinned))   # unpinned data are refused
    # drift: unchanged setup -> no hard drift; a changed config -> drift
    rows = cli.drift_report(load_config(None, {"use_mock_models": True, "study.budget": "full"}))
    assert all(r["status"] in ("OK", "DIFFERS (warning)") or r["item"].startswith("data") for r in rows), rows
    rows = cli.drift_report(load_config(None, {"use_mock_models": True, "study.budget": "full",
                                               "study3.sesoi_dz": 0.2}))
    assert any(r["status"] == "CHANGED" and r["item"].startswith("config") for r in rows)


def test_package_is_deterministic(tmp_path):
    a = cli.build_package(PROJECT_ROOT, tmp_path / "a.zip", "mt")
    b = cli.build_package(PROJECT_ROOT, tmp_path / "b.zip", "mt")
    assert a["zip_sha256"] == b["zip_sha256"] and a["content_hash"] == b["content_hash"]
    import zipfile
    names = zipfile.ZipFile(tmp_path / "a.zip").namelist()
    assert not any("/runs/" in n or "/cache/" in n or n.endswith("/.env") or "__pycache__" in n for n in names)
    assert "mt/src/mtrans/gate.py" in names


def test_note_wording_and_plausible_gate_notes():
    """v0.2.2 (researcher, 2026-11-07): no "confirm?" question when the listener cannot ask, and
    gate notes must be believable counts."""
    from mtrans.gate import build_games, plausible_note
    from mtrans.study3 import mediator_note
    cfg = load_config()
    ask = mediator_note(cfg, ["probably"], {"probably": 70.0}, "probability", can_ask=True)
    final = mediator_note(cfg, ["probably"], {"probably": 70.0}, "probability", can_ask=False)
    assert "confirm" in ask and "confirm" not in final and "about 70" in final
    for g in build_games(cfg):
        if g["kind"] == "note":
            assert plausible_note(g["domain"], g["word"], g["note_value"]), g
    assert not plausible_note("quantity", "some", 0.8) and not plausible_note("quantity", "dozens", 5)
    assert plausible_note("quantity", "fractions of", 0.5) and not plausible_note("quantity", "fractions of", 2)


def test_leak_scan_ignores_the_listeners_own_guess():
    """v0.2.2 (researcher's decision 21, 2026-11-07; pilot issue P4): a listener that guesses the target in its
    own question has not been shown hidden information. The same phrase from anyone else is still a leak."""
    from mtrans.selfcheck import listener_leaks
    cfg = load_config()
    trial = {"domain": "probability", "target": 60.0, "speaker_lex": {}, "listener_lex": {}}
    own = [{"role": "user", "content": 'Alex: "Are you thinking around a 60% chance?"\nSam: "Yeah, about right."'}]
    hidden = [{"role": "system", "content": "Sam is thinking of a 60% chance."}]
    assert "target_phrase" not in listener_leaks(cfg, own, "", trial, "no_help")
    assert "target_phrase" in listener_leaks(cfg, hidden, "", trial, "no_help")


def test_package_never_contains_non_redistributable_data():
    """v0.2.3: after `mtrans fetch`, the Illinois file (no licence; bundled: false) must stay out of the package."""
    files = {p.relative_to(PROJECT_ROOT).as_posix() for p in cli.package_files(PROJECT_ROOT)}
    assert "data/raw/illinois_words.csv" not in files
    assert "data/raw/zonination_probly.csv" in files
