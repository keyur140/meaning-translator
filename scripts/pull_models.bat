@echo off
REM --------------------------------------------------------------------------
REM The Meaning Translator
REM Author: KEYUR SHAILESHKUMAR PATEL
REM ORCID: https://orcid.org/0009-0008-5261-043X
REM Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
REM   Science, Brunel University London, UK; (2) Independent researcher
REM Conducted independently; not an official Brunel University London project.
REM SPDX-License-Identifier: MIT
REM --------------------------------------------------------------------------
REM Download the four pre-registered open models into Ollama (about 25 GB in total).
for %%m in (llama3.1:8b qwen3:8b gemma3:12b olmo2:7b) do ollama pull %%m
ollama list
