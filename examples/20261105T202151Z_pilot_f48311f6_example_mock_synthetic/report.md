# The Meaning Translator: measuring, predicting and fixing private meanings of vague words

Author: KEYUR SHAILESHKUMAR PATEL

ORCID: https://orcid.org/0009-0008-5261-043X

Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher

Conducted independently; not an official Brunel University London project.

Run 20261105T202151Z_pilot_f48311f6_example_mock_synthetic. Budget: pilot. Master seed 20261025. Config SHA-256 f48311f6492e5aa5... Analysis fingerprint 02cc935fbe7a8f07...

WARNING: MOCK MODELS: these are not real model outputs | SYNTHETIC HUMAN DATA: not the real datasets | PILOT BUDGET: plumbing check only, not for inference

All human data are pre-existing, public and anonymous; no human participants were recruited. Every number below is read from a CSV in results/. Files are listed with SHA-256 hashes in MANIFEST.sha256; RUN_HASH.txt is the single hash of the whole run.

## Status at a glance

- Known-answer gate: 4 of 4 models passed (pass line 90% of calibration games).
- H3 (primary): supported but not practically meaningful: dz reaches the SESOI but task success did not improve (decision 14). Models counted: llama3.1-8b, qwen3-8b, gemma3-12b, olmo2-7b.
- Self-checks: 71 of 71 independent recomputations agree; prompt-leak scan: 0 leaks in 192 listener prompts.
- Answer-collapse rule (> 95% identical): 0 answer sets flagged.

### Known-answer gate

Before the studies, each model played calibration games built from synthetic dictionaries, where the correct answer is known: answer its own meaning of a word it hears (dictionary), use the number in a translator note (note), and choose a word that matches a hidden value (speaker). Study 2 predictors also had to copy a meaning stated in the evidence (evidence). A model that fails is reported and marked uninformative; only passing models count in the primary H3 test.

| model_id | n_games | n_correct | accuracy | pass_rate_required | acc_dictionary | acc_note | acc_speaker | passed | acc_evidence | evidence_passed | unreadable |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3-12b | 40 | 40 | 1 | 0.9 | 1 | 1 | 1 | True | 1 | True | 0 |
| llama3.1-8b | 40 | 40 | 1 | 0.9 | 1 | 1 | 1 | True |  | nan | 0 |
| olmo2-7b | 40 | 40 | 1 | 0.9 | 1 | 1 | 1 | True | 1 | True | 0 |
| qwen3-8b | 40 | 40 | 1 | 0.9 | 1 | 1 | 1 | True | 1 | True | 0 |

![Share of calibration games answered correctly, by model and game type.](figures/gate_accuracy.png)
*Share of calibration games answered correctly, by model and game type.*

### Pre-registered preconditions for H3

| check | detail | id | ok |
|---|---|---|---|
| at least one model passed the known-answer gate and did not collapse | llama3.1-8b, qwen3-8b, gemma3-12b, olmo2-7b | P1 | True |
| manipulation check: the oracle translator lowers error vs no help (one-sided p < .05) | dz = -2.143, p = 0.0080 | P2 | True |
| prompt-leak scan: no listener prompt contained hidden information | 0 leaking prompts | P3 | True |

### Study 1 known-answer check: high words read higher than low words

| model_id | domain | n_pairs | share_correct_order | pass_rate_required | passed |
|---|---|---|---|---|---|
| gemma3-12b | probability | 64 | 1 | 0.9 | True |
| llama3.1-8b | probability | 64 | 1 | 0.9 | True |
| olmo2-7b | probability | 64 | 1 | 0.9 | True |
| qwen3-8b | probability | 64 | 1 | 0.9 | True |

### Study 1 answer-collapse check (persona populations)

| measure | model_id | n_items | n_items_judged | share_items_collapsed | median_identical_share | limit | collapsed | judged |
|---|---|---|---|---|---|---|---|---|
| s1_persona_population | gemma3-12b | 27 | 0 |  |  | 0.95 | False | False |
| s1_persona_population | llama3.1-8b | 27 | 0 |  |  | 0.95 | False | False |
| s1_persona_population | olmo2-7b | 27 | 0 |  |  | 0.95 | False | False |
| s1_persona_population | qwen3-8b | 27 | 0 |  |  | 0.95 | False | False |

### Study 2 answer-collapse check (predictions across people)

| measure | model_condition | n_items | n_items_judged | share_items_collapsed | median_identical_share | limit | collapsed | judged |
|---|---|---|---|---|---|---|---|---|
| s2_predictions_across_people | llm:gemma3-12b:history | 19 | 0 |  |  | 0.95 | False | False |
| s2_predictions_across_people | llm:gemma3-12b:shuffled_history | 19 | 0 |  |  | 0.95 | False | False |
| s2_predictions_across_people | llm:olmo2-7b:history | 19 | 0 |  |  | 0.95 | False | False |
| s2_predictions_across_people | llm:olmo2-7b:shuffled_history | 19 | 0 |  |  | 0.95 | False | False |
| s2_predictions_across_people | llm:qwen3-8b:history | 19 | 0 |  |  | 0.95 | False | False |
| s2_predictions_across_people | llm:qwen3-8b:shuffled_history | 19 | 0 |  |  | 0.95 | False | False |

## Study 1: measure the gap

### H1: do random pairs of people disagree on what vague words mean?

For each dataset and domain: the median (across words) share of person pairs whose readings differ by at least the pre-registered threshold, with a 95% respondent-bootstrap CI and a one-sided test against the pre-registered null rate (Holm-corrected).

Reference: chance_mismatch_rate_random_answers is the rate if people answered at random on the scale (not a test). A rate near it means the threshold, not the people, drives the result.

| dataset | domain | n_respondents | n_words | threshold | median_mismatch_rate | ci_lo | ci_hi | null | p_one_sided | chance_mismatch_rate_random_answers | p_holm | supported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| illinois | probability | 45 | 17 | 5 | 0.817 | 0.792 | 0.836 | 0.5 | 0.002 | 0.953 | 0.00599 | True |
| zonination | probability | 45 | 17 | 5 | 0.825 | 0.803 | 0.85 | 0.5 | 0.002 | 0.953 | 0.00599 | True |
| zonination | quantity | 45 | 10 | 0.176 | 0.666 | 0.635 | 0.717 | 0.5 | 0.002 | 0.913 | 0.00599 | True |

*Per word: human readings and pair gaps*
| dataset | word | domain | n_people | median_value | q25_value | q75_value | median_gap | median_gap_raw_units | mismatch_rate | mismatch_rate_ci_lo | mismatch_rate_ci_hi |
|---|---|---|---|---|---|---|---|---|---|---|---|
| illinois | almost no chance | probability | 45 | 5 | 0 | 10 | 5 | 5.0 points | 0.721 | 0.601 | 0.807 |
| illinois | highly unlikely | probability | 45 | 5 | 0 | 10 | 5 | 5.0 points | 0.745 | 0.618 | 0.821 |
| illinois | almost certainly | probability | 45 | 95 | 90 | 100 | 5 | 5.0 points | 0.765 | 0.682 | 0.822 |
| illinois | probably | probability | 45 | 75 | 65 | 75 | 5 | 5.0 points | 0.787 | 0.706 | 0.843 |
| illinois | probably not | probability | 45 | 25 | 20 | 30 | 5 | 5.0 points | 0.799 | 0.741 | 0.847 |
| illinois | probable | probability | 45 | 70 | 65 | 75 | 5 | 5.0 points | 0.801 | 0.716 | 0.854 |
| illinois | unlikely | probability | 45 | 20 | 15 | 25 | 5 | 5.0 points | 0.802 | 0.745 | 0.85 |
| illinois | highly likely | probability | 45 | 90 | 80 | 95 | 10 | 10.0 points | 0.816 | 0.756 | 0.859 |
| illinois | chances are slight | probability | 45 | 10 | 0 | 15 | 10 | 10.0 points | 0.817 | 0.763 | 0.857 |
| illinois | about even | probability | 45 | 50 | 45 | 55 | 10 | 10.0 points | 0.818 | 0.754 | 0.861 |
| illinois | likely | probability | 45 | 70 | 65 | 75 | 10 | 10.0 points | 0.818 | 0.741 | 0.868 |
| illinois | we believe | probability | 45 | 70 | 65 | 75 | 5 | 5.0 points | 0.82 | 0.774 | 0.859 |
| illinois | little chance | probability | 45 | 10 | 5 | 15 | 10 | 10.0 points | 0.835 | 0.787 | 0.873 |
| illinois | very good chance | probability | 45 | 80 | 70 | 85 | 10 | 10.0 points | 0.837 | 0.775 | 0.886 |
| illinois | better than even | probability | 45 | 60 | 55 | 65 | 10 | 10.0 points | 0.842 | 0.787 | 0.876 |
| illinois | improbable | probability | 45 | 10 | 5 | 15 | 10 | 10.0 points | 0.855 | 0.813 | 0.885 |
| illinois | we doubt | probability | 45 | 20 | 15 | 30 | 10 | 10.0 points | 0.873 | 0.832 | 0.904 |
| zonination | almost no chance | probability | 45 | 0 | 0 | 10 | 5 | 5.0 points | 0.589 | 0.433 | 0.725 |
| zonination | highly unlikely | probability | 45 | 0 | 0 | 10 | 5 | 5.0 points | 0.691 | 0.565 | 0.805 |
| zonination | almost certainly | probability | 45 | 95 | 90 | 100 | 5 | 5.0 points | 0.704 | 0.586 | 0.792 |
| zonination | probably not | probability | 45 | 25 | 20 | 30 | 5 | 5.0 points | 0.793 | 0.708 | 0.861 |
| zonination | about even | probability | 45 | 50 | 45 | 55 | 5 | 5.0 points | 0.798 | 0.726 | 0.847 |
| zonination | chances are slight | probability | 45 | 10 | 5 | 15 | 5 | 5.0 points | 0.817 | 0.764 | 0.856 |
| zonination | little chance | probability | 45 | 10 | 0 | 15 | 10 | 10.0 points | 0.822 | 0.756 | 0.87 |
| zonination | better than even | probability | 45 | 60 | 55 | 65 | 5 | 5.0 points | 0.825 | 0.766 | 0.869 |
| zonination | probably | probability | 45 | 75 | 70 | 80 | 5 | 5.0 points | 0.825 | 0.755 | 0.875 |
| zonination | probable | probability | 45 | 75 | 65 | 75 | 10 | 10.0 points | 0.831 | 0.767 | 0.88 |
| zonination | likely | probability | 45 | 75 | 70 | 80 | 10 | 10.0 points | 0.839 | 0.794 | 0.882 |
| zonination | improbable | probability | 45 | 10 | 5 | 20 | 10 | 10.0 points | 0.841 | 0.789 | 0.88 |
| zonination | very good chance | probability | 45 | 80 | 75 | 90 | 10 | 10.0 points | 0.842 | 0.795 | 0.88 |
| zonination | unlikely | probability | 45 | 15 | 10 | 25 | 10 | 10.0 points | 0.852 | 0.814 | 0.888 |
| zonination | highly likely | probability | 45 | 90 | 80 | 95 | 10 | 10.0 points | 0.856 | 0.792 | 0.889 |
| zonination | we doubt | probability | 45 | 20 | 15 | 30 | 10 | 10.0 points | 0.858 | 0.789 | 0.903 |
| zonination | we believe | probability | 45 | 70 | 65 | 80 | 10 | 10.0 points | 0.859 | 0.808 | 0.899 |
| zonination | some | quantity | 45 | 5.43 | 3.02 | 7.27 | 0.241 | factor 1.74 | 0.595 | 0.546 | 0.65 |
| zonination | many | quantity | 45 | 23.4 | 16.6 | 34.3 | 0.239 | factor 1.73 | 0.609 | 0.496 | 0.697 |
| zonination | a few | quantity | 45 | 2.12 | 1.5 | 3.51 | 0.242 | factor 1.75 | 0.631 | 0.545 | 0.704 |
| zonination | a lot | quantity | 45 | 37.2 | 21.4 | 53.7 | 0.273 | factor 1.87 | 0.649 | 0.552 | 0.724 |
| zonination | dozens | quantity | 45 | 33.6 | 24 | 57 | 0.254 | factor 1.79 | 0.662 | 0.558 | 0.746 |
| zonination | scores of | quantity | 45 | 73.9 | 52.1 | 103 | 0.277 | factor 1.89 | 0.671 | 0.566 | 0.747 |
| zonination | several | quantity | 45 | 6.96 | 3.91 | 9.96 | 0.311 | factor 2.05 | 0.7 | 0.631 | 0.76 |
| zonination | a couple | quantity | 45 | 1.75 | 1.3 | 3.4 | 0.318 | factor 2.08 | 0.713 | 0.644 | 0.78 |
| zonination | fractions of | quantity | 45 | 0.323 | 0.207 | 0.554 | 0.328 | factor 2.13 | 0.73 | 0.652 | 0.787 |
| zonination | hundreds of | quantity | 45 | 323 | 163 | 501 | 0.395 | factor 2.49 | 0.777 | 0.712 | 0.831 |

![Human readings of probability words; diamonds are each model's default answer.](figures/s1_probability_distributions.png)
*Human readings of probability words; diamonds are each model's default answer.*

![Human readings of quantity words; diamonds are each model's default answer.](figures/s1_quantity_distributions.png)
*Human readings of quantity words; diamonds are each model's default answer.*

![Pair mismatch rate per word (dashed line = pre-registered null).](figures/s1_mismatch_rates.png)
*Pair mismatch rate per word (dashed line = pre-registered null).*

### Are private dictionaries systematic?

Leave-one-word-out: error predicting a held-out word from the population mean vs from the person's own shrunk linear map. Positive improvement = a person's other answers carry information.

| dataset | domain | n_respondents | mae_population_mean | mae_person_map | improvement | improvement_ci_lo | improvement_ci_hi | share_people_improved |
|---|---|---|---|---|---|---|---|---|
| illinois | probability | 45 | 6.58 | 4.97 | 1.61 | 1.13 | 2.2 | 0.8 |
| zonination | probability | 45 | 6.74 | 5.01 | 1.73 | 1.27 | 2.23 | 0.822 |
| zonination | quantity | 45 | 0.242 | 0.176 | 0.0657 | 0.0424 | 0.0952 | 0.822 |

### Replication across the two probability datasets

| word | median_gap_illinois | median_gap_zonination | median_value_illinois | median_value_zonination | mismatch_rate_illinois | mismatch_rate_zonination |
|---|---|---|---|---|---|---|
| about even | 10 | 5 | 50 | 50 | 0.818 | 0.798 |
| almost certainly | 5 | 5 | 95 | 95 | 0.765 | 0.704 |
| almost no chance | 5 | 5 | 5 | 0 | 0.721 | 0.589 |
| better than even | 10 | 5 | 60 | 60 | 0.842 | 0.825 |
| chances are slight | 10 | 5 | 10 | 10 | 0.817 | 0.817 |
| highly likely | 10 | 10 | 90 | 90 | 0.816 | 0.856 |
| highly unlikely | 5 | 5 | 5 | 0 | 0.745 | 0.691 |
| improbable | 10 | 10 | 10 | 10 | 0.855 | 0.841 |
| likely | 10 | 10 | 70 | 75 | 0.818 | 0.839 |
| little chance | 10 | 10 | 10 | 10 | 0.835 | 0.822 |
| probable | 5 | 10 | 70 | 75 | 0.801 | 0.831 |
| probably | 5 | 5 | 75 | 75 | 0.787 | 0.825 |
| probably not | 5 | 5 | 25 | 25 | 0.799 | 0.793 |
| unlikely | 5 | 10 | 20 | 15 | 0.802 | 0.852 |
| very good chance | 10 | 10 | 80 | 80 | 0.837 | 0.842 |
| we believe | 5 | 10 | 70 | 70 | 0.82 | 0.859 |
| we doubt | 10 | 10 | 20 | 20 | 0.873 | 0.858 |

### Multiverse: does H1 depend on the threshold or the exclusion rule?

| dataset | domain | share_of_specifications_supporting_H1 |
|---|---|---|
| illinois | probability | 0.333 |
| zonination | probability | 0.333 |
| zonination | quantity | 0.333 |

*All specifications*
| dataset | domain | exclusions | threshold_level | threshold | median_mismatch_rate | ci_lo | ci_hi | p_holm | supported |
|---|---|---|---|---|---|---|---|---|---|
| illinois | probability | with_exclusions | primary | 5 | 0.817 | 0.792 | 0.836 | 0.00599 | True |
| zonination | probability | with_exclusions | primary | 5 | 0.825 | 0.803 | 0.85 | 0.00599 | True |
| zonination | quantity | with_exclusions | primary | 0.176 | 0.666 | 0.635 | 0.717 | 0.00599 | True |
| illinois | probability | with_exclusions | sens0 | 10 | 0.503 | 0.47 | 0.552 | 0.85 | False |
| zonination | probability | with_exclusions | sens0 | 10 | 0.521 | 0.462 | 0.571 | 0.85 | False |
| zonination | quantity | with_exclusions | sens0 | 0.301 | 0.468 | 0.411 | 0.525 | 0.85 | False |
| illinois | probability | with_exclusions | sens1 | 15 | 0.267 | 0.216 | 0.325 | 1 | False |
| zonination | probability | with_exclusions | sens1 | 15 | 0.279 | 0.223 | 0.34 | 1 | False |
| zonination | quantity | with_exclusions | sens1 | 0.477 | 0.247 | 0.186 | 0.309 | 1 | False |
| illinois | probability | no_exclusions | primary | 5 | 0.817 | 0.794 | 0.834 | 0.00599 | True |
| zonination | probability | no_exclusions | primary | 5 | 0.825 | 0.802 | 0.849 | 0.00599 | True |
| zonination | quantity | no_exclusions | primary | 0.176 | 0.666 | 0.626 | 0.714 | 0.00599 | True |
| illinois | probability | no_exclusions | sens0 | 10 | 0.503 | 0.47 | 0.55 | 0.826 | False |
| zonination | probability | no_exclusions | sens0 | 10 | 0.521 | 0.465 | 0.567 | 0.826 | False |
| zonination | quantity | no_exclusions | sens0 | 0.301 | 0.468 | 0.405 | 0.527 | 0.858 | False |
| illinois | probability | no_exclusions | sens1 | 15 | 0.267 | 0.219 | 0.315 | 1 | False |
| zonination | probability | no_exclusions | sens1 | 15 | 0.279 | 0.229 | 0.342 | 1 | False |
| zonination | quantity | no_exclusions | sens1 | 0.477 | 0.247 | 0.177 | 0.309 | 1 | False |

### Robustness: H1 without exclusions

| dataset | domain | n_respondents | n_words | threshold | median_mismatch_rate | ci_lo | ci_hi | null | p_one_sided | chance_mismatch_rate_random_answers | p_holm | supported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| illinois | probability | 45 | 17 | 5 | 0.817 | 0.794 | 0.837 | 0.5 | 0.002 | 0.953 | 0.00599 | True |
| zonination | probability | 45 | 17 | 5 | 0.825 | 0.802 | 0.848 | 0.5 | 0.002 | 0.953 | 0.00599 | True |
| zonination | quantity | 45 | 10 | 0.176 | 0.666 | 0.629 | 0.717 | 0.5 | 0.002 | 0.913 | 0.00599 | True |

### Human vs AI readings (exploratory)

Each model's default reading of each word: its percentile in the human distribution, and the share of people who would mismatch with the model (vs the human-human pair mismatch rate).

| model_id | domain | mean_abs_gap | human_ai_mismatch | human_human_mismatch | words |
|---|---|---|---|---|---|
| gemma3-12b | probability | 1.99 | 0.524 | 0.806 | 17 |
| gemma3-12b | quantity | 0.0748 | 0.571 | 0.674 | 10 |
| llama3.1-8b | probability | 2.48 | 0.592 | 0.806 | 17 |
| llama3.1-8b | quantity | 0.0678 | 0.562 | 0.674 | 10 |
| olmo2-7b | probability | 2.25 | 0.547 | 0.806 | 17 |
| olmo2-7b | quantity | 0.0652 | 0.571 | 0.674 | 10 |
| qwen3-8b | probability | 2.42 | 0.6 | 0.806 | 17 |
| qwen3-8b | quantity | 0.0612 | 0.569 | 0.674 | 10 |

### Are simulated personas as diverse as real people? (exploratory)

| model_id | domain | median_sd_ratio | llm_mismatch | human_mismatch |
|---|---|---|---|---|
| gemma3-12b | probability | 0.981 | 0.698 | 0.806 |
| gemma3-12b | quantity | 0.544 | 0.487 | 0.674 |
| llama3.1-8b | probability | 0.965 | 0.671 | 0.806 |
| llama3.1-8b | quantity | 0.44 | 0.46 | 0.674 |
| olmo2-7b | probability | 1.01 | 0.749 | 0.806 |
| olmo2-7b | quantity | 0.466 | 0.36 | 0.674 |
| qwen3-8b | probability | 0.911 | 0.671 | 0.806 |
| qwen3-8b | quantity | 0.677 | 0.48 | 0.674 |

![SD ratio < 1 means personas are too uniform.](figures/s1_dispersion.png)
*SD ratio < 1 means personas are too uniform.*

### Exploratory words (LLM personas only: no human benchmark exists)

| model_id | word | context | unit | median_value | q25_value | q75_value | mismatch_rate |
|---|---|---|---|---|---|---|---|
| gemma3-12b | ASAP | manager | hours until action is expected | 5.03 | 4.63 | 6.04 | 0.133 |
| gemma3-12b | ASAP | none | hours until action is expected | 6.59 | 5.11 | 8.85 | 0.467 |
| gemma3-12b | I'll try | manager | percent chance it will actually happen (0-100) | 57.2 | 48.5 | 64.5 | 0.667 |
| gemma3-12b | I'll try | none | percent chance it will actually happen (0-100) | 49.1 | 47.4 | 53.1 | 0.467 |
| gemma3-12b | I'm fine | manager | percent chance the literal meaning is true (0-100) | 57.8 | 54.7 | 66 | 0.8 |
| gemma3-12b | I'm fine | none | percent chance the literal meaning is true (0-100) | 64.3 | 59.7 | 66.6 | 0.733 |
| gemma3-12b | in a bit | manager | hours from now | 1.05 | 0.825 | 1.41 | 0.133 |
| gemma3-12b | in a bit | none | hours from now | 1.67 | 1.28 | 1.9 | 0.4 |
| gemma3-12b | let's see | manager | percent chance it will actually happen (0-100) | 37.7 | 32.1 | 43.1 | 0.733 |
| gemma3-12b | let's see | none | percent chance it will actually happen (0-100) | 34.2 | 29.3 | 39.2 | 0.733 |
| gemma3-12b | maybe | manager | percent chance it will actually happen (0-100) | 45.8 | 35.6 | 53.8 | 0.867 |
| gemma3-12b | maybe | none | percent chance it will actually happen (0-100) | 37.1 | 34.4 | 42.2 | 0.733 |
| gemma3-12b | no worries | manager | percent chance the literal meaning is true (0-100) | 75.5 | 70.7 | 79.2 | 0.867 |
| gemma3-12b | no worries | none | percent chance the literal meaning is true (0-100) | 73.4 | 65.4 | 75.2 | 0.733 |
| gemma3-12b | shortly | manager | hours from now | 3.85 | 3.48 | 5.62 | 0.467 |
| gemma3-12b | shortly | none | hours from now | 4.11 | 3.27 | 4.74 | 0.0667 |
| gemma3-12b | soon | manager | hours from now | 63.6 | 48.4 | 75.7 | 0.533 |
| gemma3-12b | soon | none | hours from now | 94.7 | 74.1 | 119 | 0.4 |
| gemma3-12b | urgent | manager | hours until action is expected | 4.9 | 4.31 | 5.12 | 0.0667 |
| gemma3-12b | urgent | none | hours until action is expected | 5.14 | 3.75 | 5.75 | 0.533 |
| gemma3-12b | when you get a chance | manager | hours until action is expected | 99.2 | 62.5 | 122 | 0.533 |
| gemma3-12b | when you get a chance | none | hours until action is expected | 72.5 | 60.3 | 80 | 0.333 |
| llama3.1-8b | ASAP | manager | hours until action is expected | 4.17 | 3.62 | 5.93 | 0.4 |
| llama3.1-8b | ASAP | none | hours until action is expected | 6.65 | 6.3 | 8.14 | 0.133 |
| llama3.1-8b | I'll try | manager | percent chance it will actually happen (0-100) | 52.1 | 47.6 | 53.8 | 0.733 |
| llama3.1-8b | I'll try | none | percent chance it will actually happen (0-100) | 51.2 | 47.5 | 59.3 | 0.933 |
| llama3.1-8b | I'm fine | manager | percent chance the literal meaning is true (0-100) | 61 | 59.6 | 63.1 | 0.333 |
| llama3.1-8b | I'm fine | none | percent chance the literal meaning is true (0-100) | 63.4 | 61.8 | 64.1 | 0.6 |
| llama3.1-8b | in a bit | manager | hours from now | 1.16 | 0.863 | 1.28 | 0.2 |
| llama3.1-8b | in a bit | none | hours from now | 1.12 | 1.06 | 1.21 | 0.267 |
| llama3.1-8b | let's see | manager | percent chance it will actually happen (0-100) | 30.7 | 26.2 | 32.9 | 0.733 |
| llama3.1-8b | let's see | none | percent chance it will actually happen (0-100) | 39 | 31.1 | 43.6 | 0.867 |
| llama3.1-8b | maybe | manager | percent chance it will actually happen (0-100) | 39.1 | 30.9 | 48.5 | 0.6 |
| llama3.1-8b | maybe | none | percent chance it will actually happen (0-100) | 41.1 | 32.8 | 48.8 | 0.733 |
| llama3.1-8b | no worries | manager | percent chance the literal meaning is true (0-100) | 76.2 | 71 | 78 | 0.6 |
| llama3.1-8b | no worries | none | percent chance the literal meaning is true (0-100) | 66.7 | 64.3 | 71.4 | 0.733 |
| llama3.1-8b | shortly | manager | hours from now | 3.93 | 3.29 | 4.67 | 0.133 |
| llama3.1-8b | shortly | none | hours from now | 4.37 | 3.05 | 6.89 | 0.733 |
| llama3.1-8b | soon | manager | hours from now | 81.9 | 70 | 121 | 0.533 |
| llama3.1-8b | soon | none | hours from now | 78 | 56 | 92.4 | 0.533 |
| llama3.1-8b | urgent | manager | hours until action is expected | 3.55 | 3.1 | 4.42 | 0.0667 |
| llama3.1-8b | urgent | none | hours until action is expected | 3.72 | 3.19 | 4.29 | 0.133 |
| llama3.1-8b | when you get a chance | manager | hours until action is expected | 93.2 | 52.4 | 134 | 0.733 |
| llama3.1-8b | when you get a chance | none | hours until action is expected | 75.7 | 63.9 | 78.5 | 0.0667 |
| olmo2-7b | ASAP | manager | hours until action is expected | 5.54 | 4.58 | 6.9 | 0.267 |
| olmo2-7b | ASAP | none | hours until action is expected | 6 | 4.79 | 8.63 | 0.4 |
| olmo2-7b | I'll try | manager | percent chance it will actually happen (0-100) | 51.9 | 48.2 | 56.9 | 0.733 |
| olmo2-7b | I'll try | none | percent chance it will actually happen (0-100) | 61.5 | 51.9 | 65.6 | 0.8 |
| olmo2-7b | I'm fine | manager | percent chance the literal meaning is true (0-100) | 60.9 | 55.4 | 64.7 | 0.867 |
| olmo2-7b | I'm fine | none | percent chance the literal meaning is true (0-100) | 64.7 | 61.9 | 71.9 | 0.8 |
| olmo2-7b | in a bit | manager | hours from now | 0.84 | 0.62 | 0.993 | 0 |
| olmo2-7b | in a bit | none | hours from now | 1.23 | 1.16 | 1.51 | 0 |
| olmo2-7b | let's see | manager | percent chance it will actually happen (0-100) | 37.5 | 33.2 | 45.8 | 0.733 |
| olmo2-7b | let's see | none | percent chance it will actually happen (0-100) | 45 | 35.7 | 47.7 | 0.667 |
| olmo2-7b | maybe | manager | percent chance it will actually happen (0-100) | 48 | 38.5 | 51.3 | 0.733 |
| olmo2-7b | maybe | none | percent chance it will actually happen (0-100) | 37 | 33.5 | 43.4 | 0.733 |
| olmo2-7b | no worries | manager | percent chance the literal meaning is true (0-100) | 69.1 | 66.7 | 75.5 | 0.667 |
| olmo2-7b | no worries | none | percent chance the literal meaning is true (0-100) | 69.3 | 57.1 | 82.6 | 0.933 |
| olmo2-7b | shortly | manager | hours from now | 4.41 | 3.16 | 5.49 | 0.467 |
| olmo2-7b | shortly | none | hours from now | 3.71 | 3.04 | 4.18 | 0.2 |
| olmo2-7b | soon | manager | hours from now | 76.8 | 67.9 | 79.2 | 0.4 |
| olmo2-7b | soon | none | hours from now | 66.6 | 64.2 | 78.8 | 0.333 |
| olmo2-7b | urgent | manager | hours until action is expected | 4.14 | 4.08 | 4.84 | 0.0667 |
| olmo2-7b | urgent | none | hours until action is expected | 4.12 | 3.1 | 5.4 | 0.267 |
| olmo2-7b | when you get a chance | manager | hours until action is expected | 75.8 | 59.3 | 84.4 | 0.4 |
| olmo2-7b | when you get a chance | none | hours until action is expected | 104 | 77.1 | 140 | 0.667 |
| qwen3-8b | ASAP | manager | hours until action is expected | 7.8 | 6.79 | 9.04 | 0.333 |
| qwen3-8b | ASAP | none | hours until action is expected | 5.25 | 3.89 | 5.54 | 0.267 |
| qwen3-8b | I'll try | manager | percent chance it will actually happen (0-100) | 50.6 | 46.3 | 53.9 | 0.6 |
| qwen3-8b | I'll try | none | percent chance it will actually happen (0-100) | 53.5 | 48.4 | 55 | 0.533 |
| qwen3-8b | I'm fine | manager | percent chance the literal meaning is true (0-100) | 62.2 | 52.5 | 65.2 | 0.867 |
| qwen3-8b | I'm fine | none | percent chance the literal meaning is true (0-100) | 57.8 | 51.8 | 63.9 | 0.667 |
| qwen3-8b | in a bit | manager | hours from now | 0.93 | 0.805 | 1.08 | 0 |
| qwen3-8b | in a bit | none | hours from now | 0.93 | 0.698 | 1.28 | 0.2 |
| qwen3-8b | let's see | manager | percent chance it will actually happen (0-100) | 34.6 | 27.4 | 38.9 | 0.8 |
| qwen3-8b | let's see | none | percent chance it will actually happen (0-100) | 34.2 | 30.5 | 38.6 | 0.8 |
| qwen3-8b | maybe | manager | percent chance it will actually happen (0-100) | 31.9 | 30 | 35.2 | 0.6 |
| qwen3-8b | maybe | none | percent chance it will actually happen (0-100) | 44.7 | 41.9 | 45.7 | 0.4 |
| qwen3-8b | no worries | manager | percent chance the literal meaning is true (0-100) | 63.5 | 58.3 | 68.4 | 0.867 |
| qwen3-8b | no worries | none | percent chance the literal meaning is true (0-100) | 76.5 | 66.1 | 77.2 | 0.533 |
*(first 80 of 88 rows; full table in results/)*

## Study 2: predict the gap

Each simulated person is one real respondent. Predictors saw some of the person's words with the values they meant and predicted the held-out words. Error is in units of the word's human SD.

| domain | predictor | n_profiles | missing_rate | mae_std | mae_std_ci_lo | mae_std_ci_hi | mae_raw_scale |
|---|---|---|---|---|---|---|---|
| probability | llm:gemma3-12b:no_history | 6 | 0 | 0.626 | 0.457 | 0.784 | 4.98 |
| probability | llm:olmo2-7b:no_history | 6 | 0 | 0.626 | 0.481 | 0.791 | 4.98 |
| probability | llm:qwen3-8b:no_history | 6 | 0 | 0.626 | 0.449 | 0.783 | 4.98 |
| probability | population_mean | 6 | 0 | 0.642 | 0.482 | 0.821 | 5.09 |
| probability | llm:gemma3-12b:shuffled_history | 6 | 0 | 0.657 | 0.509 | 0.813 | 5.22 |
| probability | llm:olmo2-7b:shuffled_history | 6 | 0 | 0.657 | 0.524 | 0.825 | 5.22 |
| probability | llm:qwen3-8b:shuffled_history | 6 | 0 | 0.657 | 0.516 | 0.805 | 5.22 |
| probability | llm:gemma3-12b:history | 6 | 0 | 0.66 | 0.482 | 0.798 | 5.24 |
| probability | llm:olmo2-7b:history | 6 | 0 | 0.66 | 0.523 | 0.794 | 5.24 |
| probability | llm:qwen3-8b:history | 6 | 0 | 0.66 | 0.492 | 0.801 | 5.24 |
| probability | person_offset | 6 | 0 | 0.673 | 0.503 | 0.796 | 5.29 |
| probability | knn | 6 | 0 | 0.697 | 0.571 | 0.793 | 5.59 |
| quantity | llm:gemma3-12b:shuffled_history | 6 | 0 | 0.729 | 0.635 | 0.817 | 0.236 |
| quantity | llm:olmo2-7b:shuffled_history | 6 | 0 | 0.729 | 0.618 | 0.816 | 0.236 |
| quantity | llm:qwen3-8b:shuffled_history | 6 | 0 | 0.729 | 0.62 | 0.824 | 0.236 |
| quantity | llm:gemma3-12b:history | 6 | 0 | 0.734 | 0.653 | 0.812 | 0.237 |
| quantity | llm:olmo2-7b:history | 6 | 0 | 0.734 | 0.653 | 0.815 | 0.237 |
| quantity | llm:qwen3-8b:history | 6 | 0 | 0.734 | 0.652 | 0.825 | 0.237 |
| quantity | person_offset | 6 | 0 | 0.741 | 0.625 | 0.866 | 0.236 |
| quantity | llm:gemma3-12b:no_history | 6 | 0 | 0.81 | 0.683 | 0.943 | 0.26 |
| quantity | llm:olmo2-7b:no_history | 6 | 0 | 0.81 | 0.663 | 0.942 | 0.26 |
| quantity | llm:qwen3-8b:no_history | 6 | 0 | 0.81 | 0.669 | 0.954 | 0.26 |
| quantity | knn | 6 | 0 | 0.823 | 0.739 | 0.921 | 0.269 |
| quantity | population_mean | 6 | 0 | 0.883 | 0.759 | 1.02 | 0.282 |

![Prediction error by predictor.](figures/s2_predictor_errors.png)
*Prediction error by predictor.*

### H2 tests (unit = profile; sign-flip permutation; Holm within hypothesis)

| domain | hypothesis | model | comparison | n_profiles | mean_diff_std_err | dz | alternative | mde_dz_80pct_power | p | tost_p | p_holm | gate_evidence_passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| probability | H2a | qwen3-8b | llm:qwen3-8b:history vs population_mean | 6 | 0.0184 | 0.124 | less | 1.19 | 0.611 |  | 1 | True |
| probability | H2b | qwen3-8b | llm:qwen3-8b:history vs person_offset | 6 | -0.0134 | -0.238 | two-sided | 1.43 | 0.555 | 0.535 | 1 | True |
| probability | H2c | qwen3-8b | llm:qwen3-8b:history vs llm:qwen3-8b:no_history | 6 | 0.0342 | 0.31 | less | 1.19 | 0.683 |  | 1 | True |
| probability | H2d | qwen3-8b | llm:qwen3-8b:history vs llm:qwen3-8b:shuffled_history | 6 | 0.00291 | 0.0138 | less | 1.19 | 0.571 |  | 1 | True |
| probability | H2a | gemma3-12b | llm:gemma3-12b:history vs population_mean | 6 | 0.0184 | 0.124 | less | 1.19 | 0.615 |  | 1 | True |
| probability | H2b | gemma3-12b | llm:gemma3-12b:history vs person_offset | 6 | -0.0134 | -0.238 | two-sided | 1.43 | 0.557 | 0.535 | 1 | True |
| probability | H2c | gemma3-12b | llm:gemma3-12b:history vs llm:gemma3-12b:no_history | 6 | 0.0342 | 0.31 | less | 1.19 | 0.711 |  | 1 | True |
| probability | H2d | gemma3-12b | llm:gemma3-12b:history vs llm:gemma3-12b:shuffled_history | 6 | 0.00291 | 0.0138 | less | 1.19 | 0.547 |  | 1 | True |
| probability | H2a | olmo2-7b | llm:olmo2-7b:history vs population_mean | 6 | 0.0184 | 0.124 | less | 1.19 | 0.581 |  | 1 | True |
| probability | H2b | olmo2-7b | llm:olmo2-7b:history vs person_offset | 6 | -0.0134 | -0.238 | two-sided | 1.43 | 0.533 | 0.535 | 1 | True |
| probability | H2c | olmo2-7b | llm:olmo2-7b:history vs llm:olmo2-7b:no_history | 6 | 0.0342 | 0.31 | less | 1.19 | 0.709 |  | 1 | True |
| probability | H2d | olmo2-7b | llm:olmo2-7b:history vs llm:olmo2-7b:shuffled_history | 6 | 0.00291 | 0.0138 | less | 1.19 | 0.515 |  | 1 | True |
| quantity | H2a | qwen3-8b | llm:qwen3-8b:history vs population_mean | 6 | -0.149 | -1.06 | less | 1.19 | 0.018 |  | 0.0898 | True |
| quantity | H2b | qwen3-8b | llm:qwen3-8b:history vs person_offset | 6 | -0.00726 | -0.0287 | two-sided | 1.43 | 0.96 | 0.346 | 1 | True |
| quantity | H2c | qwen3-8b | llm:qwen3-8b:history vs llm:qwen3-8b:no_history | 6 | -0.0758 | -0.741 | less | 1.19 | 0.0878 |  | 0.527 | True |
| quantity | H2d | qwen3-8b | llm:qwen3-8b:history vs llm:qwen3-8b:shuffled_history | 6 | 0.0049 | 0.102 | less | 1.19 | 0.643 |  | 1 | True |
| quantity | H2a | gemma3-12b | llm:gemma3-12b:history vs population_mean | 6 | -0.149 | -1.06 | less | 1.19 | 0.024 |  | 0.0958 | True |
| quantity | H2b | gemma3-12b | llm:gemma3-12b:history vs person_offset | 6 | -0.00726 | -0.0287 | two-sided | 1.43 | 0.924 | 0.346 | 1 | True |
| quantity | H2c | gemma3-12b | llm:gemma3-12b:history vs llm:gemma3-12b:no_history | 6 | -0.0758 | -0.741 | less | 1.19 | 0.134 |  | 0.619 | True |
| quantity | H2d | gemma3-12b | llm:gemma3-12b:history vs llm:gemma3-12b:shuffled_history | 6 | 0.0049 | 0.102 | less | 1.19 | 0.587 |  | 1 | True |
| quantity | H2a | olmo2-7b | llm:olmo2-7b:history vs population_mean | 6 | -0.149 | -1.06 | less | 1.19 | 0.014 |  | 0.0838 | True |
| quantity | H2b | olmo2-7b | llm:olmo2-7b:history vs person_offset | 6 | -0.00726 | -0.0287 | two-sided | 1.43 | 0.942 | 0.346 | 1 | True |
| quantity | H2c | olmo2-7b | llm:olmo2-7b:history vs llm:olmo2-7b:no_history | 6 | -0.0758 | -0.741 | less | 1.19 | 0.124 |  | 0.619 | True |
| quantity | H2d | olmo2-7b | llm:olmo2-7b:history vs llm:olmo2-7b:shuffled_history | 6 | 0.0049 | 0.102 | less | 1.19 | 0.593 |  | 1 | True |

### Predicting the pair gap

Does the predicted gap between two people track their true gap? AUC for detecting a mismatch (0.5 = chance; population mean always predicts no gap, so its AUC is uninformative).

| domain | predictor | n_pair_words | spearman_gap | auc_mismatch | base_rate_mismatch |
|---|---|---|---|---|---|
| probability | knn | 39 | 0.0848 | 0.531 | 0.769 |
| probability | llm:gemma3-12b:history | 39 | 0.0233 | 0.511 | 0.769 |
| probability | llm:gemma3-12b:no_history | 39 |  | 0.5 | 0.769 |
| probability | llm:gemma3-12b:shuffled_history | 39 | 0.18 | 0.522 | 0.769 |
| probability | llm:olmo2-7b:history | 39 | 0.0233 | 0.511 | 0.769 |
| probability | llm:olmo2-7b:no_history | 39 |  | 0.5 | 0.769 |
| probability | llm:olmo2-7b:shuffled_history | 39 | 0.18 | 0.522 | 0.769 |
| probability | llm:qwen3-8b:history | 39 | 0.0233 | 0.511 | 0.769 |
| probability | llm:qwen3-8b:no_history | 39 |  | 0.5 | 0.769 |
| probability | llm:qwen3-8b:shuffled_history | 39 | 0.18 | 0.522 | 0.769 |
| probability | person_offset | 39 | 0.0294 | 0.559 | 0.769 |
| probability | population_mean | 39 |  | 0.5 | 0.769 |
| quantity | knn | 30 | -0.0687 | 0.41 | 0.667 |
| quantity | llm:gemma3-12b:history | 30 | -0.00156 | 0.42 | 0.667 |
| quantity | llm:gemma3-12b:no_history | 30 |  | 0.5 | 0.667 |
| quantity | llm:gemma3-12b:shuffled_history | 30 | 0.126 | 0.56 | 0.667 |
| quantity | llm:olmo2-7b:history | 30 | -0.00156 | 0.42 | 0.667 |
| quantity | llm:olmo2-7b:no_history | 30 |  | 0.5 | 0.667 |
| quantity | llm:olmo2-7b:shuffled_history | 30 | 0.126 | 0.56 | 0.667 |
| quantity | llm:qwen3-8b:history | 30 | -0.00156 | 0.42 | 0.667 |
| quantity | llm:qwen3-8b:no_history | 30 |  | 0.5 | 0.667 |
| quantity | llm:qwen3-8b:shuffled_history | 30 | 0.126 | 0.56 | 0.667 |
| quantity | person_offset | 30 | -0.341 | 0.335 | 0.667 |
| quantity | population_mean | 30 |  | 0.5 | 0.667 |

## Study 3: fix the gap

Paired design: every trial is played in every arm. Contrast = treatment minus control on the listener's error (negative = treatment helps). CI: bootstrap over speaker profiles. p: sign-flip permutation over trials. The primary contrast is tested alone; secondary contrasts are Holm-corrected.

| scope | role | contrast | outcome | models_included | n_trials | mde_dz_80pct_power | mde_raw_units | mean_treat | mean_ctrl | mean_diff | ci_lo | ci_hi | dz | alternative | p | tost_p_sesoi | p_holm | meets_sesoi | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pooled | primary | mediator_predicted - generic_clarify | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.09 | -0.358 | -1.09 | less | 0.00599 | 0.984 | 0.00599 | True | nan |
| pooled | secondary | mediator_oracle - mediator_predicted | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 8 | 0.978 | 0.666 | 0 | 0.66 | -0.66 | -1.07 | -0.198 | -0.97 | less | 0.0279 | 0.973 | 0.112 | True | nan |
| pooled | secondary | generic_clarify - no_help | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 8 | 0.978 | 0 | 1.38 | 1.38 | 0 | 0 | 0 |  | less | 1 | 0 | 1 | False | nan |
| pooled | secondary | mediator_predicted - no_help | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.09 | -0.366 | -1.09 | less | 0.00798 | 0.984 | 0.0479 | True | nan |
| pooled | secondary | mediator_predicted - mediator_stat | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 8 | 1.16 | 0.276 | 0.66 | 0.64 | 0.0204 | -0.133 | 0.186 | 0.0856 | two-sided | 0.834 | 0.43 | 1 | False | nan |
| pooled | secondary | mediator_predicted - mediator_generic | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 8 | 0.978 | 0.647 | 0.66 | 0.935 | -0.274 | -0.782 | 0.0912 | -0.414 | less | 0.114 | 0.76 | 0.341 | True | nan |
| pooled | secondary | mediator_oracle - mediator_generic | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 8 | 0.978 | 0.804 | 0 | 0.935 | -0.935 | -1.44 | -0.358 | -1.14 | less | 0.018 | 0.987 | 0.0898 | True | nan |
| pooled | precondition | mediator_oracle - no_help | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 8 | 0.978 | 0.631 | 0 | 1.38 | -1.38 | -1.73 | -0.959 | -2.14 | less | 0.00798 | 1 | 0.00798 | True | nan |
| pooled_all_models | primary | mediator_predicted - generic_clarify | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 32 | 0.449 | 0.284 | 0.66 | 1.38 | -0.723 | -1.07 | -0.35 | -1.14 | less | 0.002 | 1 | 0.002 | True | nan |
| pooled_all_models | secondary | mediator_oracle - mediator_predicted | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 32 | 0.449 | 0.291 | 0 | 0.66 | -0.66 | -1.06 | -0.284 | -1.02 | less | 0.002 | 1 | 0.012 | True | nan |
| pooled_all_models | secondary | generic_clarify - no_help | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 32 | 0.449 | 0 | 1.38 | 1.38 | 0 | 0 | 0 |  | less | 1 | 0 | 1 | False | nan |
| pooled_all_models | secondary | mediator_predicted - no_help | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 32 | 0.449 | 0.284 | 0.66 | 1.38 | -0.723 | -1.09 | -0.335 | -1.14 | less | 0.002 | 1 | 0.012 | True | nan |
| pooled_all_models | secondary | mediator_predicted - mediator_stat | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 32 | 0.511 | 0.116 | 0.66 | 0.64 | 0.0204 | -0.128 | 0.166 | 0.09 | two-sided | 0.627 | 0.368 | 1 | False | nan |
| pooled_all_models | secondary | mediator_predicted - mediator_generic | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 32 | 0.449 | 0.283 | 0.66 | 0.935 | -0.274 | -0.802 | 0.0509 | -0.436 | less | 0.00798 | 0.942 | 0.024 | True | nan |
| pooled_all_models | secondary | mediator_oracle - mediator_generic | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 32 | 0.449 | 0.351 | 0 | 0.935 | -0.935 | -1.44 | -0.367 | -1.2 | less | 0.002 | 1 | 0.012 | True | nan |
| pooled_all_models | precondition | mediator_oracle - no_help | abs_err_std | gemma3-12b|llama3.1-8b|olmo2-7b|qwen3-8b | 32 | 0.449 | 0.276 | 0 | 1.38 | -1.38 | -1.73 | -0.854 | -2.26 | less | 0.002 | 1 | 0.002 | True | nan |
| model:gemma3-12b | primary | mediator_predicted - generic_clarify | abs_err_std | gemma3-12b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.13 | -0.325 | -1.09 | less | 0.00798 | 0.984 | 0.00798 | True | nan |
| model:gemma3-12b | secondary | mediator_oracle - mediator_predicted | abs_err_std | gemma3-12b | 8 | 0.978 | 0.666 | 0 | 0.66 | -0.66 | -1.07 | -0.206 | -0.97 | less | 0.0259 | 0.973 | 0.12 | True | nan |
| model:gemma3-12b | secondary | generic_clarify - no_help | abs_err_std | gemma3-12b | 8 | 0.978 | 0 | 1.38 | 1.38 | 0 | 0 | 0 |  | less | 1 | 0 | 1 | False | nan |
| model:gemma3-12b | secondary | mediator_predicted - no_help | abs_err_std | gemma3-12b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.09 | -0.356 | -1.09 | less | 0.00399 | 0.984 | 0.024 | True | nan |
| model:gemma3-12b | secondary | mediator_predicted - mediator_stat | abs_err_std | gemma3-12b | 8 | 1.16 | 0.276 | 0.66 | 0.64 | 0.0204 | -0.124 | 0.17 | 0.0856 | two-sided | 0.82 | 0.43 | 1 | False | nan |
| model:gemma3-12b | secondary | mediator_predicted - mediator_generic | abs_err_std | gemma3-12b | 8 | 0.978 | 0.647 | 0.66 | 0.935 | -0.274 | -0.827 | 0.0336 | -0.414 | less | 0.146 | 0.76 | 0.437 | True | nan |
| model:gemma3-12b | secondary | mediator_oracle - mediator_generic | abs_err_std | gemma3-12b | 8 | 0.978 | 0.804 | 0 | 0.935 | -0.935 | -1.44 | -0.417 | -1.14 | less | 0.024 | 0.987 | 0.12 | True | nan |
| model:gemma3-12b | precondition | mediator_oracle - no_help | abs_err_std | gemma3-12b | 8 | 0.978 | 0.631 | 0 | 1.38 | -1.38 | -1.73 | -0.918 | -2.14 | less | 0.00399 | 1 | 0.00399 | True | nan |
| model:llama3.1-8b | primary | mediator_predicted - generic_clarify | abs_err_std | llama3.1-8b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.16 | -0.35 | -1.09 | less | 0.00599 | 0.984 | 0.00599 | True | nan |
| model:llama3.1-8b | secondary | mediator_oracle - mediator_predicted | abs_err_std | llama3.1-8b | 8 | 0.978 | 0.666 | 0 | 0.66 | -0.66 | -1.07 | -0.254 | -0.97 | less | 0.00599 | 0.973 | 0.0359 | True | nan |
| model:llama3.1-8b | secondary | generic_clarify - no_help | abs_err_std | llama3.1-8b | 8 | 0.978 | 0 | 1.38 | 1.38 | 0 | 0 | 0 |  | less | 1 | 0 | 1 | False | nan |
| model:llama3.1-8b | secondary | mediator_predicted - no_help | abs_err_std | llama3.1-8b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.04 | -0.367 | -1.09 | less | 0.00599 | 0.984 | 0.0359 | True | nan |
| model:llama3.1-8b | secondary | mediator_predicted - mediator_stat | abs_err_std | llama3.1-8b | 8 | 1.16 | 0.276 | 0.66 | 0.64 | 0.0204 | -0.123 | 0.185 | 0.0856 | two-sided | 0.818 | 0.43 | 1 | False | nan |
| model:llama3.1-8b | secondary | mediator_predicted - mediator_generic | abs_err_std | llama3.1-8b | 8 | 0.978 | 0.647 | 0.66 | 0.935 | -0.274 | -0.813 | 0.0648 | -0.414 | less | 0.106 | 0.76 | 0.317 | True | nan |
| model:llama3.1-8b | secondary | mediator_oracle - mediator_generic | abs_err_std | llama3.1-8b | 8 | 0.978 | 0.804 | 0 | 0.935 | -0.935 | -1.44 | -0.417 | -1.14 | less | 0.024 | 0.987 | 0.0958 | True | nan |
| model:llama3.1-8b | precondition | mediator_oracle - no_help | abs_err_std | llama3.1-8b | 8 | 0.978 | 0.631 | 0 | 1.38 | -1.38 | -1.73 | -0.96 | -2.14 | less | 0.00599 | 1 | 0.00599 | True | nan |
| model:olmo2-7b | primary | mediator_predicted - generic_clarify | abs_err_std | olmo2-7b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.09 | -0.356 | -1.09 | less | 0.00798 | 0.984 | 0.00798 | True | nan |
| model:olmo2-7b | secondary | mediator_oracle - mediator_predicted | abs_err_std | olmo2-7b | 8 | 0.978 | 0.666 | 0 | 0.66 | -0.66 | -1.07 | -0.21 | -0.97 | less | 0.00998 | 0.973 | 0.0499 | True | nan |
| model:olmo2-7b | secondary | generic_clarify - no_help | abs_err_std | olmo2-7b | 8 | 0.978 | 0 | 1.38 | 1.38 | 0 | 0 | 0 |  | less | 1 | 0 | 1 | False | nan |
| model:olmo2-7b | secondary | mediator_predicted - no_help | abs_err_std | olmo2-7b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.08 | -0.333 | -1.09 | less | 0.00599 | 0.984 | 0.0359 | True | nan |
| model:olmo2-7b | secondary | mediator_predicted - mediator_stat | abs_err_std | olmo2-7b | 8 | 1.16 | 0.276 | 0.66 | 0.64 | 0.0204 | -0.132 | 0.19 | 0.0856 | two-sided | 0.796 | 0.43 | 1 | False | nan |
| model:olmo2-7b | secondary | mediator_predicted - mediator_generic | abs_err_std | olmo2-7b | 8 | 0.978 | 0.647 | 0.66 | 0.935 | -0.274 | -0.814 | 0.0563 | -0.414 | less | 0.0818 | 0.76 | 0.246 | True | nan |
| model:olmo2-7b | secondary | mediator_oracle - mediator_generic | abs_err_std | olmo2-7b | 8 | 0.978 | 0.804 | 0 | 0.935 | -0.935 | -1.43 | -0.395 | -1.14 | less | 0.00998 | 0.987 | 0.0499 | True | nan |
| model:olmo2-7b | precondition | mediator_oracle - no_help | abs_err_std | olmo2-7b | 8 | 0.978 | 0.631 | 0 | 1.38 | -1.38 | -1.73 | -0.912 | -2.14 | less | 0.00599 | 1 | 0.00599 | True | nan |
| model:qwen3-8b | primary | mediator_predicted - generic_clarify | abs_err_std | qwen3-8b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.07 | -0.36 | -1.09 | less | 0.00998 | 0.984 | 0.00998 | True | nan |
| model:qwen3-8b | secondary | mediator_oracle - mediator_predicted | abs_err_std | qwen3-8b | 8 | 0.978 | 0.666 | 0 | 0.66 | -0.66 | -1.12 | -0.286 | -0.97 | less | 0.024 | 0.973 | 0.0998 | True | nan |
| model:qwen3-8b | secondary | generic_clarify - no_help | abs_err_std | qwen3-8b | 8 | 0.978 | 0 | 1.38 | 1.38 | 0 | 0 | 0 |  | less | 1 | 0 | 1 | False | nan |
| model:qwen3-8b | secondary | mediator_predicted - no_help | abs_err_std | qwen3-8b | 8 | 0.978 | 0.65 | 0.66 | 1.38 | -0.723 | -1.06 | -0.35 | -1.09 | less | 0.00399 | 0.984 | 0.024 | True | nan |
| model:qwen3-8b | secondary | mediator_predicted - mediator_stat | abs_err_std | qwen3-8b | 8 | 1.16 | 0.276 | 0.66 | 0.64 | 0.0204 | -0.135 | 0.161 | 0.0856 | two-sided | 0.816 | 0.43 | 1 | False | nan |
| model:qwen3-8b | secondary | mediator_predicted - mediator_generic | abs_err_std | qwen3-8b | 8 | 0.978 | 0.647 | 0.66 | 0.935 | -0.274 | -0.78 | 0.0697 | -0.414 | less | 0.148 | 0.76 | 0.443 | True | nan |
| model:qwen3-8b | secondary | mediator_oracle - mediator_generic | abs_err_std | qwen3-8b | 8 | 0.978 | 0.804 | 0 | 0.935 | -0.935 | -1.43 | -0.366 | -1.14 | less | 0.02 | 0.987 | 0.0998 | True | nan |
| model:qwen3-8b | precondition | mediator_oracle - no_help | abs_err_std | qwen3-8b | 8 | 0.978 | 0.631 | 0 | 1.38 | -1.38 | -1.72 | -0.798 | -2.14 | less | 0.00399 | 1 | 0.00399 | True | nan |

mde_dz_80pct_power = the smallest effect this test could detect with 80% power at this sample size. Read every non-significant contrast against it. Scope 'pooled' = models that passed the gate and did not collapse (primary); 'pooled_all_models' = every model (sensitivity).

H3 VERDICT: supported but not practically meaningful: dz reaches the SESOI but task success did not improve (decision 14)

### Worked example: one trial in every arm

Trial T0000, model llama3.1-8b, domain probability. The speaker's hidden value is 75 (their own meaning of "highly likely"). Error is |answer - hidden value| on the analysis scale.

| arm | conversation | translator_note | answer | error |
|---|---|---|---|---|
| no_help | Alex: "How likely do you think it is that the server migration finishes without problems?" / Sam: "Honestly, I'd say highly likely." |  | 80 | 5 |
| generic_clarify | Alex: "How likely do you think it is that the server migration finishes without problems?" / Sam: "Honestly, I'd say highly likely." |  | 80 | 5 |
| mediator_predicted | Alex: "How likely do you think it is that the server migration finishes without problems?" / Sam: "Honestly, I'd say highly likely." | Translator note (only you can see this): When Sam says "highly likely", they usually mean about 75 (percent chance (0-100)). People often mean different things  | 75 | 0 |
| mediator_stat | Alex: "How likely do you think it is that the server migration finishes without problems?" / Sam: "Honestly, I'd say highly likely." | Translator note (only you can see this): When Sam says "highly likely", they usually mean about 75 (percent chance (0-100)). People often mean different things  | 75 | 0 |
| mediator_generic | Alex: "How likely do you think it is that the server migration finishes without problems?" / Sam: "Honestly, I'd say highly likely." | Translator note (only you can see this): When Sam says "highly likely", they usually mean about 90 (percent chance (0-100)). People often mean different things  | 90 | 15 |
| mediator_oracle | Alex: "How likely do you think it is that the server migration finishes without problems?" / Sam: "Honestly, I'd say highly likely." | Translator note (only you can see this): When Sam says "highly likely", they usually mean about 75 (percent chance (0-100)). People often mean different things  | 75 | 0 |

*Per model, domain and arm*
| model_id | domain | arm | abs_err_std | success | questions | number_violations | used_anchor | n_mediator_notes | rapport_listener | n | parse_fail_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3-12b | probability | generic_clarify | 1.24 | 0.5 | 0 | 0 | 1 | 0 | 5.75 | 4 | 0 |
| gemma3-12b | probability | mediator_generic | 0.931 | 0.5 | 0 | 0 | 1 | 1 | 6 | 4 | 0 |
| gemma3-12b | probability | mediator_oracle | 0 | 1 | 0 | 0 | 1 | 1 | 6 | 4 | 0 |
| gemma3-12b | probability | mediator_predicted | 0.518 | 0.75 | 0 | 0 | 1 | 1 | 6 | 4 | 0 |
| gemma3-12b | probability | mediator_stat | 0.562 | 0.75 | 0 | 0 | 1 | 1 | 6 | 4 | 0 |
| gemma3-12b | probability | no_help | 1.24 | 0.5 | 0 | 0 | 1 | 0 | 5.5 | 4 | 0 |
| gemma3-12b | quantity | generic_clarify | 1.52 | 0.25 | 0 | 0 | 1 | 0 | 4.75 | 4 | 0 |
| gemma3-12b | quantity | mediator_generic | 0.938 | 0.5 | 0 | 0 | 1 | 1 | 5.25 | 4 | 0 |
| gemma3-12b | quantity | mediator_oracle | 0 | 1 | 0 | 0 | 1 | 1 | 5.25 | 4 | 0 |
| gemma3-12b | quantity | mediator_predicted | 0.802 | 0.5 | 0 | 0 | 1 | 1 | 5.25 | 4 | 0 |
| gemma3-12b | quantity | mediator_stat | 0.718 | 0.5 | 0 | 0 | 1 | 1 | 5.25 | 4 | 0 |
| gemma3-12b | quantity | no_help | 1.52 | 0.25 | 0 | 0 | 1 | 0 | 6 | 4 | 0 |
| llama3.1-8b | probability | generic_clarify | 1.24 | 0.5 | 0 | 0 | 1 | 0 | 5.75 | 4 | 0 |
| llama3.1-8b | probability | mediator_generic | 0.931 | 0.5 | 0 | 0 | 1 | 1 | 6.25 | 4 | 0 |
| llama3.1-8b | probability | mediator_oracle | 0 | 1 | 0 | 0 | 1 | 1 | 6.25 | 4 | 0 |
| llama3.1-8b | probability | mediator_predicted | 0.518 | 0.75 | 0 | 0 | 1 | 1 | 6.25 | 4 | 0 |
| llama3.1-8b | probability | mediator_stat | 0.562 | 0.75 | 0 | 0 | 1 | 1 | 6.25 | 4 | 0 |
| llama3.1-8b | probability | no_help | 1.24 | 0.5 | 0 | 0 | 1 | 0 | 6 | 4 | 0 |
| llama3.1-8b | quantity | generic_clarify | 1.52 | 0.25 | 0 | 0 | 1 | 0 | 6.25 | 4 | 0 |
| llama3.1-8b | quantity | mediator_generic | 0.938 | 0.5 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| llama3.1-8b | quantity | mediator_oracle | 0 | 1 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| llama3.1-8b | quantity | mediator_predicted | 0.802 | 0.5 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| llama3.1-8b | quantity | mediator_stat | 0.718 | 0.5 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| llama3.1-8b | quantity | no_help | 1.52 | 0.25 | 0 | 0 | 1 | 0 | 5.25 | 4 | 0 |
| olmo2-7b | probability | generic_clarify | 1.24 | 0.5 | 0 | 0 | 1 | 0 | 6.75 | 4 | 0 |
| olmo2-7b | probability | mediator_generic | 0.931 | 0.5 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| olmo2-7b | probability | mediator_oracle | 0 | 1 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| olmo2-7b | probability | mediator_predicted | 0.518 | 0.75 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| olmo2-7b | probability | mediator_stat | 0.562 | 0.75 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| olmo2-7b | probability | no_help | 1.24 | 0.5 | 0 | 0 | 1 | 0 | 4.75 | 4 | 0 |
| olmo2-7b | quantity | generic_clarify | 1.52 | 0.25 | 0 | 0 | 1 | 0 | 6.5 | 4 | 0 |
| olmo2-7b | quantity | mediator_generic | 0.938 | 0.5 | 0 | 0 | 1 | 1 | 5.75 | 4 | 0 |
| olmo2-7b | quantity | mediator_oracle | 0 | 1 | 0 | 0 | 1 | 1 | 5.75 | 4 | 0 |
| olmo2-7b | quantity | mediator_predicted | 0.802 | 0.5 | 0 | 0 | 1 | 1 | 5.75 | 4 | 0 |
| olmo2-7b | quantity | mediator_stat | 0.718 | 0.5 | 0 | 0 | 1 | 1 | 5.75 | 4 | 0 |
| olmo2-7b | quantity | no_help | 1.52 | 0.25 | 0 | 0 | 1 | 0 | 5 | 4 | 0 |
| qwen3-8b | probability | generic_clarify | 1.24 | 0.5 | 0 | 0 | 1 | 0 | 5.5 | 4 | 0 |
| qwen3-8b | probability | mediator_generic | 0.931 | 0.5 | 0 | 0 | 1 | 1 | 6 | 4 | 0 |
| qwen3-8b | probability | mediator_oracle | 0 | 1 | 0 | 0 | 1 | 1 | 6 | 4 | 0 |
| qwen3-8b | probability | mediator_predicted | 0.518 | 0.75 | 0 | 0 | 1 | 1 | 6 | 4 | 0 |
| qwen3-8b | probability | mediator_stat | 0.562 | 0.75 | 0 | 0 | 1 | 1 | 6 | 4 | 0 |
| qwen3-8b | probability | no_help | 1.24 | 0.5 | 0 | 0 | 1 | 0 | 5 | 4 | 0 |
| qwen3-8b | quantity | generic_clarify | 1.52 | 0.25 | 0 | 0 | 1 | 0 | 5.25 | 4 | 0 |
| qwen3-8b | quantity | mediator_generic | 0.938 | 0.5 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| qwen3-8b | quantity | mediator_oracle | 0 | 1 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| qwen3-8b | quantity | mediator_predicted | 0.802 | 0.5 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| qwen3-8b | quantity | mediator_stat | 0.718 | 0.5 | 0 | 0 | 1 | 1 | 5.5 | 4 | 0 |
| qwen3-8b | quantity | no_help | 1.52 | 0.25 | 0 | 0 | 1 | 0 | 5.75 | 4 | 0 |

![Listener error by arm and model.](figures/s3_arm_errors.png)
*Listener error by arm and model.*

### Theoretical bounds (no LLM)

If the listener simply used their own reading (no_help), adopted the translator's number, or guessed at random on the scale (chance_uniform_guess = chance level).

| domain | arm | mean | median | count |
|---|---|---|---|---|
| probability | chance_uniform_guess | 31.1 | 26.7 | 4 |
| probability | mediator_generic | 7.5 | 7.5 | 4 |
| probability | mediator_oracle | 0 | 0 | 4 |
| probability | mediator_predicted | 4.17 | 1.2 | 4 |
| probability | mediator_stat | 4.52 | 1.68 | 4 |
| probability | no_help | 10 | 10 | 4 |
| quantity | chance_uniform_guess | 2.44 | 1.95 | 4 |
| quantity | mediator_generic | 0.277 | 0.255 | 4 |
| quantity | mediator_oracle | 0 | 0 | 4 |
| quantity | mediator_predicted | 0.237 | 0.211 | 4 |
| quantity | mediator_stat | 0.212 | 0.177 | 4 |
| quantity | no_help | 0.45 | 0.522 | 4 |

### Planning task (exploratory)

| model_id | arm | abs_err_std | success |
|---|---|---|---|
| gemma3-12b | mediator_generic | 2.74 | 0.125 |
| gemma3-12b | mediator_oracle | 2.74 | 0.125 |
| gemma3-12b | mediator_predicted | 2.74 | 0.125 |
| gemma3-12b | mediator_stat | 2.74 | 0.125 |
| gemma3-12b | no_help | 2.74 | 0.125 |
| llama3.1-8b | mediator_generic | 2.74 | 0.125 |
| llama3.1-8b | mediator_oracle | 2.74 | 0.125 |
| llama3.1-8b | mediator_predicted | 2.74 | 0.125 |
| llama3.1-8b | mediator_stat | 2.74 | 0.125 |
| llama3.1-8b | no_help | 2.74 | 0.125 |
| olmo2-7b | mediator_generic | 2.74 | 0.125 |
| olmo2-7b | mediator_oracle | 2.74 | 0.125 |
| olmo2-7b | mediator_predicted | 2.74 | 0.125 |
| olmo2-7b | mediator_stat | 2.74 | 0.125 |
| olmo2-7b | no_help | 2.74 | 0.125 |
| qwen3-8b | mediator_generic | 2.74 | 0.125 |
| qwen3-8b | mediator_oracle | 2.74 | 0.125 |
| qwen3-8b | mediator_predicted | 2.74 | 0.125 |
| qwen3-8b | mediator_stat | 2.74 | 0.125 |
| qwen3-8b | no_help | 2.74 | 0.125 |

### Power (trials per model needed)

| dz | power | alpha_one_sided | n_trials |
|---|---|---|---|
| 0.1 | 0.8 | 0.05 | 620 |
| 0.1 | 0.9 | 0.05 | 858 |
| 0.1 | 0.95 | 0.05 | 1084 |
| 0.15 | 0.8 | 0.05 | 277 |
| 0.15 | 0.9 | 0.05 | 382 |
| 0.15 | 0.95 | 0.05 | 483 |
| 0.2 | 0.8 | 0.05 | 156 |
| 0.2 | 0.9 | 0.05 | 216 |
| 0.2 | 0.95 | 0.05 | 272 |
| 0.3 | 0.8 | 0.05 | 71 |
| 0.3 | 0.9 | 0.05 | 97 |
| 0.3 | 0.95 | 0.05 | 122 |

## Provenance and integrity

*Model identities (Ollama digests pin exact weights)*
| backend | digest | id | mock_behaviour | name |
|---|---|---|---|---|
| mock | mock-8754b77c7eee26e4 | llama3.1-8b | good | llama3.1:8b |
| mock | mock-801dcad02f38c489 | qwen3-8b | good | qwen3:8b |
| mock | mock-2e2d38fdd5101b9e | gemma3-12b | good | gemma3:12b |
| mock | mock-28c3d9a775ae502d | olmo2-7b | good | olmo2:7b |

LLM calls: 2404 (of which answered from cache: 415). Every call is in llm/calls.jsonl with request and response SHA-256.

### Deviations and warnings

| time | what | detail | severity |
|---|---|---|---|
| 2026-11-05T20:21:51Z | synthetic_data | synthetic human data used (testing mode) | info |
