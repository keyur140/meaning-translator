#!/usr/bin/env bash
# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
# Download the four pre-registered open models into Ollama (about 25 GB in total).
set -e
for m in llama3.1:8b qwen3:8b gemma3:12b olmo2:7b; do ollama pull "$m"; done
ollama list
