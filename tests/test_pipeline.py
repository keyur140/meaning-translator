# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""End-to-end: run all three studies with the offline mock model on synthetic data,
then verify every hash. Also checks the HTTP client against a fake
OpenAI-compatible server, so the real-model path is exercised without a GPU."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from mtrans.cli import main
from mtrans.config import load_config
from mtrans.llm.client import LLMClient
from mtrans.runlog import verify_run


def test_full_pipeline_mock(tmp_path, monkeypatch):
    monkeypatch.setenv("MTRANS_RUNS_DIR", str(tmp_path / "runs"))
    monkeypatch.setenv("MTRANS_CACHE_DIR", str(tmp_path / "cache"))
    assert main(["run", "--mock", "--synthetic-data", "--budget", "pilot"]) == 0
    run_dir = next((tmp_path / "runs").iterdir())
    for f in ["report.html", "report.md", "MANIFEST.sha256", "RUN_HASH.txt", "run_summary.json",
              "inputs/config.resolved.yaml", "inputs/environment.json", "inputs/code_fingerprint.json",
              "llm/calls.jsonl", "results/s1_primary_H1_domain_tests.csv", "results/s2_hypothesis_tests.csv",
              "results/s3_contrasts.csv"]:
        assert (run_dir / f).exists(), f
    ok, problems = verify_run(run_dir)
    assert ok, problems
    # tampering is detected
    p = run_dir / "results" / "s3_contrasts.csv"
    p.write_text(p.read_text() + "x")
    ok, problems = verify_run(run_dir)
    assert not ok and any("s3_contrasts" in x for x in problems)


def test_rerun_is_identical(tmp_path, monkeypatch):
    """Same config + same cache => byte-identical results."""
    monkeypatch.setenv("MTRANS_CACHE_DIR", str(tmp_path / "cache"))
    outs = []
    for k in range(2):
        monkeypatch.setenv("MTRANS_RUNS_DIR", str(tmp_path / f"runs{k}"))
        assert main(["run", "--mock", "--synthetic-data", "--budget", "pilot", "--studies", "1,2"]) == 0
        rd = next((tmp_path / f"runs{k}").iterdir())
        outs.append({f.name: f.read_bytes() for f in (rd / "results").iterdir()})
    assert outs[0].keys() == outs[1].keys()
    for name in outs[0]:
        assert outs[0][name] == outs[1][name], name


class _FakeOpenAI(BaseHTTPRequestHandler):
    seen = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _FakeOpenAI.seen.append(body)
        out = {"choices": [{"message": {"role": "assistant", "content": '{"value": 42}'}}],
               "usage": {"prompt_tokens": 10, "completion_tokens": 3}}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def test_openai_compatible_client(tmp_path, monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), _FakeOpenAI)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("OPENROUTER_BASE_URL", f"http://127.0.0.1:{srv.server_port}/v1")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    cfg = load_config()
    client = LLMClient(cfg, cache_dir=tmp_path / "c")
    model = {"id": "t", "backend": "openrouter", "name": "some/model", "family": "x"}
    r1 = client.chat(model, [{"role": "user", "content": "hi"}], json_mode=True)
    r2 = client.chat(model, [{"role": "user", "content": "hi"}], json_mode=True)
    srv.shutdown()
    assert r1.text == '{"value": 42}' and not r1.cached
    assert r2.cached and r2.request_sha256 == r1.request_sha256
    assert len(_FakeOpenAI.seen) == 1  # second call came from cache
    sent = _FakeOpenAI.seen[0]
    assert sent["temperature"] == 0.0 and "seed" in sent and sent["response_format"] == {"type": "json_object"}


def test_qwen_thinking_is_switched_off_at_the_server(tmp_path, monkeypatch):
    """v0.2.2 pilot finding: Ollama >= 0.40 ignores the "/no_think" text switch, so Qwen3
    must also get reasoning_effort "none" in the request body. Other models must not."""
    srv = HTTPServer(("127.0.0.1", 0), _FakeOpenAI)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("OLLAMA_BASE_URL", f"http://127.0.0.1:{srv.server_port}/v1")
    cfg = load_config()
    client = LLMClient(cfg, cache_dir=tmp_path / "c")
    monkeypatch.setattr(client, "model_digest", lambda m: {"digest": "test"})
    _FakeOpenAI.seen.clear()
    qwen = {"id": "q", "backend": "ollama", "name": "qwen3:8b", "family": "qwen"}
    llama = {"id": "l", "backend": "ollama", "name": "llama3.1:8b", "family": "llama"}
    client.chat(qwen, [{"role": "user", "content": "hi"}], json_mode=True)
    client.chat(llama, [{"role": "user", "content": "hi"}], json_mode=True)
    srv.shutdown()
    q_body, l_body = _FakeOpenAI.seen
    assert q_body["reasoning_effort"] == "none" and q_body["messages"][-1]["content"].endswith("/no_think")
    assert "reasoning_effort" not in l_body
