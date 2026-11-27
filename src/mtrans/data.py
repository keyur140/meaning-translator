# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Public human datasets: download (if not bundled), SHA-256 verification,
tidying to long format, and the pre-registered exclusion rules."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

from .hashing import sha256_file


def _norm(s: str) -> str:
    return " ".join(str(s).strip().lower().split())


def fetch_dataset_files(cfg, run) -> dict[str, dict[str, Any]]:
    """Make sure every file of every requested dataset is present and verified.
    Returns {dataset: {part: {"path", "sha256", "status"}}}."""
    out: dict[str, dict[str, Any]] = {}
    for ds in cfg.raw["data"]["datasets"]:
        spec = cfg.registry[ds]
        out[ds] = {}
        for part, f in spec["files"].items():
            path = cfg.root / f["path"]
            status = "present"
            if not path.exists():
                try:
                    run.log.info("Downloading %s/%s from %s", ds, part, f["url"])
                    r = requests.get(f["url"], timeout=60)
                    r.raise_for_status()
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(r.content)
                    status = "downloaded"
                except Exception as e:
                    msg = f"could not obtain {ds}/{part} from {f['url']}: {e}"
                    if cfg.raw["data"].get("require_all_datasets"):
                        raise RuntimeError(msg) from e
                    run.deviation("dataset_unavailable", msg)
                    out[ds][part] = {"path": str(path), "sha256": None, "status": "unavailable"}
                    continue
            digest = sha256_file(path)
            exp = f.get("expected_sha256")
            if exp and digest != exp:
                raise RuntimeError(f"SHA-256 mismatch for {path}: expected {exp}, got {digest}. "
                                   f"The source file changed; do not proceed without investigating.")
            if not exp:
                run.deviation("unpinned_hash",
                              f"{ds}/{part} has no expected_sha256 in data/registry.yaml. Observed {digest}. "
                              f"Pin it before the confirmatory run.", severity="info")
                status += "+unpinned"
            out[ds][part] = {"path": str(path), "sha256": digest, "status": status}
    return out


def _read_wide(path: Path, dataset: str, word_map: dict[str, str]) -> tuple[pd.DataFrame, list[str]]:
    df = pd.read_csv(path)
    cols = {_norm(c): c for c in df.columns}
    rows, unmatched = [], []
    matched = {}
    for norm_col, word in word_map.items():
        if norm_col in cols:
            matched[cols[norm_col]] = word
        else:
            unmatched.append(norm_col)
    sub = df[list(matched)].copy()
    sub.columns = [matched[c] for c in sub.columns]
    sub.insert(0, "row", np.arange(len(sub)))
    long = sub.melt(id_vars="row", var_name="word", value_name="value")
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long["respondent_id"] = dataset + ":" + long["row"].astype(str)
    long["dataset"] = dataset
    return long.drop(columns="row"), unmatched


def load_human(cfg, run, files: dict[str, dict[str, Any]]) -> pd.DataFrame:
    """Tidy long table: respondent_id, dataset, word, domain, value."""
    frames = []
    for ds, parts in files.items():
        for part, info in parts.items():
            if info["status"] == "unavailable":
                continue
            word_map = {_norm(w.columns[ds]): w.word for w in cfg.words if ds in w.columns and w.domain == part}
            long, unmatched = _read_wide(Path(info["path"]), ds, word_map)
            if unmatched:
                run.deviation("columns_unmatched", f"{ds}/{part}: expected columns not found: {unmatched}")
            if ds == "zonination":
                # the two zonination polls are separate files; rows are not linked across them,
                # so probability and quantity respondents get separate ids
                long["respondent_id"] = long["respondent_id"] + f":{part[:4]}"
            frames.append(long)
    df = pd.concat(frames, ignore_index=True)
    df["domain"] = df["word"].map(cfg.domain_of)
    df = df.dropna(subset=["value"]).reset_index(drop=True)
    return df[["respondent_id", "dataset", "word", "domain", "value"]]


def apply_exclusions(cfg, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (kept, excluded_log). Rules are pre-registered in study.yaml -> data.exclusions."""
    ex = cfg.raw["data"]["exclusions"]
    polarity = {w.word: w.polarity for w in cfg.words}
    df = df.copy()
    df["reason"] = ""
    if ex.get("out_of_scale_values"):
        for dom in df["domain"].unique():
            sc = cfg.domain(dom)["scale"]
            m = (df["domain"] == dom) & ((df["value"] < sc["min"]) | (df["value"] > sc["max"]))
            df.loc[m, "reason"] = "out_of_scale"
    if ex.get("scale_reversal"):
        prob = df["domain"] == "probability"
        pol = df["word"].map(polarity)
        rev = prob & (((pol == -1) & (df["value"] > ex["reversal_high"])) |
                      ((pol == 1) & (df["value"] < ex["reversal_low"])))
        df.loc[rev & (df["reason"] == ""), "reason"] = "scale_reversal_item"
        n_rev = df[rev].groupby("respondent_id").size()
        bad = set(n_rev[n_rev >= ex["max_reversals"]].index)
        df.loc[df["respondent_id"].isin(bad), "reason"] = "scale_reversal_respondent"
    excluded = df[df["reason"] != ""].copy()
    kept = df[df["reason"] == ""].drop(columns="reason").reset_index(drop=True)
    return kept, excluded.reset_index(drop=True)


def transform(values, transform_name: str):
    v = np.asarray(values, dtype=float)
    if transform_name == "identity":
        return v
    if transform_name == "log10":
        return np.log10(np.clip(v, 1e-6, None))
    if transform_name == "log10p1":
        return np.log10(np.clip(v, 0, None) + 1.0)
    raise ValueError(transform_name)


def inverse_transform(values, transform_name: str):
    v = np.asarray(values, dtype=float)
    if transform_name == "identity":
        return v
    if transform_name == "log10":
        return 10 ** v
    if transform_name == "log10p1":
        return 10 ** v - 1.0
    raise ValueError(transform_name)


def wide_profiles(df: pd.DataFrame) -> pd.DataFrame:
    """respondent x word matrix (raw values)."""
    return df.pivot_table(index="respondent_id", columns="word", values="value", aggfunc="first")


def synthetic_human(cfg, n_per_dataset: int = 45, seed_key: str = "synthetic_human",
                    world: str = "gap") -> pd.DataFrame:
    """Fake human ratings with the same shape as the real datasets, for testing the
    pipeline WITHOUT looking at real results (protects the preregistration).
    Model: each person applies their own linear map (level + stretch) to a typical
    meaning, plus noise. Reports from synthetic runs are stamped SYNTHETIC.

    world="gap"    people differ (planted private meanings; the default)
    world="no_gap" everyone shares (almost) the same dictionary: H1 must NOT be supported
    """
    from .llm.mock import TYPICAL
    from .stats import rng_for
    if world not in ("gap", "no_gap"):
        raise ValueError(world)
    k = 1.0 if world == "gap" else 0.0
    rng = rng_for(cfg.seed, seed_key)
    rows = []
    for ds in cfg.raw["data"]["datasets"]:
        for dom in ("probability", "quantity"):
            words = [w for w in cfg.words if w.domain == dom and ds in w.columns]
            if not words:
                continue
            tf = cfg.domain(dom)["scale"]["transform"]
            for p in range(n_per_dataset):
                level = k * rng.normal(0, 4 if dom == "probability" else 0.2)  # v0.2.0: clear quantity gap (was 0.1)
                stretch = 1 + k * rng.normal(0, 0.15)
                for w in words:
                    base = transform([TYPICAL[w.word]], tf)[0]
                    centre = 50 if dom == "probability" else 1.0
                    noise_sd = (6 if dom == "probability" else 0.2) if world == "gap" else \
                        (1.0 if dom == "probability" else 0.01)
                    x = centre + stretch * (base - centre) + level + rng.normal(0, noise_sd)
                    v = float(inverse_transform([x], tf)[0])
                    if dom == "probability":
                        v = float(np.clip(np.round(v / 5) * 5, 0, 100))
                    rows.append({"respondent_id": f"{ds}:{p}:{dom[:4]}", "dataset": ds, "word": w.word,
                                 "domain": dom, "value": round(v, 3)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 20/80 split (decision 26)
def split_key(respondent_id: str, salt: str) -> str:
    """Random-looking but fixed sort key. Depends only on the salt and the id (dataset + row of the
    pinned file), never on any answer, so the split was fixed before any answer was read."""
    from .hashing import sha256_text
    return sha256_text(f"{salt}|{respondent_id}")


def split_table(cfg, ids) -> pd.DataFrame:
    """Exactly round(explore_share * n) respondents per dataset are 'explore' (those with the
    smallest keys); the rest are 'confirm'."""
    sp = cfg.raw["data"]["split"]
    share = float(sp["explore_share"])
    t = pd.DataFrame({"respondent_id": sorted(set(ids))})
    t["key"] = [split_key(i, sp["salt"]) for i in t["respondent_id"]]
    t["ds"] = t["respondent_id"].str.split(":").str[0]
    t["part"] = "confirm"
    for _, g in t.groupby("ds"):
        k = int(round(share * len(g)))
        t.loc[g.sort_values("key").index[:k], "part"] = "explore"
    return t[["respondent_id", "part"]].reset_index(drop=True)


def split_hash(table: pd.DataFrame) -> str:
    from .hashing import sha256_text
    return sha256_text("".join(f"{r.respondent_id},{r.part}\n" for r in table.itertuples()))


def apply_split(cfg, run, df: pd.DataFrame, part: str) -> pd.DataFrame:
    """Keep only one part of the real people. 'confirm' and 'all' are allowed only in strict
    (registered) runs; the caller enforces that."""
    sp = cfg.raw["data"].get("split", {})
    if not sp.get("enabled") or part == "all":
        return df
    t = split_table(cfg, df["respondent_id"])
    keep = set(t.loc[t["part"] == part, "respondent_id"])
    out = df[df["respondent_id"].isin(keep)].reset_index(drop=True)
    run.notes["human_split"] = {"part": part, "explore_share": sp["explore_share"], "salt": sp["salt"],
                                "split_sha256": split_hash(t), "n_respondents_part": len(keep),
                                "n_respondents_all": len(t)}
    return out
