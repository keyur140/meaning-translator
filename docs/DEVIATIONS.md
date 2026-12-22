# Deviations from the preregistration

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
*Conducted independently; not an official Brunel University London project.*

Fill in one row for every change after registration, however small. Automatic deviations from each run
(`deviations.json`) are listed in the run report; copy the relevant ones here with their reason.
Format follows the Willroth & Atherton (2024) deviation-reporting template.

| # | Date (UTC) | Registered plan (section) | What was done instead | Reason | Who decided | Effect on conclusions |
|---|---|---|---|---|---|---|
| 1 | 2026-12-22 | The confirmatory run uses strict mode; an interrupted run is resumed from the request cache (sections 3.3 and 3.6) | The two hosted models' answers to the known-answer games and the Study 1 questions are requested day by day before `run --strict` starts, with `scripts/collect_hosted.py`, and kept in the request cache that the strict run reads. Same questions, models, settings, seeds and analysis; the Study 1 questions are asked in a fixed random order | Groq's free limit fell from 1,000 to 100 requests a day per model ([`ISSUES.md`](ISSUES.md), P10) | Researcher: stay on the free tier with the registered models. AI assistant: the day-by-day procedure and the order of the questions | None expected on the tests. A change of a hosted model during the collection months cannot be ruled out; it is monitored (P10) |

Checklist before submitting the paper
- [ ] `python -m mtrans drift` shows no drift, or every difference is in this table.
- [ ] The confirmatory run used `--strict` and its RUN_HASH is reported.
- [ ] Every gate failure, collapse flag and precondition result is reported, including for excluded models.
- [ ] Every registered test is reported, including uninformative ones.
