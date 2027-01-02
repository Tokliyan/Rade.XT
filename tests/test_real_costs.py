"""Real trading costs, live-quote fills and the go-live scorecard (all paper, no network)."""
from datetime import date, datetime, timezone

import pandas as pd
import pytest

import data_feed
import report_cards as rc
from broker import PaperBroker
from config import AGENTS_BY_NAME, ASX_BROKERAGE_FLAT, PAPER_TRADING


def test_paper_switch_untouched():
    assert PAPER_TRADING is True


def test_asx_agents_pay_flat_brokerage_crypto_pays_percent():
    for name in ("asx_bluechip_steady", "asx_smallcap_growth", "news_sentiment_asx"):
        a = AGENTS_BY_NAME[name]
        assert a.fee_flat == ASX_BROKERAGE_FLAT == 3.0 and a.fee_pct == 0.0 and a.slippage_pct > 0
    for name in ("crypto_store_of_value", "news_sentiment_crypto"):
        a = AGENTS_BY_NAME[name]
        assert a.fee_flat == 0.0 and a.fee_pct == 0.001


def test_flat_brokerage_and_slippage(tmp_path):
    b = PaperBroker(starting_balance=100.0, fee_pct=0.0, fee_flat=3.0, slippage_pct=0.01, log_path=str(tmp_path / "l.csv"))
    f = b.execute(None, "CBA.AX", "BUY", 0.5, 100.0)
    assert f["price"] == pytest.approx(101.0) and f["fee"] == pytest.approx(3.0)
    assert b.cash == pytest.approx(100 - 50.5 - 3)
    f = b.execute(None, "CBA.AX", "SELL", 0.5, 100.0)
    assert f["price"] == pytest.approx(99.0)
    assert b.cash == pytest.approx(46.5 + 49.5 - 3)   # round trip at an unchanged price loses $7


def test_buy_capped_by_cash_after_brokerage(tmp_path):
    b = PaperBroker(starting_balance=10.0, fee_pct=0.0, fee_flat=3.0, log_path=str(tmp_path / "l.csv"))
    f = b.execute(None, "X", "BUY", 1.0, 100.0)
    assert f["qty"] == pytest.approx(0.07) and b.cash == pytest.approx(0.0)
    poor = PaperBroker(starting_balance=2.0, fee_pct=0.0, fee_flat=3.0, log_path=str(tmp_path / "m.csv"))
    assert poor.execute(None, "X", "BUY", 1.0, 100.0) is None and poor.cash == 2.0


def test_live_quote_buys_at_ask_sells_at_bid(tmp_path):
    b = PaperBroker(starting_balance=100.0, fee_pct=0.001, slippage_pct=0.05, log_path=str(tmp_path / "l.csv"))
    q = {"bid": 99.0, "ask": 101.0, "last": 100.0}
    assert b.execute(None, "BTC/USDT", "BUY", 0.1, 100.0, q)["price"] == 101.0
    assert b.execute(None, "BTC/USDT", "SELL", 0.1, 100.0, q)["price"] == 99.0


def test_old_default_behaviour_unchanged(tmp_path):
    b = PaperBroker(starting_balance=100.0, fee_pct=0.001, log_path=str(tmp_path / "l.csv"))
    b.execute(None, "X", "BUY", 0.5, 100.0)
    assert b.cash == pytest.approx(100 - 50 - 0.05)


def test_asx_session_hours():
    syd_open = datetime(2026, 12, 23, 0, 30, tzinfo=timezone.utc)    # 11:30 Sydney, Wednesday
    syd_night = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)   # 21:00 Sydney
    saturday = datetime(2026, 12, 26, 1, 0, tzinfo=timezone.utc)     # 12:00 Sydney, Saturday
    assert data_feed.asx_session_open(syd_open)
    assert not data_feed.asx_session_open(syd_night)
    assert not data_feed.asx_session_open(saturday)
    with pytest.raises(ValueError):
        data_feed.get_live_quote_stock("CBA.AX", now=syd_night)


def test_scorecard_counts_only_days_on_real_costs():
    idx = pd.date_range("2026-11-01", "2027-04-01", freq="D")
    eq = pd.Series([100 + i * 0.1 for i in range(len(idx))], index=idx)
    bench = pd.Series([100 + i * 0.05 for i in range(len(idx))], index=idx)
    row = rc.golive_row("a", eq, bench, date(2027, 4, 1), "2026-12-23", 90)
    assert row["days"] == 99 and row["since"] == "2026-12-23"
    assert row["beats_market"] and row["ready"] and row["status"].startswith("passed")
    early = rc.golive_row("a", eq[eq.index <= "2027-01-10"], bench, date(2027, 1, 10), "2026-12-23", 90)
    assert early["days"] == 18 and not early["ready"] and early["status"].startswith("not yet: 18 of 90")
    none = rc.golive_row("b", None, None, date(2026, 12, 23), "2026-12-23", 90, "no trades yet")
    assert none["days"] == 0 and none["status"] == "no trades yet" and not none["ready"]


def test_scorecard_behind_market_never_ready():
    idx = pd.date_range("2026-12-01", "2027-04-01", freq="D")
    eq = pd.Series(100.0, index=idx)
    bench = pd.Series([100 + i for i in range(len(idx))], index=idx, dtype=float)
    row = rc.golive_row("a", eq, bench, date(2027, 4, 1), "2026-12-23", 90)
    assert not row["ready"] and row["status"] == "behind the market after costs"


def test_market_check_off_since_daily_rules():
    # 2 Jan 2027: the crypto agent's new daily rule has its own 200-day test and was
    # tested without the extra BTC check, so no agent uses the market check now.
    on = [n for n, a in AGENTS_BY_NAME.items() if a.market_check]
    assert on == []


def test_crypto_regime_rule(monkeypatch):
    def candles(up):
        n = 260
        c = [100 + i for i in range(n)] if up else [400 - i for i in range(n)]
        return pd.DataFrame({"open": c, "high": c, "low": c, "close": c, "volume": 1.0})
    monkeypatch.setattr(data_feed, "get_live_ohlcv", lambda ex, s, tf, limit=500: candles(True))
    assert data_feed.crypto_regime()["risk_on"] is True
    monkeypatch.setattr(data_feed, "get_live_ohlcv", lambda ex, s, tf, limit=500: candles(False))
    assert data_feed.crypto_regime()["risk_on"] is False
