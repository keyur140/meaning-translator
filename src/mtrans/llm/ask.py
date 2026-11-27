# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Ask-and-parse helpers with a pre-registered re-ask rule and parallel execution."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Iterable

from ..parse import extract_json, parse_value

REASK = 'Your previous reply could not be read. Reply with exactly this JSON and nothing else: {"%s": <number>}'


def ask_value(client, model, messages, *, task, meta, temperature=None, sample_index=0, key="value"):
    retries = client.cfg.raw["generation"].get("parse_retries", 1)
    msgs = list(messages)
    resp = client.chat(model, msgs, temperature=temperature, task=task, meta=meta, sample_index=sample_index,
                       json_mode=True)
    value, method = parse_value(resp.text, key)
    attempts = 1
    while value is None and attempts <= retries:
        msgs = msgs + [{"role": "assistant", "content": resp.text}, {"role": "user", "content": REASK % key}]
        resp = client.chat(model, msgs, temperature=temperature, task=task, meta=meta, sample_index=sample_index,
                           json_mode=True)
        value, method = parse_value(resp.text, key)
        attempts += 1
    return {"value": value, "parse": method if value is not None else "failed", "attempts": attempts,
            "request_sha256": resp.request_sha256, "response_sha256": resp.response_sha256, "raw": resp.text}


def ask_json(client, model, messages, *, task, meta, temperature=None, sample_index=0,
             validate: Callable[[Any], bool] = lambda o: isinstance(o, dict)):
    retries = client.cfg.raw["generation"].get("parse_retries", 1)
    msgs = list(messages)
    resp = client.chat(model, msgs, temperature=temperature, task=task, meta=meta, sample_index=sample_index,
                       json_mode=True)
    obj = extract_json(resp.text)
    attempts = 1
    while not (obj is not None and validate(obj)) and attempts <= retries:
        msgs = msgs + [{"role": "assistant", "content": resp.text},
                       {"role": "user", "content": "Your previous reply could not be read. Reply with the JSON "
                                                   "object requested and nothing else."}]
        resp = client.chat(model, msgs, temperature=temperature, task=task, meta=meta, sample_index=sample_index,
                           json_mode=True)
        obj = extract_json(resp.text)
        attempts += 1
    ok = obj is not None and validate(obj)
    return {"obj": obj if ok else None, "parse": "json" if ok else "failed", "attempts": attempts,
            "request_sha256": resp.request_sha256, "response_sha256": resp.response_sha256, "raw": resp.text}


def run_parallel(fn: Callable[[Any], dict], jobs: Iterable[Any], workers: int, log=None, label="jobs") -> list[dict]:
    jobs = list(jobs)
    results: list[dict | None] = [None] * len(jobs)
    step = max(1, len(jobs) // 10)
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        futures = {ex.submit(fn, j): k for k, j in enumerate(jobs)}
        done = 0
        for fut in futures:
            k = futures[fut]
            results[k] = fut.result()
            done += 1
            if log and (done % step == 0 or done == len(jobs)):
                log.info("  %s: %d/%d", label, done, len(jobs))
    return results  # type: ignore[return-value]
