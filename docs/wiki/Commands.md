# Commands

| Command | What it does |
|---|---|
| `fetch` | Download missing public datasets and print their SHA-256 (no analysis) |
| `check [--ping]` | Data hashes, Ollama reachable, models pulled, and (with `--ping`) a test call to each model |
| `run [--budget B] [--studies 1,2,3] [--mock] [--synthetic-data]` | Run the studies and write a complete, hashed run folder |
| `estimate [--budget B]` | Number of model calls and rough run time |
| `power` | Trials needed for each effect size and power level |
| `freeze [--budget full]` | Hashes to paste into the OSF form (writes `osf/FREEZE.json`) |
| `verify <run>` | Re-check every SHA-256 in a run folder |
| `report <run>` | Rebuild a run's report (written as `report_regenerated.*`; the original is untouched) |
| `export <run>` | Open-data release folder for OSF or Zenodo |
| `gate` | Run only the known-answer gate |
| `pilot` | Gate + all studies with the real models on synthetic people (real results stay unseen) |
| `run --strict` | Confirmatory mode: refuses unless everything matches `osf/FREEZE.json` |
| `drift` | Compare code, config, data, model weights and environment with `osf/FREEZE.json` |
| `package` | Deterministic zip of the software, with SHA-256, for the registration |
| `validate-synthetic [--quick]` | Exploratory validation in 6 fake worlds, plus false-positive and power simulations |
| `ledger [paths]` | (v0.3.0) Add every model request made so far to `osf/SEEN_REQUESTS.sha256`, so H4 uses only unseen answers. `freeze` runs it too |

On macOS/Linux use `./run.sh <command>`; on Windows use `run.bat <command>`. Or, after setup, `.venv/bin/python -m mtrans <command>`.

## Troubleshooting

- **`check` says a model is not found:** run `ollama pull <name>`, for example `ollama pull qwen3:8b`.
- **Slow:** raise `generation.concurrency` in `study.yaml` and set the `OLLAMA_NUM_PARALLEL` environment variable to the same number before `ollama serve`. Smaller budgets run much faster.
- **Out of memory:** close other apps, or temporarily swap `gemma3:12b` for `gemma3:4b`. Record this as a deviation if you have already registered.
- **A model writes long reasoning:** Qwen3 gets `/no_think` automatically, and any `<think>` blocks are stripped before parsing.
- **Unreadable answers:** the report lists the parse-failure rate per model. Above 10%, the model is flagged and a sensitivity analysis without it is added automatically.
