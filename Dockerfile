# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
# Locked, reproducible environment for the analysis (v0.3.1).
# The models themselves run in Ollama on the host; point the container at it:
#   docker build -t meaning-translator:0.3.1 .
#   docker run --rm -v "$PWD/runs:/app/runs" -e OLLAMA_BASE_URL=http://host.docker.internal:11434/v1 \
#       -e OLLAMA_NATIVE_URL=http://host.docker.internal:11434 meaning-translator:0.3.1 check --ping
# Record the image digest (docker images --digests) in the OSF registration.
FROM python:3.13.7-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONHASHSEED=0 MPLBACKEND=Agg \
    MTRANS_CACHE_DIR=/app/cache/llm
WORKDIR /app
COPY requirements-lock.txt ./
RUN pip install --no-cache-dir -r requirements-lock.txt
COPY . .
RUN pip install --no-cache-dir --no-deps -e . && python -m pytest -q tests/test_core.py tests/test_safeguards.py
ENTRYPOINT ["python", "-m", "mtrans"]
CMD ["--help"]
