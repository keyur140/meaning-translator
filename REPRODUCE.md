# Reproduce The Meaning Translator

Everything needed to check or rerun this study is in this repository. You should not need to contact the author.

**Study:** The Meaning Translator · preregistered on OSF, DOI [10.17605/OSF.IO/839BN](https://doi.org/10.17605/OSF.IO/839BN)
**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
*Conducted independently; not an official Brunel University London project.*
**Registered software:** v0.3.1 (MIT), release zip SHA-256 `d12d07f381a743a469818b4e0c1621ecad37ceb948ba6d1a4da69fb209b8d1f9`

## 1. Check the files are the registered ones (1 minute, no setup)

```bash
sha256sum -c SHA256SUMS          # every code, prompt, config, data, OSF and benchmark file
```
`SHA256SUMS` covers every file under `src/`, `prompts/`, `config/`, `data/`, `osf/` and `benchmark/`. All lines should end in `OK`.

Key fingerprints (also in [`osf/FREEZE.json`](osf/FREEZE.json), SHA-256 `29cd74d7ef7e70e30104e19110d5a63005b7ee18a80b0867abd901883c9afcb8`):

| What | SHA-256 |
|---|---|
| Analysis fingerprint (Merkle root of `src/**/*.py`, `prompts/*.txt`, `config/*.yaml`, `data/registry.yaml`) | `1235c01dd565955a351ff981fdf88657fc25f30becc3edec9d4442299ce3cf87` |
| `config/study.yaml` (the file itself) | `9db5abd18ebf269209b81fc3b46e70a6acd856ff92798a3d72d231e5d4bc066b` |
| Resolved configuration (`config_sha256` in FREEZE.json) | `02b1eaa261885baed09146e3582dd6424fee271a8b9b234271e6396db9b23e7e` |
| `osf/preregistration.md` (as registered) | `68cdae723c7469ec6311848a087c0e001340551cff825fabe9fc1f423b11560d` |
| `osf/HUMAN_SPLIT.csv` (20% explore / 80% confirm) | `de18db733c6a923c849b24699e13e392654e439ec152fdd81d48d4133becdb84` |
| `osf/SEEN_REQUESTS.sha256` (5,592 requests made before registration) | `f1b656dbf652105cd5623959576aa5f5fa556da6e10d59109d3e503d142ddb1e` |
| `benchmark/games.json` (Meaning Gate) | `b30b4d8ee5cb227517eba1762a5042cfdbdaa1e1abfc8ada2773be837f3f439c` |

## 2. Data

| Dataset | File | SHA-256 | How you get it |
|---|---|---|---|
| Zonination, probability | `data/raw/zonination_probly.csv` | `235c1b22fc8bd096f8235b93e8d4801bcaf5b6f042dd90cc81a0d3afa45e4ee9` | bundled (MIT) |
| Zonination, quantity | `data/raw/zonination_numberly.csv` | `92e6bfc13eed3c9019fb85dfe7303abac999e2c67ec199a2d20d44650ef7b5e6` | bundled (MIT) |
| Illinois, probability words | downloaded to `data/raw/` | `61f3805174b6616dfa2d96110e01bf921a49375391d39cee4ff587b4d4859fad` | `./run.sh fetch` (not redistributed; no licence) |

The software refuses to use any file whose SHA-256 differs from `data/registry.yaml`.
Respondent split: `sha256("meaning-translator-split-2026-11-20" | respondent_id)`; in each dataset the 20% smallest keys are *explore*, the rest *confirm*.

## 3. Models (open-weight, exact weights)

| ID | Name | Where | Weights digest (SHA-256) |
|---|---|---|---|
| llama3.1-8b | `llama3.1:8b` (Q4_K_M) | local, Ollama | `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` |
| qwen3-8b | `qwen3:8b` (Q4_K_M) | local, Ollama | `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41` |
| gemma3-12b | `gemma3:12b` (Q4_K_M) | local, Ollama | `b92b218582c521ba287f38f1d6057dcd3c6cbff036f13cac97b5d861f5e58ec3` |
| olmo2-7b | `olmo2:7b` (Q4_K_M) | local, Ollama | `4208d3b406db076e1569c97a2fb67cf9c86b845544c1a61ff218259daf9e3538` |
| gpt-oss-120b | `openai/gpt-oss-120b` | hosted, Groq | not pinnable (name checked only) |
| qwen3.8-27b | `qwen/qwen3.8-27b` | hosted, Groq | not pinnable (name checked only) |

`./run.sh check` prints the digest of each local model you have pulled; `./run.sh drift` compares them with the registration.

## 4. Seeds and decoding

- Master seed: **20261025** (`config/study.yaml`, `study.master_seed`). Every sub-seed is derived from it; each run writes `inputs/seeds.json`.
- Decoding: temperature **0.0** for single answers, **0.7** for persona populations, top-p **1.0**, max **400** tokens, JSON mode.
- Every model answer is cached by the SHA-256 of (model, prompt, temperature, sample index), so a rerun gives identical answers.

## 5. Environment used for the freeze

Python 3.13.18 on Linux x86-64; PyYAML 6.0.3, matplotlib 3.11.2, numpy 2.5.4, pandas 3.1.1, requests 2.34.2, scipy 1.18.1
(exact pins in `requirements-lock.txt`). `Dockerfile` gives a locked environment. Other versions usually work; `drift` lists any differences.

## 6. Commands

```bash
./run.sh setup                     # private Python environment (.venv)
./run.sh test                      # offline tests, about 1 minute, no models needed
./scripts/pull_models.sh           # pulls the four local models
./run.sh fetch                     # downloads Illinois and checks its SHA-256
./run.sh drift                     # must print: NO DRIFT
./run.sh run --budget full --strict   # the registered confirmatory run
./run.sh verify runs/<run_folder>  # re-checks every file hash in a finished run
```
**Hosted models on a small free limit.** The two hosted models need `GROQ_API_KEY` in the environment. When the free tier
allows only a few requests a day, collect their gate and Study 1 answers first, a little every day; the registered run then
finds them in its answer cache (`cache/llm`) and asks only what is missing ([`docs/ISSUES.md`](docs/ISSUES.md), P10):

```bash
python scripts/collect_hosted.py . cache/llm collection_log.jsonl --minutes 20   # once a day; safe to repeat
python scripts/collect_hosted.py . "$(mktemp -d)" requests.txt --dry             # sends nothing, lists every request SHA-256
```

Strict mode refuses to start if code, prompts, config, data, the split file, the seen ledger or local model weights differ
from `osf/FREEZE.json`. Each run folder holds `MANIFEST.sha256` (works with `sha256sum -c`), `RUN_HASH.txt`,
`llm/calls.jsonl` (every prompt and answer) and `report.html`.

To reproduce only the exploratory 20% results shown in the README, run without `--strict`
(the confirm part is never loaded then) and compare with run hash `6c26442a4386b7da2894714130d5763fc9ea0f8f0b3d7fd6f2d0ff564f74e29d`.

## 7. Licences and citation

- Code: v0.3.1 and identical files MIT; later versions AGPL-3.0-only or commercial. See [`NOTICE.md`](NOTICE.md), [`COMMERCIAL.md`](COMMERCIAL.md).
- Cite: [`CITATION.cff`](CITATION.cff) and the OSF DOI above.
- Known issues and every deviation: [`docs/ISSUES.md`](docs/ISSUES.md), [`docs/DEVIATIONS.md`](docs/DEVIATIONS.md).
