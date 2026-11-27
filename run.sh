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
# One-command runner for macOS / Linux.
#   ./run.sh setup               create .venv and install
#   ./run.sh check               verify data hashes + models are ready
#   ./run.sh test                offline self-test (no models needed)
#   ./run.sh pilot                     gate + all studies, real models, SYNTHETIC people
#   ./run.sh standard | full           run all three studies at that budget
#   ./run.sh <any mtrans args>   e.g. ./run.sh verify <run_folder>
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
if [ ! -d .venv ]; then
  echo "Creating virtual environment (.venv) ..."
  "$PY" -m venv .venv
  .venv/bin/python -m pip install --upgrade pip >/dev/null
  .venv/bin/python -m pip install -e ".[test]"
fi
[ -f .env ] || cp .env.example .env
M=".venv/bin/python -m mtrans"
case "${1:-help}" in
  setup)    echo "Ready." ;;
  test)     .venv/bin/python -m pytest -q tests ;;
  check)    $M check --ping ;;
  pilot)    $M pilot "${@:2}" ;;           # real models, SYNTHETIC people (decision 13)
  standard|full) $M run --budget "$1" "${@:2}" ;;
  help|-h|--help) $M --help ;;
  *)        $M "$@" ;;
esac
