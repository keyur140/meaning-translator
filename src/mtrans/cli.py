# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Command line: python -m mtrans <command>

  check     test the setup: data hashes, model server, models pulled
  fetch     download any missing public datasets and print their SHA-256 (no analysis)
  run       run the studies and write a complete, hashed run folder
  verify    re-check every SHA-256 in a run folder
  freeze    print the hashes to paste into the OSF preregistration
  power     trials needed per model for a given effect size
  estimate  how many model calls (and roughly how long) a budget will take
  report    rebuild the report of an existing run (written as report_regenerated.*)
  export    package a finished run as an open-data release folder (for OSF / Zenodo)
  gate      run only the known-answer gate (do the models follow their dictionary and the note?)
  pilot     gate + pilot with the REAL models on SYNTHETIC people (real results stay unseen)
  drift     compare code, config, data, model weights and environment with osf/FREEZE.json
  package   build a deterministic zip of the software and print its SHA-256 (for the preregistration)
  validate-synthetic  exploratory validation in several fake worlds (mock models, synthetic people)
  split     write osf/HUMAN_SPLIT.csv: which real respondents are explore (20%) or confirm (80%); ids only
ledger    write osf/SEEN_REQUESTS.sha256: every model request made before registration (for H4)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import pandas as pd

from .config import PROJECT_ROOT, load_config


def _cfg(args):
    ov = {}
    if getattr(args, "budget", None):
        ov["study.budget"] = args.budget
    if getattr(args, "mock", False):
        ov["use_mock_models"] = True
    ov.update(getattr(args, "overrides", None) or {})  # used by validate-synthetic
    return load_config(getattr(args, "config", None), ov)


# ---------------------------------------------------------------- check
def cmd_check(args) -> int:
    from .llm.client import LLMClient
    from .hashing import sha256_file
    cfg = _cfg(args)
    ok = True
    print(f"Project: {PROJECT_ROOT}")
    print(f"Config SHA-256: {cfg.hash()}  (budget: {cfg.budget_name})")
    print("\nData files:")
    for ds in cfg.raw["data"]["datasets"]:
        for part, f in cfg.registry[ds]["files"].items():
            p = PROJECT_ROOT / f["path"]
            if not p.exists():
                print(f"  [download at run] {ds}/{part}  <- {f['url']}")
                continue
            h = sha256_file(p)
            exp = f.get("expected_sha256")
            status = "OK" if exp == h else ("UNPINNED" if not exp else "MISMATCH")
            ok &= status != "MISMATCH"
            print(f"  [{status}] {ds}/{part} {h}")
    print("\nModels:")
    client = LLMClient(cfg)
    for m in cfg.models:
        info = client.model_digest(m)
        if info.get("warning"):
            print(f"  [WARN] {m['id']:<14} {m['name']:<16} {info['warning']}")
            ok &= m["backend"] != "ollama"
        else:
            print(f"  [OK]   {m['id']:<14} {m['name']:<16} digest {str(info.get('digest'))[:16]}")
    if args.ping:
        print("\nTest call to each model:")
        for m in cfg.models:
            try:
                t0 = time.time()
                r = client.chat(m, [{"role": "user", "content": 'Reply with exactly: {"value": 42}'}],
                                task="ping", meta={})
                print(f"  {m['id']:<14} {time.time() - t0:5.1f}s  {r.text.strip()[:60]!r}")
            except Exception as e:
                ok = False
                print(f"  {m['id']:<14} FAILED: {e}")
    print("\nResult:", "READY" if ok else "NOT READY (see above)")
    return 0 if ok else 1


# ---------------------------------------------------------------- run
def cmd_run(args) -> int:
    from . import data as D
    from .llm.client import LLMClient
    from .report import build_report
    from .runlog import Run

    cfg = _cfg(args)
    if getattr(args, "strict", False):
        problems = strict_problems(cfg)
        if problems:
            print("STRICT MODE: refusing to run. The setup does not match osf/FREEZE.json:\n  - "
                  + "\n  - ".join(problems))
            return 2
        print("STRICT MODE: code, prompts, config, data and model weights match osf/FREEZE.json.")
    if getattr(args, "synthetic_data", False) is False and getattr(args, "strict", False) is False \
            and cfg.budget_name == "full" and not cfg.raw.get("use_mock_models"):
        print("NOTE: a full-budget run on real data without --strict. For the confirmatory run use --strict.")
    studies = {int(s) for s in args.studies.split(",")}
    label = args.label or ""
    if args.mock:
        label = (label + "_mock").strip("_")
    if args.synthetic_data:
        label = (label + "_synthetic").strip("_")
    run = Run(cfg, label=label)
    client = LLMClient(cfg, run)
    status = "completed"
    try:
        run.write_json(run.path("inputs", "model_digests.json"), client.digests_report())
        for d in client.digests_report():
            if d.get("warning"):
                run.deviation("model_identity", f"{d['id']}: {d['warning']}")
        if args.synthetic_data:
            run.log.warning("Using SYNTHETIC human data (testing mode). Results are not about real people.")
            raw = D.synthetic_human(cfg, world=cfg.raw.get("synthetic_world", "gap"))
            run.deviation("synthetic_data", "synthetic human data used (testing mode)", severity="info")
        else:
            files = D.fetch_dataset_files(cfg, run)
            run.write_json(run.path("inputs", "data_files.json"), files)
            raw = D.load_human(cfg, run, files)
            # decision 26: the 80% confirmatory part is locked until the strict (registered) run
            part = "confirm" if getattr(args, "strict", False) else "explore"
            raw = D.apply_split(cfg, run, raw, part)
            if part == "explore" and cfg.raw["data"].get("split", {}).get("enabled"):
                run.deviation("human_split_explore", "real data: only the 20% exploratory part of the "
                              "respondents was loaded (decision 26); results are exploratory", severity="info")
        kept, excluded = D.apply_exclusions(cfg, raw)
        raw.to_csv(run.path("inputs", "human_data_raw.csv"), index=False, lineterminator="\n")
        kept.to_csv(run.path("inputs", "human_data_used.csv"), index=False, lineterminator="\n")
        excluded.to_csv(run.path("inputs", "human_data_excluded.csv"), index=False, lineterminator="\n")
        run.notes["human_rows_raw"] = len(raw)
        run.notes["human_rows_used"] = len(kept)
        run.notes["human_respondents_used"] = int(kept["respondent_id"].nunique())
        run.notes["exclusions"] = excluded["reason"].value_counts().to_dict() if len(excluded) else {}
        run.log.info("Human data: %d rows (%d respondents) after exclusions; excluded %d rows",
                     len(kept), kept["respondent_id"].nunique(), len(excluded))

        run.notes["strict_mode"] = bool(getattr(args, "strict", False))
        from . import selfcheck as SC
        checks: list = []
        leak_summary: dict = {"n_leaks": 0, "listener_prompts_scanned": 0, "types": []}
        gate_res = None
        if cfg.raw.get("gate", {}).get("enabled", True) and not getattr(args, "skip_gate", False):
            from .gate import run_gate
            gate_res = run_gate(cfg, run, client)
            run.notes["gate_passed"] = gate_res["passed"]
            run.notes["gate_evidence_failed"] = gate_res["evidence_failed"]
        elif getattr(args, "skip_gate", False):
            run.deviation("gate_skipped", "known-answer gate skipped by --skip-gate (not allowed with --strict)")
        s2_res = None
        if 1 in studies:
            from .study1 import run_study1
            r1 = run_study1(cfg, run, client, kept, raw)
            if "parse_failure_rate" in r1:
                run.notes["s1_parse_failure_rate"] = r1["parse_failure_rate"]
            checks += SC.recompute_s1(cfg, r1["primary"]["words"], kept)
        if 2 in studies or 3 in studies:
            from .study2 import run_study2
            s2_res = run_study2(cfg, run, client, kept, gate_res["evidence_failed"] if gate_res else None)
            checks += SC.recompute_s2(s2_res["scored"], s2_res["summary"])
            run.notes["s2_history_sources"] = s2_res["history_sources"]
            run.notes["s2_llm_missing_rate"] = s2_res["llm_missing_rate"]
        if 3 in studies:
            from .study2 import predicted_lexicons
            from .study3 import run_study3
            sources = cfg.raw["study3"]["predicted_sources"]
            pred = {arm: predicted_lexicons(cfg, s2_res["profiles"], s2_res["scored"], src, kept)
                    for arm, src in sources.items() if arm in cfg.raw["study3"]["arms"]}
            for arm, src in sources.items():
                if src.startswith("llm:") and f"{src}:history" not in set(s2_res["scored"]["predictor"]):
                    run.deviation("mediator_source_missing",
                                  f"{arm}: {src} has no Study 2 predictions; fell back to person_offset")
            run.write_json(run.path("results", "s3_predicted_lexicons.json"), pred)
            r3 = run_study3(cfg, run, client, kept, s2_res["profiles"], pred,
                            gate_res["passed"] if gate_res else None)
            checks += r3["selfchecks"]
            leak_summary = r3["leak_summary"]
            run.notes["h3_verdict"] = r3["status"]["verdict"]
        sc = SC.write_selfcheck(run, checks, leak_summary)
        run.notes["selfcheck_all_ok"] = sc["all_ok"]
    except KeyboardInterrupt:
        status = "interrupted"
        run.deviation("interrupted", "run stopped by user; rerun the same command to resume from cache", "error")
    except Exception as e:
        status = "failed"
        run.deviation("exception", f"{type(e).__name__}: {e}", "error")
        (run.path("logs", "traceback.txt")).write_text(traceback.format_exc(), encoding="utf-8")
        run.log.error("Run failed: %s (traceback in logs/traceback.txt)", e)
    run.notes["llm_calls"] = client.n_calls
    run.notes["llm_cached"] = client.n_cached
    run.notes["studies"] = sorted(studies)
    run.notes["mock_models"] = bool(cfg.raw.get("use_mock_models"))
    run.notes["synthetic_human_data"] = bool(args.synthetic_data)
    try:
        flags = {"mock": bool(cfg.raw.get("use_mock_models")), "synthetic": bool(args.synthetic_data)}
        prelim = {"analysis_fingerprint": run.fingerprint["analysis_fingerprint"], "notes": run.notes}
        build_report(cfg, run.dir, flags, summary=prelim, deviations=run.deviations)
    except Exception as e:
        run.deviation("report_failed", f"{type(e).__name__}: {e}", "error")
        (run.path("logs", "report_traceback.txt")).write_text(traceback.format_exc(), encoding="utf-8")
    summary = run.finalize(status)
    print(f"\nRun folder: {run.dir}\nStatus: {status}\nReport: {run.dir / 'report.html'}\n"
          f"Run hash: {summary.get('run_hash')}")
    return 0 if status == "completed" else 1


# ---------------------------------------------------------------- verify / freeze / power / report
def _run_dir(arg: str) -> Path:
    p = Path(arg)
    if not p.exists():
        p = PROJECT_ROOT / "runs" / arg
    return p


def cmd_verify(args) -> int:
    from .runlog import verify_run
    ok, problems = verify_run(_run_dir(args.run))
    print("VERIFIED: every file matches its SHA-256" if ok else "FAILED:\n  " + "\n  ".join(problems))
    return 0 if ok else 1


def cmd_freeze(args) -> int:
    from .runlog import code_fingerprint
    from .hashing import sha256_file
    cfg = _cfg(args)
    fp = code_fingerprint(PROJECT_ROOT)
    data = {}
    for ds in cfg.raw["data"]["datasets"]:
        for part, f in cfg.registry[ds]["files"].items():
            p = PROJECT_ROOT / f["path"]
            data[f"{ds}/{part}"] = {"expected_sha256": f.get("expected_sha256"),
                                    "observed_sha256": sha256_file(p) if p.exists() else None}
    from . import __version__
    from .llm.client import LLMClient
    from .runlog import environment_info
    digests = LLMClient(cfg).digests_report()
    env = environment_info(PROJECT_ROOT)
    out = {"mtrans_version": __version__, "analysis_fingerprint": fp["analysis_fingerprint"],
           "component_roots": fp["roots"], "config_sha256": cfg.hash(), "budget": cfg.budget_name,
           "master_seed": cfg.seed, "models": cfg.raw["models"], "model_digests": digests, "data": data,
           "environment": {"python": env["python"], "packages": env["packages"], "platform": env["platform"]},
           "files": fp["parts"]}
    from . import h4 as H4
    from .hashing import sha256_file as _sha
    # the ledger only grows: add every request in this machine's cache and runs/ before hashing it
    import argparse as _ap
    cmd_ledger(_ap.Namespace(paths=[]))
    lp = _freeze_path().parent / H4.LEDGER_NAME
    out["seen_ledger"] = {"path": "osf/" + H4.LEDGER_NAME, "sha256": _sha(lp) if lp.exists() else None,
                          "n_requests": len(H4.load_ledger(PROJECT_ROOT, lp) or [])}
    sp_path = _freeze_path().parent / "HUMAN_SPLIT.csv"
    if cfg.raw["data"].get("split", {}).get("enabled"):
        out["human_split"] = {"path": "osf/HUMAN_SPLIT.csv", "file_sha256": _sha(sp_path) if sp_path.exists() else None,
                              "explore_share": cfg.raw["data"]["split"]["explore_share"],
                              "salt": cfg.raw["data"]["split"]["salt"]}
    path = _freeze_path()
    path.write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Analysis fingerprint (paste into OSF): {fp['analysis_fingerprint']}")
    print(f"Config SHA-256 (budget={cfg.budget_name}): {cfg.hash()}")
    for k, v in data.items():
        print(f"Data {k}: {v['observed_sha256'] or 'not downloaded yet'}"
              + ("" if v["expected_sha256"] else "   <- pin this in data/registry.yaml"))
    for d in digests:
        print(f"Model {d['id']}: {d.get('digest') or 'NO DIGEST: ' + str(d.get('warning'))}")
    print(f"Seen ledger (H4): {out['seen_ledger']['sha256'] or 'MISSING: run `python -m mtrans ledger` first'}"
          f" ({out['seen_ledger']['n_requests']} requests)")
    if "human_split" in out:
        print(f"Human split file (decision 26): {out['human_split']['file_sha256'] or 'MISSING: run `python -m mtrans split` first'}")
    print(f"Full list written to {path}")
    if cfg.budget_name != "full":
        print("NOTE: freeze with --budget full for the confirmatory registration.")
    return 0


class _QuietRun:
    """Minimal stand-in for Run when only file paths and respondent ids are needed."""
    def __init__(self):
        import logging
        self.log = logging.getLogger("mtrans.split")
        self.notes: dict = {}
        self.deviations: list = []

    def deviation(self, kind, text, severity="warning"):
        self.deviations.append({"kind": kind, "text": text, "severity": severity})


def cmd_split(args) -> int:
    """Write osf/HUMAN_SPLIT.csv: respondent id -> explore|confirm (no answers), and print its hash."""
    from . import data as D
    cfg = _cfg(args)
    qr = _QuietRun()
    files = D.fetch_dataset_files(cfg, qr)
    ids = D.load_human(cfg, qr, files)["respondent_id"]   # answers are read into memory but never shown
    t = D.split_table(cfg, ids)
    out = _freeze_path().parent / "HUMAN_SPLIT.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(out, index=False, lineterminator="\n")
    n = t.assign(ds=t["respondent_id"].str.split(":").str[0]).groupby(["ds", "part"]).size()
    print(f"Split file: {out}")
    print(n.to_string())
    print(f"Split SHA-256 (paste into OSF): {D.split_hash(t)}")
    return 0


def cmd_ledger(args) -> int:
    """v0.3.0 (decision 23): record every model request made before registration, so H4 can be
    tested only on answers nobody has seen. Reads cache folders and llm/calls.jsonl files."""
    import os
    from . import h4 as H4
    paths = [Path(p) for p in (args.paths or [])]
    default_cache = Path(os.environ.get("MTRANS_CACHE_DIR", PROJECT_ROOT / "cache" / "llm"))
    for p in [default_cache, PROJECT_ROOT / "runs"]:
        if p.exists() and p not in paths:
            paths.append(p)
    seen = H4.collect_seen(paths)
    lp = _freeze_path().parent / H4.LEDGER_NAME           # osf/SEEN_REQUESTS.sha256, next to FREEZE.json
    old = H4.load_ledger(PROJECT_ROOT, lp) or set()
    info = H4.write_ledger(PROJECT_ROOT, seen | old, lp)   # a ledger only ever grows
    print("Read: " + ", ".join(str(p) for p in paths))
    print(f"Seen ledger: {info['n_requests']} requests ({len(old)} before) -> {info['path']}")
    print(f"Ledger SHA-256 (also written into FREEZE.json): {info['sha256']}")
    return 0


def cmd_fetch(args) -> int:
    """Download missing datasets without analysing them, so their hashes can be pinned."""
    import requests
    from .hashing import sha256_file
    cfg = _cfg(args)
    for ds in cfg.raw["data"]["datasets"]:
        for part, f in cfg.registry[ds]["files"].items():
            p = PROJECT_ROOT / f["path"]
            if not p.exists():
                print(f"Downloading {ds}/{part} from {f['url']} ...")
                try:
                    r = requests.get(f["url"], timeout=60)
                    r.raise_for_status()
                except Exception as e:
                    print(f"  FAILED: {e}\n  Download it in a browser from {cfg.registry[ds]['source_url']} "
                          f"and save it as {p}")
                    continue
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(r.content)
            h = sha256_file(p)
            # check that the expected word columns are present (format check only: no values are analysed)
            from .data import _norm
            cols = {_norm(c) for c in pd.read_csv(p, nrows=0).columns}
            want = {_norm(w.columns[ds]) for w in cfg.words if ds in w.columns and w.domain == part}
            missing = sorted(want - cols)
            print(f"  {ds}/{part}: {len(want) - len(missing)}/{len(want)} expected word columns found"
                  + (f"; MISSING {missing} -> edit the column names in config/lexicon.yaml" if missing else ""))
            exp = f.get("expected_sha256")
            note = "matches pinned hash" if exp == h else ("NOT PINNED: copy this hash into data/registry.yaml"
                                                           if not exp else "MISMATCH with pinned hash!")
            print(f"  {ds}/{part}: {h}  ({note})")
    print("Nothing was analysed. Pin hashes before the confirmatory run.")
    return 0


def cmd_estimate(args) -> int:
    from .study1 import llm_jobs
    cfg = _cfg(args)
    b = cfg.budget
    n_models = len(cfg.models)
    s1 = len(llm_jobs(cfg)) if cfg.raw["study1"]["llm_population"]["enabled"] else 0
    n_prof = {"probability": 165, "quantity": 46} if b["s2_profiles"] == "all" else \
        {"probability": int(b["s2_profiles"]), "quantity": int(b["s2_profiles"])}
    k = cfg.raw["study2"]["observed_words_per_profile"]
    s2_hist = sum(n_prof[d] * k[d] for d in n_prof) if cfg.raw["study2"]["history_style"] == "llm" else 0
    conds = 1 + int(bool(cfg.raw["study2"].get("include_no_history_control"))) \
        + int(bool(cfg.raw["study2"].get("include_shuffled_history_control")))  # v0.2.0: counts all 3 conditions
    s2_pred = sum(n_prof.values()) * len(cfg.raw["study2"]["predictor_models"]) * conds
    arms = len(cfg.raw["study3"]["arms"])
    per_conv_lo, per_conv_hi = 3, 3 + 2 * ((int(cfg.raw["study3"]["max_turns"]) - 1) // 2)
    s3_lo = int(b["s3_trials"]) * arms * n_models * per_conv_lo
    s3_hi = int(b["s3_trials"]) * arms * n_models * per_conv_hi
    pl = int(b["s3_planning_trials"]) * (arms - 1) * n_models * 2 if cfg.raw["study3"].get("planning_task") else 0
    g = cfg.raw.get("gate", {})
    gate = (sum(g.get("games", {}).values()) * n_models + int(g.get("evidence_games", 0))
            * len(cfg.raw["study2"]["predictor_models"])) if g.get("enabled", True) else 0
    total_lo = gate + s1 + s2_hist + s2_pred + s3_lo + pl
    total_hi = gate + s1 + s2_hist + s2_pred + s3_hi + pl
    print(f"Budget: {cfg.budget_name}   models: {n_models}")
    print(f"  Known-answer gate:      {gate:>8,} calls")
    print(f"  Study 1 LLM survey:     {s1:>8,} calls")
    print(f"  Study 2 histories:      {s2_hist:>8,} calls  (approx.; 'all' profiles assumed ~211)")
    print(f"  Study 2 predictions:    {s2_pred:>8,} calls")
    print(f"  Study 3 conversations:  {s3_lo:>8,} - {s3_hi:,} calls")
    print(f"  Study 3 planning:       {pl:>8,} calls")
    print(f"  TOTAL:                  {total_lo:>8,} - {total_hi:,} calls")
    for label, sec in [("fast GPU (~0.7 s/call)", 0.7), ("laptop GPU / Apple M-series (~2 s/call)", 2.0),
                       ("CPU only (~8 s/call)", 8.0)]:
        lo = total_lo * sec / max(1, cfg.raw["generation"].get("concurrency", 1)) / 3600
        hi = total_hi * sec / max(1, cfg.raw["generation"].get("concurrency", 1)) / 3600
        print(f"  ~{lo:,.1f}-{hi:,.1f} h on {label}, concurrency {cfg.raw['generation'].get('concurrency', 1)}")
    print("Interrupted runs resume from the cache: rerun the same command.")
    return 0


def cmd_power(args) -> int:
    from .study3 import power_table
    pd.set_option("display.width", 120)
    print(power_table(alpha=args.alpha).to_string(index=False))
    return 0


def cmd_report(args) -> int:
    from .report import build_report
    run_dir = _run_dir(args.run)
    cfg = _cfg(args)
    summ = json.loads((run_dir / "run_summary.json").read_text())
    md, h = build_report(cfg, run_dir, {"mock": summ["notes"].get("mock_models"),
                                        "synthetic": summ["notes"].get("synthetic_human_data")},
                         suffix="_regenerated")
    print(f"Wrote {md} and {h} (the original report and manifest are untouched)")
    return 0


def cmd_export(args) -> int:
    import shutil
    from .hashing import hash_tree, merkle_root, write_sha256sums
    from .runlog import verify_run
    run_dir = _run_dir(args.run)
    ok, problems = verify_run(run_dir)
    if not ok:
        print("Refusing to export: the run folder fails verification:\n  " + "\n  ".join(problems))
        return 1
    cfg = _cfg(args)
    out = PROJECT_ROOT / "release" / run_dir.name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    no_redistribute = {ds for ds, spec in cfg.registry.items() if not spec.get("bundled")}
    for sub in ("results", "figures", "inputs", "logs", "llm"):
        if (run_dir / sub).exists():
            shutil.copytree(run_dir / sub, out / sub)
    for f in ("report.html", "report.md", "run_summary.json", "deviations.json", "MANIFEST.sha256", "RUN_HASH.txt"):
        if (run_dir / f).exists():
            shutil.copy2(run_dir / f, out / f)
    # Raw rows from datasets whose licence does not allow redistribution are removed;
    # aggregate results (per-word statistics) are kept.
    removed = []
    for f in ("human_data_raw.csv", "human_data_used.csv", "human_data_excluded.csv"):
        p = out / "inputs" / f
        if p.exists():
            df = pd.read_csv(p)
            keep = ~df["dataset"].isin(no_redistribute) if "dataset" in df else slice(None)
            df[keep].to_csv(p, index=False, lineterminator="\n")
            removed.append(f)
    s2 = out / "results" / "s2_profiles_and_histories.json"
    notes = [f"Source run: {run_dir.name} (original RUN_HASH: "
             f"{(run_dir / 'RUN_HASH.txt').read_text().split()[0]}).",
             f"Raw rows from {sorted(no_redistribute)} were removed from inputs/ ({', '.join(removed)}) because the "
             f"source does not grant redistribution; obtain them from the source URL in data/registry.yaml. "
             f"Per-person values for those datasets may still appear inside study result files "
             f"(s2_*, s3_*); remove those files too if your repository requires it."]
    if s2.exists():
        pass
    from .authorship import author_lines
    card = ["# Data card", "", *[f"{l}  " for l in author_lines()], "",
            f"**Release of run:** {run_dir.name}", "",
            "**What this is:** outputs of the Meaning Translator pipeline: per-word statistics from public human "
            "rating datasets, open-LLM survey answers, Study 2 predictions and Study 3 simulated conversations.",
            "", "**Human data sources:** pre-existing, public, anonymous surveys (see data/registry.yaml in the "
            "software). No human participants were recruited.",
            "", "**LLM data:** generated locally with open-weight models; exact weights in inputs/model_digests.json; "
            "every prompt and response in llm/calls.jsonl.",
            "", "**Licence:** derived data CC BY 4.0 unless a source licence says otherwise; Zonination data MIT; "
            "Illinois raw rows not redistributed.", "",
            "**Integrity:** RELEASE_MANIFEST.sha256 lists the SHA-256 of every file in this release."]
    (out / "DATA_CARD.md").write_text("\n".join(card) + "\n", encoding="utf-8")
    (out / "RELEASE_NOTES.md").write_text("# Open-data release\n\n" + "\n\n".join(notes) +
                                         "\n\nThe original MANIFEST.sha256 refers to the unmodified run; "
                                         "RELEASE_MANIFEST.sha256 lists this release.\n", encoding="utf-8")
    files = hash_tree(out, ["**/*"], exclude=["RELEASE_MANIFEST.sha256"])
    write_sha256sums(files, out / "RELEASE_MANIFEST.sha256")
    print(f"Release written to {out}\nRelease hash: {merkle_root(files)}")
    return 0


# ---------------------------------------------------------------- strict mode / drift (v0.2.0)
def _freeze_path() -> Path:
    return PROJECT_ROOT / "osf" / "FREEZE.json"


def drift_report(cfg) -> list[dict]:
    """Every item frozen in osf/FREEZE.json vs the current setup."""
    from .hashing import sha256_file
    from .llm.client import LLMClient
    from .runlog import code_fingerprint, environment_info
    fz = json.loads(_freeze_path().read_text(encoding="utf-8"))
    fp = code_fingerprint(PROJECT_ROOT)
    rows = [{"item": "analysis fingerprint (code + prompts + config + data registry)",
             "frozen": fz.get("analysis_fingerprint"), "now": fp["analysis_fingerprint"]}]
    for k, v in fp["roots"].items():
        rows.append({"item": f"  component: {k}", "frozen": fz.get("component_roots", {}).get(k), "now": v})
    rows.append({"item": f"config SHA-256 (budget {cfg.budget_name})", "frozen": fz.get("config_sha256"),
                 "now": cfg.hash()})
    for key, d in fz.get("data", {}).items():
        ds, part = key.split("/", 1)
        f = cfg.registry.get(ds, {}).get("files", {}).get(part, {})
        pth = PROJECT_ROOT / f.get("path", "missing")
        rows.append({"item": f"data {key}", "frozen": d.get("observed_sha256") or d.get("expected_sha256"),
                     "now": sha256_file(pth) if pth.exists() else None})
    client = LLMClient(cfg)
    frozen_dig = {d["id"]: d.get("digest") for d in fz.get("model_digests", [])}
    frozen_names = {m["id"]: m.get("name") for m in fz.get("models", [])}
    for m in cfg.models:
        if m["backend"] not in ("ollama", "mock"):
            # decision 28: hosted weights cannot be pinned; the registered model name is what is checked
            rows.append({"item": f"model name {m['id']} (hosted; weights not pinnable)",
                         "frozen": frozen_names.get(m["id"]), "now": m["name"]})
            continue
        rows.append({"item": f"model weights {m['id']} ({m['name']})", "frozen": frozen_dig.get(m["id"]),
                     "now": client.model_digest(m).get("digest")})
    env = environment_info(PROJECT_ROOT)
    for pkg, ver in (fz.get("environment", {}).get("packages") or {}).items():
        rows.append({"item": f"package {pkg}", "frozen": ver, "now": env["packages"].get(pkg), "soft": True})
    if fz.get("environment"):
        rows.append({"item": "python", "frozen": fz["environment"].get("python", "").split()[0],
                     "now": env["python"].split()[0], "soft": True})
    for r in rows:
        r["status"] = "OK" if r["frozen"] == r["now"] and r["frozen"] is not None else \
            ("NOT FROZEN" if r["frozen"] is None else ("DIFFERS (warning)" if r.get("soft") else "CHANGED"))
    return rows


def strict_problems(cfg) -> list[str]:
    st = cfg.raw.get("strict", {})
    problems = []
    if not _freeze_path().exists():
        return ["osf/FREEZE.json does not exist: run `python -m mtrans freeze --budget full` and register it"]
    if cfg.raw.get("use_mock_models"):
        problems.append("mock models are switched on")
    if st.get("require_budget") and cfg.budget_name != st["require_budget"]:
        problems.append(f"budget is {cfg.budget_name!r}, the registration requires {st['require_budget']!r}")
    if not cfg.raw.get("gate", {}).get("enabled", True):
        problems.append("the known-answer gate is switched off")
    if st.get("require_pinned_data"):
        for ds in cfg.raw["data"]["datasets"]:
            for part, f in cfg.registry[ds]["files"].items():
                if not f.get("expected_sha256"):
                    problems.append(f"data {ds}/{part} has no pinned SHA-256 in data/registry.yaml")
    if cfg.raw["study1"].get("h4", {}).get("enabled", False):
        from . import h4 as H4
        from .hashing import sha256_file as _sha
        lp = _freeze_path().parent / H4.LEDGER_NAME
        frozen = json.loads(_freeze_path().read_text(encoding="utf-8")).get("seen_ledger", {}).get("sha256")
        if not lp.exists():
            problems.append("osf/SEEN_REQUESTS.sha256 (H4 seen ledger) does not exist")
        elif frozen != _sha(lp):
            problems.append("osf/SEEN_REQUESTS.sha256 differs from the ledger hash in FREEZE.json")
    if cfg.raw["data"].get("split", {}).get("enabled"):
        from .hashing import sha256_file as _sha2
        spf = _freeze_path().parent / "HUMAN_SPLIT.csv"
        frozen_sp = json.loads(_freeze_path().read_text(encoding="utf-8")).get("human_split", {}).get("file_sha256")
        if not spf.exists():
            problems.append("osf/HUMAN_SPLIT.csv (20/80 split, decision 26) does not exist")
        elif frozen_sp != _sha2(spf):
            problems.append("osf/HUMAN_SPLIT.csv differs from the split hash in FREEZE.json")
    for r in drift_report(cfg):
        if r["status"] in ("CHANGED", "NOT FROZEN") and not r.get("soft"):
            if r["item"].startswith("model weights") and not st.get("require_model_digests", True):
                continue
            problems.append(f"{r['item'].strip()}: frozen {str(r['frozen'])[:16]}..., now {str(r['now'])[:16]}...")
    return problems


def cmd_drift(args) -> int:
    cfg = _cfg(args)
    if not _freeze_path().exists():
        print("No osf/FREEZE.json yet. Run: python -m mtrans freeze --budget full")
        return 1
    rows = drift_report(cfg)
    w = max(len(r["item"]) for r in rows)
    for r in rows:
        print(f"  [{r['status']:<17}] {r['item']:<{w}}  frozen {str(r['frozen'])[:16]:<16}  now {str(r['now'])[:16]}")
    hard = [r for r in rows if r["status"] in ("CHANGED", "NOT FROZEN") and not r.get("soft")]
    print("\nNO DRIFT: the setup matches the registration." if not hard else
          f"\nDRIFT: {len(hard)} item(s) differ from the registration (see above).")
    return 0 if not hard else 1


# ---------------------------------------------------------------- deterministic package (v0.2.0)
PACKAGE_EXCLUDE_DIRS = {"runs", "cache", "release", "dist", "__pycache__", ".pytest_cache", ".git", ".venv",
                        "venv", ".mypy_cache", ".ruff_cache", "build"}
PACKAGE_EXCLUDE_FILES = {".env", ".DS_Store"}


def _not_redistributable(root: Path) -> set[str]:
    """Data files whose licence does not allow sharing (registry `bundled: false`). They are downloaded at run
    time and must never go into the package, even after `mtrans fetch` has saved them (v0.2.3 fix)."""
    import yaml
    reg_path = root / "data" / "registry.yaml"
    if not reg_path.exists():
        return set()
    reg = yaml.safe_load(reg_path.read_text(encoding="utf-8")) or {}
    return {f["path"] for spec in reg.values() if isinstance(spec, dict) and not spec.get("bundled", True)
            for f in (spec.get("files") or {}).values() if isinstance(f, dict) and f.get("path")}


def package_files(root: Path) -> list[Path]:
    out = []
    skip = _not_redistributable(root)
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in PACKAGE_EXCLUDE_DIRS for part in rel.parts) or p.is_dir() or rel.as_posix() in skip:
            continue
        if p.name in PACKAGE_EXCLUDE_FILES or p.suffix in (".pyc", ".pyo") or ".egg-info" in str(rel):
            continue
        out.append(p)
    return out


def build_package(root: Path, out_zip: Path, prefix: str) -> dict:
    """Zip with sorted entries, fixed timestamps (1980-01-01) and fixed permissions,
    so the same files always give the same bytes and the same SHA-256."""
    import zipfile
    from .hashing import merkle_root, sha256_file
    files = package_files(root)
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    tree = {}
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            rel = p.relative_to(root).as_posix()
            zi = zipfile.ZipInfo(f"{prefix}/{rel}", date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = ((0o755 if p.suffix in (".sh",) else 0o644) | 0o100000) << 16
            zi.create_system = 3
            z.writestr(zi, p.read_bytes(), compresslevel=9)
            tree[rel] = sha256_file(p)
    return {"zip": str(out_zip), "zip_sha256": sha256_file(out_zip), "n_files": len(files),
            "content_hash": merkle_root(tree)}


def cmd_package(args) -> int:
    from . import __version__
    out = Path(args.out) if args.out else PROJECT_ROOT / "dist" / f"meaning-translator-v{__version__}.zip"
    info = build_package(PROJECT_ROOT, out, f"meaning-translator-v{__version__}")
    Path(str(out) + ".sha256").write_text(f"{info['zip_sha256']}  {out.name}\n", encoding="utf-8")
    print(f"Package: {info['zip']} ({info['n_files']} files)")
    print(f"Zip SHA-256 (paste into OSF):   {info['zip_sha256']}")
    print(f"Content hash (Merkle root of every file; independent of zip tool): {info['content_hash']}")
    return 0


# ---------------------------------------------------------------- gate / pilot / validation (v0.2.0)
def cmd_gate(args) -> int:
    from .gate import run_gate
    from .llm.client import LLMClient
    from .runlog import Run
    cfg = _cfg(args)
    run = Run(cfg, label=("gate_mock" if args.mock else "gate"))
    client = LLMClient(cfg, run)
    run.write_json(run.path("inputs", "model_digests.json"), client.digests_report())
    status = "completed"
    try:
        res = run_gate(cfg, run, client)
        run.notes["gate_passed"] = res["passed"]
        print(res["summary"].to_string(index=False))
    except Exception as e:
        status = "failed"
        run.deviation("exception", f"{type(e).__name__}: {e}", "error")
        (run.path("logs", "traceback.txt")).write_text(traceback.format_exc(), encoding="utf-8")
    summary = run.finalize(status)
    print(f"\nRun folder: {run.dir}\nRun hash: {summary.get('run_hash')}")
    return 0 if status == "completed" else 1


def cmd_pilot(args) -> int:
    """The researcher's decision (2026-11-05): gate + a pilot with the REAL models on
    SYNTHETIC people before freezing. Real human data are never loaded."""
    args.synthetic_data = True
    args.budget = args.budget or "pilot"
    args.label = (args.label or "") + "_pilot_realmodels"
    args.strict = False
    args.skip_gate = False
    if not hasattr(args, "studies"):
        args.studies = "1,2,3"
    return cmd_run(args)


def cmd_validate(args) -> int:
    from .validate import run_validation
    return run_validation(args)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="mtrans", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "run", "freeze", "report", "estimate", "export", "fetch", "gate", "pilot", "drift"):
        sp = sub.add_parser(name)
        sp.add_argument("--config", help="path to an alternative study.yaml")
        sp.add_argument("--budget", choices=["pilot", "standard", "full"])
        sp.add_argument("--mock", action="store_true", help="use the offline mock model (pipeline test only)")
        if name == "check":
            sp.add_argument("--ping", action="store_true", help="send one test request to each model")
        if name in ("run", "pilot"):
            sp.add_argument("--studies", default="1,2,3", help="comma list, e.g. 1 or 1,2,3")
            sp.add_argument("--label", default="")
        if name == "run":
            sp.add_argument("--synthetic-data", action="store_true",
                            help="use synthetic human data (develop/test without seeing real results)")
            sp.add_argument("--strict", action="store_true",
                            help="confirmatory mode: refuse to run unless everything matches osf/FREEZE.json")
            sp.add_argument("--skip-gate", action="store_true", help="skip the known-answer gate (testing only)")
        if name in ("report", "export"):
            sp.add_argument("run")
    spl = sub.add_parser("split")
    spl.add_argument("--config", help="path to an alternative study.yaml")
    spl.add_argument("--budget", choices=["pilot", "standard", "full"])
    spl.add_argument("--mock", action="store_true")
    v = sub.add_parser("verify")
    v.add_argument("run")
    pw = sub.add_parser("power")
    pw.add_argument("--alpha", type=float, default=0.05)
    pk = sub.add_parser("package")
    pk.add_argument("--out", help="output zip path (default dist/meaning-translator-v<version>.zip)")
    lg = sub.add_parser("ledger")
    lg.add_argument("paths", nargs="*", help="extra cache folders, run folders or calls.jsonl files to include")
    vs = sub.add_parser("validate-synthetic")
    vs.add_argument("--quick", action="store_true", help="smaller simulation (for tests)")
    vs.add_argument("--out", help="output folder (default validation/<timestamp>)")
    args = ap.parse_args(argv)
    return {"check": cmd_check, "run": cmd_run, "verify": cmd_verify, "freeze": cmd_freeze,
            "power": cmd_power, "report": cmd_report, "estimate": cmd_estimate, "fetch": cmd_fetch,
            "export": cmd_export, "gate": cmd_gate, "pilot": cmd_pilot, "drift": cmd_drift,
            "package": cmd_package, "validate-synthetic": cmd_validate, "ledger": cmd_ledger, "split": cmd_split}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
