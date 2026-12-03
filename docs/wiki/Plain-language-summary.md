# Plain-language summary

> **In plain words.** When you say "probably not", how likely do you mean? People answer about 20%. Four small open AI
> models answered 60–75%. Everyday words like "probably", "a few" or "unlikely" carry a different number in each of our
> heads. This project measures how big that gap is, tests whether AI can predict one person's meaning, and tests whether
> an AI "translator" can stop the misunderstandings. It uses public survey data and open models, needs no new
> participants, and every step is pre-registered and fingerprinted with SHA-256.

## Why it matters
Doctors, forecasters, managers and friends use words like "likely", "probably not" or "a few" every day. If two people
put different numbers on the same word, they can agree on the words and still disagree on the decision. AI assistants
now write and read many of these messages too.

## What the project does
1. **Measure** how often two real people mean measurably different numbers by the same vague word, and how AI models read the same words.
2. **Predict** whether an AI can guess one person's private meaning from how they used words before.
3. **Fix** whether an AI "translator" note (for example *"for this speaker, 'probably' is about 80%"*) reduces misunderstandings, in a simulated experiment.

## How it stays honest
- The plan, the code and every setting were fixed and fingerprinted **before** the main data were analysed, and registered on OSF.
- Only 20% of the people were looked at beforehand. The other 80% stay locked, and the software refuses to analyse them unless everything matches the registration.
- No new participants: only public, anonymous survey data.

## What we have seen so far (exploratory, 33 people)
- People disagree about common probability words most of the time.
- Small AI models read negative words like "probably not" far too high (models 60–75% vs people about 20%).
- No AI beat the simple group average at predicting one person's meaning.
- Any help reduced misunderstanding in the simulation, but the registered comparison was tiny.

These are first signs from a small sample, not findings. The registered run will test them properly.
