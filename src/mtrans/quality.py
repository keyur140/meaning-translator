# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Answer-collapse rule (v0.2.0).

Lesson from the researcher's music preprint: an AI judge gave every one of
1,152 pieces the same score, so the "measure" carried no information. Here an
answer set (one model x one measure) counts as COLLAPSED when more than
`quality.collapse_max_identical_share` (95%) of its answers are the same value.

Collapsed sets are reported, never silently dropped. In Study 3 a model whose
listener answers collapse in either arm of the primary contrast is excluded
from the primary test (the sensitivity analysis with all models is still shown).
"""
from __future__ import annotations

from typing import Any, Iterable

import numpy as np
import pandas as pd


def identical_share(values: Iterable[Any]) -> tuple[float, Any, int]:
    """Share of the most common answer (rounded to 6 decimals), that answer, and n."""
    v = pd.Series(list(values), dtype="float64").dropna().round(6)
    if len(v) == 0:
        return np.nan, None, 0
    counts = v.value_counts()
    return float(counts.iloc[0] / len(v)), float(counts.index[0]), int(len(v))


def judge(cfg, values: Iterable[Any]) -> dict[str, Any]:
    q = cfg.raw.get("quality", {})
    lim = float(q.get("collapse_max_identical_share", 0.95))
    min_n = int(q.get("collapse_min_answers", 10))
    share, mode, n = identical_share(values)
    collapsed = bool(n >= min_n and share > lim)
    return {"n_answers": n, "most_common_answer": mode, "identical_share": share,
            "limit": lim, "collapsed": collapsed, "judged": n >= min_n}


def collapse_table(cfg, df: pd.DataFrame, value_col: str, by: list[str], measure: str) -> pd.DataFrame:
    """One row per answer set (e.g. model x arm) with the collapse verdict."""
    rows = []
    if df is None or not len(df) or value_col not in df:
        return pd.DataFrame(columns=["measure", *by, "n_answers", "most_common_answer", "identical_share",
                                     "limit", "collapsed", "judged"])
    for key, g in df.groupby(by):
        key = key if isinstance(key, tuple) else (key,)
        rows.append({"measure": measure, **dict(zip(by, key)), **judge(cfg, g[value_col])})
    return pd.DataFrame(rows)


def collapse_across_items(cfg, df: pd.DataFrame, value_col: str, model_col: str, item_col: str,
                          measure: str) -> pd.DataFrame:
    """For sets where every item SHOULD get a different answer (e.g. a persona
    population answering a word, predictions for many people): the set is collapsed
    when the majority of its items are individually collapsed."""
    rows = []
    if df is None or not len(df):
        return pd.DataFrame()
    for mid, g in df.groupby(model_col):
        per = [judge(cfg, gi[value_col]) for _, gi in g.groupby(item_col)]
        judged = [p for p in per if p["judged"]]
        share_items = float(np.mean([p["collapsed"] for p in judged])) if judged else np.nan
        rows.append({"measure": measure, model_col: mid, "n_items": len(per), "n_items_judged": len(judged),
                     "share_items_collapsed": share_items,
                     "median_identical_share": float(np.median([p["identical_share"] for p in judged]))
                     if judged else np.nan,
                     "limit": float(cfg.raw.get("quality", {}).get("collapse_max_identical_share", 0.95)),
                     "collapsed": bool(judged and share_items > 0.5), "judged": bool(judged)})
    return pd.DataFrame(rows)
