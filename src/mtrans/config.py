# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Load and resolve configuration (study.yaml + lexicon.yaml + data registry + .env)."""
from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .hashing import sha256_json

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_dotenv(path: Path | None = None) -> dict[str, str]:
    """Minimal .env reader (KEY=VALUE lines). Existing environment variables win."""
    path = path or PROJECT_ROOT / ".env"
    loaded: dict[str, str] = {}
    if not path.exists():
        return loaded
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val
            loaded[key] = val
    return loaded


@dataclass
class Word:
    word: str
    domain: str
    polarity: int = 0
    columns: dict[str, str] = field(default_factory=dict)


@dataclass
class Config:
    raw: dict[str, Any]
    lexicon: dict[str, Any]
    registry: dict[str, Any]
    root: Path = PROJECT_ROOT
    overrides: dict[str, Any] = field(default_factory=dict)

    # ---- convenience accessors -------------------------------------------
    @property
    def seed(self) -> int:
        return int(self.raw["study"]["master_seed"])

    @property
    def budget_name(self) -> str:
        return self.raw["study"]["budget"]

    @property
    def budget(self) -> dict[str, Any]:
        return self.raw["budgets"][self.budget_name]

    @property
    def words(self) -> list[Word]:
        return [Word(**w) for w in self.lexicon["words"]]

    def words_in(self, domain: str) -> list[Word]:
        return [w for w in self.words if w.domain == domain]

    def domain(self, name: str) -> dict[str, Any]:
        return self.lexicon["domains"][name]

    def domain_of(self, word: str) -> str:
        for w in self.words:
            if w.word == word:
                return w.domain
        raise KeyError(word)

    @property
    def confirmatory_domains(self) -> list[str]:
        return [d for d, spec in self.lexicon["domains"].items() if spec["status"] == "confirmatory"]

    @property
    def models(self) -> list[dict[str, Any]]:
        if self.raw.get("use_mock_models"):
            return [dict(m, backend="mock") for m in self.raw["models"]]
        return list(self.raw["models"])

    def model(self, model_id: str) -> dict[str, Any]:
        for m in self.models:
            if m["id"] == model_id:
                return m
        raise KeyError(f"model id {model_id!r} not in config.models")

    def resolved(self) -> dict[str, Any]:
        return {"study": self.raw, "lexicon": self.lexicon, "registry": self.registry,
                "overrides": self.overrides}

    def hash(self) -> str:
        return sha256_json(self.resolved())


def _set_dotted(d: dict[str, Any], dotted: str, value: Any) -> None:
    keys = dotted.split(".")
    cur = d
    for k in keys[:-1]:
        cur = cur.setdefault(k, {})
    cur[keys[-1]] = value


def load_config(study_path: str | Path | None = None, overrides: dict[str, Any] | None = None) -> Config:
    load_dotenv()
    study_path = Path(study_path) if study_path else PROJECT_ROOT / "config" / "study.yaml"
    raw = yaml.safe_load(study_path.read_text(encoding="utf-8"))
    lexicon = yaml.safe_load((PROJECT_ROOT / "config" / "lexicon.yaml").read_text(encoding="utf-8"))
    registry = yaml.safe_load((PROJECT_ROOT / "data" / "registry.yaml").read_text(encoding="utf-8"))
    raw = copy.deepcopy(raw)
    overrides = overrides or {}
    for k, v in overrides.items():
        _set_dotted(raw, k, v)
    return Config(raw=raw, lexicon=lexicon, registry=registry, overrides=overrides)
