# Meaning Gate: a known-answer benchmark for vague-word instructions

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
**Affiliations:** (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher
*Conducted independently; not an official Brunel University London project.*

## In plain words
Before we trust a model to play a person in the Meaning Translator experiment, we check that it can follow a
dictionary it is given. Each game states the right answer in the prompt, for example "in your dictionary, 'likely'
means 70%". A model that cannot copy that number cannot be trusted to carry a person's private meanings. This
folder publishes those games as a small benchmark that anyone can run on any model.

## What is in it

| File | What it is |
|---|---|
| `games.json` | 50 games: 40 gate games (14 dictionary, 13 note, 13 speaker) and 10 evidence games for Study 2 predictors. Each game has its dictionary, topic, word and expected answer. SHA-256 `b30b4d8ee5cb227517eba1762a5042cfdbdaa1e1abfc8ada2773be837f3f439c` |
| `leaderboard.csv` | Scores of 6 open-weight models on the 40 gate games, with the run hash of each run |

The dictionaries are generated from the study's master seed (20261025). They contain **no human survey data**.

## The three kinds of game
- **Dictionary (14):** the listener hears one of its own words and must answer its own meaning.
- **Note (13):** the listener gets a translator note and must use the note's number.
- **Speaker (13):** the speaker must pick the word whose meaning in its dictionary matches a target number.

A game is correct when the answer is within the study's tolerance (5 percentage points for probability, a factor of
1.5 for quantity). The study's pass line is 90% (36 of 40), set by the researcher on 2026-11-05 before any model was run.

## Leaderboard (20 November 2026)

| Model | Access | Correct of 40 | Dictionary | Note | Speaker | Pass (90%) |
|---|---|---|---|---|---|---|
| gpt-oss-120b | Groq API | 40 (100%) | 100% | 100% | 100% | yes |
| Qwen 3.8 27B | Groq API | 40 (100%) | 100% | 100% | 100% | yes |
| Llama 3.1 8B | local, Ollama | 35 (87.5%) | 100% | 76.9% | 84.6% | no |
| Qwen3 8B | local, Ollama | 32 (80%) | 100% | 69.2% | 69.2% | no |
| OLMo 2 7B | local, Ollama | 29 (72.5%) | 92.9% | 84.6% | 38.5% | no |
| Gemma 3 12B | local, Ollama | 25 (62.5%) | 100% | 0% | 84.6% | no |

Local models: run `20261120T155336Z_pilot_9c4ca5ed_explore20_real` (run hash `6c26442a…`), exact weight digests in its
`inputs/model_digests.json`. Hosted models: run `20261120T154430Z_pilot_a7c36909_gate` (run hash `ec3df245…`); a hosted
provider can change weights without notice, so only the model name is recorded. Decoding: temperature 0, top-p 1,
max 400 tokens, JSON mode.

## Run it on your own model
```bash
python -m mtrans gate --budget pilot          # models listed in config/study.yaml
```
Add your model to `models:` in `config/study.yaml` (any OpenAI-compatible server). Results land in
`runs/<run>/results/gate_summary.csv` and `gate_games.csv`.

## Limits
- 40 games is small: one game is 2.5 percentage points.
- The games are public from this release on, so future models may have seen them in training.
- The benchmark checks instruction following with stated numbers. It does not test how models read vague words
  the way people do; that comparison (Study 1, H4) needs the registered human data and will be published after the
  registered run.
