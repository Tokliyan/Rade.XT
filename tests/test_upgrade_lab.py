"""Self-tests for research/upgrade_lab/run_lab.py (no network)."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "research", "upgrade_lab"))
import run_lab as lab  # noqa: E402


def _df(prices, start="2020-01-01"):
    idx = pd.bdate_range(start, periods=len(prices))
    p = np.asarray(prices, dtype=float)
    return pd.DataFrame({"open": p, "high": p, "low": p, "close": p}, index=idx)


def test_hold_matches_price_minus_costs():
    df = _df(np.linspace(100, 200, 300))
    eq, tr = lab.simulate_sleeve(df, lab.r_hold(df, None), 1000.0, 3.0, 0.0, 0.0)
    # one buy at day 1's open (price 100.33...), $3 fee, then rides to 200
    assert len(tr) == 1
    expected = (1000.0 - 3.0) / df["open"].iloc[1] * 200.0
    assert abs(eq.iloc[-1] - expected) < 1e-6


def test_signal_fills_next_day_not_same_day():
    # weight flips on at day 5's close; the buy must happen at day 6's open
    df = _df(np.arange(1, 21))
    w = pd.Series(0.0, index=df.index)
    w.iloc[5:] = 1.0
    _, tr = lab.simulate_sleeve(df, w, 100.0, 0.0, 0.0, 0.0)
    assert tr[0]["date"] == df.index[6]


def test_flat_fee_hurts_small_accounts_more():
    rng = np.random.default_rng(1)
    df = _df(100 * np.exp(np.cumsum(rng.normal(0, 0.01, 800))))
    rule = lab.r_sma_cross(20, 50)
    w = rule(df, None)
    small, _ = lab.simulate_sleeve(df, w, 100.0, 3.0, 0.0, 0.0)
    big, _ = lab.simulate_sleeve(df, w, 10_000.0, 3.0, 0.0, 0.0)
    assert small.iloc[-1] / 100.0 < big.iloc[-1] / 10_000.0


def test_rules_never_look_ahead():
    # changing a future price must not change any earlier weight
    rng = np.random.default_rng(2)
    p = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 700)))
    df = _df(p)
    df2 = df.copy()
    df2.iloc[600:, :] *= 3.0
    mkt = df
    for key, (_, rule) in lab.RULES.items():
        a, b = rule(df, mkt), rule(df2, mkt)
        assert (a.iloc[:600] == b.iloc[:600]).all(), key


def test_metrics_basic():
    df = _df(np.linspace(100, 110, 400))
    eq, tr = lab.simulate_sleeve(df, lab.r_hold(df, None), 100.0, 0.0, 0.0, 0.0)
    m = lab.metrics(eq, tr)
    assert m["max_drawdown_pct"] == 0.0
    assert m["total_return_pct"] > 9


def test_event_lab_no_peeking_and_hold_length():
    import event_lab as ev
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2020-01-01", periods=400)
    p = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 400)))
    v = rng.lognormal(10, 0.6, 400)
    df = pd.DataFrame({"open": p, "high": p, "low": p, "close": p, "volume": v}, index=idx)
    df2 = df.copy()
    df2.iloc[300:, :] *= 5.0
    for k in ev.events(df):
        assert (ev.events(df)[k].iloc[:300] == ev.events(df2)[k].iloc[:300]).all(), k
    flag = pd.Series(False, index=idx)
    flag.iloc[10] = True
    w = ev.hold_weights(flag, 20)
    assert w.sum() == 20 and w.iloc[10] == 1 and w.iloc[30] == 0


def test_trend_lab_rules_no_peeking_and_hold_sim():
    import trend_lab as tl
    rng = np.random.default_rng(5)
    idx = pd.bdate_range("2015-01-01", periods=900)
    p = 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.012, 900)))
    df = pd.DataFrame({"open": p, "high": p * 1.01, "low": p * 0.99, "close": p}, index=idx)
    df2 = df.copy()
    df2.iloc[700:, :] *= 2.0
    for k, (_, rule, _) in tl.RULES.items():
        assert np.allclose(rule(df).iloc[:695].to_numpy(), rule(df2).iloc[:695].to_numpy()), k
    eq, tr = tl.simulate({"SPY": df}, tl.RULES["hold"][1], idx[300])
    assert len(tr) == 1 and eq.iloc[-1] > 0
