"""The daily rules picked on 2 Jan 2027: live code must match what the Upgrade lab tested."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "research", "upgrade_lab"))
import run_lab as lab  # noqa: E402
import main  # noqa: E402
from broker import PaperBroker  # noqa: E402
from config import AGENTS_BY_NAME  # noqa: E402
from strategy import (DonchianBreakoutStrategy, HoldStrategy, TrendVolTargetStrategy,  # noqa: E402
                      completed_daily)


def _prices(n, seed, freq="B", start="2022-01-03", vol=0.02):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq=freq)
    p = 100 * np.exp(np.cumsum(rng.normal(0.0005, vol, n)))
    return pd.DataFrame({"open": p, "high": p, "low": p, "close": p, "volume": 1.0}, index=idx)


def test_donchian_matches_lab_every_day():
    df = _prices(600, 1)
    s = DonchianBreakoutStrategy()
    lab_w = lab.r_donchian(df, None)
    live_w = s.weights(df)
    assert (lab_w.to_numpy() == live_w.to_numpy()).all()


def test_trend_voltarget_matches_lab_except_unfinished_week():
    df = _prices(900, 2, freq="D", vol=0.035)
    s = TrendVolTargetStrategy()
    far_future = df.index[-1] + pd.Timedelta(days=30)     # every week in df is over
    lab_w = lab.r_trend_voltarget(df, None)
    live_w = s.weights(df, now=far_future)
    assert np.allclose(lab_w.to_numpy(), live_w.to_numpy())
    assert lab_w.max() > 0 and (lab_w == 0).any()          # the test data exercises both states


def test_completed_daily_drops_today():
    df = _prices(10, 3, freq="D", start="2027-01-01")
    done = completed_daily(df, now=pd.Timestamp("2027-01-05 09:00", tz="UTC"))
    assert done.index[-1] == pd.Timestamp("2027-01-04")
    sydney = df.copy()
    sydney.index = sydney.index.tz_localize("Australia/Sydney")
    # 23:30 UTC on 4 Jan is already 5 Jan in Sydney
    done = completed_daily(sydney, now=pd.Timestamp("2027-01-04 23:30", tz="UTC"))
    assert done.index[-1].date() == pd.Timestamp("2027-01-04").date()


def test_hold_always_fully_in():
    df = _prices(50, 4)
    assert HoldStrategy().target_weight(df) == 1.0
    assert HoldStrategy().generate_signal(df) == "BUY"


def test_configured_agents_use_the_picked_rules():
    a = AGENTS_BY_NAME
    assert isinstance(a["asx_bluechip_steady"].strategy, HoldStrategy)
    assert isinstance(a["asx_smallcap_growth"].strategy, DonchianBreakoutStrategy)
    assert isinstance(a["crypto_store_of_value"].strategy, TrendVolTargetStrategy)
    assert a["asx_bluechip_steady"].starting_balance == 10_000
    assert a["asx_smallcap_growth"].starting_balance == 10_000
    assert a["crypto_store_of_value"].market_check == ""


class _FixedWeight:
    daily = True
    history_days = 30

    def __init__(self, w):
        self.w = w

    def target_weight(self, df, now=None):
        return self.w


def _run(monkeypatch, weight, cash, positions=None, entry=None, fee_flat=3.0, symbols=("AAA.AX", "BBB.AX")):
    df = _prices(40, 5)
    monkeypatch.setattr(main, "get_live_ohlcv_stock", lambda *a, **k: df)
    monkeypatch.setattr(main, "get_live_quote_stock", lambda s: {"last": 100.0, "age_min": 1})
    agent = AGENTS_BY_NAME["asx_bluechip_steady"]
    broker = PaperBroker(starting_balance=cash, fee_pct=0.0, fee_flat=fee_flat, slippage_pct=0.0, log_path=None)
    broker.positions = dict(positions or {})
    entry = dict(entry or {})
    prices, snap, _ = main.run_weight_symbols(agent, _FixedWeight(weight), list(symbols), broker, entry, False, True)
    return broker, entry


def test_weight_mode_buys_each_slice_and_keeps_slices(monkeypatch):
    broker, entry = _run(monkeypatch, 1.0, 10_000.0)
    assert set(broker.positions) == {"AAA.AX", "BBB.AX"}
    assert 4_990 < broker.positions["AAA.AX"] * 100 <= 4_997      # whole $5,000 slice less the $3 fee
    assert broker.cash < 20
    assert abs(sum(entry[main.SLEEVES_KEY].values()) - broker.cash) < 1e-6
    # a second tick at the same weight does nothing
    before = dict(broker.positions)
    prices = {"AAA.AX": 100.0, "BBB.AX": 100.0}
    broker2, _ = _run(monkeypatch, 1.0, broker.cash, broker.positions, entry)
    assert broker2.positions == before


def test_weight_mode_sells_out_at_zero(monkeypatch):
    broker, entry = _run(monkeypatch, 1.0, 10_000.0)
    broker2, entry2 = _run(monkeypatch, 0.0, broker.cash, broker.positions, entry)
    assert all(q == 0 for q in broker2.positions.values())
    assert 9_970 < broker2.cash < 10_000 - 4 * 3 + 1e-6    # 2 buys + 2 sells at $3, plus the agent's 0.05% spread


def test_weight_mode_skips_trades_too_small_for_the_fee(monkeypatch):
    broker, _ = _run(monkeypatch, 1.0, 100.0)             # $50 slices: $3 is 6% > 2% cap
    assert not any(broker.positions.values())
