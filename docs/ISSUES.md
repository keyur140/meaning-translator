# Known issues and validation findings

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
*Conducted independently; not an official Brunel University London project.*

Everything the checks found, including what was fixed, so nothing is hidden. Status: OPEN (needs the
researcher), FIXED, or ACCEPTED (a known limitation, reported).

## Findings of the synthetic validation (v0.2.0-v0.3.0)

The pre-stated checks were written before any fake world ran. The first two passes used the quick
setting; their results are kept in `validation/history/`.

| # | Found in | What happened | Cause | Action | Status |
|---|---|---|---|---|---|
| V1 | Pass 1, W1 | H1 not supported for Zonination quantity (rate 0.54, p = .08) | The fake world planted a quantity gap too small to detect with 45 fake people (true rate about 0.54, close to the 0.5 null). The pipeline gave the right answer for that world | Planted a clear quantity gap in the `gap` world (person level SD 0.1 -> 0.2, noise 0.15 -> 0.2, log10 units). No analysis code changed | FIXED (world) |
| V2 | Pass 1, W1 | Study 2 predictions flagged as collapsed for all predictors | The mock model's quantity predictions ignored the person (always the typical value). The collapse rule caught it correctly | Mock now uses the person's evidence for quantity too. No analysis code changed | FIXED (mock) |
| V3 | Passes 1-2, W2 | H3 "supported" in the world where everyone means almost the same | Not a bug. Standardized error divides by the human SD, which is tiny when people agree, so a raw gap of a few points (one 5-point rounding step) becomes a large standardized error that the translator removes. The mock speaker also chose its second-best word when asked to clarify (pass 1), fixed in pass 2 | Kept the pre-stated check and its FAIL. Raw errors and task success are reported next to standardized error; limitation 6 added to the preregistration. The researcher decided (decision 14) that "practically meaningful" also needs a task-success gain; implemented in v0.2.1 and the validation re-run. The original check stays FAIL (H3 is still "supported" in W2, as the standardized test is unchanged); a new check, added after this finding and disclosed, tests that W2 is not called practically meaningful | RESOLVED (decision 14) |
| V4 | v0.3.0 first run, W1 | H4b "supported" for gemma3-12b (Holm p = .047) although no mock model has a persona effect | Floor effect: persona answers are more spread out, and near 0% the spread can only go up, so the MEAN of a low word rises. Real models would show the same artefact | H4 now summarises each word by the MEDIAN gap of its answers; check "W1: H4b NOT supported for any model" added after this finding and marked as such. First run kept in `validation/history/20261114_v0.3.0_first_run_mean_gap/`. Re-run: 33 of 34 checks (only W2, by design) | FIXED (v0.3.0; decision 25) |

## Other known issues

| # | Issue | Status |
|---|---|---|
| K1 | The mock listener never asks a clarifying question (its rule checks for "?" in the conversation, which the opening question already contains), so `generic_clarify` equals `no_help` in mock runs. Real models do ask. Mock output is never data | ACCEPTED (mock only) |
| K2 | The Illinois dataset could not be downloaded from the build sandbox; `fetch` gives manual instructions and a column check. Its hash must be pinned before freezing | OPEN (researcher, step 5) |
| K3 | Real models were not run during development (no GPU in the build environment). The pilot with real models on synthetic people (decision 13) is the first real-model test | DONE 2026-11-07 (see P-findings below) |
| K4 | The zip SHA-256 can differ across zlib versions even with identical files; the content hash (Merkle root of the files) does not. Register both | ACCEPTED |
| K5 | During v0.1.0 development the assistant ran Study 1 once on the bundled Zonination data; outputs were never shown to the researcher (disclosed in the preregistration, 3.1) | ACCEPTED (disclosed) |
| K6 | The H1 bootstrap test is conservative when the null is exactly true (see validation S2): fewer false positives than 5%, slightly less power near the null | ACCEPTED (reported) |

## Findings of the real-model pilot (2026-11-07, synthetic people only)

| # | What happened | Cause | Action | Status |
|---|---|---|---|---|
| P1 | Qwen3 returned empty JSON (`{}`) in all 6 gate answers it gave before the run was stopped, and each answer took 60-120 s on CPU | Ollama 0.40.15 ignores the "/no_think" text switch, so Qwen3 kept thinking and the JSON grammar sometimes cut the answer | Client sends `reasoning_effort: "none"` for Qwen on Ollama (v0.2.2). Answers now take about 4 s and parse. Researcher approved | FIXED (v0.2.2) |
| P2 | All four models failed the 90% gate (Gemma 65%, OLMo 70%, Llama 75%, Qwen 78%). Weakest part: note games, where models mostly kept their own reading (Gemma 12 of 13) | Partly the prompt: the note asked "Do you want to confirm?" when asking was not allowed, and some synthetic note values were not believable | Researcher's decision 18: wording fixed, believable notes, 90% line unchanged. Gate rerun: Llama 87.5%, Qwen 80%, OLMo 72.5%, Gemma 62.5% (note games 77%, 69%, 85%, 0%). Still no model passes. Decisions 19-20: keep the 90% line and the four models; register as is | ACCEPTED (researcher) |
| P3 | Gemma 3 12B ran out of memory with 2 parallel requests on a 15 GB machine (runner killed, retried) | Memory | Each failed call was retried and then answered (0% unreadable for Gemma). The full pilot runs with OLLAMA_NUM_PARALLEL=1 | ACCEPTED (machine) |
| P4 | Prompt-leak scan flagged 4 of 503 listener prompts (`target_phrase`), which failed H3 precondition P3 | All 4 are Gemma conversations where the listener itself asked "are you thinking around a 60% chance?" and its guess equalled the target. The scan also reads the listener's own lines, so it counts the listener's guess as a leak | Researcher's decision 21: the target-phrase check skips the listener's own chat lines. Rescanning the pilot's 503 listener prompts with the fixed scan: 0 leaks | FIXED (v0.2.2) |
| P5 | Study 1 direction check failed for 3 of 4 models; all 4 read "probably not" as 60-75% | Model behaviour (prompt checked word for word); persona mode makes it worse | Disclosed in the preregistration (section 6.7) as a pilot observation, at the researcher's request | ACCEPTED (disclosed) |
| P6 | The collapse rule was not judged in the pilot | The pilot budget gives fewer than `collapse_min_answers` (10) answers per item | None needed: it is judged at the standard and full budgets | ACCEPTED |
| P7 | (2026-11-14) The standard-budget Study 1 check on synthetic people stopped after about 600 calls | The cloud build machine restarts when the session is idle; about 13,700 new calls would take days there | Not finalised; its requests are in the seen ledger. The researcher can run it locally (`./run.sh pilot --budget standard --studies 1`); `freeze` then adds those requests to the ledger | OPEN (researcher) |
| P8 | (2026-11-14) Groq API key on the build machine had expired, so the 70B comparison models were not run | Expired key | Decision 24: the researcher renews the key. Hosted weights cannot be pinned by digest (reported) | OPEN (researcher) |

## P9 (2026-11-27) Hosted free tier has a daily request cap: FIXED in 0.3.1
Groq's free tier allows 1,000 requests per day and 8,000 tokens per minute per model (response headers, 2026-11-20).
A full run needs roughly 19,000-31,000 requests per hosted model. Before the fix, a used-up daily quota would have made
every call fail after its retries. Now the client reads `x-ratelimit-reset-requests` / `Retry-After` and pauses until
the quota resets (at most 24 h). The researcher chose to stay on the free tier and run slowly (2026-11-27).


## P10 (2026-12-22) Groq's free limit fell from 1,000 to 100 requests a day: answers are collected day by day, OPEN (running)
**What happened.** On 2026-12-21 Groq's response headers showed 100 requests per day per model on the free tier (1,000 on
2026-11-20, see P9), and at most 10 per minute. One hosted model needs roughly 14,000-27,500 different requests for the
whole registered run, so the run cannot finish in one sitting. The researcher chose to stay on the free tier with the
registered models (2026-12-21) instead of paying or running downloadable copies of the two models.

**What is done.** Since 2026-12-22 `scripts/collect_hosted.py` asks the two hosted models the registered questions that
need no survey answers (the 40 known-answer games and the 8,446 different Study 1 questions), as many as the daily limit
allows, and keeps the answers in the study's answer cache. The registered strict run reads them from there later.

**What changes and what does not.** The questions, models, settings, seeds, sample and tests are the registered ones. What
changes is the procedure: these answers are requested over months and before `run --strict` starts, by a script that is
not part of the registered package. This is logged as a deviation in [`DEVIATIONS.md`](DEVIATIONS.md).

**Safeguards.**
- The script uses the functions of the registered version and refuses to start if the analysis fingerprint differs from
  `osf/FREEZE.json`. It loads no survey answers. It prints counts and the gate score, never a Study 1 answer.
- The requests are the registered run's own: for each hosted model all 8,486 request fingerprints are identical to those
  the registered run would send (checked with the package versions in `osf/FREEZE.json`). None of the Study 1 requests is
  in the list of requests made before registration, so H4 can use them as registered.
- The Study 1 questions are asked in one fixed random order, the same for both models, so that a change on the provider's
  side would touch all words alike. (The first 24 and 26 of them, on 2026-12-22, were asked in the registered order.)
- Every answer is logged with its time, the model name and `system_fingerprint` the provider reports, and the SHA-256 of
  the request and the answer.
- Hosted weights cannot be pinned. As a check for a changed model, the 80 gate requests of 2026-11-20 were asked again on
  2026-12-22: 77 answers were word for word the same and 3 (gpt-oss-120b) worded an opening sentence differently; no
  decision and no number changed, and both models again passed 40 of 40 games. The gate will be repeated about once a
  month while the collection runs.

**Known risk.** If the provider changes or retires one of the two models before the end, that will be reported here, and
missing answers will not be filled from another source without a disclosed change.

**2026-12-23.** Only 11 of the 100 daily requests were left for Qwen 3.8 27B when the second session started, about 24 hours
after the first, while gpt-oss-120b had 97. The study's script had not run in between, so something else used the account.
The same script now also spaces its requests to 10 per minute; the questions are unchanged.

## P11 (2026-12-22) Practice run of the four local models on a Kaggle GPU, made-up people only: DONE
The registered package ran on a Kaggle machine with two T4 GPUs and Ollama 0.40.15. `drift` reported NO DRIFT (code, data,
weights of the four local models, package versions). Run hash `7055b21f1dabd16f7195d72f4e517b0535044d1bce93ba881002ec4e35e115f5`.
- **Stop and resume.** A run stopped on purpose was resumed and kept its 90 answers. Repeating the finished run from the
  cache made 0 new model calls and gave 33 of 33 identical result files.
- **Answers asked again without the cache are not all identical.** 1,552 of 1,590 answers (97.6%) were the same; the cause of
  the other 38 was not examined. Exact repetition of a run therefore rests on the saved answer cache, which will be
  published with the results, not on asking the models again.
- **Gate.** Correct games out of 40: Llama 34, Qwen3 8B 30, OLMo 30, Gemma 24. All four are below the 36 needed, as before
  registration.
- **Time.** The local part of the registered run should take roughly 23 hours (scaled up from this run), so two or three
  Kaggle sessions of at most 12 hours.

## V5 (2026-11-27) Validation worlds assumed four models: FIXED in 0.3.1
The first v0.3.1 synthetic validation (kept in `validation/history/20261127_v0.3.1_first_run_6_models`) failed 13 of 34
checks because decision 28 added two hosted models while the fake worlds (and checks such as "all 4 models ...") were
defined for the four local models; the hosted models ran as "good" mocks in every world. The worlds now use only the four
local models, so each pre-stated check keeps its meaning. No check, threshold or analysis changed. Re-run: 33/34 (W2 fails
by design, as in every earlier version), validation hash `e5668df6...`.
