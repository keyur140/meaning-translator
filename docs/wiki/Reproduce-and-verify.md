# Reproduce and verify

## Check the registered package
1. Download `meaning-translator-v0.3.1.zip` from the [GitHub release](https://github.com/keyur140/meaning-translator/releases/tag/v0.3.1) or the [OSF registration](https://osf.io/839bn/files).
2. Check its fingerprint:
```bash
sha256sum meaning-translator-v0.3.1.zip
# d12d07f381a743a469818b4e0c1621ecad37ceb948ba6d1a4da69fb209b8d1f9
```
3. Inside the unzipped folder, compare the setup with the registration:
```bash
./run.sh drift          # should print NO DRIFT
```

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
docs/DEVIATIONS_TEMPLATE.md  table for deviations after registration
validation/              exploratory synthetic validation (EXPLORATORY, SYNTHETIC, NOT DATA)
CHANGELOG.md             what changed in each version
Dockerfile               locked environment
tests/                   unit and end-to-end tests
```
