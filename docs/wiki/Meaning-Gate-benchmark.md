# Meaning Gate benchmark

[`benchmark/`](https://github.com/keyur140/meaning-translator/tree/main/benchmark) publishes the 40 known-answer games (plus 10 evidence games) that every model must pass
before its results count, with a leaderboard of 6 open-weight models. The games contain no human data. Run it on any
model with `python -m mtrans gate`.

| Model | Access | Correct of 40 | Pass (90%) |
|---|---|---|---|
| gpt-oss-120b | Groq API | 40 | yes |
| Qwen 3.8 27B | Groq API | 40 | yes |
| Llama 3.1 8B | local | 35 | no |
| Qwen3 8B | local | 32 | no |
| OLMo 2 7B | local | 29 | no |
| Gemma 3 12B | local | 25 | no |

Full details, the scoring tolerance and limits: [benchmark/README.md](https://github.com/keyur140/meaning-translator/blob/main/benchmark/README.md). Submit a new model's score with the *Meaning Gate result* issue template.
