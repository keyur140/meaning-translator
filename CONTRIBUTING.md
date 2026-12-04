# Contributing

Thank you for your interest in The Meaning Translator.

This repository holds a **preregistered study** (OSF, DOI [10.17605/OSF.IO/839BN](https://doi.org/10.17605/OSF.IO/839BN)). The registered analysis is frozen: `osf/FREEZE.json` pins the code, configuration, prompts, model weights and data, and `python -m mtrans run --strict` refuses to run if any of them change. Because of this:

- **Bug reports are very welcome.** Please open an issue with the command you ran, the run folder's `manifest.json`, and what you expected. Confirmed bugs are logged in `docs/ISSUES.md` and, if they touch the registered analysis, in the deviations log, with no silent fixes.
- **Changes to the analysis** (thresholds, hypotheses, prompts, models) cannot be merged into the registered version. They can be proposed for a later, separately registered study.
- **New models for the Meaning Gate benchmark** are welcome: run `python -m mtrans gate` on your model and open an issue with `gate_summary.csv`, the run hash and the model's exact weights digest.

## Ground rules
- Every number in this repository must come from a run file. Please do not round, estimate or hand-edit results.
- Do not upload human survey data. The Illinois dataset is not redistributed here; follow `data/DATA_CARD.md` to obtain it from its source.
- Run `python -m pytest -q` before opening a pull request.

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Licence of contributions
Versions after 0.3.1 are dual-licensed (AGPL-3.0-only or a commercial licence; see `NOTICE.md` and `COMMERCIAL.md`). A code contribution can be merged only if you agree in writing that the author may release it under both licences.
