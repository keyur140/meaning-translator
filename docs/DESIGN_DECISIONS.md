# Design decisions log

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
**Affiliations:** (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher
*Conducted independently; not an official Brunel University London project.*

This file records who made each scientific choice, when, and why. The
researcher (KEYUR SHAILESHKUMAR PATEL) made every decision in Part A. Claude, the AI coding
assistant that built the software, proposed the options and a recommendation
for each one. Part B lists the remaining defaults Claude set while building.
The researcher should review Part B and confirm or change each item before the
confirmatory run. Every value lives in `config/study.yaml` (marked `# DECISION`)
or `config/lexicon.yaml`. Any change alters the config SHA-256 that is stamped
on every run.

## Standing constraints (set by the researcher, project instructions)

- Fully computational: no human participants are recruited or contacted.
- Empirical and open science: open-source models, no-cost runs, OSF preregistration.
- SHA-256 hashing of data, code, prompts, configuration and outputs.
- Strict, rigorous and reproducible: every run saves its configuration, seeds, logs and reports.
- The researcher keeps the scientific judgment. The assistant asks before it fixes any design choice.

## Part A: decisions made by the researcher (2026-10-25, UTC)

| # | Question | Options offered | Researcher's choice | Time (UTC) |
|---|---|---|---|---|
| 1 | Which data should Study 1 rest on? | Human data + LLM comparison; human data only; LLM-simulated only | **Human data + LLM comparison**: public human datasets give real pseudo-pairs, and open LLMs answer the same items as a comparison population | 03:39:58 |
| 2 | Which vague words? | Benchmarked core + exploratory extras; benchmarked only; topic's six words only | **Benchmarked core + exploratory extras**: 17 probability and 10 quantity words are confirmatory; time, urgency, sincerity and commitment phrases are exploratory (LLM only) | 03:40:21 |
| 3 | Which models, and how are they run? | 4 local models via Ollama; same families via a free hosted API; one small local model | **4 local models via Ollama**: Llama 3.1 8B, Qwen3 8B, Gemma 3 12B, OLMo 2 7B (exact weight digests recorded) | 03:40:51 |
| 4 | Ground truth for "private meanings" in Study 2? | Real profiles with generated messages; fully simulated personas; real public text with no ground truth | **Real profiles, generated messages**: each simulated person carries one real human's ratings. Caveat: the messages are LLM-written, so the result is an upper bound | 03:41:44 |
| 5 | Study 3 task? | Number-passing game; joint planning task; game primary + planning secondary | **Game primary, planning secondary** (the planning task is exploratory) | 03:42:00 |
| 6 | Mismatch threshold? | 10 pts / factor 2; 15 pts / factor 2; 5 pts / factor 1.5 | **5 percentage points / factor 1.5** (a gap at or above this counts as a mismatch). This is also the Study 3 success tolerance | 03:45:52 |
| 7 | Smallest effect size of interest (SESOI) for Study 3? | dz 0.20 (272 trials); dz 0.15 (483 trials); dz 0.30 (122 trials) | **dz = 0.15**, which needs 483 trials for 95% power at one-sided alpha .05. Rounded up to **500 trials** | 03:46:30 |
| 8 | Where does the mediator get its predicted meanings? | One pre-chosen LLM; simple statistical baseline; both as separate arms | **Both, as separate arms**: `mediator_predicted` uses Qwen3 8B's Study 2 predictions, and `mediator_stat` uses the person-offset model | 03:47:21 |
| 9 | Add a generic-dictionary mediator arm? | Add generic arm; add generic + placebo arms; keep 5 arms | **Add generic arm**: `mediator_generic` shows what people on average mean. Personal vs generic becomes a pre-registered secondary contrast | 03:50:32 |

Note added after decision 6: people mostly answer probability items in steps
of 5, so at a 5-point threshold almost any two different answers count as a
mismatch. Claude therefore added a pre-registered multiverse/sensitivity
analysis (thresholds of 10 and 15 points, factors of 2 and 3, each with and
without exclusions). It shows whether the H1 conclusion depends on the threshold.

Scientific controls Claude added after the researcher asked for maximum
rigor ("go fully genius"). They do not change any hypothesis the researcher chose:
- Study 2 **shuffled-history control (H2d)**: the same messages carry another
  person's numbers. It tests whether the LLM uses person-specific evidence.
- Study 2 **no-history control (H2c)**: it tests whether the LLM uses the evidence at all.
- Study 1 **multiverse** across thresholds and exclusion rules.
- Study 3 **Monte Carlo bounds** (no LLM) and **TOST equivalence** against the SESOI, so null results can be interpreted.
- An **open-data export** (`mtrans export`) that strips raw rows the data licences do not allow to be redistributed.

## Part A2: decisions made by the researcher for v0.2.0 (2026-11-05, UTC)

After reading seven of the researcher's earlier studies (music preprint, Replication Oracle, AI-to-learner
ECG, Monoculture Alarm, MEWS, WakeUpEngine, Regional Opportunity Finder), Claude proposed safeguards
learned from them and asked four questions (two more followed the validation). The researcher chose:

| # | Question | Options offered | Researcher's choice | Time (UTC) |
|---|---|---|---|---|
| 10 | How strict should the known-answer gate be? | 80% of games; 90% of games; 70% of games | **90% of calibration games** (36 of 40). Stricter than Claude's recommendation (80%) | 19:08:21 |
| 11 | Which models count in the primary Study 3 test? | Passing models only, all shown; all models, gate as a label | **Passing models only, all shown**: H3 uses models that pass the gate and do not collapse; H3 with all models is a sensitivity analysis | 19:09:01 |
| 12 | When does an answer set count as "collapsed"? | More than 95% identical; more than 80% identical | **More than 95% identical** (same as the Replication Oracle) | 19:09:22 |
| 13 | Run a pilot with the real models before freezing? | Pilot with real models on fake people; no pilot | **Pilot: real models, fake people** (`python -m mtrans pilot`); real results stay unseen | 19:09:40 |
| 14 | Should H3 also need better task success to count as meaningful? (raised by the synthetic validation, check W2) | Keep H3, show raw results; also require better task success | **Also require better task success**: "practically meaningful" needs dz ≤ −0.15 AND higher task success (one-sided p < .05). Applied in v0.2.1 | 20:00:48 |
| 15 | Replace the OSF draft with the v0.2 preview? | Yes; not yet | **Yes, replace the draft** (v0.2 text including decision 14) | 20:01:30 |
| 16 | (2026-11-07, real-model pilot, synthetic people) Which human data should the pilot use? | Synthetic people; real Zonination with Illinois sealed; all real data | **Synthetic people (as planned)**: preregistration stays blind | 12:08:23 |
| 17 | (2026-11-07) Put the Qwen3 thinking fix into the package? | Asked in chat | **Yes** ("Put it") | 12:19:22 |
| 18 | (2026-11-07) All four models failed the gate (65-78%). What to do? | Fix note wording and rerun gate; keep as is; lower the pass line; swap models | **Fix note wording, rerun gate**: no "confirm?" when the listener cannot ask; believable note values; 90% line unchanged | 12:46:54 |
| 19 | (2026-11-07) Models still fail the gate after the fix (62.5-87.5%). What next? | Keep 90% line, decide after the pilot; swap Gemma 3; lower the pass line to 85% | **Keep the 90% line, decide after seeing the full pilot** | 12:59:42 |
| 20 | (2026-11-07, after the full pilot) What to do about the gate? | Keep 90% and register as is; swap Gemma 3 and retest; lower the pass line to 85%; get a GPU for larger models | **Keep the 90% line and register as is**. Claude recommended swapping Gemma 3. If no model passes in the full run, H3 is reported as uninformative | 18:56:00 |
| 21 | (2026-11-07) Should the prompt-leak scan ignore the listener's own words? (pilot issue P4) | Yes, scan only hidden sources; no, keep as is | **Yes, scan only hidden sources**: the target-phrase check skips the listener's own chat lines; every other leak check is unchanged | 18:56:05 |
| 22 | (2026-11-14) Which upgrades to build before preregistering? | All of: new H4 on negative words, bigger-model comparison, overnight standard-budget check; subsets; none | **All three** (v0.3.0) | 00:53:34 |
| 23 | (2026-11-14) Approve the H4 design? | As drafted (H4a + H4b, 10-point SESOI, seen ledger); 5-point SESOI; H4a only; hold | **Approve as drafted** | 01:00:29 |
| 24 | (2026-11-14) Bigger models now that the Groq key expired? | Local 14B models; renew the Groq key for 70B; skip | **Renew the Groq key for 70B** (Claude recommended local 14B for pinned weights) | 01:01:13 |
| 25 | (2026-11-14) Use word medians instead of means for H4? (raised by the synthetic validation, issue V4) | Yes, medians; no, keep means | **Yes, use medians**: each word is summarised by the median gap of its answers | 09:04:30 |
| 26 | (2026-11-20) Explore the real data before registering? | Register first; real data now, all exploratory; split 20/80 | **Split 20/80 with safeguards**: a fixed random 20% of respondents per dataset are explored now; the 80% are used only in the registered (strict) run | 15:49:02 |
| 27 | (2026-11-20) Study 2: how to standardise errors for a word where every person gave the same answer (SD = 0, found on the 20% explore part)? | Minimum spread; skip such words; leave as is | **Use a minimum spread**: each word's SD is at least the smallest non-zero word SD in its domain | 20:18:07 |
| 28 | (2026-11-20) Add the larger hosted models (Groq) to the registered set? | Add gpt-oss-120b and Qwen 3.8 27B; keep the four local models only | **Add both** ("Lets do it"): Studies 1 and 3 use 6 models; Study 2 predictors unchanged; hosted weights checked by name only | 20:44:36 |

Safeguards Claude added in v0.2.0 to carry out these decisions and the lessons from the earlier studies
(none of them changes a hypothesis):
- **Known-answer gate** (`src/mtrans/gate.py`): 40 calibration games per model built from synthetic
  dictionaries (14 dictionary, 13 note, 13 speaker), plus 10 evidence-copy games for Study 2 predictors.
- **Pre-registered preconditions for H3**: P1 at least one eligible model; P2 the oracle translator beats
  no help (manipulation check); P3 the prompt-leak scan is clean. If one fails, H3 is reported as
  *uninformative*, never replaced.
- **Study 1 direction check**: a model's default reading of a high word must exceed its reading of a low
  word in at least 90% of pairs (uses the lexicon's polarity, no human data).
- **Answer-collapse rule** applied to Study 1 persona populations, Study 2 predictions across people (not
  the no-history control, which is identical by design), Study 3 listener answers and rapport.
- **Prompt-leak scan and independent recomputation** (`src/mtrans/selfcheck.py`).
- **Strict mode, drift check, FREEZE.json with model digests and environment, deterministic package**.
- **Smallest detectable effect (MDE) next to every test, chance levels, worked example** in reports.
- **Exploratory synthetic validation** (`python -m mtrans validate-synthetic`): 5 fake worlds with
  pre-stated checks, a re-execution check, and false-positive and power simulations.

Defaults Claude set in v0.2.0 (please review, like Part B):

| Setting | Default | Why | Where |
|---|---|---|---|
| Gate game mix | 14 dictionary / 13 note / 13 speaker; 10 evidence | Covers each assumption the design relies on, about equally | `gate.games` |
| Note distance | Note value at least 2 x tolerance from the listener's own reading | Otherwise using one's own reading would also look "correct" | `gate.note_min_distance_factor` |
| Collapse minimum | Sets with fewer than 10 answers are not judged | Too few answers to tell collapse from agreement | `quality.collapse_min_answers` |
| Collapse in Study 1 / 2 | A model is collapsed when most of its words are individually collapsed | A single word can have honest agreement ("about even" = 50) | `quality.py` |
| Chance level (Study 1) | Random answers: 0-100 in steps of 5; quantity log-uniform 0.1-1000 | Shows how much a high mismatch rate comes from the threshold itself | `study1.chance_mismatch_rate` |
| Chance level (Study 3) | A uniform random guess on the scale | A floor every arm should beat | `study3.monte_carlo` |

## Part B: defaults set by the assistant (please review before the confirmatory run)

| Setting | Default | Why | Where |
|---|---|---|---|
| Master seed | 20261025 | The date the design was frozen. Any fixed integer works; just don't change it after registration | `study.master_seed` |
| Exclusion rule | Drop values outside the scale. Drop single "scale reversals" (a low word such as "almost no chance" rated > 60, or a high word rated < 40). Drop respondents with 3 or more reversals | Conservative: removes only clear errors, never ordinary disagreement (which is what we study) | `data.exclusions` |
| H1 null mismatch rate | 0.5 | "Most random pairs mean different things" is a natural claim to test | `study1.h1_null_mismatch_rate` |
| Evidence words per person (Study 2) | 8 of 17 probability words; 5 of 10 quantity words | Leaves enough held-out words to score | `study2.observed_words_per_profile` |
| Message generator / predictors | Llama 3.1 8B generates the messages; Qwen3, Gemma 3 and OLMo 2 predict | Generator and predictors come from different families, so a model doesn't decode its own writing | `study2.*` |
| Statistical baselines | Population mean; shrunk person map (lambda = 2); kNN (k = 5) | Simple, transparent yardsticks | `study2.baselines`, `stats.py` |
| H2b equivalence bound | +/- 0.20 dz | Conventional "small" effect | `study2.h2b_equivalence_bound_dz` |
| Conversation length | Speaker opens; listener may ask up to 2 questions | Long enough to clarify, short enough to run | `study3.max_turns` |
| Numbers in chat | Not allowed (redacted and counted); the mediator may use numbers | The phenomenon needs everyday vague talk | `study3.allow_numbers_in_chat` |
| Primary test scope | Pooled over the 4 models (unit = trial) | One confirmatory test; per-model results are secondary | `study3.primary_scope` |
| Multiplicity | Holm within each family of secondary tests | Standard, not over-conservative | `study3.multiplicity` |
| Decoding | Temperature 0 for single answers; 0.7 for personas and repeats; one re-ask if unreadable | Deterministic where possible | `generation.*` |
| Parse-failure flag | > 10% unreadable answers for a model -> flagged, plus a sensitivity analysis without that model | Pre-registers how bad output is handled | `generation.max_parse_failure_rate` |
| Persona attributes | Age, gender, English variety, occupation, education | Broad, simple demographic spread | `study1.llm_population.persona_attributes` |
| Exploratory scales | "soon", "in a bit", "shortly" in hours; "urgent", "ASAP", "when you get a chance" in hours until action; "I'm fine", "no worries" as % literally true; "let's see", "I'll try", "maybe" as % it happens | No human data exist, so a numeric scale had to be chosen | `config/lexicon.yaml` |

## Integrity note on development

While writing the data loaders (about 03:35 UTC), the assistant once ran the
Study 1 code on the bundled public Zonination data to check that it worked.
After that, all development and testing used synthetic data
(`--synthetic-data`) and the offline mock model (`--mock`). The assistant did
not share any real-data numbers with the researcher, so the threshold
decisions (6 to 9) were made blind to real results. The Illinois dataset has
never been downloaded or analysed. Disclose this in the OSF form (see
`osf/preregistration.md`, section "Existing data").

v0.2.0 (2026-11-05): all new code was developed and validated only with the offline mock model and
synthetic people. No real data were loaded or analysed. The synthetic validation's first pass found three
problems in the fake worlds and the mock model (not in the analysis); they were fixed and are logged in
`docs/ISSUES.md`, with the first-pass results kept.

v0.2.1 (2026-11-05): decision 14 implemented; the synthetic validation was re-run on the new code
(`validation/20261105_v0.2.1_exploratory_synthetic/`). A pre-stated check for W1 ("practically meaningful") and
one for W2 ("not practically meaningful") were added before that run; both were written after the v0.2.0
finding and are marked as such.

v0.2.2 (2026-11-07): the first real-model pilot (Ollama 0.40.15 on a 4-core CPU, synthetic people only).
Decisions 16-21 above. Changes: Qwen3 thinking switched off at the server; the translator note asks "Do you
want to confirm?" only when the listener may ask; gate note values must be believable counts; the leak scan no longer counts the listener's own guesses. No
hypothesis, threshold or analysis changed. Before/after gate results are in `docs/ISSUES.md` (P1-P2).

v0.3.0 (2026-11-14): decisions 22-25. Added H4 (negative probability words) with the seen ledger, pinned the
Illinois hash (downloaded, not analysed), and kept non-redistributable data out of the package.

v0.3.1 (2026-11-20): decision 26. The 20/80 respondent split (`python -m mtrans split`, `osf/HUMAN_SPLIT.csv`) was
built from ids only and hashed before any real answer was analysed. While building it the assistant printed the first
two data rows of the bundled Zonination probability file in its terminal; both respondents fall in the 80% confirm part,
and the values were not shared or used. The bigger models (openai/gpt-oss-120b and qwen/qwen3.8-27b on Groq; Llama 70B
is no longer offered there) were run through the known-answer gate only; they made no Study 1 requests.
Decision 27 (2026-11-20) changes only how Study 2 errors are standardised when a word's human SD is 0; it was found on the 20% explore part ("a couple", 6 people) before the 80% was read. Probability results on the 20% did not change.
