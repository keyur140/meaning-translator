"""Decision 26: a fixed 20/80 split of the real respondents (ids only, never answers)."""
from types import SimpleNamespace

import pandas as pd

from mtrans import data as D
from mtrans.config import load_config


def _ids():
    return [f"illinois:{i}" for i in range(75)] + [f"zonination:{i}:prob" for i in range(46)] + \
           [f"zonination:{i}:quan" for i in range(46)]


def test_split_is_exact_fixed_and_order_free():
    cfg = load_config()
    a = D.split_table(cfg, _ids())
    b = D.split_table(cfg, list(reversed(_ids())))
    assert D.split_hash(a) == D.split_hash(b)
    n = a.assign(ds=a["respondent_id"].str.split(":").str[0]).groupby(["ds", "part"]).size()
    assert n[("illinois", "explore")] == 15 and n[("zonination", "explore")] == 18


def test_apply_split_keeps_only_the_asked_part():
    cfg = load_config()
    df = pd.DataFrame({"respondent_id": _ids(), "value": 1.0})
    run = SimpleNamespace(notes={})
    ex = D.apply_split(cfg, run, df, "explore")
    co = D.apply_split(cfg, run, df, "confirm")
    assert len(ex) == 33 and len(co) == len(df) - 33
    assert not set(ex["respondent_id"]) & set(co["respondent_id"])
    assert run.notes["human_split"]["part"] == "confirm"


def test_non_strict_runs_never_load_the_confirm_part():
    import inspect
    from mtrans import cli
    src = inspect.getsource(cli.cmd_run)
    assert 'part = "confirm" if getattr(args, "strict", False) else "explore"' in src


def test_zero_spread_words_get_the_domain_minimum_sd():
    from mtrans.study2 import minimum_spread_sd
    cfg = load_config()
    h = pd.DataFrame({"domain": "probability", "word": ["likely"] * 3 + ["unlikely"] * 3 + ["probable"] * 3,
                      "value": [70, 70, 70, 10, 20, 30, 60, 70, 80]})
    sd = minimum_spread_sd(cfg, h)
    assert sd["likely"] == sd["unlikely"] == 10.0 and sd["probable"] == 10.0


def test_daily_rate_limit_pause_is_read_from_headers():
    from mtrans.llm.client import _parse_duration, _rate_limit_pause
    assert _parse_duration("7h12m0s") == 7 * 3600 + 12 * 60
    assert abs(_parse_duration("1m26.4s") - 86.4) < 1e-9
    assert _rate_limit_pause({"x-ratelimit-remaining-requests": "0", "x-ratelimit-reset-requests": "2h0m0s"}) == 7205.0
    assert _rate_limit_pause({"x-ratelimit-remaining-requests": "5", "x-ratelimit-reset-requests": "2h"}) == 0.0
    assert _rate_limit_pause({"retry-after": "30"}) == 35.0
