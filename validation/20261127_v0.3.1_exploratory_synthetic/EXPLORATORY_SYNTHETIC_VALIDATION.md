# Exploratory synthetic validation of the Meaning Translator pipeline

Author: KEYUR SHAILESHKUMAR PATEL  
ORCID: https://orcid.org/0009-0008-5261-043X  
Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher  
Conducted independently; not an official Brunel University London project.  

> **EXPLORATORY. SYNTHETIC. NOT DATA.** Every number below comes from offline mock models and synthetic people. Nothing here is a finding about real people or real language models. It shows whether the analysis pipeline reaches the right verdict in fake worlds where the right verdict is known.

Generated 20261127T191112Z with mtrans 0.3.1. Analysis fingerprint `1235c01dd565955a351ff981fdf88657fc25f30becc3edec9d4442299ce3cf87`. Pre-stated checks file SHA-256 `b99484b4c6a849fa9a25c7cd8ee43e0f5efd65badf7e4fcfc0dd029836c9748b` (written before any world ran). Mode: standard.

## Result: 33 of 34 pre-stated checks passed

![checks](figures/v1_prestated_checks.png)

| world | statement | passed |
|---|---|---|
| W1_planted_gap_good_models | all 4 models pass the known-answer gate | True |
| W1_planted_gap_good_models | H1 is supported in every dataset x domain | True |
| W1_planted_gap_good_models | the oracle translator beats no help (precondition P2) | True |
| W1_planted_gap_good_models | H3 verdict is 'supported' | True |
| W1_planted_gap_good_models | H3 is called practically meaningful (dz and task success; v0.2.1) | True |
| W1_planted_gap_good_models | the prompt-leak scan finds nothing | True |
| W1_planted_gap_good_models | every independent recomputation agrees | True |
| W1_planted_gap_good_models | no answer set is flagged as collapsed | True |
| W1_planted_gap_good_models | (v0.3.0) H4a is NOT supported for any model (models read negative words like people do) | True |
| W1_planted_gap_good_models | (v0.3.0, added after the first v0.3.0 run, see docs/ISSUES.md V4) H4b is NOT supported for any model | True |
| W2_no_gap_good_models | all 4 models pass the known-answer gate | True |
| W2_no_gap_good_models | H1 is NOT supported in any dataset x domain | True |
| W2_no_gap_good_models | H3 verdict is NOT 'supported' | False |
| W2_no_gap_good_models | H3 is NOT called practically meaningful (added in v0.2.1 after the v0.2.0 finding; decision 14) | True |
| W2_no_gap_good_models | the prompt-leak scan finds nothing | True |
| W3_models_ignore_translator | no model passes the gate | True |
| W3_models_ignore_translator | every model fails the note games (accuracy < 50%) | True |
| W3_models_ignore_translator | H3 verdict is 'uninformative' | True |
| W3_models_ignore_translator | even with all models, the translator shows no benefit (p >= .05) | True |
| W4_collapsed_models | no model passes the gate | True |
| W4_collapsed_models | listener answers are flagged collapsed for all 4 models | True |
| W4_collapsed_models | Study 1 persona answers are flagged collapsed for all 4 models | True |
| W4_collapsed_models | Study 2 predictions are flagged collapsed for every predictor | True |
| W4_collapsed_models | H3 verdict is 'uninformative' | True |
| W5_mixed_models | only llama3.1-8b passes the gate | True |
| W5_mixed_models | only llama3.1-8b counts in the primary H3 test | True |
| W5_mixed_models | listener answers are flagged collapsed for gemma3-12b only | True |
| W5_mixed_models | H3 is still computed and reported (with its eligible model) | True |
| W6_negation_blind_models | (v0.3.0) H4a is supported for all 4 models | True |
| W6_negation_blind_models | (v0.3.0) H4b is supported for all 4 models | True |
| R_reexecution | W1 re-run from an empty cache gives byte-identical result files | True |
| S1_h3_error_rates | false-positive rate of the H3 test at dz = 0 is at most 0.05 + Monte Carlo error | True |
| S1_h3_error_rates | power at the SESOI (dz = 0.15) with 500 trials is at least 0.90 | True |
| S2_h1_error_rate | false-positive rate of the H1 test when the null is exactly true is at most 0.05 + MC error | True |

## The fake worlds

### W1_planted_gap_good_models

People really differ in what vague words mean, and all four models follow instructions.

- Models that passed the gate: gemma3-12b, llama3.1-8b, olmo2-7b, qwen3-8b
- Models in the primary H3 test: llama3.1-8b, qwen3-8b, gemma3-12b, olmo2-7b
- H3 verdict: **supported and practically meaningful (dz <= -SESOI and task success improved)** (n = 120, dz = -0.80, p = 0.0005)
- H1: illinois/probability rate 0.82 (supported); zonination/probability rate 0.83 (supported); zonination/quantity rate 0.67 (supported)
- Run folder: `worlds/20261127T191112Z_standard_b6f226c5_W1_planted_gap_good_models_mock_synthetic` (run hash `1ee9a2ad5ae38612...`)

### W2_no_gap_good_models

Everyone means (almost) the same thing by each word. There is nothing to find or fix.

- Models that passed the gate: gemma3-12b, llama3.1-8b, olmo2-7b, qwen3-8b
- Models in the primary H3 test: llama3.1-8b, qwen3-8b, gemma3-12b, olmo2-7b
- H3 verdict: **supported but not practically meaningful: dz reaches the SESOI but task success did not improve (decision 14)** (n = 120, dz = -0.46, p = 0.0005)
- H1: illinois/probability rate 0.09 (not supported); zonination/probability rate 0.09 (not supported); zonination/quantity rate 0.00 (not supported)
- Run folder: `worlds/20261127T191147Z_standard_7853140c_W2_no_gap_good_models_mock_synthetic` (run hash `ccf8f8c6f6e2b5a9...`)

### W3_models_ignore_translator

People differ, but every model ignores the translator's note.

- Models that passed the gate: none
- Models in the primary H3 test: none
- H3 verdict: **uninformative (no eligible data)**
- H1: illinois/probability rate 0.82 (supported); zonination/probability rate 0.83 (supported); zonination/quantity rate 0.67 (supported)
- Run folder: `worlds/20261127T191221Z_standard_74a4faee_W3_models_ignore_translator_mock_synthetic` (run hash `c26b39fd1bbecfa3...`)

### W4_collapsed_models

Every model gives the same answer to everything (like the AI judge in the music study).

- Models that passed the gate: none
- Models in the primary H3 test: none
- H3 verdict: **uninformative (no eligible data)**
- H1: illinois/probability rate 0.82 (supported); zonination/probability rate 0.83 (supported); zonination/quantity rate 0.67 (supported)
- Run folder: `worlds/20261127T191254Z_standard_25a1a6a2_W4_collapsed_models_mock_synthetic` (run hash `7ac0a0b35a24482e...`)

### W5_mixed_models

One good model, one that ignores the note, one collapsed, one very noisy.

- Models that passed the gate: llama3.1-8b
- Models in the primary H3 test: llama3.1-8b
- H3 verdict: **supported and practically meaningful (dz <= -SESOI and task success improved)** (n = 120, dz = -0.80, p = 0.0005)
- H1: illinois/probability rate 0.82 (supported); zonination/probability rate 0.83 (supported); zonination/quantity rate 0.67 (supported)
- Run folder: `worlds/20261127T191327Z_standard_380ea38c_W5_mixed_models_mock_synthetic` (run hash `66f1db17e3965419...`)

### W6_negation_blind_models

(v0.3.0, H4) Every model reads negative words such as 'probably not' as if they were positive, and more so as a persona.

- Models that passed the gate: gemma3-12b, llama3.1-8b, olmo2-7b, qwen3-8b
- Models in the primary H3 test: llama3.1-8b, qwen3-8b, gemma3-12b, olmo2-7b
- H3 verdict: **supported and practically meaningful (dz <= -SESOI and task success improved)** (n = 120, dz = -0.80, p = 0.0005)
- H1: illinois/probability rate 0.82 (supported); zonination/probability rate 0.83 (supported); zonination/quantity rate 0.67 (supported)
- Run folder: `worlds/20261127T191401Z_standard_03da28d9_W6_negation_blind_models_mock_synthetic` (run hash `33d6dcbbd877fe6b...`)

![gate](figures/v2_gate_by_world.png)

![arms](figures/v3_arm_error_by_world.png)

## Re-execution

W1 was run a second time from an empty cache. Result files that differ: 0. Results root hash: first `c4dcaac2085fcfc6...`, second `c4dcaac2085fcfc6...`.

## False-positive rate and power of the H3 test (no LLM)

The real H3 test (sign-flip permutation, one-sided) applied to simulated per-trial differences with a known true effect, at the registered sample size. 'heavy tailed' uses t(3) errors with 20% exact ties, closer to real listener errors.

| shape | true_dz | n_trials | reps | rejections | rate | rate_ci_upper95 |
|---|---|---|---|---|---|---|
| normal | -0 | 500 | 2000 | 113 | 0.0565 | 0.0657 |
| normal | -0.05 | 500 | 2000 | 583 | 0.291 | 0.309 |
| normal | -0.1 | 500 | 2000 | 1423 | 0.712 | 0.728 |
| normal | -0.15 | 500 | 2000 | 1910 | 0.955 | 0.962 |
| normal | -0.2 | 500 | 2000 | 1992 | 0.996 | 0.998 |
| normal | -0.3 | 500 | 2000 | 2000 | 1 | 1 |
| heavy_tailed | -0 | 500 | 2000 | 102 | 0.051 | 0.0598 |
| heavy_tailed | -0.05 | 500 | 2000 | 597 | 0.298 | 0.316 |
| heavy_tailed | -0.1 | 500 | 2000 | 1449 | 0.725 | 0.741 |
| heavy_tailed | -0.15 | 500 | 2000 | 1909 | 0.955 | 0.962 |
| heavy_tailed | -0.2 | 500 | 2000 | 1993 | 0.997 | 0.998 |
| heavy_tailed | -0.3 | 500 | 2000 | 2000 | 1 | 1 |

![power](figures/v4_h3_power_curve.png)

## False-positive rate of the H1 test (no LLM)

Simulated people whose true pair-mismatch rate is exactly 0.50 for every word (the H1 null), and 0.60.

| true_median_mismatch_rate | n_respondents | reps | bootstrap | rejections | rate | rate_ci_upper95 |
|---|---|---|---|---|---|---|
| 0.50 (null true) | 120 | 300 | 500 | 5 | 0.0167 | 0.0347 |
| 0.60 | 120 | 300 | 500 | 300 | 1 | 1 |

![h1](figures/v5_h1_calibration.png)

## What this does and does not show

- It shows the code finds a planted effect, finds nothing when there is nothing, and catches models that ignore the translator or give one answer to everything.
- It does not show that real models behave like any of these mocks. That is what the known-answer gate and the pilot with the real models (on synthetic people) are for.
- Mock models are far cleaner than real ones, so effect sizes here say nothing about real effect sizes.

Files: `validation_summary.json` (all numbers), `PRESTATED_CHECKS.json`, `worlds/` (complete hashed run folders), `MANIFEST.sha256`, `VALIDATION_HASH.txt`.
