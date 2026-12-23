# --------------------------------------------------------------------------
# The Meaning Translator, a KP26 Research Lab project
# Copyright (C) 2026 KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
# --------------------------------------------------------------------------
"""Daily collection of the two hosted models' answers (OSF registration doi:10.17605/OSF.IO/839BN; docs/ISSUES.md, P10).

Groq's free limit is small (100 requests a day per model on 2026-12-21), so the hosted answers are collected a little
every day and kept in the study's answer cache. The registered run later finds them there.

What this does NOT do: it never loads survey answers (no import of the data-loading functions), never analyses or prints
a Study 1 answer, and never changes a registered file. It calls the registered functions for the known-answer gate and the
Study 1 survey questions, so every request is byte for byte the one the registered run would send (its SHA-256 is the
cache key). It refuses to start if the code, prompts, config or data registry differ from osf/FREEZE.json.

The Study 1 questions are independent of each other. They are asked in one fixed random order, the same for both models,
so that a change on the provider's side during the months of collection would touch all words alike, not only the last ones.

usage: collect_hosted.py REPO CACHE_DIR LOG.jsonl [--minutes 9] [--gate-only] [--dry]
  REPO       folder with the registered version 0.3.1 (it needs GROQ_API_KEY in the environment)
  --gate-only  ask only the 40 known-answer games; with an empty CACHE_DIR this repeats the gate (has the model changed?)
"""
import argparse, collections, json, logging, re, sys, threading, time
from datetime import datetime, timezone
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("repo"); ap.add_argument("cache"); ap.add_argument("log")
ap.add_argument("--minutes", type=float, default=9.0)
ap.add_argument("--gate-only", action="store_true", help="only the known-answer games, no Study 1 questions")
ap.add_argument("--dry", action="store_true", help="send nothing; write the request hashes that would be asked to LOG")
a = ap.parse_args()
if a.dry and any(Path(a.cache).glob("*/*.json")):
    sys.exit("STOP: --dry stores stand-in answers, so it needs an empty CACHE_DIR")
sys.path.insert(0, str(Path(a.repo) / "src"))
import mtrans.llm.client as C                                              # noqa: E402
from mtrans.config import PROJECT_ROOT, load_config                        # noqa: E402
from mtrans.gate import build_games, play_game, summarize                  # noqa: E402
from mtrans.runlog import code_fingerprint                                 # noqa: E402
import mtrans.study1 as S1                                                 # noqa: E402
import pandas as pd                                                        # noqa: E402
import requests                                                            # noqa: E402

HOSTED = ["gpt-oss-120b", "qwen3.8-27b"]
END = time.time() + a.minutes * 60
frozen = json.loads((PROJECT_ROOT / "osf" / "FREEZE.json").read_text(encoding="utf-8"))
fp = code_fingerprint(PROJECT_ROOT)["analysis_fingerprint"]
if fp != frozen["analysis_fingerprint"]:
    sys.exit(f"STOP: code fingerprint {fp[:16]} differs from the registered {frozen['analysis_fingerprint'][:16]}")
frozen_names = {m["id"]: m["name"] for m in frozen["models"]}
log_lock = threading.Lock()


class QuotaUsed(BaseException):
    """Raised instead of sleeping for hours; not an Exception, so the registered retry loop does not catch it."""


class Limits:
    def __init__(self):
        self.lock, self.stop, self.live, self.headers = threading.Lock(), "", 0, {}
        self.refused = collections.Counter()             # which limit refused how often (HTTP 429)
        self.sent = collections.deque(maxlen=10)         # times of the last ten requests (limit: 10 per minute)

    def pause(self, seconds):
        """Wait, unless that would run past the end of this session."""
        if time.time() + seconds > END:
            self.stop = "time limit of this session"
            raise QuotaUsed(self.stop)
        time.sleep(seconds)


STATE: dict[str, Limits] = collections.defaultdict(Limits)


class Requests:
    """Stands in for the `requests` module inside the registered client: same call, plus a log line and the daily stop."""

    def __getattr__(self, name):
        return getattr(requests, name)

    def post(self, url, **k):
        name = json.loads(k["data"])["model"]
        st = STATE[name]
        with st.lock:                                    # one request at a time per model keeps within the per-minute limits
            while True:
                if not st.stop and time.time() > END:
                    st.stop = "time limit of this session"
                if st.stop:
                    raise QuotaUsed(st.stop)
                if int(st.headers.get("x-ratelimit-remaining-tokens", "8000")) < 1500:
                    st.pause(min(60.0, C._parse_duration(st.headers.get("x-ratelimit-reset-tokens", "")) + 0.5))
                if len(st.sent) == 10 and time.time() - st.sent[0] < 60.5:
                    st.pause(60.5 - (time.time() - st.sent[0]))
                st.sent.append(time.time())
                r = requests.post(url, **k)
                st.headers = r.headers
                if r.status_code in (401, 403):
                    st.stop = f"HTTP {r.status_code}: key refused"
                    raise QuotaUsed(st.stop)
                if r.status_code != 429:
                    break
                limit = re.search(r"on ([a-z ]+ \([A-Z]+\)): Limit (\d+)", r.text)          # the message also names the account: not kept
                st.refused[f"{limit[1]}, limit {limit[2]}" if limit else "unnamed limit"] += 1
                wait = C._parse_duration(r.headers.get("retry-after", "")) or 10.0
                if r.headers.get("x-ratelimit-remaining-requests") == "0" or wait > 120:
                    st.stop = "daily limit used"
                    raise QuotaUsed(st.stop)
                st.pause(wait + 0.2)
            if r.ok:
                st.live += 1
                d = r.json()
                line = {"time_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "model": name, "served_model": d.get("model"),
                        "system_fingerprint": d.get("system_fingerprint"), "groq_id": r.headers.get("x-groq-id"), "usage": {
                            u: (d.get("usage") or {}).get(u) for u in ("prompt_tokens", "completion_tokens")},
                        "limit_per_day": r.headers.get("x-ratelimit-limit-requests"), "left_today": r.headers.get("x-ratelimit-remaining-requests"),
                        "tokens_left_this_minute": r.headers.get("x-ratelimit-remaining-tokens"), "seconds": round(r.elapsed.total_seconds(), 2),
                        "body_sha256": C.sha256_text(k["data"]), "answer_sha256": C.sha256_text(d["choices"][0]["message"].get("content") or "")}
                with log_lock, open(a.log, "a", encoding="utf-8") as f:
                    f.write(json.dumps(line) + "\n")
            return r


C.requests = Requests()


registered_jobs = S1.llm_jobs


def fixed_random_order(cfg):
    """The registered questions, all of them, sorted by a salted hash that does not contain the model."""
    def key(j):
        who = j["persona"]["persona_id"] if j["persona"] else None
        return C.sha256_text(f"meaning-translator-hosted-order|{j['word']}|{j['domain']}|{j['context']}|{j['mode']}|{j['repeat']}|{who}")
    return sorted(registered_jobs(cfg), key=key)


S1.llm_jobs = fixed_random_order


class Quiet:
    """The registered functions only need a logger here; nothing is written to a run folder."""
    log = logging.getLogger("collect")


class Counter(C.LLMClient):
    """The registered client, counting distinct requests that already have an answer."""

    def __init__(self, *x, **k):
        super().__init__(*x, **k)
        self.seen: dict[str, set] = collections.defaultdict(set)

    def _log(self, request, seed, resp, task, meta):
        self.seen[task].add(resp.request_sha256)

    def _call(self, model, request, seed, task, meta):
        if a.dry:
            with log_lock, open(a.log, "a", encoding="utf-8") as f:
                f.write(f"{model['id']} {task} {C.sha256_json(request)}\n")
            return '{"value": 50, "action": "answer"}', {}
        return super()._call(model, request, seed, task, meta)


def collect(mid, out):
    cfg = load_config(None, {"study.budget": "full"})
    cfg.raw["models"] = [m for m in cfg.raw["models"] if m["id"] == mid]
    model = cfg.models[0]
    assert model["name"] == frozen_names[mid], "model name differs from the registered one"
    client = Counter(cfg, None, Path(a.cache))
    res = {"study1_questions": len(registered_jobs(cfg)), "gate": None}
    try:
        games = [g for g in build_games(cfg) if g["kind"] != "evidence"]
        rows = [play_game(cfg, client, model, g) for g in games]
        s = summarize(cfg, pd.DataFrame(rows)).iloc[0]
        res["gate"] = f"{int(s['n_correct'])}/{int(s['n_games'])}"          # made-up games: no survey answers involved
        if not a.gate_only:
            S1.run_llm_population(cfg, Quiet, client)
            res["study1_complete"] = True
    except QuotaUsed:
        pass
    except Exception as e:
        res["error"] = f"{type(e).__name__}: {str(e)[:200]}"
    st = STATE[model["name"]]
    res.update(new_today=st.live, stopped=st.stop or "finished", limit_per_day=st.headers.get("x-ratelimit-limit-requests"),
               refused=dict(st.refused),
               answered={t: len(v) for t, v in client.seen.items()})
    out[mid] = res


out: dict[str, dict] = {}
ts = [threading.Thread(target=collect, args=(m, out)) for m in HOSTED]
[t.start() for t in ts]
[t.join() for t in ts]
if not a.dry:
    print(json.dumps({"time_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "code_fingerprint": fp, "models": out}, indent=1))
