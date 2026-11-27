# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""One client for every OpenAI-compatible chat endpoint (Ollama, vLLM, LM Studio,
OpenRouter, Hugging Face router, ...), plus an offline mock.

Reproducibility features:
  * every request is canonicalised and hashed (SHA-256); the hash is the cache key
  * a per-request seed is derived from that hash, so reruns send the same seed
  * every call (cached or not) is appended to <run>/llm/calls.jsonl with hashes
  * for Ollama models the exact weight digest is recorded
"""
from __future__ import annotations

import json
import os
import random
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

from ..hashing import canonical_json, sha256_json, sha256_text
from .mock import MockModel


@dataclass
class LLMResponse:
    text: str
    request_sha256: str
    response_sha256: str
    cached: bool
    model_id: str
    latency_s: float
    usage: dict[str, Any]


class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, cfg, run=None, cache_dir: Path | None = None):
        self.cfg = cfg
        self.run = run
        self.gen = cfg.raw["generation"]
        self.cache_dir = cache_dir or Path(os.environ.get("MTRANS_CACHE_DIR", cfg.root / "cache" / "llm"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._key_locks: dict[str, threading.Lock] = {}
        self._digests: dict[str, Any] = {}
        self._mock = MockModel(cfg)
        self.calls_path = run.path("llm", "calls.jsonl") if run else None
        self.n_calls = 0
        self.n_cached = 0

    # ------------------------------------------------------------------
    def _backend(self, model: dict[str, Any]) -> dict[str, Any]:
        return self.cfg.raw["backends"][model["backend"]]

    def _base_url(self, backend: dict[str, Any]) -> str:
        return os.environ.get(backend.get("base_url_env", ""), "") or backend.get("base_url_default", "")

    def model_digest(self, model: dict[str, Any]) -> dict[str, Any]:
        """Exact model identity. For Ollama this is the weight digest; for hosted
        APIs only the name is known (a reproducibility limitation, logged)."""
        mid = model["id"]
        if mid in self._digests:
            return self._digests[mid]
        backend = self._backend(model)
        info: dict[str, Any] = {"id": mid, "name": model["name"], "backend": model["backend"]}
        if backend["kind"] == "mock":
            from .mock import behaviour_of
            beh = behaviour_of(self.cfg, model)
            # the behaviour is part of the identity, so different validation worlds never share cache entries
            info["digest"] = "mock-" + sha256_text(model["name"] + ("" if beh == "good" else "|" + beh))[:16]
            info["mock_behaviour"] = beh
        elif model["backend"] == "ollama":
            native = os.environ.get("OLLAMA_NATIVE_URL", backend.get("ollama_native_url_default"))
            try:
                r = requests.get(f"{native}/api/tags", timeout=10)
                r.raise_for_status()
                for m in r.json().get("models", []):
                    if m.get("name") == model["name"] or m.get("model") == model["name"]:
                        info["digest"] = m.get("digest")
                        info["details"] = m.get("details")
                        info["size_bytes"] = m.get("size")
                if "digest" not in info:
                    info["digest"] = None
                    info["warning"] = f"model {model['name']} not found in Ollama; run: ollama pull {model['name']}"
            except Exception as e:  # pragma: no cover - network
                info["digest"] = None
                info["warning"] = f"could not reach Ollama at {native}: {e}"
        else:
            info["digest"] = None
            info["warning"] = "hosted API: provider may change weights silently; only the model name is recorded"
        self._digests[mid] = info
        return info

    # ------------------------------------------------------------------
    def chat(self, model: dict[str, Any], messages: list[dict[str, str]], *, temperature: float | None = None,
             task: str = "generic", meta: dict[str, Any] | None = None, sample_index: int = 0,
             json_mode: bool = False, max_tokens: int | None = None) -> LLMResponse:
        temperature = self.gen["temperature"] if temperature is None else temperature
        max_tokens = max_tokens or self.gen["max_tokens"]
        msgs = [dict(m) for m in messages]
        if self.gen.get("disable_thinking") and model.get("family") == "qwen" and msgs and msgs[-1]["role"] == "user":
            msgs[-1]["content"] = msgs[-1]["content"] + " /no_think"
        digest = self.model_digest(model)
        request = {
            "model": model["name"],
            "model_digest": digest.get("digest"),
            "backend": model["backend"],
            "messages": msgs,
            "temperature": temperature,
            "top_p": self.gen["top_p"],
            "max_tokens": max_tokens,
            "json_mode": json_mode,
            "sample_index": sample_index,  # distinguishes repeated samples of the same prompt
        }
        # Pilot fix (2026-11-07): Ollama >= 0.40 ignores the "/no_think" text switch, so Qwen3
        # kept thinking (~190 hidden tokens, ~10x slower) and sometimes returned empty JSON.
        # Ask the server to switch thinking off. Part of the request, so it gets its own cache key.
        if self.gen.get("disable_thinking") and model.get("family") == "qwen" and model["backend"] == "ollama":
            request["reasoning_effort"] = "none"
        req_hash = sha256_json(request)
        seed = int(req_hash[:8], 16) % (2 ** 31)
        cache_file = self.cache_dir / req_hash[:2] / f"{req_hash}.json"

        t0 = time.time()
        cached = False
        with self._lock:
            key_lock = self._key_locks.setdefault(req_hash, threading.Lock())
        with key_lock:  # identical requests in parallel are sent once; the rest read the cache
            payload = None
            if self.gen.get("cache", True) and cache_file.exists():
                try:
                    payload = json.loads(cache_file.read_text(encoding="utf-8"))
                except Exception:
                    payload = None  # corrupt cache entry (e.g. interrupted write): recompute
            if payload is not None:
                text, usage = payload["text"], payload.get("usage", {})
                cached = True
            else:
                text, usage = self._call(model, request, seed, task, meta or {})
                if self.gen.get("cache", True):
                    cache_file.parent.mkdir(parents=True, exist_ok=True)
                    tmp = cache_file.with_suffix(f".tmp{threading.get_ident()}")
                    tmp.write_text(json.dumps({"request": request, "seed": seed, "text": text, "usage": usage},
                                              ensure_ascii=False), encoding="utf-8")
                    os.replace(tmp, cache_file)  # atomic: never a half-written cache file
        latency = time.time() - t0
        resp = LLMResponse(text=text, request_sha256=req_hash, response_sha256=sha256_text(text), cached=cached,
                           model_id=model["id"], latency_s=round(latency, 3), usage=usage)
        self._log(request, seed, resp, task, meta or {})
        return resp

    # ------------------------------------------------------------------
    def _call(self, model, request, seed, task, meta) -> tuple[str, dict[str, Any]]:
        backend = self._backend(model)
        if backend["kind"] == "mock":
            return self._mock.respond(model, request["messages"], seed=seed, task=task, meta=meta), {}
        url = self._base_url(backend).rstrip("/") + "/chat/completions"
        key = os.environ.get(backend.get("api_key_env", ""), "") or "not-needed"
        body = {
            "model": request["model"],
            "messages": request["messages"],
            "temperature": request["temperature"],
            "top_p": request["top_p"],
            "max_tokens": request["max_tokens"],
            "seed": seed,
            "stream": False,
        }
        if request.get("reasoning_effort"):
            body["reasoning_effort"] = request["reasoning_effort"]
        if request["json_mode"]:
            body["response_format"] = {"type": "json_object"}
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        if model["backend"] == "openrouter":
            headers["X-Title"] = "meaning-translator research pipeline"
        last_err = None
        for attempt in range(self.gen["max_retries"] + 1):
            try:
                r = requests.post(url, headers=headers, data=json.dumps(body),
                                  timeout=self.gen["request_timeout_s"])
                if r.status_code == 400 and "response_format" in body:
                    body.pop("response_format")  # some servers lack JSON mode; prompts still ask for JSON
                    continue
                if r.status_code == 429:
                    # Issue P9 (2026-11-27): a hosted free tier has a DAILY request cap. Wait until the provider says the
                    # quota resets (at most 24 h) instead of failing; waiting never changes an answer.
                    pause = _rate_limit_pause(r.headers)
                    if pause > 60:
                        if self.run:
                            self.run.log.warning("Rate limit for %s: daily quota used; pausing %.0f min until it resets",
                                                 model["id"], pause / 60)
                        time.sleep(pause)
                        continue
                if r.status_code in (429, 500, 502, 503, 504):
                    raise LLMError(f"HTTP {r.status_code}: {r.text[:200]}")
                r.raise_for_status()
                data = r.json()
                text = data["choices"][0]["message"].get("content") or ""
                return text, data.get("usage", {}) or {}
            except Exception as e:  # pragma: no cover - network
                last_err = e
                wait = min(60, 2 ** attempt) + random.random()
                if self.run:
                    self.run.log.warning("LLM call failed (%s, attempt %d): %s; retrying in %.1fs",
                                         model["id"], attempt + 1, e, wait)
                time.sleep(wait)
        raise LLMError(f"LLM call to {model['id']} failed after retries: {last_err}")

    def _log(self, request, seed, resp: LLMResponse, task, meta) -> None:
        with self._lock:
            self.n_calls += 1
            self.n_cached += int(resp.cached)
            if not self.calls_path:
                return
            rec = {
                "request_sha256": resp.request_sha256,
                "response_sha256": resp.response_sha256,
                "model_id": resp.model_id,
                "model": request["model"],
                "model_digest": request["model_digest"],
                "task": task,
                "meta": meta,
                "seed": seed,
                "temperature": request["temperature"],
                "sample_index": request["sample_index"],
                "cached": resp.cached,
                "latency_s": resp.latency_s,
                "usage": resp.usage,
                "messages": request["messages"],
                "response": resp.text,
            }
            with open(self.calls_path, "a", encoding="utf-8") as f:
                f.write(canonical_json(rec) + "\n")

    def digests_report(self) -> list[dict[str, Any]]:
        return [self.model_digest(m) for m in self.cfg.models]


def _parse_duration(text: str) -> float:
    """'7h12m0s', '1m26.4s', '697ms' or plain seconds -> seconds."""
    import re
    text = (text or "").strip()
    if not text:
        return 0.0
    try:
        return float(text)
    except ValueError:
        pass
    total = 0.0
    for num, unit in re.findall(r"([0-9.]+)(ms|h|m|s)", text):
        total += float(num) * {"h": 3600, "m": 60, "s": 1, "ms": 0.001}[unit]
    return total


def _rate_limit_pause(headers) -> float:
    """Seconds to wait after HTTP 429, from Retry-After or the request-quota reset header (capped at 24 h)."""
    cands = [_parse_duration(headers.get("retry-after", "")),
             _parse_duration(headers.get("x-ratelimit-reset-requests", "")) if
             str(headers.get("x-ratelimit-remaining-requests", "1")).strip() == "0" else 0.0]
    return min(max(cands) + 5.0, 24 * 3600.0) if max(cands) > 0 else 0.0
