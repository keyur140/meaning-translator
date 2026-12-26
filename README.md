<p align="center">
  <img src="https://raw.githubusercontent.com/keyur140/keyur140/main/assets/kp26-banner.png" alt="KP26 Research Lab — Keyur Patel" width="720"></p> <p align="center"><img src="https://capsule-render.vercel.app/api?type=waving&color=0:009E73,50:0072B2,100:6C5CE7&height=150&section=header&text=The%20Meaning%20Translator&fontColor=ffffff&fontSize=44&desc=Measuring%2C%20predicting%20and%20fixing%20the%20private%20meanings%20of%20vague%20words&descSize=15&descAlignY=72" alt="The Meaning Translator" width="100%"/>
</p>

# The Meaning Translator

**Measuring, predicting and fixing the private meanings of vague words.**

![version](https://img.shields.io/badge/version-0.3.1-0072B2)
[![licence](https://img.shields.io/badge/licence-AGPL--3.0_%2B_commercial_(v0.3.1%3A_MIT)-009E73)](NOTICE.md)
![python](https://img.shields.io/badge/python-3.10%2B-56B4E9)
[![preregistration](https://img.shields.io/badge/OSF_preregistration-10.17605%2FOSF.IO%2F839BN-009E73)](https://doi.org/10.17605/OSF.IO/839BN)
![models](https://img.shields.io/badge/models-6_open--weight-CC79A7)
![tests](https://img.shields.io/badge/offline_tests-37_passing-009E73)
[![Zenodo DOI](https://zenodo.org/badge/1474808584.svg)](https://zenodo.org/badge/latestdoi/1474808584)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/keyur140/meaning-translator/badge)](https://scorecard.dev/viewer/?uri=github.com/keyur140/meaning-translator)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/18007/badge)](https://www.bestpractices.dev/projects/18007)
[![tests](https://github.com/keyur140/meaning-translator/actions/workflows/tests.yml/badge.svg)](https://github.com/keyur140/meaning-translator/actions/workflows/tests.yml)

**A KP26 Research Lab project**

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
**Affiliations:** (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher
*Conducted independently; not an official Brunel University London project.*
*KP26 Research Lab is the author's personal research name. It is not a registered company.*
**Lab contact:** kp26.research.lab@gmail.com

> **In plain words.** When you say "probably not", how likely do you mean? People answer about 20%. Four small open AI
> models answered 60–75%. Everyday words like "probably", "a few" or "unlikely" carry a different number in each of our
> heads. This project measures how big that gap is, tests whether AI can predict one person's meaning, and tests whether
> an AI "translator" can stop the misunderstandings. It uses public survey data and open models, needs no new
> participants, and every step is pre-registered and fingerprinted with SHA-256.

**Status (22 Dec 2026):** software v0.3.1 is built, tested and registered; an **exploratory** run on a fixed 20% of the real
respondents is done; the study was preregistered on OSF on 2026-11-28 (DOI [10.17605/OSF.IO/839BN](https://doi.org/10.17605/OSF.IO/839BN); see `OSF_REGISTRATION.md`).
For the registered (confirmatory) run, the answers of the two hosted models are now collected day by day within the free
limit of 100 requests a day ([`docs/ISSUES.md`](docs/ISSUES.md), P10; daily counts in [`progress.csv`](https://github.com/keyur140/meaning-translator/blob/progress/progress.csv)).
The locked 80% of the respondents is still unopened. Every result below is exploratory.

## The three studies

```mermaid
flowchart LR
    D[("Public surveys<br/>Zonination + Illinois<br/>167 respondents")] --> S1
    M["Open-weight models<br/>4 local + 2 hosted"] --> S1
    S1["Study 1 · Measure<br/>Do two people mean<br/>the same number?"] --> S2
    S2["Study 2 · Predict<br/>Can AI guess one<br/>person's meaning?"] --> S3
    S3["Study 3 · Fix<br/>Does a translator note<br/>cut misunderstandings?"]
    G{{"Known-answer gate<br/>90% pass line"}} -.-> S3
    style S1 fill:#56B4E9,color:#000
    style S2 fill:#E69F00,color:#000
    style S3 fill:#CC79A7,color:#000
    style G fill:#F0E442,color:#000
```

| Study | Question | Data |
|---|---|---|
| **1. Measure the gap** | How often do two real people mean measurably different things by "probably", "a few", ...? And how do AI models read the same words? | Public human rating datasets, plus open LLMs as a comparison population |
| **2. Predict the gap** | Can an open LLM infer one person's private meanings from how they used words before? | Real people's ratings, plus LLM-written message histories |
| **3. Fix the gap** | Does an AI translator ("When Sam says *probably*, they usually mean about 75%") reduce miscommunication? | LLM agents carrying real people's dictionaries, in a 6-arm pre-registered experiment |

### How one Study 3 trial works

```mermaid
sequenceDiagram
    participant S as Speaker agent<br/>(real person A's meanings)
    participant T as Translator
    participant L as Listener agent<br/>(real person B's meanings)
    S->>L: "It will probably rain."
    Note over T: one of 6 arms: no help · please clarify ·<br/>stat note · dictionary note · predicted note · oracle note
    T-->>L: "For this speaker, 'probably' is about 80%."
    L->>L: decides and reports a number
    Note over L: error = distance from the speaker's true meaning
```

## Exploratory results (real 20%, 20 Nov 2026)

All numbers come from run `20261120T155336Z_pilot_9c4ca5ed_explore20_real` (run hash `6c26442a…`) and the Study 2
re-score `9ed78496…`; charts are drawn from the run files by `scripts/make_readme_figures.py`. 33 respondents
(Illinois 15, Zonination 18). Small samples: treat these as first signs, not findings.

| | |
|---|---|
| ![gate](docs/figures/gate_leaderboard.png) | ![negative words](docs/figures/negative_words_gap.png) |
| ![disagreement](docs/figures/h1_disagreement.png) | ![study 3](docs/figures/study3_arms.png) |

- **Study 1.** Pairs of people disagree (by ≥ 5 points) on the median probability word 80% (Illinois) and 76%
  (Zonination) of the time, above the 50% line (p = .006 after Holm). Quantity words: 6 people, 47%, not enough to tell.
- **Negative words.** All four local models read the 8 negative probability words 24–39 points higher than people;
  positive words were within about 6 points. "Probably not": people 20%, models 60–75%.
- **Study 2.** No AI beat the plain group average at predicting one person's probability words (8.8 vs 9.3 points for
  the best AI); 6 people per domain.
- **Study 3.** Any help lowered the listener's error (no help 1.35 → 0.93–1.08). The registered contrast, predicted
  translator vs "please clarify", went the right way but was tiny (dz = −0.09, p = .28). The formal H3 verdict is
  *uninformative* because no local model passed the gate; the two larger models, which passed 40/40, are now registered.

## Benchmark: Meaning Gate

[`benchmark/`](benchmark/) publishes the 40 known-answer games (plus 10 evidence games) that every model must pass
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

## How the study keeps itself honest

```mermaid
flowchart TB
    A["167 real respondents"] -->|"hash of id + fixed salt"| B["20% explore<br/>33 people<br/>(read now)"]
    A --> C["80% confirm<br/>134 people<br/>(locked until registration)"]
    B --> E["Exploratory report"]
    F["OSF preregistration<br/>+ FREEZE.json hashes"] --> G["Strict run<br/>refuses any drift"]
    C --> G
    H["Seen ledger<br/>5,592 earlier AI requests"] --> G
    style B fill:#E69F00,color:#000
    style C fill:#0072B2,color:#fff
    style G fill:#009E73,color:#fff
```

Every scientific choice is in `config/study.yaml` and was made by the researcher (28 decisions, `docs/DESIGN_DECISIONS.md`).
The registered plan is `osf/preregistration.md`; `scripts/audit_prereg.py` checks it against the config.

### Safeguards

| Safeguard | What it protects against | Where |
|---|---|---|
| **Known-answer gate** | A model that ignores its dictionary or the translator note (a measure that "runs" but means nothing) | `mtrans gate`, `results/gate_summary.csv` |
| **Answer-collapse rule** | A model giving the same answer to everything (> 95% identical) | `results/*_collapse_check.csv` |
| **H3 preconditions** | Reading H3 when the experiment could not have worked (no eligible model, oracle fails, leak) | `results/s3_primary_status.json` |
| **Task-success rule** (decision 14) | Calling a tiny raw gain "practically meaningful" because standardized error inflates it | `results/s3_primary_status.json` (`task_success`) |
| **Prompt-leak scan** | The listener seeing the hidden value or the speaker's dictionary | `results/selfcheck.json` |
| **Independent recomputation** | A coding error in the main analysis | `results/selfcheck.json` |
| **Strict mode + drift check** | Running different code, settings, data or model weights from what was registered | `run --strict`, `mtrans drift` |
| **Deterministic package** | Not being able to prove which software was registered | `mtrans package` |
| **Seen ledger** (v0.3) | Testing H4 on model answers already seen before registration | `mtrans ledger`, `osf/SEEN_REQUESTS.sha256` |
| **20/80 split** (v0.3.1) | Exploring real data and then testing on the same people | `mtrans split`, `osf/HUMAN_SPLIT.csv` |
| **Synthetic validation** | A pipeline that cannot find a planted effect, or finds one that is not there | `mtrans validate-synthetic`, `validation/` |
| **Prereg audit** (v0.3.1) | The registration text and the code saying different things | `scripts/audit_prereg.py` |
| **MDE, chance levels, worked example** | Over-reading nulls or numbers without a reference point | every report |

---

**Reproduce or verify:** see [`REPRODUCE.md`](REPRODUCE.md) (exact commands, model weight hashes, seeds) and run `sha256sum -c SHA256SUMS`.

## Quick start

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

---

## The recommended workflow (preregistration-safe)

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
10. Record every deviation in `docs/DEVIATIONS.md`.

Docker (optional, locked environment): `docker build -t meaning-translator:0.3.1 .` then run any command
with `docker run --rm -v "$PWD/runs:/app/runs" -e OLLAMA_BASE_URL=http://host.docker.internal:11434/v1
-e OLLAMA_NATIVE_URL=http://host.docker.internal:11434 meaning-translator:0.3.1 check --ping`.

---

## What a run folder contains

```
runs/20261101T090000Z_full_ab12cd34/
├── report.html / report.md      all results, tables and figures, with warnings stamped on top
├── RUN_HASH.txt                 one SHA-256 (Merkle root) for the whole run
├── MANIFEST.sha256              SHA-256 of every file (works with `sha256sum -c`)
├── run_summary.json             status, timings, config hash, fingerprint, call counts
├── deviations.json              anything that differed from the plan (also in the report)
├── results/gate_summary.csv     known-answer gate per model (PASS/FAIL)
├── results/s3_primary_status.json  H3 verdict and preconditions
├── results/selfcheck.json       recomputation checks and prompt-leak scan
├── inputs/
│   ├── config.resolved.yaml     the exact settings used
│   ├── code_fingerprint.json    hashes of every code, prompt and config file
│   ├── environment.json         Python, package versions, OS
│   ├── seeds.json               master seed and how sub-seeds are derived
│   ├── model_digests.json       exact model weights (Ollama digests)
│   ├── data_files.json          dataset files and their verified hashes
│   └── human_data_{raw,used,excluded}.csv
├── llm/calls.jsonl              every prompt and response, with request/response SHA-256 and seed
├── results/                     every number in the report, as CSV/JSON
├── figures/                     PNG figures
└── logs/run.log                 timestamped log
```

---

## Project layout

```
config/study.yaml        every scientific choice (marked # DECISION)
config/lexicon.yaml      the words, their scales and survey questions
data/registry.yaml       dataset sources, licences and pinned SHA-256
data/DATA_CARD.md        what the human datasets are, licences, limitations
data/raw/                bundled Zonination data (MIT); Illinois is downloaded at run time
prompts/*.txt            every prompt, versioned and hashed
src/mtrans/              the code (study1.py, study2.py, study3.py, stats.py, ...)
osf/preregistration.md   OSF preregistration draft
docs/DESIGN_DECISIONS.md who decided what, and when
docs/PROJECT_BRIEF.pdf   plain-language project brief with charts (source: PROJECT_BRIEF.html)
docs/ISSUES.md           known issues and what the validation found
docs/GLOSSARY.md         plain meanings of every term
docs/DEVIATIONS.md       deviations after registration (empty form: DEVIATIONS_TEMPLATE.md)
validation/              exploratory synthetic validation (EXPLORATORY, SYNTHETIC, NOT DATA)
CHANGELOG.md             what changed in each version
Dockerfile               locked environment
tests/                   unit and end-to-end tests
```

## Commands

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

## Data and credit
- Zonination, *Perceptions of Probability and Numbers* (/r/samplesize, MIT licence): https://github.com/zonination/perceptions
- W. Fagen-Ulmschneider, *Perception of Probability Words*, University of Illinois: https://discovery.cs.illinois.edu/dataset/words/ (downloaded at run time; not redistributed)
- Inspired by Sherman Kent's "Words of Estimative Probability" (CIA, 1964).

## Licence

- **Versions after 0.3.1:** GNU AGPL-3.0-only ([`LICENSE`](LICENSE)). Free for research, teaching and open-source use. If you run a changed version as an online service, you must share your changed source code with its users.
- **Paid option:** a commercial licence for closed products or paid services, from the author. See [`COMMERCIAL.md`](COMMERCIAL.md).
- **Version 0.3.1 and earlier stay MIT forever** ([`LICENSE-MIT-v0.3.1.txt`](LICENSE-MIT-v0.3.1.txt)), including the registered package (SHA-256 `d12d07f381a743a469818b4e0c1621ecad37ceb948ba6d1a4da69fb209b8d1f9`) and every file here that is identical to it. The code, prompt and configuration files keep their MIT headers unchanged because the preregistered run checks their SHA-256.
- **Documents, figures and derived results:** CC BY 4.0. Third-party data keep their own terms. Details: [`NOTICE.md`](NOTICE.md).

## How to cite

If you use this software, its data or its results, please cite:

> PATEL, KEYUR SHAILESHKUMAR (2026). *The Meaning Translator: measuring, predicting and fixing private meanings of vague words* (Version 0.3.1) [Computer software]. ORCID: https://orcid.org/0009-0008-5261-043X

```bibtex
@software{patel_meaning_translator_2026,
  author  = {PATEL, KEYUR SHAILESHKUMAR},
  title   = {The Meaning Translator: measuring, predicting and fixing private meanings of vague words},
  year    = {2026},
  version = {0.3.1},
  note    = {ORCID: 0009-0008-5261-043X. Conducted independently; not an official Brunel University London project.}
}
```

Please also cite the preregistration: PATEL, KEYUR SHAILESHKUMAR (2026). *The Meaning Translator* [Preregistration]. OSF. https://doi.org/10.17605/OSF.IO/839BN

Machine-readable metadata is in `CITATION.cff` (GitHub, Zenodo and Zotero read it automatically).

## Author

KEYUR SHAILESHKUMAR PATEL. ORCID: https://orcid.org/0009-0008-5261-043X
(1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher.
Conducted independently; not an official Brunel University London project.

Software development was assisted by an AI coding assistant (Claude). All scientific decisions were made by the author; see `docs/DESIGN_DECISIONS.md`.

**Use of AI (statement for the paper):** An AI coding assistant (Claude, Anthropic) wrote the software and documentation drafts under the author's direction, proposed design options with a recommendation, and ran the synthetic validation, the real-model pilot, the larger-model gate and the exploratory run on the 20% part. The author made every scientific decision (28 logged decisions with timestamps), reviewed the outputs, and is responsible for the work. Open-weight language models (Llama 3.1, Qwen3, Gemma 3, OLMo 2, gpt-oss, Qwen 3.8) are the objects of study and the simulated agents.
**CRediT:** KEYUR SHAILESHKUMAR PATEL: conceptualization, methodology, investigation, formal analysis, data curation, writing (review and editing), project administration.
**Funding:** none. **Competing interests:** none declared.
