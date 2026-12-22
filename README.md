# Progress of the registered run

This branch only holds [`progress.csv`](progress.csv): how many of the registered questions the two hosted models of
[The Meaning Translator](https://github.com/keyur140/meaning-translator) have answered so far. One line is added after each
day's collection. It contains counts and the SHA-256 of the answers file, never an answer.

| Column | Meaning |
|---|---|
| `last_answer_utc` | time of the newest answer counted (UTC) |
| `gpt-oss-120b answers`, `qwen3.8-27b answers` | registered questions answered so far: 40 known-answer games and 8,446 Study 1 questions per model |
| `questions per model` | how many there are |
| `sha256 of the answers file` | fingerprint of the file that holds all answers so far; the file will be published with the results |

Why the answers come in day by day: [`docs/ISSUES.md`](https://github.com/keyur140/meaning-translator/blob/main/docs/ISSUES.md), P10.
Study plan: OSF registration [10.17605/OSF.IO/839BN](https://doi.org/10.17605/OSF.IO/839BN).

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
*Conducted independently; not an official Brunel University London project.*
