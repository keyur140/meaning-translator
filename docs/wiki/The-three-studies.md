# The three studies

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
