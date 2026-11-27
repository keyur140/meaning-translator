# Glossary

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
*Conducted independently; not an official Brunel University London project.*

Plain meanings of the terms used in the code, reports and preregistration.

| Term | Plain meaning |
|---|---|
| Vague word | A word like "probably" or "a few" that stands for a number nobody says out loud. |
| Private dictionary | What one person means by each vague word, e.g. "probably" = 70%. |
| Pseudo-pair | Two real survey respondents put together on paper. They never met; we compare their answers. |
| Gap | How far apart two readings are: percentage points for probability; a factor (×1.5, ×2) for quantity. |
| Mismatch | A gap at or above the threshold the researcher chose (5 points, or ×1.5). |
| Mismatch rate | Share of all pairs of people who mismatch on a word. |
| Chance level | The value you would get from random answers. A result near it carries little information. |
| Profile | One real respondent's answers, used as one simulated person in Studies 2 and 3. |
| Observed / held-out words | Words whose meaning the predictor sees as evidence / words it must predict. |
| Baseline | A simple non-AI predictor (population mean, person offset, nearest neighbours) to compare against. |
| Speaker / listener | The two AI agents in Study 3. The speaker knows a hidden value; the listener must work it out. |
| Arm | One version of the conversation (no help, reminder, translator with different sources, oracle). |
| Translator (mediator) note | A private note to the listener: "When Sam says 'probably', they usually mean about 70%." |
| Oracle | The translator using the speaker's true meanings. The best a translator could ever do. |
| Known-answer gate | Calibration games with known correct answers, played before the study, to show a model does what the design assumes. |
| Answer collapse | A model giving (almost) the same answer to everything: more than 95% identical. |
| Precondition | A check that must pass for H3 to mean anything. If one fails, H3 is "uninformative" but still reported. |
| Prompt-leak scan | A check that no listener ever saw the hidden value or the speaker's dictionary outside a translator note. |
| Task success | The listener's answer is within the tolerance (5 points, or ×1.5) of the hidden value. In plain units, unlike standardized error. |
| Practically meaningful | For H3: the translator's effect reaches dz ≤ −0.15 AND task success improves (decision 14). |
| Standardized error | Error divided by how much people normally differ on that word; makes words comparable, but inflates tiny gaps when people agree. |
| SESOI | Smallest effect size of interest: dz = 0.15, the smallest benefit the researcher would care about. |
| dz | Effect size for paired data: mean difference divided by the SD of the differences. |
| MDE | Minimum detectable effect: the smallest effect the test would find 80% of the time with this sample. |
| TOST | Equivalence test: shows an effect is smaller than the SESOI, so a null can be read as "no meaningful effect". |
| Holm correction | A standard adjustment when several related tests are run together. |
| Sign-flip permutation test | A test that randomly flips the sign of each paired difference to see what chance alone gives. |
| Bootstrap | Resampling the data many times to get a confidence interval. |
| Multiverse | Re-running a test under every reasonable analytic choice to see if the conclusion depends on one. |
| SHA-256 | A fingerprint of a file. Change one byte and the fingerprint changes completely. |
| Analysis fingerprint | One SHA-256 over all code, prompts, config and data registry. Registered on OSF. |
| RUN_HASH | One SHA-256 over every file in a run folder. |
| FREEZE.json | The frozen record of hashes, model digests and environment that the registration points to. |
| Strict mode | The confirmatory run refuses to start if anything differs from FREEZE.json. |
| Drift | Any difference between the current setup and FREEZE.json. |
| Mock model | An offline fake model for testing. Its output is never data. |
| Synthetic people | Fake survey answers with a known structure, for testing without touching real results. |
| Synthetic validation | Running the whole pipeline in fake worlds where the right answer is known. Exploratory. |
| Ollama digest | The fingerprint of a model's exact weights. |
