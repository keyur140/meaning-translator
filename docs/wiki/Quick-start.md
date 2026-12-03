# Quick start

### 0. What you need
- **Python 3.10 or newer** ([python.org](https://www.python.org/downloads/))
- **Ollama** to run the open models locally for free ([ollama.com/download](https://ollama.com/download))
- Disk: about 25 GB for the four models. RAM/VRAM: 16 GB recommended (Gemma 3 12B is the largest).

### 1. Unzip and set up
```bash
cd meaning-translator
./run.sh setup        # macOS / Linux   (Windows: run.bat setup)
./run.sh test         # offline self-test: no models needed, about 1 minute
```
`setup` creates a private Python environment in `.venv/` and copies `.env.example` to `.env`.

### 2. Get the models
```bash
ollama serve                    # if Ollama is not already running
./scripts/pull_models.sh        # Windows: scripts\pull_models.bat
./run.sh check                  # verifies data hashes, models and a test call to each
```
`check` should end with `READY`. It also prints each model's **digest**, the SHA-256 of the exact weights, which goes in your OSF form.

### 3. Add API keys (only if you use hosted models)
Local Ollama needs no keys. To use a hosted open model instead, put the key in `.env` (`OPENROUTER_API_KEY` or `HF_TOKEN`) and change that model's `backend:` in `config/study.yaml`. Hosted models cannot be pinned to exact weights, and the report flags this.

### 4. Run
```bash
./run.sh estimate --budget full   # how many model calls and roughly how long
./run.sh gate                     # a few minutes: do the models follow their dictionary and the note?
./run.sh pilot                    # about 30-60 min: gate + all studies with the REAL models on SYNTHETIC people
./run.sh standard                 # several hours: reduced sample
./run.sh run --budget full --strict   # the pre-registered confirmatory run (refuses if anything drifted)
```
Each run creates a folder in `runs/`. Open `report.html` in it. If a run is interrupted, run the same command again: every model answer is cached by its SHA-256, so it carries on where it stopped and gives identical results.

Useful options: `--studies 1` (only Study 1), `--label mytest`, `--mock` (offline fake model), `--synthetic-data` (fake human data, for testing without seeing real results).

## The recommended workflow

1. `./run.sh test`, then look at `examples/` and `validation/` to see a full report and the synthetic
   validation without touching real data.
2. **Pilot with the real models on fake people** (your decision 13): `./run.sh pilot`. It runs the
   known-answer gate and all three studies on synthetic people, so real results stay unseen. Read
   `results/gate_summary.csv` and a few conversations in `llm/calls.jsonl`. If a model fails the gate,
   decide (before registering) whether to keep it, fix its prompt, or replace it; record the choice.
3. Review `docs/DESIGN_DECISIONS.md` (Part B and the v0.2 defaults) and confirm or change each one.
4. The Illinois data hash is pinned (v0.3.0). `./run.sh fetch` downloads the file **without analysing it** and checks its
   SHA-256 against `data/registry.yaml`. The file is never put in the package (no licence).
   Optional: `./run.sh pilot --budget standard --studies 1` on your own machine (a larger check on synthetic people).
5. **Freeze:** `./run.sh freeze --budget full`. This writes `osf/FREEZE.json` with the analysis fingerprint,
   config hash, data hashes, model weight digests, environment and the seen-ledger hash (it first adds every
   request this machine has made to `osf/SEEN_REQUESTS.sha256`).
6. **Package:** `./run.sh package`. It builds `dist/meaning-translator-v0.3.1.zip` deterministically and
   prints its SHA-256 and a content hash.
7. Complete `osf/preregistration.md`, paste the hashes, and submit it on [osf.io](https://osf.io). Upload
   `osf/FREEZE.json`, the package zip and the `validation/` report to the OSF project.
8. `./run.sh drift` must say NO DRIFT. Then run `./run.sh run --budget full --strict`. Strict mode refuses
   to start if code, prompts, config, data or model weights differ from `FREEZE.json`.
9. `./run.sh verify <run_folder>` checks every file hash. `./run.sh export <run_folder>` makes an open-data
   release folder (it strips raw rows that a licence does not allow to be shared).
10. Record every deviation in `docs/DEVIATIONS_TEMPLATE.md`.

Docker (optional, locked environment): `docker build -t meaning-translator:0.3.1 .` then run any command
with `docker run --rm -v "$PWD/runs:/app/runs" -e OLLAMA_BASE_URL=http://host.docker.internal:11434/v1
-e OLLAMA_NATIVE_URL=http://host.docker.internal:11434 meaning-translator:0.3.1 check --ping`.
