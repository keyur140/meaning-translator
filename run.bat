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
REM One-command runner for Windows.
REM   run.bat setup | check | test | pilot | standard | full | <any mtrans args>
cd /d "%~dp0"
if not exist .venv (
  echo Creating virtual environment (.venv) ...
  py -3 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\python -m pip install -e ".[test]"
)
if not exist .env copy .env.example .env >nul
set M=.venv\Scripts\python -m mtrans
if "%1"=="" goto help
if "%1"=="setup" (echo Ready. & goto end)
if "%1"=="test" (.venv\Scripts\python -m pytest -q tests & goto end)
if "%1"=="check" (%M% check --ping & goto end)
if "%1"=="pilot" (%M% pilot %2 %3 %4 & goto end)
if "%1"=="standard" (%M% run --budget standard %2 %3 %4 & goto end)
if "%1"=="full" (%M% run --budget full %2 %3 %4 & goto end)
%M% %*
goto end
:help
%M% --help
:end
