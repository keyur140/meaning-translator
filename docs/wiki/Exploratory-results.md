# Exploratory results

All numbers come from run `20261120T155336Z_pilot_9c4ca5ed_explore20_real` (run hash `6c26442a…`) and the Study 2
re-score `9ed78496…`; charts are drawn from the run files by `scripts/make_readme_figures.py`. 33 respondents
(Illinois 15, Zonination 18). Small samples: treat these as first signs, not findings.

| | |
|---|---|
| ![gate](https://raw.githubusercontent.com/keyur140/meaning-translator/main/docs/figures/gate_leaderboard.png) | ![negative words](https://raw.githubusercontent.com/keyur140/meaning-translator/main/docs/figures/negative_words_gap.png) |
| ![disagreement](https://raw.githubusercontent.com/keyur140/meaning-translator/main/docs/figures/h1_disagreement.png) | ![study 3](https://raw.githubusercontent.com/keyur140/meaning-translator/main/docs/figures/study3_arms.png) |

- **Study 1.** Pairs of people disagree (by ≥ 5 points) on the median probability word 80% (Illinois) and 76%
  (Zonination) of the time, above the 50% line (p = .006 after Holm). Quantity words: 6 people, 47%, not enough to tell.
- **Negative words.** All four local models read the 8 negative probability words 24–39 points higher than people;
  positive words were within about 6 points. "Probably not": people 20%, models 60–75%.
- **Study 2.** No AI beat the plain group average at predicting one person's probability words (8.8 vs 9.3 points for
  the best AI); 6 people per domain.
- **Study 3.** Any help lowered the listener's error (no help 1.35 → 0.93–1.08). The registered contrast, predicted
  translator vs "please clarify", went the right way but was tiny (dz = −0.09, p = .28). The formal H3 verdict is
  *uninformative* because no local model passed the gate; the two larger models, which passed 40/40, are now registered.

> These results come from the 20% explore part only and are excluded from every confirmatory test.
