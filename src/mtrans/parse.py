# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Robust extraction of structured answers from model text. Every parse outcome
is recorded so the parse-failure rate can be reported (and pre-registered)."""
from __future__ import annotations

import json
import re
from typing import Any

_THINK = re.compile(r"<think>.*?</think>", re.S)
_NUM = re.compile(r"-?\d+(?:[.,]\d+)?")


def strip_reasoning(text: str) -> str:
    return _THINK.sub("", text or "").strip()


def extract_json(text: str) -> Any | None:
    t = strip_reasoning(text)
    t = re.sub(r"^```(?:json)?|```$", "", t.strip(), flags=re.M).strip()
    try:
        return json.loads(t)
    except Exception:
        pass
    # first balanced {...}
    start = t.find("{")
    while start != -1:
        depth = 0
        for k in range(start, len(t)):
            if t[k] == "{":
                depth += 1
            elif t[k] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(t[start:k + 1])
                    except Exception:
                        break
        start = t.find("{", start + 1)
    return None


def to_float(x: Any) -> float | None:
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, str):
        m = _NUM.search(x.replace(",", ""))
        return float(m.group()) if m else None
    return None


def parse_value(text: str, key: str = "value") -> tuple[float | None, str]:
    """Returns (value, method) where method in {json, regex, failed}."""
    obj = extract_json(text)
    if isinstance(obj, dict) and key in obj:
        v = to_float(obj[key])
        if v is not None:
            return v, "json"
    m = _NUM.findall(strip_reasoning(text).replace(",", ""))
    if len(m) == 1:
        return float(m[0]), "regex"
    return None, "failed"


_NUMBER_WORDS = r"\b(zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|percent|half|quarter|dozen)\b"


def contains_number(text: str) -> bool:
    """Detects explicit numbers in agent chat (rule violation in Study 3).
    'a couple', 'a few', 'dozens', 'hundreds of' are vague words and allowed."""
    t = strip_reasoning(text).lower()
    t = re.sub(r"\b(a couple|dozens|hundreds of|scores of|fractions of|about even|better than even)\b", "", t)
    return bool(re.search(r"\d", t) or re.search(_NUMBER_WORDS, t) or "%" in t)


def redact_numbers(text: str) -> str:
    """Replace explicit numbers so they never reach the partner (keeps the game honest)."""
    t = strip_reasoning(text)
    t = re.sub(r"-?\d+(?:[.,]\d+)?\s*%?", "[number removed]", t)
    t = re.sub(r"(?<!a couple)(?<!dozens)" + _NUMBER_WORDS + r"(?! of)", "[number removed]", t, flags=re.I)
    return t.replace("%", "")


def clean_agent_message(text: str, name: str) -> str:
    """Remove reasoning tags, a leading 'Name:' label and wrapping quotes from an agent's chat line."""
    t = strip_reasoning(text).strip()
    t = re.sub(rf"^[\s*_]*{re.escape(name)}[\s*_]*:[\s*_]*", "", t, flags=re.I)
    t = t.strip().strip('"').strip("\u201c\u201d").strip()
    return t
