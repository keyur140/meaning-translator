# Changelog

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
*Conducted independently; not an official Brunel University London project.*

## Unreleased (the registered package v0.3.1 is unchanged)

- `scripts/collect_hosted.py`: collects the two hosted models' answers to the registered gate and Study 1 questions day by
  day, because Groq's free limit fell to 100 requests a day (`docs/ISSUES.md`, P10; `docs/DEVIATIONS.md`, row 1).
- Practice run of the local models on a Kaggle GPU with made-up people (`docs/ISSUES.md`, P11).
- Live page: progress of that collection, read from the public file `progress.csv` on the branch `progress`.

## 0.3.1 (2026-11-27): 20/80 split, larger models, benchmark

Researcher's decisions 26-28 (`docs/DESIGN_DECISIONS.md`).

- **20/80 split of the real respondents (decision 26).** `mtrans split` writes `osf/HUMAN_SPLIT.csv` (ids and part
  only, SHA-256 `de18db73...`). Non-strict runs load only the 20% explore part; the 80% confirm part loads only with
  `--strict`. `freeze` records the split file hash; strict mode refuses to run if it is missing or changed.
- **Exploratory run on the real 20%** (2026-11-20, run hash `6c26442a...`), reported in the OSF draft section 6.9.
- **Study 2 minimum spread (decision 27).** A word on which every person gave the same answer had SD 0 and an
  infinite standardised error; each word's SD is now at least the smallest non-zero word SD in its domain.
- **Two larger hosted models (decision 28):** `openai/gpt-oss-120b` and `qwen/qwen3.8-27b` on Groq join Studies 1
  and 3 (6 models). Both passed the known-answer gate 40/40 before registration. Strict mode checks hosted models by
  name, since their weights cannot be pinned.
- **Free-tier rate limits (issue P9).** On HTTP 429 with a used-up daily quota the client now waits until the quota
  resets (at most 24 h) instead of failing; `max_retries` raised to 10. Waiting never changes an answer.
- **Benchmark.** `benchmark/`: the 50 known-answer games (no human data) and a leaderboard of 6 models.
- **Audit script.** `scripts/audit_prereg.py` checks the preregistration text against `config/study.yaml`, every
  zip against its `.sha256`, and the author line and no-email rule in every text file.
- OSF draft v0.3.1: stale statements about real-data access corrected; Illinois hash filled in.

## 0.3.0 (2026-11-14): H4, seen ledger, pinned Illinois hash

Researcher's decisions 22-25 (`docs/DESIGN_DECISIONS.md`).

- **H4 (new confirmatory hypothesis, decision 23).** Open models read negative probability words ("probably not",
  "unlikely", ...) higher than people do (H4a: mean word gap > 10 points), and more so as a persona (H4b).
  Exact sign-flip tests over the 8 words, Holm across models. Each word is summarised by the median gap of its
  answers (decision 25). `src/mtrans/h4.py`; results `s1_H4_negative_words.csv`, `s1_H4_word_gaps.csv`,
  `s1_H4_status.json`; a report section.
- **Seen ledger.** `mtrans ledger` writes `osf/SEEN_REQUESTS.sha256`: the SHA-256 of every model request made
  before registration (4,655 requests from every run on the build machine: pilot, gates, the stopped standard
  run, synthetic validation). It only grows; `freeze` adds the local cache and runs and writes the ledger hash
  into FREEZE.json; strict mode refuses to run if it is missing or changed. H4 uses only answers not in it.
- **Illinois hash pinned** (`61f38051...`). The file was downloaded by `fetch` and checked only for its column
  names and row count (74 rows); it was not analysed.
- **Licence fix.** `package` never includes data files marked `bundled: false` (the Illinois file), even after
  `fetch` has saved them. Before, a fetch followed by a package would have redistributed it.
- **Synthetic validation:** new world W6 (every model negation-blind) with checks that H4a and H4b are
  supported, and a W1 check that H4a is not. The first v0.3.0 run found that word MEANS fake H4b near the 0%
  floor (issue V4; kept in `validation/history/`); with medians, 33 of 34 checks pass (only W2, by design).
  A W1 check "H4b not supported" was added after that finding and is marked as such. Neutral repeats in the
  validation budget rose from 1 to 3 so that H4b can be computed.
- Tests: `tests/test_h4.py` (3), `test_package_never_contains_non_redistributable_data`; strict-mode test no
  longer depends on Illinois being unpinned (32 pass).
- Bigger models (decision 24, renew the Groq key for 70B): not yet run; the key on the build machine had
  expired. The standard-budget Study 1 check stopped after a machine restart (see `docs/ISSUES.md` P7).

## 0.2.2 (2026-11-07): fixes from the real-model pilot

- **Qwen3 thinking switched off at the server.** The first real-model pilot (Ollama 0.40.15, CPU) showed that
  Ollama ignores the "/no_think" text switch: Qwen3 kept thinking (about 190 hidden tokens per answer, about
  10 times slower) and its first 6 gate answers were all empty JSON (`{}`). The client now also sends
  `reasoning_effort: "none"` for Qwen-family Ollama models (`llm/client.py`). The field is part of the hashed
  request, so old cached answers are never reused. Implements the existing setting `generation.disable_thinking`;
  no scientific choice changed. Approved by the researcher on 2026-11-07. Test:
  `test_qwen_thinking_is_switched_off_at_the_server`.
- **Translator note wording** (researcher's decision 18). The note ended "Do you want to confirm with Sam?"
  even on final "answer now" turns where asking is not allowed, which left it unclear which number to give.
  The question is now added only when the listener may ask (`study3.mediator_note(..., can_ask=)`; Study 3
  final turns, planning task and gate note games).
- **Believable gate notes** (decision 18). A note value is redrawn if it is not believable for its word: "fractions
  of" < 1, other count words >= 1, "dozens" >= 12, "scores of" >= 20, "hundreds of" >= 100 (`gate.plausible_note`).
  The redraw uses its own random stream, so every other gate game is identical to v0.2.1 (checked). 2 of 13 note
  games changed in the first pass (for example "some" meetings = 0.82 became 1.68) and 2 more with the
  number-word floors.
- **Leak scan** (decision 21). The target-phrase check no longer reads the listener's own chat lines: in the pilot,
  Gemma as listener asked "are you thinking around a 60% chance?", its guess equalled the target, and the scan
  counted that as a leak (4 of 503 prompts, failing H3 precondition P3). Rescanning those prompts with the fix: 0 leaks.
- Decision 20: the 90% gate line and the four models stay as registered.
- OSF draft section 6.7: the pilot and what it showed (including the "probably not" observation), disclosed before
  registration.
- Tests: `test_qwen_thinking_is_switched_off_at_the_server`, `test_note_wording_and_plausible_gate_notes`,
  `test_leak_scan_ignores_the_listeners_own_guess` (28 pass).
- Synthetic validation re-run on v0.2.2 (`validation/20261107_v0.2.2_exploratory_synthetic/`, hash `e6bfa24a...`):
  29 of 30 checks, with the same result for every check as on v0.2.1 (W2 stays FAIL by design).
- `docs/PROJECT_BRIEF.pdf` still describes v0.2.1 and was not regenerated.

## 0.2.1 (2026-11-05): task-success rule for H3

- Researcher's decision 14: H3 is "practically meaningful" only if dz ≤ −0.15 AND task success is higher with
  the translator than with the reminder (one-sided sign-flip, p < .05). `study3.practically_meaningful_requires_success`.
  Reported in `results/s3_primary_status.json` (`task_success`).
- Synthetic validation re-run on this code; one new check (W2 not "practically meaningful"), added after the
  v0.2.0 finding and marked as such.
- Preregistration v0.2 replaces the v0.1 draft (decision 15).

## 0.2.0 (2026-11-05): safeguards, validation, OSF-ready

Lessons from the researcher's earlier studies, turned into code. No hypothesis was changed.

Added
- Known-answer gate run before any study (`mtrans gate`; part of every `run`). 40 calibration games per
  model from synthetic dictionaries; pass line 90% (researcher's decision 10). Study 2 predictors also play
  10 evidence-copy games.
- Only models that pass the gate and do not collapse count in the primary H3 test; H3 with all models is a
  sensitivity analysis (decision 11).
- Answer-collapse rule: more than 95% identical answers = collapsed (decision 12), for Study 1 personas,
  Study 2 predictions, Study 3 listener answers and rapport.
- Pre-registered preconditions for H3 (P1 eligible model, P2 manipulation check, P3 no leaks) and verdict
  wording: supported / equivalent (smaller than the SESOI) / inconclusive / uninformative.
- Prompt-leak scan of every listener prompt; independent recomputation of key numbers
  (`results/selfcheck.json`).
- Study 1 direction check (high words read higher than low words) for each model.
- Strict mode (`run --strict`), `drift`, a richer `freeze` (model digests, environment), deterministic
  `package` with zip SHA-256 and a content hash, Dockerfile.
- `pilot` command: gate + pilot with the real models on synthetic people (decision 13).
- `validate-synthetic`: 5 fake worlds with pre-stated checks, a re-execution check, false-positive and
  power simulations, figures and a hashed report.
- Reports: status at a glance, gate chart, preconditions, collapse tables, MDE next to every test,
  chance levels (Study 1 random answers, Study 3 random guess), a worked example.
- Docs: ISSUES.md, GLOSSARY.md, DEVIATIONS_TEMPLATE.md, this changelog, project brief, preregistration v0.2.

Changed
- Mock model: behaviours for validation (good, ignores_notes, ignores_dictionary, collapse, noisy); the
  speaker restates its best word when asked; quantity predictions use the person's evidence; the listener
  only matches words in the speaker's lines (it could match "likely" in its own question before).
- Synthetic people: a `no_gap` world, and a clearer planted quantity gap in the `gap` world.
- `estimate` counts the gate and all three Study 2 conditions (it undercounted the shuffled-history
  control).

## 0.1.1 (2026-10-26)
- Author attribution everywhere (name, ORCID, affiliations, independence note).

## 0.1.0 (2026-10-25)
- First complete package: Studies 1-3, hashing, run folders, reports, OSF draft, design decisions log.
