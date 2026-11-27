# Data card: human rating datasets used by the Meaning Translator

**Author:** KEYUR SHAILESHKUMAR PATEL · ORCID https://orcid.org/0009-0008-5261-043X
**Affiliations:** (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) Independent researcher
*Conducted independently; not an official Brunel University London project.*

| Dataset | Content | Size | Licence | In this package? | SHA-256 |
|---|---|---|---|---|---|
| Zonination, *Perceptions of Probability and Numbers* (/r/samplesize, 2015/2017) | Numeric readings of 17 probability phrases (0-100%) and 10 quantity phrases (counts) | 46 respondents per poll (the two polls are not linked) | MIT (`raw/ZONINATION_LICENSE.txt`) | Yes, `raw/zonination_*.csv` | see `registry.yaml` |
| Fagen-Ulmschneider, *Perception of Probability Words* (University of Illinois) | Numeric readings of 17 probability phrases (0-100%) | ~75 rows | Not stated by the source | No, downloaded at run time (`mtrans fetch`) | pin in `registry.yaml` |

- **Collection:** by third parties, for other purposes; anonymous; no identifying information.
- **Use here:** secondary analysis only; no human participants are recruited or contacted.
- **Known limitations:** small online convenience samples; answers often given in steps of 5.
- **Processing:** pre-registered exclusions (see `config/study.yaml` → `data.exclusions`); every run saves raw, used and excluded rows with their hashes.
- **Raw files must stay byte-identical:** they are verified against pinned SHA-256 hashes, so no header is added to them.

## v0.2.0 additions

- **Calibration dictionaries for the known-answer gate** are synthetic (generated from the master seed with
  their own seed key, `gate_dictionaries`). They are not derived from any real respondent and never enter a
  study analysis. The exact games are saved in every run as `results/gate_games_spec.json`.
- **Synthetic validation worlds** (`validation/`) use synthetic people only (`gap` and `no_gap` worlds) and the
  offline mock model. They are labelled EXPLORATORY · SYNTHETIC · NOT DATA and contain no real data.
- No real human data were loaded or analysed during v0.2.0 development.
- v0.2.1 (decision 14, task-success rule for H3) changed only the analysis wording of H3; no data, source or
  licence changed. The synthetic validation was re-run on v0.2.1 (`validation/20261105_v0.2.1_exploratory_synthetic/`).
- v0.2.2 (pilot fixes, decisions 16-21) changed no data, source or licence. The real-model pilot used synthetic
  people only. The synthetic validation was re-run on v0.2.2 (`validation/20261107_v0.2.2_exploratory_synthetic/`).
