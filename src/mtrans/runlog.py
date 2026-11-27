# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Run directories: every run saves its config, seeds, environment, input hashes,
raw LLM calls, logs, results, report and a SHA-256 manifest of everything."""
from __future__ import annotations

import datetime as _dt
import json
import logging
import os
import platform
import subprocess
import sys
import uuid
from importlib import metadata
from pathlib import Path
from typing import Any

import yaml

from . import __version__
from .config import Config
from .hashing import hash_tree, merkle_root, read_sha256sums, sha256_file, sha256_json, write_sha256sums

KEY_PACKAGES = ["numpy", "pandas", "scipy", "matplotlib", "PyYAML", "requests"]
MANIFEST = "MANIFEST.sha256"


def utcnow() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def code_fingerprint(root: Path) -> dict[str, Any]:
    """Hashes of everything that defines the analysis: code, prompts, config, data registry."""
    parts = {
        "src": hash_tree(root / "src", ["**/*.py"], exclude=["__pycache__"]),
        "prompts": hash_tree(root / "prompts", ["**/*.txt"]),
        "config": hash_tree(root / "config", ["*.yaml"]),
        "data_registry": {"registry.yaml": sha256_file(root / "data" / "registry.yaml")},
    }
    return {"parts": parts, "roots": {k: merkle_root(v) for k, v in parts.items()},
            "analysis_fingerprint": merkle_root({k: merkle_root(v) for k, v in parts.items()})}


def environment_info(root: Path) -> dict[str, Any]:
    pkgs = {}
    for p in KEY_PACKAGES:
        try:
            pkgs[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pkgs[p] = None
    git = None
    try:
        git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True,
                             timeout=5).stdout.strip() or None
    except Exception:
        pass
    return {
        "mtrans_version": __version__,
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "packages": pkgs,
        "git_commit": git,
        "hostname_hash": sha256_json(platform.node())[:12],  # identifies the machine without exposing its name
    }


class Run:
    def __init__(self, cfg: Config, label: str = "", runs_dir: Path | None = None, run_dir: Path | None = None):
        self.cfg = cfg
        self.started = utcnow()
        if run_dir is None:
            runs_dir = runs_dir or Path(os.environ.get("MTRANS_RUNS_DIR", cfg.root / "runs"))
            stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            name = f"{stamp}_{cfg.budget_name}_{cfg.hash()[:8]}"
            if label:
                name += f"_{label}"
            run_dir = runs_dir / name
        self.dir = Path(run_dir)
        self.resumed = self.dir.exists()
        for sub in ["logs", "results", "figures", "llm", "inputs"]:
            (self.dir / sub).mkdir(parents=True, exist_ok=True)
        self.run_id = self.dir.name
        self.deviations: list[dict[str, Any]] = []
        self.notes: dict[str, Any] = {}
        self._setup_logging()
        self._write_inputs()

    # ------------------------------------------------------------------
    def _setup_logging(self) -> None:
        self.log = logging.getLogger(f"mtrans.{self.run_id}")
        self.log.setLevel(logging.INFO)
        self.log.handlers.clear()
        fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%Y-%m-%dT%H:%M:%S")
        fh = logging.FileHandler(self.dir / "logs" / "run.log", encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        self.log.addHandler(fh)
        self.log.addHandler(sh)
        self.log.propagate = False

    def _write_inputs(self) -> None:
        inp = self.dir / "inputs"
        (inp / "config.resolved.yaml").write_text(
            yaml.safe_dump(self.cfg.resolved(), sort_keys=True, allow_unicode=True), encoding="utf-8")
        fp = code_fingerprint(self.cfg.root)
        self.write_json(inp / "code_fingerprint.json", fp)
        self.write_json(inp / "environment.json", environment_info(self.cfg.root))
        from .authorship import AUTHOR
        self.write_json(inp / "AUTHORSHIP.json", {**AUTHOR, "role": "Sole author; all scientific decisions",
                                                  "software_assistance": "AI coding assistant (Claude); see "
                                                                         "docs/DESIGN_DECISIONS.md"})
        self.write_json(inp / "seeds.json", {"master_seed": self.cfg.seed,
                                             "derivation": "numpy SeedSequence(master_seed).spawn per component; "
                                                           "LLM seed = int(sha256(request)[:8],16) % 2**31"})
        self.fingerprint = fp
        self.log.info("Run %s %s (config %s, analysis fingerprint %s)", self.run_id,
                      "resumed" if self.resumed else "started", self.cfg.hash()[:12],
                      fp["analysis_fingerprint"][:12])

    # ------------------------------------------------------------------
    def path(self, *parts: str) -> Path:
        p = self.dir.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    @staticmethod
    def write_json(path: Path, obj: Any) -> None:
        from .hashing import _normalise
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_normalise(obj), indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")

    def save_df(self, df, name: str) -> Path:
        p = self.path("results", f"{name}.csv")
        df.to_csv(p, index=False, lineterminator="\n")
        return p

    def deviation(self, what: str, detail: str, severity: str = "warning") -> None:
        d = {"time": utcnow(), "what": what, "detail": detail, "severity": severity}
        self.deviations.append(d)
        self.log.warning("DEVIATION %s: %s", what, detail)

    # ------------------------------------------------------------------
    def finalize(self, status: str = "completed") -> dict[str, Any]:
        self.write_json(self.dir / "deviations.json", self.deviations)
        from .authorship import AUTHOR
        summary = {
            "run_id": self.run_id,
            "author": {k: AUTHOR[k] for k in ("name", "orcid", "affiliations", "note")},
            "status": status,
            "started_utc": self.started,
            "finished_utc": utcnow(),
            "budget": self.cfg.budget_name,
            "config_sha256": self.cfg.hash(),
            "analysis_fingerprint": self.fingerprint["analysis_fingerprint"],
            "master_seed": self.cfg.seed,
            "n_deviations": len(self.deviations),
            "notes": self.notes,
        }
        self.write_json(self.dir / "run_summary.json", summary)
        self.log.info("Finalizing run: hashing all outputs.")
        for h in list(self.log.handlers):  # close the log file so it is not changed after hashing
            h.flush()
            if isinstance(h, logging.FileHandler):
                h.close()
                self.log.removeHandler(h)
        files = hash_tree(self.dir, ["**/*"], exclude=[MANIFEST, "llm/cache"])
        write_sha256sums(files, self.dir / MANIFEST)
        root = merkle_root(files)
        from .authorship import author_lines
        (self.dir / "RUN_HASH.txt").write_text(
            f"{root}\n\nSHA-256 Merkle root of every file listed in {MANIFEST}.\n"
            f"Verify with: python -m mtrans verify {self.dir.name}\n\n" + "\n".join(author_lines()) + "\n",
            encoding="utf-8")
        self.log.info("Run finalized. %d files hashed. Run hash %s", len(files), root)
        summary["run_hash"] = root
        return summary


def verify_run(run_dir: Path) -> tuple[bool, list[str]]:
    manifest = run_dir / MANIFEST
    if not manifest.exists():
        return False, [f"no {MANIFEST} in {run_dir}"]
    expected = read_sha256sums(manifest)
    problems = []
    for rel, digest in expected.items():
        p = run_dir / rel
        if not p.exists():
            problems.append(f"MISSING  {rel}")
        elif sha256_file(p) != digest:
            problems.append(f"CHANGED  {rel}")
    root_file = run_dir / "RUN_HASH.txt"
    if root_file.exists():
        if root_file.read_text(encoding="utf-8").split()[0] != merkle_root(expected):
            problems.append("RUN_HASH.txt does not match the manifest")
    return not problems, problems
