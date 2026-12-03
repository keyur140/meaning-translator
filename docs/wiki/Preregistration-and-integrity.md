# Preregistration and integrity

- **Registration:** https://osf.io/839bn/ · DOI [10.17605/OSF.IO/839BN](https://doi.org/10.17605/OSF.IO/839BN)
- **Registered hashes:** [OSF_REGISTRATION.md](https://github.com/keyur140/meaning-translator/blob/main/OSF_REGISTRATION.md)
- **Plan:** [osf/preregistration.md](https://github.com/keyur140/meaning-translator/blob/main/osf/preregistration.md)
- **Decisions log:** [docs/DESIGN_DECISIONS.md](https://github.com/keyur140/meaning-translator/blob/main/docs/DESIGN_DECISIONS.md) (28 decisions, all made by the author)
- **Known issues and disclosures:** [docs/ISSUES.md](https://github.com/keyur140/meaning-translator/blob/main/docs/ISSUES.md)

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
