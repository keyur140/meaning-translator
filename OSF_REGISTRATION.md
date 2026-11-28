# OSF registration

The Meaning Translator study is preregistered on OSF.

- **Registration:** https://osf.io/839bn/
- **DOI:** [10.17605/OSF.IO/839BN](https://doi.org/10.17605/OSF.IO/839BN)
- **Status:** public (checked signed out on 2026-11-28; all 13 registered files visible with matching SHA-256)
- **Submitted:** 2026-11-28 (00:30 UTC), template "OSF Preregistration", immediate release.
- **Author:** KEYUR SHAILESHKUMAR PATEL, ORCID https://orcid.org/0009-0008-5261-043X. Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher. Conducted independently; not an official Brunel University London project.
- **Licence:** CC BY 4.0

## What was registered

| Item | SHA-256 |
|---|---|
| Release package `meaning-translator-v0.3.1.zip` (2,786 files) | `d12d07f381a743a469818b4e0c1621ecad37ceb948ba6d1a4da69fb209b8d1f9` |
| Package content hash (Merkle root, independent of zip tool) | `2b8b69208c05789103d66fd7c768e81b7f11c56a3f0e29935849da9e769eff7b` |
| `osf/FREEZE.json` | `29cd74d7ef7e70e30104e19110d5a63005b7ee18a80b0867abd901883c9afcb8` |
| `osf/HUMAN_SPLIT.csv` (20% explore / 80% confirm) | `de18db733c6a923c849b24699e13e392654e439ec152fdd81d48d4133becdb84` |
| `osf/SEEN_REQUESTS.sha256` (5,592 requests) | `f1b656dbf652105cd5623959576aa5f5fa556da6e10d59109d3e503d142ddb1e` |
| `osf/preregistration.md` (as uploaded to OSF) | `68cdae723c7469ec6311848a087c0e001340551cff825fabe9fc1f423b11560d` |
| `benchmark/games.json` | `b30b4d8ee5cb227517eba1762a5042cfdbdaa1e1abfc8ada2773be837f3f439c` |

Source commit: `c83f5af29b6784e137c05e87c897d53ef69f2b7f`.

## Check it yourself
```bash
sha256sum osf/preregistration.md osf/FREEZE.json osf/HUMAN_SPLIT.csv osf/SEEN_REQUESTS.sha256
python -m mtrans drift --budget full     # should print NO DRIFT
```

The confirmatory 80% of the human data had not been analysed at registration. It loads only with `python -m mtrans run --strict`, which refuses to run if any frozen hash differs. Any change after registration is logged in `osf/DEVIATIONS_TEMPLATE.md` and `docs/ISSUES.md`.
