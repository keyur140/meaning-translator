# FAQ

**Is this an official Brunel University London project?**
No. It is conducted independently by the author; Brunel is listed because the author is an MSc student there.

**Were any new participants recruited?**
No. The study uses two public, anonymous survey datasets. Open-weight AI models play the agents in Study 3.

**Have the main results been seen already?**
No. A fixed 20% of respondents was explored before registration and is reported as exploratory. The other 80% are locked; the software loads them only in `--strict` mode, which refuses to run unless code, settings, data and model weights match the registration.

**Why do the hosted models say "weights not pinnable"?**
A hosted provider can change a model without notice, so only its name can be checked. Local Ollama models are pinned by the SHA-256 of their weights.

**Why is the Illinois data file not in the repository?**
It has no licence that allows redistribution. The software downloads it from the source and checks its SHA-256.

**Can I test my own model?**
Yes: run the [[Meaning Gate benchmark|Meaning-Gate-benchmark]] and open a *Meaning Gate result* issue.

**Was AI used to build this?**
Yes. An AI coding assistant (Claude, Anthropic) wrote the software and documentation drafts under the author's direction. The author made every scientific decision; see the AI statement on [[How to cite|How-to-cite]].

**Something looks wrong. What do I do?**
Open an issue. Confirmed problems are logged in [docs/ISSUES.md](https://github.com/keyur140/meaning-translator/blob/main/docs/ISSUES.md) and disclosed.
