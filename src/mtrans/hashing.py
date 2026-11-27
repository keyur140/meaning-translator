# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""SHA-256 helpers. Every input, prompt, request and output is hashed so a run
can be verified byte for byte later (`mtrans verify <run_dir>`)."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable

CHUNK = 1 << 20


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def _normalise(obj: Any) -> Any:
    """Make an object JSON-canonical: sorted keys, no NaN, tuples as lists."""
    if isinstance(obj, dict):
        return {str(k): _normalise(v) for k, v in sorted(obj.items(), key=lambda kv: str(kv[0]))}
    if isinstance(obj, (list, tuple)):
        return [_normalise(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if hasattr(obj, "item") and callable(obj.item):  # numpy scalars
        return _normalise(obj.item())
    return obj


def canonical_json(obj: Any) -> str:
    return json.dumps(_normalise(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_json(obj: Any) -> str:
    return sha256_text(canonical_json(obj))


def hash_tree(root: str | Path, patterns: Iterable[str] = ("**/*",), exclude: Iterable[str] = ()) -> dict[str, str]:
    """Return {relative_path: sha256} for files under root, sorted."""
    root = Path(root)
    excl = tuple(exclude)
    out: dict[str, str] = {}
    for pat in patterns:
        for p in sorted(root.glob(pat)):
            if not p.is_file():
                continue
            rel = p.relative_to(root).as_posix()
            if any(part in rel for part in excl):
                continue
            out[rel] = sha256_file(p)
    return dict(sorted(out.items()))


def write_sha256sums(mapping: dict[str, str], path: str | Path) -> None:
    """Write a file compatible with `sha256sum -c`."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for rel, digest in sorted(mapping.items()):
            f.write(f"{digest}  {rel}\n")


def read_sha256sums(path: str | Path) -> dict[str, str]:
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        out[rel] = digest
    return out


def merkle_root(mapping: dict[str, str]) -> str:
    """One hash that summarises a whole set of files (order-independent)."""
    return sha256_text("\n".join(f"{k}:{v}" for k, v in sorted(mapping.items())))
