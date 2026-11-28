# OSF Preregistration (draft v0.3.1)

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
**Affiliations:** (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher
*Conducted independently; not an official Brunel University London project.*

**Template:** OSF Preregistration (Center for Open Science). The sections below follow that template, so each answer can be pasted into the OSF form.
**Status:** DRAFT for the researcher to review and edit. Completed by the researcher on 2026-11-28.
**Software version:** meaning-translator 0.3.1. Run `python -m mtrans freeze --budget full` and `python -m mtrans package`, and paste the hashes into section 6.1.
**What changed since draft v0.1:** a known-answer gate, an answer-collapse rule, pre-registered preconditions for H3, strict mode, an exploratory synthetic validation (section 6.5) and AI-use / CRediT / funding statements (section 6.6). No hypothesis, threshold or sample size changed. The changes are marked **[v0.2]**.

---

## 1. Study information

### 1.1 Title
The Meaning Translator: measuring, predicting and fixing private meanings of vague words. A computational, pre-registered study with public human data and open language models.

### 1.2 Authors
KEYUR SHAILESHKUMAR PATEL
ORCID: https://orcid.org/0009-0008-5261-043X
Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher
Note: Conducted independently; not an official Brunel University London project.

### 1.3 Description
People who share a language still carry private dictionaries. "Probably" may mean 60% to one person and 85% to another, and "a few" may mean 3 or 6. We test three things computationally, with no new human participants:

1. **Measure:** how often two randomly paired real people mean measurably different things by the same vague word.
2. **Predict:** whether open language models can infer a specific person's private meanings, and the gap between two people, from a short record of how that person used words.
3. **Fix:** whether an AI "translator" that flags likely mismatches reduces miscommunication in a pre-registered, simulated experiment. In the experiment, LLM agents carry real people's private dictionaries.

Human data come from two pre-existing, public, anonymous surveys in which individuals rated vague words numerically: Zonination's /r/samplesize poll (MIT licence) and the University of Illinois "Perception of Probability Words" survey. Open-weight models are run locally (Ollama), and their exact weight digests are recorded. [v0.3.1] Two larger open-weight models (openai/gpt-oss-120b and qwen/qwen3.8-27b) are run through the Groq API (decision 28); for these only the model name can be recorded. Every input, prompt, model call and output is hashed with SHA-256.

### 1.4 Hypotheses

**Study 1: measure the gap (real human data)**

- **H1 (confirmatory).** For each dataset × domain (Zonination–probability, Illinois–probability, Zonination–quantity), the median across words of the *pair mismatch rate* is greater than 0.5. The pair mismatch rate is the share of all unique pairs of respondents whose readings of a word differ by at least 5 percentage points (probability) or by at least a factor of 1.5 (quantity). Three tests, Holm-corrected, alpha = .05, one-sided.
- **H1-S (secondary, sensitivity).** H1 repeated at 10 and 15 points (factors of 2 and 3), each with and without exclusions (a 3 × 2 multiverse). We report the share of specifications that support H1.
- **H1-C (secondary).** Private dictionaries are systematic: predicting a held-out word from a person's own shrunk linear map of population meanings beats the population mean. Leave-one-word-out; the 95% bootstrap CI of the mean improvement excludes 0.

- **[v0.3] H4 (confirmatory; researcher's decision 23, 2026-11-14).** Open models read *negative* probability words higher than people do. Words: the 8 lexicon words with negative polarity (we doubt, improbable, unlikely, probably not, little chance, almost no chance, highly unlikely, chances are slight); the 8 positive words are reported for comparison. Gap = model reading − human median for that word (percentage points; human median over all kept respondents of both probability datasets). Each word is summarised by the **median** gap of its answers (decision 25: a mean drifts upward near the 0% floor when answers are more spread out, which would fake H4b; found by the synthetic validation, `docs/ISSUES.md` V4). Only the *unseen* model answers count: answers whose request SHA-256 is not in the seen ledger `osf/SEEN_REQUESTS.sha256` (section 6.8).
  - **H4a.** For each model, the mean over the 8 negative words of the word-median gap is greater than 10 points (smallest effect of interest). One-sided exact sign-flip test over words on (gap − 10); Holm across models; α = .05.
  - **H4b.** For each model, the negative-word gap is larger when answering as a persona than when answering neutrally at the same temperature (neutral repeats sampled at the persona temperature, 0.7), paired by word. One-sided exact sign-flip test over words; Holm across models.
  - A model with fewer than 6 negative words with unseen answers is *uninformative* for H4. H4 is reported for every model, including models that fail the Study 1 direction check (that failure is what H4 is about).
  - **Why H4 exists:** the pilot on synthetic people (section 6.7) showed this pattern in all four models. It is therefore tested only on answers nobody saw before registration: new personas, new repeats and models not yet run.

**Study 2: predict the gap (real profiles, simulated evidence)**

Each LLM predictor (Qwen3 8B, Gemma 3 12B, OLMo 2 7B) is tested separately within each domain (probability, quantity). The unit of analysis is the person (mean standardized absolute error across their held-out words). **[v0.2]** A predictor that fails the evidence-copy games of the gate (section 2.5) or whose predictions collapse is still tested and reported, labelled *uninformative*.

- **H2a (confirmatory).** With the person's history, the LLM's error is lower than that of the population-mean baseline. One-sided; Holm across the 6 model × domain tests.
- **H2b (confirmatory, two-sided).** The LLM's error differs from that of the statistical person-offset baseline. Equivalence is also tested (TOST, ±0.20 dz). Each test is classified as superior, inferior, equivalent or inconclusive.
- **H2c (confirmatory).** History beats no history: the LLM uses the evidence. One-sided; Holm across 6.
- **H2d (confirmatory).** The true history beats a shuffled history (the same messages and words, but another real person's numbers): the LLM uses person-specific evidence. One-sided; Holm across 6.
- **H2e (exploratory).** The predicted pair gap tracks the true pair gap (Spearman rho; AUC for detecting a mismatch).

**Study 3: fix the gap (simulated experiment, within-trial design)**

- **H3 (primary, confirmatory).** The listener's standardized error is lower with the *LLM-predicted translator* (`mediator_predicted`) than with the *generic clarification reminder* (`generic_clarify`). **[v0.2]** The test pools the models that pass the known-answer gate (section 2.5) and whose listener answers do not collapse (section 2.6); the unit is the trial, and the test is one-sided at alpha = .05. The effect is considered practically meaningful if dz ≤ −0.15 (the SESOI) **and [v0.2] task success is also higher with the translator than with the reminder** (per-trial success difference averaged over eligible models, one-sided sign-flip test, p < .05; researcher's decision 14). The same test with all 4 models is reported as a sensitivity analysis.
- **[v0.2] Preconditions for H3.** H3 is interpretable only if (P1) at least one model is eligible, (P2) the oracle translator lowers error compared with no help (manipulation check: `mediator_oracle` < `no_help`, one-sided p < .05, eligible models), and (P3) the prompt-leak scan finds no listener prompt containing the hidden value or the speaker's dictionary outside a translator note. If any precondition fails, H3 is reported with its numbers and labelled *uninformative*; it is not replaced by another test.
- **Secondary contrasts (Holm-corrected as one family):**
  - S3a: `mediator_oracle` < `mediator_predicted` (room left for better prediction)
  - S3b: `generic_clarify` < `no_help` (does a reminder alone help?)
  - S3c: `mediator_predicted` < `no_help`
  - S3d: `mediator_predicted` vs `mediator_stat` (two-sided: does AI prediction beat simple statistics?)
  - S3e: `mediator_predicted` < `mediator_generic` (**does personal translation beat a generic dictionary?**)
  - S3f: `mediator_oracle` < `mediator_generic` (do perfectly known personal meanings beat a dictionary?)
- **Secondary outcomes:** task success (error within the tolerance), number of clarification questions, rule violations.
- **Exploratory:** agent-rated rapport (a weak stand-in for how pairs feel); per-model contrasts; the planning task.

## 2. Design plan

### 2.1 Study type
Other: a computational study combining secondary analysis of pre-existing public human data with a pre-registered simulation experiment using open-weight language models. No human participants are recruited.

### 2.2 Blinding
No human participants, so participant blinding does not apply. Analyst blinding: all analysis code, prompts and configuration are written and frozen before the confirmatory run. They are identified by an SHA-256 "analysis fingerprint" recorded in this registration. During development the code was run only on synthetic data and an offline mock model (see 3.1). Model agents are not told which arm they are in. In the mediator arms the listener sees a "translator note", and in the reminder arm a reminder; the speaker's prompt is identical in every arm.

### 2.3 Study design
- **Study 1.** Observational. Every unique pair of respondents within a dataset (n(n−1)/2 pairs) is analysed. An LLM population (each model answering as itself and as 100 sampled personas) is a descriptive comparison.
- **Study 2.** For each real respondent, a seeded random subset of words is "observed" (8 of 17 probability words; 5 of 10 quantity words) and the rest are held out. A generator model (Llama 3.1 8B) writes one short message using each observed word. The history the predictor sees is those messages plus the value the person meant. Predictors: 3 LLMs × {history, no history, shuffled history} and 3 statistical baselines.
- **Study 3.** Within-trial design. Every trial (speaker profile, listener profile, hidden target, topic) is played in all 6 arms (`no_help`, `generic_clarify`, `mediator_predicted`, `mediator_stat`, `mediator_generic`, `mediator_oracle`) by each of the 6 [v0.3.1] models. The speaker's target is the speaker's own meaning of a randomly chosen word, so the speaker always has a word that exactly expresses it. The listener may ask up to 2 questions and then gives a number. Agents may not use explicit numbers: any numbers are redacted and counted. The translator note reads: *"When Sam says 'probably', they usually mean about X (unit). People often mean different things by these words. Do you want to confirm with Sam?"* X comes from the arm's source: Qwen3 predictions, the person-offset model, the population median (generic), or the true value (oracle).

### 2.4 Randomization
All randomness comes from one master seed (20261025) through named, independent NumPy SeedSequence streams. These cover persona sampling, profile and word splits, topics, trial construction, donors and resampling. Each model request gets a seed derived from the SHA-256 of the request.

### 2.5 [v0.2] Known-answer gate
Before any study, each model plays 40 calibration games whose correct answer is known exactly. The games use the exact Study 3 prompts but **synthetic** dictionaries (never the real data) and are never study trials:
- 14 *dictionary* games: the listener hears one word from its own dictionary and must answer its own meaning of it;
- 13 *note* games: the listener receives a translator note whose number differs from its own reading by at least 2 × the tolerance, and must answer the note's number;
- 13 *speaker* games: the speaker must choose a word whose meaning, by its own dictionary, matches the hidden value.
An answer is correct when it is within the mismatch tolerance (5 points or a factor of 1.5). **A model passes when at least 90% of its games (36 of 40) are correct** (researcher's decision, 2026-11-05). Study 2 predictor models also play 10 *evidence* games: the evidence states what the person meant by a word, and the model must copy that meaning when asked for it; the same 90% rule applies. The games are fixed by the master seed and identical for every model. Gate results are reported for every model.

Study 1 has an additional known-answer check: each model's default reading of every word marked high in the lexicon (polarity +1) must exceed its reading of every word marked low (polarity −1) in at least 90% of pairs. A model that fails is reported and its Study 1 AI readings are labelled uninformative.

### 2.6 [v0.2] Answer-collapse rule
An answer set (one model × one measure) is *collapsed* when **more than 95% of its answers are identical** (researcher's decision, 2026-11-05; sets with fewer than 10 answers are not judged). Sets: Study 1 persona answers per word (a model is collapsed when most of its words are collapsed); Study 2 predictions for each word across people (the no-history control is not judged, as it is identical across people by design); Study 3 listener answers per model × arm × domain; rapport ratings per model. Collapsed sets are reported, never silently removed. A model whose listener answers collapse in either arm of the primary contrast is excluded from the primary H3 test.

## 3. Sampling plan

### 3.1 Existing data
**Authors have observed the data, but have not performed the proposed analyses** (OSF foreknowledge level chosen by the researcher on 2026-11-28). A fixed 20% of the respondents was explored before registration and led to decision 27, so the cautious level is stated. The proposed analyses were run once on that 20% explore part, as exploration only, and those results are excluded from every confirmatory test. The confirmatory analyses use only the other 80%, which has not been analysed and stays locked until the registered run.

Disclosure: both human datasets are public. During software development (2026-10-25), the AI coding assistant ran the Study 1 code once on the bundled Zonination data to check that the loader worked. The researcher did not see those outputs. Development up to 2026-11-14 used only synthetic data and a mock model, and every threshold and hypothesis H1-H4 was chosen by the researcher without access to real-data results. The Illinois file was downloaded on 2026-11-14 only to pin its SHA-256 (column names and row count checked, nothing analysed). [v0.3.1] On 2026-11-20 the researcher chose a 20/80 split (decision 26): a fixed, hashed 20% of the respondents (Illinois 15 of 75, Zonination 18 of 92) was analysed for exploration, and the other 80% stays unread until the registered run (section 6.9). The only changes made after that exploration are decision 27 (a minimum spread in Study 2 scoring, triggered by a zero-spread word in the 20%) and decision 28 (adding the two larger models, chosen from the known-answer gate, which uses no human data). The researcher confirmed on 2026-11-28 that they have not viewed analyses of these datasets beyond the publicly posted summary charts and the exploratory 20% report. The datasets' own public visualisations (e.g. Zonination's ridge plots) were not used to set any parameter.

**[v0.2] Work done before registration without real data:** (a) an exploratory synthetic validation with offline mock models and synthetic people (section 6.5); (b) a pilot with the real models on synthetic people, run on 2026-11-07 (section 6.7; changes made after the pilot: software 0.2.2, decisions 16-21). Neither touched the human datasets. The model answers in the pilot are real model outputs and were seen before registration; they are disclosed in section 6.7.

### 3.2 Explanation of existing data
The data are anonymous survey responses collected by third parties for other purposes. No identifying information is present. Model outputs from the pilot, the gates and the exploratory 20% run exist and are listed in the seen ledger (section 6.8); the confirmatory model outputs will be generated only by the frozen pipeline.

### 3.3 Data collection procedures
Human data: downloaded from the URLs in `data/registry.yaml` and verified against pinned SHA-256 hashes. A mismatched hash aborts the run. Model data: generated locally with Ollama using the pinned model tags. The weight digests of the models used are recorded in each run (`inputs/model_digests.json`) (Ollama digests: llama3.1:8b `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e`; qwen3:8b `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`; gemma3:12b `b92b218582c521ba287f38f1d6057dcd3c6cbff036f13cac97b5d861f5e58ec3`; olmo2:7b `4208d3b406db076e1569c97a2fb67cf9c86b845544c1a61ff218259daf9e3538`; hosted models openai/gpt-oss-120b and qwen/qwen3.8-27b on Groq: names only, decision 28). Decoding: temperature 0 for single answers; temperature 0.7 for personas and repeats; max 400 tokens; one re-ask if the answer cannot be parsed.
**[v0.2]** The confirmatory run uses strict mode (`run --budget full --strict`): it refuses to start unless the analysis fingerprint, configuration, data hashes and model weight digests match the frozen record (`osf/FREEZE.json`) uploaded with this registration. `python -m mtrans drift` lists any difference.

### 3.4 Sample size
- Study 1 humans: all available respondents (Zonination 46 probability and 46 quantity; Illinois as downloaded on 2026-11-14: 74 rows, SHA-256 `61f3805174b6616dfa2d96110e01bf921a49375391d39cee4ff587b4d4859fad`; the file was checked only for its column names and row count, not analysed). [v0.3] H4 uses the same respondents.
- [v0.3.1] **20/80 split (decision 26).** Before registration a fixed random 20% of the real respondents in each dataset (Illinois 15 of 75, Zonination 18 of 92) were opened for exploration. **Every confirmatory test (H1-H4) uses only the other 80%** (Illinois 60, Zonination 74), which stay unread until registration. See section 6.9.
- Study 1 LLMs: 6 models [v0.3.1: 4 local + 2 hosted, decision 28] × (5 neutral repeats + 100 personas) per word; exploratory words additionally in 5 relationship contexts.
- Study 2: every respondent who passes the exclusions; 200 random pairs per domain for the gap analysis.
- Study 3: 500 trials (alternating probability and quantity) × 6 arms × 6 models [v0.3.1, decision 28]; 60 planning trials (exploratory).

### 3.5 Sample size rationale
Study 3: for a one-sided paired test at alpha = .05 to detect the SESOI dz = 0.15 with 95% power, 483 trials are needed (noncentral t; `python -m mtrans power`). We round up to 500. Studies 1 and 2 use all available human data; their precision is reported as bootstrap CIs.

### 3.6 Stopping rule
Fixed sample: there is no optional stopping. An interrupted run is resumed from the request cache, and the cache makes the results identical to an uninterrupted run.

## 4. Variables

### 4.1 Manipulated variables
Study 2: predictor type and evidence condition. Study 3: arm (6 levels, within-trial).

### 4.2 Measured variables
- Human and LLM numeric readings of each word (percent for probability words; counts for quantity words; hours or percent for the exploratory scales; see `config/lexicon.yaml`).
- Study 2 predicted readings.
- Study 3: the listener's final number, questions asked, number-rule violations, a rapport rating from 1 to 7, and whether the anchor word was used.

### 4.3 Indices
- **Gap.** Probability: absolute difference in percentage points. Quantity: |log10(a) − log10(b)|. Exploratory time and urgency: |log10(a+1) − log10(b+1)|.
- **Pair mismatch.** Gap ≥ 5 points or ≥ log10(1.5).
- **Standardized error.** Absolute error on the transformed scale divided by the human SD of that word (Study 2) or the mean human SD of the domain (Study 3).
- **Success.** Error ≤ 5 points or ≤ a factor of 1.5.

## 5. Analysis plan

### 5.1 Statistical models
- **H1.** Point estimate of the median-across-words pair mismatch rate. 95% CI and one-sided p from a respondent-level bootstrap: whole respondents are resampled, pairs of the same original respondent are excluded, and B = 10,000. Holm correction across the 3 tests.
- **H1-C.** Leave-one-word-out with a ridge-shrunk linear person map (shrinkage toward slope 1 and the population level, lambda = 2). Mean per-person improvement over the population mean, with a bootstrap CI.
- **H2.** The paired difference in per-person mean standardized error, tested with a sign-flip permutation test (10,000 permutations). TOST against ±0.20 dz for H2b. Holm within each hypothesis family.
- **H3 and secondary contrasts.** Per trial, the difference between arms in standardized error, averaged over the eligible models (pooled scope). Sign-flip permutation test (10,000). 95% CI from a cluster bootstrap over speaker profiles. Cohen's dz, and TOST against ±0.15 dz.
- **[v0.2] Minimum detectable effect.** Every test reports the smallest dz it could detect with 80% power at its achieved sample size (noncentral t), so that a non-significant result can be read.
- **[v0.2] Chance levels.** Study 1 reports the mismatch rate that random answers would produce at the same threshold; Study 3 reports the error of a uniform random guess. Both are reference values, not tests.

### 5.2 Transformations
Probability words are analysed on the raw 0–100 scale. Quantity words use log10. Exploratory time and urgency words use log10(x+1).

### 5.3 Inference criteria
alpha = .05. H1, H2a, H2c, H2d and H3 are one-sided in the stated direction; H2b and S3d are two-sided. H3 is a single primary test with no correction. Secondary families are Holm-corrected. H3 is called *supported* if p < .05, and *practically meaningful* if the point estimate also reaches dz ≤ −0.15 and task success is higher with the translator (one-sided p < .05) **[v0.2]**. A non-significant H3 is called *evidence of absence* only if TOST p < .05. **[v0.2]** The H3 verdict is one of: *supported* (and whether practically meaningful, which needs both dz ≤ −0.15 and a task-success gain); *not supported, effect smaller than the SESOI* (TOST p < .05); *inconclusive* (reported with the MDE); *uninformative* (a precondition failed).

### 5.4 Data exclusion
Pre-registered rules (study.yaml → `data.exclusions`):
(1) values outside the domain scale are dropped;
(2) a scale reversal (a clearly-low probability word rated > 60, or a clearly-high word rated < 40) is dropped item-wise;
(3) respondents with ≥ 3 reversals are dropped entirely.
Every confirmatory Study 1 test is also reported with no exclusions. LLM answers outside the scale are set to missing.

### 5.5 Missing data
An unreadable model answer is re-asked once and is otherwise missing. Contrasts use complete pairs only. If a model's unreadable rate exceeds 10%, it is flagged and the Study 3 contrasts are also reported without it. Missing rates are reported for every model and study.

### 5.5b [v0.2] Self-checks
Each run recomputes key numbers a second, independent way (Study 1 mismatch rates by plain loops; Study 2 mean errors; Study 3 errors re-scored and the primary mean difference re-derived) and scans every listener prompt for leaks. Results are in `results/selfcheck.json`; any disagreement is logged as an error-level deviation and reported.

### 5.6 Exploratory analyses (not confirmatory)
- Human vs AI readings: the percentile of each model's default answer in the human distribution, and the human–AI mismatch rate.
- Persona diversity: the SD ratio of LLM personas to humans.
- Exploratory words ("soon", "urgent", "I'm fine", "let's see", and others) by relationship context (manager, coworker, friend, partner).
- Study 2 pair-gap prediction (H2e).
- Study 3 per-model contrasts, rapport, and the planning task.
- No-LLM Monte Carlo bounds.

## 6. Other

### 6.1 Reproducibility commitments (fill in from `python -m mtrans freeze --budget full`)
- Analysis fingerprint (code + prompts + config + data registry): `1235c01dd565955a351ff981fdf88657fc25f30becc3edec9d4442299ce3cf87`
- Config SHA-256 (budget = full): `02b1eaa261885baed09146e3582dd6424fee271a8b9b234271e6396db9b23e7e`
- Zonination probability file SHA-256: `235c1b22fc8bd096f8235b93e8d4801bcaf5b6f042dd90cc81a0d3afa45e4ee9`
- Zonination quantity file SHA-256: `92e6bfc13eed3c9019fb85dfe7303abac999e2c67ec199a2d20d44650ef7b5e6`
- Illinois file SHA-256: `61f3805174b6616dfa2d96110e01bf921a49375391d39cee4ff587b4d4859fad` (pinned in `data/registry.yaml`)
- Ollama model digests: llama3.1:8b `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e`; qwen3:8b `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`; gemma3:12b `b92b218582c521ba287f38f1d6057dcd3c6cbff036f13cac97b5d861f5e58ec3`; olmo2:7b `4208d3b406db076e1569c97a2fb67cf9c86b845544c1a61ff218259daf9e3538`; hosted models (Groq): names only, `openai/gpt-oss-120b`, `qwen/qwen3.8-27b` (decision 28)
- **[v0.3.1]** 20/80 split file `osf/HUMAN_SPLIT.csv` SHA-256: `de18db733c6a923c849b24699e13e392654e439ec152fdd81d48d4133becdb84`
- **[v0.3]** Seen ledger `osf/SEEN_REQUESTS.sha256`: `f1b656dbf652105cd5623959576aa5f5fa556da6e10d59109d3e503d142ddb1e` (5,592 requests)
- Master seed: 20261025
- **[v0.2]** Software package (`python -m mtrans package`): zip SHA-256 and content hash: given in the OSF summary and the GitHub release (they cannot be printed inside the zip they fingerprint)
- **[v0.2]** `osf/FREEZE.json` SHA-256 `29cd74d7ef7e70e30104e19110d5a63005b7ee18a80b0867abd901883c9afcb8` (frozen 2026-11-27, budget full; uploaded with this registration)
- **[v0.2]** Synthetic validation hash (`validation/20261127_v0.3.1_exploratory_synthetic/VALIDATION_HASH.txt`, v0.3.1, 33 of 34 pre-stated checks): `e5668df6a49ec8eb98f1a9570db07fb4c8e8bdf9f4e9140057f343ad3188e8c0`
- **[v0.2]** Docker image digest: not used (the Python environment is recorded in `osf/FREEZE.json`)

Each run folder contains `MANIFEST.sha256` (every file), `RUN_HASH.txt` (one Merkle root for the run), `llm/calls.jsonl` (every prompt and response with hashes), `inputs/` (resolved config, environment, code fingerprint, model digests, the data used and excluded), `results/` (every CSV), `figures/`, `logs/`, `deviations.json`, and `report.html`/`report.md`. Anyone can verify a run with `python -m mtrans verify <run>`.

### 6.2 Deviations
Any deviation (unavailable data, unpinned hashes, model-identity warnings, parse-failure flags, interruptions) is logged automatically in `deviations.json` and in the report. Any change to the frozen configuration after registration will be reported as a deviation, with its reason, in the paper.

### 6.3 Limitations stated in advance
(1) The human samples are small convenience samples from online communities. (2) In Study 2, the messages are LLM-written, so the result is an upper bound on what can be inferred from real writing. (3) Study 3's agents are simulations: effects show what a translator can do for agents carrying real human dictionaries, not what it does for people. A human replication is the natural next step. (4) Zonination's probability and quantity polls are separate files, so their respondents cannot be linked; the planning task's composite speakers combine two people (exploratory only). (5) Agent "rapport" is not a measure of human feelings. **[v0.2]** (6) Standardized error divides by the human SD; where people agree closely, a small raw improvement becomes a large standardized one (found in the synthetic validation, section 6.5). Raw-unit errors and task success are therefore always reported next to standardized results, and "practically meaningful" also requires a task-success gain (decision 14). (7) The known-answer gate shows that a model can follow its dictionary and the note in simple games; it does not show the model behaves like a person.

### 6.4 Ethics
Only anonymous, public, pre-existing data are used. No human participants. No institutional ethics review was sought: the work is conducted independently, outside the author's degree programme, and uses only public, anonymous, pre-existing data with no participants.

### 6.5 [v0.2] Exploratory synthetic validation (EXPLORATORY · SYNTHETIC · NOT DATA)
Run before registration with offline mock models and synthetic people only (`python -m mtrans validate-synthetic`; report and hashed run folders in `validation/20261107_v0.2.2_exploratory_synthetic/`, re-run on software 0.2.2 with the same 30 checks and identical check results as on 0.2.1 (kept in `validation/20261105_v0.2.1_exploratory_synthetic/`), validation hash `e6bfa24a4fcf96491503572e1a1a503c23b5aaaf04230e6d460cf9407fd65127`). The 30 checks were written and hashed before any world ran (two of them were added after the v0.2.0 run, see below). **29 of 30 passed.**

| World | Set-up | Gate | H3 verdict | Checks |
|---|---|---|---|---|
| W1 | people differ; 4 good models | 4/4 pass | supported and practically meaningful (dz = −0.80; task success 42% → 79%) | 8/8 |
| W2 | everyone means almost the same | 4/4 pass | supported but not practically meaningful (dz = −0.46; task success 100% in both arms) | 4/5 (see below) |
| W3 | every model ignores the translator note | 0/4 pass | uninformative (no eligible model) | 4/4 |
| W4 | every model gives one answer to everything | 0/4 pass | uninformative; collapse flagged in Studies 1-3 | 5/5 |
| W5 | one good, one ignores the note, one collapsed, one noisy | only the good model passes | computed on the good model only | 4/4 |

- Re-execution: W1 re-run from an empty cache gave byte-identical result files.
- H3 test at n = 500 (2,000 simulations each): false-positive rate 5.7% (normal errors) and 5.1% (heavy-tailed errors with ties), within Monte Carlo error of 5%; power at dz = 0.15: 95.5% and 95.5%.
- H1 test with the null exactly true (300 simulations, 120 respondents): false-positive rate 1.7% (conservative); power at a true rate of 0.60: 100%.
- **Failed check (W2).** With almost no disagreement the human SD is tiny, so a raw gap of one 5-point step becomes a large standardized error that the translator removes; H3 was "supported" although task success was 100% in both arms. This is a property of the standardized outcome, not a coding error. It is reported here, raw-unit errors and task success are reported next to every standardized result, and it is listed as limitation 6. In response, the researcher added a task-success condition to "practically meaningful" (decision 14, 2026-11-05; software 0.2.1); the validation was then re-run on that code.
- With the task-success rule (decision 14), W2 is no longer called practically meaningful. The two checks on "practically meaningful" (W1 yes, W2 no) were added after the v0.2.0 run had shown the W2 problem; both passed. The v0.2.0 run (27 of 28) is kept in `validation/history/` and, complete, in the v0.2.0 package.
- Two earlier quick passes found problems in the fake worlds and the mock model, not in the analysis (`docs/ISSUES.md`, V1-V3); their results are kept in `validation/history/`.

These results describe the software's behaviour in fake worlds. They are not evidence about real people or real models.

### 6.7 [v0.2.2] Pilot with the real models on synthetic people (2026-11-07)
Run with the four registered models (Ollama 0.40.15, CPU only) at the `pilot` budget, on synthetic people only; the
human datasets were not loaded. Run folders and hashes are in the OSF project (gate `8c68cc85729bd400ef1b9cae2ef65818cd96001fbbbedad7597a31fd9e84dad2`, gate after fixes `56ffeb4e3b43049ab83ef2be2bfcfa7eb733f4da6be48e1fab032fb367b1d711`, full pilot `9e94edcba6bb42f120225369961d4c31b44e1ff0b3ea052d710344b5b5ca7dbc`).

- **Changes made because of the pilot** (software 0.2.2, `docs/ISSUES.md` P1-P3): Qwen3 thinking switched off at
  the server, because Ollama ignored the "/no_think" switch and Qwen3 returned empty answers; the translator note
  asks "Do you want to confirm?" only when the listener may ask; gate note values must be believable (decision 18); the prompt-leak scan no longer counts the listener's own guesses (decision 21; the 4 pilot "leaks" were such guesses).
  No hypothesis, threshold or analysis rule changed.
- **Known-answer gate after the changes:** Llama 3.1 8B 87.5%, Qwen3 8B 80%, OLMo 2 7B 72.5%, Gemma 3 12B 62.5%
  (pass line 90%, unchanged; decisions 19-20: the researcher kept the line and the four models after the pilot). Gemma 3 never used the translator note (0 of 13 note games).
- **What we disclose before the full study.** In the pilot, the small models often read negative probability
  words as positive: all four read "probably not" as 60-75% (people typically say about 25%), and three of four
  did the same for "unlikely". Asking the models to answer as a persona made this worse (for example Qwen3 read
  "unlikely" as 10% without a persona and 75% as a persona). The models' answers also changed little across
  different personas. These observations come from a small pilot (6 personas and 1 neutral answer per word and
  model) and are reported as pilot observations, not findings.
- Study 2 and Study 3 results at the pilot budget were used only to check that the pipeline runs (smallest
  detectable effect dz = 1.19 for Study 2). Study 3 (32 trials per arm, all models pooled, sensitivity only): the oracle translator lowered error compared with no help (dz = -0.39, one-sided p = .016; task success 69% vs 41%); the predicted translator compared with a generic reminder gave dz = -0.21, p = .13 (smallest detectable dz = 0.45). The primary H3 test was uninformative (no model passed the gate). These numbers come from synthetic people and are not evidence.

### 6.8 [v0.3] Seen ledger for H4
`osf/SEEN_REQUESTS.sha256` lists the SHA-256 of every model request made before registration (from the answer cache and every run folder: the pilot, the gates, the standard-budget check). It is built by `python -m mtrans ledger`, refreshed automatically by `freeze`, can only grow, and its own SHA-256 is written into `osf/FREEZE.json`. Strict mode refuses to run if the ledger is missing or differs from the frozen hash. Because every request is hashed with its model, prompt, temperature and sample index, anyone can check which answers were new. At packaging (v0.3.0) it held 4,655 requests, SHA-256 `d38b72c12fce5674d92da01fbc754ba7768448d4e83d028a75a9f307f6ad11c4`; at the freeze (2026-11-27, after the larger-model gate and the exploratory 20% run) it holds 5,592 requests, SHA-256 `f1b656dbf652105cd5623959576aa5f5fa556da6e10d59109d3e503d142ddb1e`.

### 6.9 [v0.3.1] 20/80 split of the real respondents (decision 26, 2026-11-20)
The researcher chose to explore part of the real data before registering. Each respondent's id (dataset and row of the pinned file) is hashed with a fixed salt (`meaning-translator-split-2026-11-20`); in each dataset the 20% with the smallest hashes form the *explore* part and the rest the *confirm* part. The split uses ids only, never answers, and was written to `osf/HUMAN_SPLIT.csv` (ids and part only, SHA-256 `de18db733c6a923c849b24699e13e392654e439ec152fdd81d48d4133becdb84`; content hash `9a7864e25dfe18d76d85ecbe019817d816476c43938d868c87ab05e50b092d41`) **before** any exploratory analysis. The code loads only the explore part in every non-strict run; the confirm part loads only with `--strict`, which requires `osf/FREEZE.json` and a matching split file. The confirmatory sample is therefore the 80% confirm part, and all results from the explore part are exploratory. Integrity note: while building the split the assistant printed the first two data rows of the bundled Zonination probability file in its own terminal; both respondents are in the confirm part; the values were not shown to the researcher or used in any decision. **Decision 28 (2026-11-20):** the two larger hosted models, which passed the known-answer gate 40/40 before registration, are added to the registered model set for Studies 1 and 3 (Study 2 predictors are unchanged). They made no Study 1 or Study 3 requests before registration, so all their H4 answers are unseen. Limitation: a hosted provider can change weights without notice; strict mode checks the model names only. **Decision 27 (found on the explore part):** in Study 2 each error is divided by the human SD of the word (transformed scale); where every person gave the same answer that SD is 0, so each word's SD is now at least the smallest non-zero word SD in its domain. This changes no other part of the analysis. The exploratory run on the 20% is reported separately (run `20261120T155336Z_pilot_9c4ca5ed_explore20_real`, run hash `6c26442a4386b7da2894714130d5763fc9ea0f8f0b3d7fd6f2d0ff564f74e29d`).

### 6.6 [v0.2] Statements
- **Use of AI.** An AI coding assistant (Claude, Anthropic) wrote the software and documentation drafts under the author's direction, proposed design options with a recommendation, and ran the synthetic validation, the real-model pilot, the larger-model gate and the exploratory run on the 20% part. The author made every scientific decision (28 decisions logged with timestamps in `docs/DESIGN_DECISIONS.md`), reviewed the outputs, and takes responsibility for the work. Open-weight language models are the objects of study and the simulated agents.
- **CRediT.** KEYUR SHAILESHKUMAR PATEL: conceptualization, methodology, investigation, formal analysis, data curation, writing (review and editing), project administration.
- **Funding.** None.
- **Competing interests.** None declared.
- **Data and code availability.** Code (MIT licence), configuration, prompts, the frozen record and the synthetic validation are uploaded to this OSF project. Confirmatory outputs will be released with `mtrans export`, which removes raw rows that the Illinois dataset's terms do not allow to be redistributed.
