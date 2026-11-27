# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Prompt templates live in prompts/*.txt so they are versioned and hashed.
Format: sections headed '### system' / '### user'; placeholders are {{name}}."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from .config import PROJECT_ROOT

_SECTION = re.compile(r"^### (system|user|assistant)\s*$", re.M)
_VAR = re.compile(r"\{\{(\w+)\}\}")


@lru_cache(maxsize=None)
def _load(name: str) -> list[tuple[str, str]]:
    text = (PROJECT_ROOT / "prompts" / f"{name}.txt").read_text(encoding="utf-8")
    parts = _SECTION.split(text)
    out = []
    for k in range(1, len(parts), 2):
        out.append((parts[k], parts[k + 1].strip("\n")))
    return out


def render(_template: str, /, **values) -> list[dict[str, str]]:
    msgs = []
    for role, body in _load(_template):
        def sub(m):
            key = m.group(1)
            if key not in values:
                raise KeyError(f"prompt {_template!r} needs {{{{{key}}}}}")
            return str(values[key])
        msgs.append({"role": role, "content": _VAR.sub(sub, body).strip()})
    return msgs
