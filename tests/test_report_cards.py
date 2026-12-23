"""QuantStats report cards: equity rebuild from paper trades (no network)."""
from datetime import date, datetime, timezone

import pandas as pd
import pytest

import report_cards as rc
from nightly_review import build_report


def t(day, side, qty, price, cash_after, sym="CBA.AX", fee=0.0):
    return {"timestamp": datetime(2026, 11, day, 1, tzinfo=timezone.utc).isoformat(),
            "symbol": sym, "side": side, "qty": qty, "price": price, "fee": fee, "cash_after": cash_after}


def test_yahoo_symbol():
    assert rc.yahoo_symbol("BTC/USDT") == "BTC-USD"
    assert rc.yahoo_symbol("CBA.AX") == "CBA.AX"


def test_rebuild_follows_cash_and_holdings():
    trades = [t(3, "buy", 0.5, 100.0, 50.0), t(5, "sell", 0.5, 110.0, 105.0)]
    start, cash0, book = rc.rebuild_daily_book(trades, 100.0)
    assert start == date(2026, 11, 3) and cash0 == 100.0
    assert book[date(2026, 11, 3)] == (50.0, {"CBA.AX": 0.5})
    assert book[date(2026, 11, 5)] == (105.0, {})


def test_balance_reset_restarts_the_curve():
    old = [t(1, "buy", 10, 100.0, 9000.0), t(2, "sell", 10, 101.0, 10010.0)]   # $10,000 era
    new = [t(6, "buy", 0.4, 100.0, 60.0)]                                     # reset to $100
    start, cash0, book = rc.rebuild_daily_book(old + new, 100.0)
    assert start == date(2026, 11, 6) and cash0 == 100.0
    assert list(book) == [date(2026, 11, 6)]
    assert book[date(2026, 11, 6)] == (60.0, {"CBA.AX": 0.4})


def test_equity_series_marks_to_market_and_carries_forward():
    start, cash0, book = rc.rebuild_daily_book([t(3, "buy", 0.5, 100.0, 50.0)], 100.0)
    days = pd.date_range("2026-10-30", "2026-11-10", freq="D")
    closes = pd.DataFrame({"CBA.AX": [100.0 + i for i in range(len(days))]}, index=days)
    eq = rc.equity_series(book, start, closes, date(2026, 11, 10), 100.0, crypto=False, start_cash=cash0)
    assert eq.index[0] == pd.Timestamp("2026-11-02") and eq.iloc[0] == 100.0   # anchored the business day before
    assert eq.index[1] == pd.Timestamp("2026-11-03")
    assert eq.loc["2026-11-03"] == pytest.approx(50.0 + 0.5 * closes.loc["2026-11-03", "CBA.AX"])
    assert eq.loc["2026-11-10"] == pytest.approx(50.0 + 0.5 * closes.loc["2026-11-10", "CBA.AX"])
    assert all(d.weekday() < 5 for d in eq.index)   # ASX agents: business days


def test_summary_line_and_report_carry_cards():
    cards = {"cards": [{"agent": "asx_bluechip_steady", "total_return_pct": 3.7, "max_drawdown_pct": 1.2},
                       {"agent": "news_sentiment_asx", "note": "no trades yet"}], "errors": []}
    assert rc.summary_line(cards["cards"]) == "report cards: asx_bluechip_steady +3.7% (worst drop 1.2%)"
    rep = build_report("success", [], [], [], cards)
    assert "report cards" in rep["summary"]
    assert rep["details"]["report_cards"] == cards["cards"]
    assert build_report("success", [], [], [])["details"]["report_cards"] == []


def test_build_cards_end_to_end(tmp_path, monkeypatch):
    pytest.importorskip("quantstats")
    days = pd.date_range("2026-08-01", "2026-11-30", freq="D")
    prices = pd.DataFrame({"CBA.AX": [100 + (i % 7) - (i % 3) + i * 0.05 for i in range(len(days))],
                           "BHP.AX": [40.0 + i * 0.01 for i in range(len(days))],
                           "^AXJO": [8000 + i for i in range(len(days))]}, index=days)
    monkeypatch.setattr(rc, "_download_closes", lambda syms, s, e: prices)

    class Store:
        def trades_for_agent(self, name):
            return [t(3, "buy", 0.5, 100.0, 50.0), t(20, "sell", 0.5, 104.0, 102.0)] if name == "a" else []

    class Cfg:
        symbols = ["CBA.AX", "BHP.AX"]
        starting_balance = 100.0

    monkeypatch.setitem(rc.BENCHMARKS, "a", "^AXJO")
    out = rc.build_cards(Store(), {"a": Cfg(), "b": Cfg()}, now=datetime(2026, 11, 30, tzinfo=timezone.utc),
                         out_dir=str(tmp_path))
    assert out["errors"] == []
    assert {g["agent"] for g in out["golive"]} == {"a", "b"}
    a = next(c for c in out["cards"] if c["agent"] == "a")
    assert a["benchmark"] == "^AXJO" and (tmp_path / "a.html").exists()
    assert next(c for c in out["cards"] if c["agent"] == "b")["note"] == "no trades yet"


def test_missing_prices_are_flagged_not_valued_at_zero():
    start, _, book = rc.rebuild_daily_book([t(3, "buy", 0.5, 100.0, 50.0)], 100.0)
    eq = rc.equity_series(book, start, pd.DataFrame(), date(2026, 11, 10), 100.0, crypto=False)
    assert eq.attrs["missing_prices"] == ["CBA.AX"]


def test_dashboard_json_is_small_and_drops_file_paths(tmp_path):
    import json
    cards = {"cards": [{"agent": "a", "total_return_pct": 1.0, "file": "report_cards/a.html",
                        "equity": [["2026-11-01", 100.0]]}], "errors": []}
    path = rc.write_dashboard_json(cards, {"status": "ok", "summary": "s", "needs_you": []},
                                   path=str(tmp_path / "r.json"))
    d = json.load(open(path))
    assert d["paper_only"] and d["night_run"]["status"] == "ok"
    assert "file" not in d["cards"][0] and d["cards"][0]["equity"] == [["2026-11-01", 100.0]]


def test_points_thins_long_series_and_keeps_last_day():
    s = pd.Series(range(400), index=pd.date_range("2026-01-01", periods=400, freq="D"), dtype=float)
    pts = rc._points(s)
    assert len(pts) <= rc.MAX_POINTS + 1 and pts[-1][1] == 399.0


def test_download_passes_plain_dates(monkeypatch):
    import sys, types
    seen = {}
    def fake_download(syms, start, end, **kw):
        seen.update(start=start, end=end)
        return pd.DataFrame({"Close": [1.0]}, index=pd.to_datetime(["2026-11-03"]))
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(download=fake_download))
    rc._download_closes({"CBA.AX"}, pd.Timestamp("2026-08-15"), pd.Timestamp("2026-12-24"))
    assert seen == {"start": "2026-08-15", "end": "2026-12-24"}
