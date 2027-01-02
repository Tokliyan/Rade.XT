"""The two 12-market trend agents (2 Jan 2027): costs per market, fee guard, review layer, roundup."""
import numpy as np
import pandas as pd

import main
import review
import roundup
from broker import PaperBroker
from config import AGENTS_BY_NAME, TREND_MARKETS, symbol_costs


def _df(n=420, seed=1, freq="B"):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(end=pd.Timestamp.now().normalize() - pd.Timedelta(days=1), periods=n, freq=freq)
    p = 100 * np.exp(np.cumsum(rng.normal(0.003, 0.01, n)))      # steady uptrend: the rule wants in
    return pd.DataFrame({"open": p, "high": p, "low": p, "close": p, "volume": 1000.0}, index=idx)


def test_agents_configured():
    for name in ("trend_portfolio", "trend_review"):
        a = AGENTS_BY_NAME[name]
        assert a.symbols == TREND_MARKETS and len(a.symbols) == 12
        assert a.starting_balance == 1_000 and a.data_source == "mixed"
    assert AGENTS_BY_NAME["trend_review"].review and not AGENTS_BY_NAME["trend_portfolio"].review


def test_symbol_costs():
    a = AGENTS_BY_NAME["trend_portfolio"]
    assert symbol_costs(a, "BTC-USD") == (0.0, 0.001, 0.001)
    assert symbol_costs(a, "SPY") == (3.0, 0.0, 0.0005)
    assert symbol_costs(a, "STW.AX") == (3.0, 0.0, 0.0005)


def _run(monkeypatch, agent_name, reviewer=None, cash=1_000.0):
    df = _df()
    monkeypatch.setattr(main, "get_live_ohlcv_stock", lambda *a, **k: df)
    px = float(df["close"].iloc[-1])
    monkeypatch.setattr(main, "get_live_quote_stock", lambda s: {"last": px, "age_min": 1})
    monkeypatch.setattr(main, "get_live_quote_us", lambda s: {"last": px, "age_min": 1})
    monkeypatch.setattr(main, "get_live_quote_crypto", lambda ex, s: {"bid": px, "ask": px, "last": px})
    if reviewer:
        monkeypatch.setattr(review, "review_buy", reviewer)
    agent = AGENTS_BY_NAME[agent_name]
    broker = PaperBroker(starting_balance=cash, fee_pct=agent.fee_pct, fee_flat=agent.fee_flat,
                         slippage_pct=agent.slippage_pct, log_path=None)
    entry = {}
    main.run_weight_symbols(agent, agent.strategy, list(agent.symbols), broker, entry, False, True)
    return broker, entry


def test_at_1000_funds_skip_buys_where_fee_is_over_2pct_crypto_trades(monkeypatch):
    broker, entry = _run(monkeypatch, "trend_portfolio")
    held = {s for s, q in broker.positions.items() if q > 0}
    assert held == {"BTC-USD", "ETH-USD"}                 # $83 slices: a $3 fund fee is 3.6%
    assert broker.fee_flat == 3.0                          # per-symbol costs restored afterwards


def test_at_10000_funds_trade(monkeypatch):
    broker, _ = _run(monkeypatch, "trend_portfolio", cash=10_000.0)
    assert sum(1 for q in broker.positions.values() if q > 0) == 12


def test_review_can_block_and_is_cached(monkeypatch):
    calls = []

    def fake(agent, sym, df, w):
        calls.append(sym)
        return {"factor": 0.0 if sym == "BTC-USD" else 0.5, "summary": "test"}

    broker, entry = _run(monkeypatch, "trend_review", reviewer=fake)
    assert broker.positions.get("BTC-USD", 0) == 0            # blocked
    assert broker.positions.get("ETH-USD", 0) > 0              # halved, still bought
    assert set(calls) >= {"BTC-USD", "ETH-USD"}
    assert entry["_review"]["BTC-USD"]["factor"] == 0.0


def test_combine_rules():
    assert review.combine("SUPPORT", 2) == 1.0
    assert review.combine("OPPOSE", 2) == 0.5
    assert review.combine("SUPPORT", 8) == 0.5
    assert review.combine("OPPOSE", 9) == 0.0


def test_review_buy_fails_open(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no key")
    monkeypatch.setattr(review, "_ask", boom)
    r = review.review_buy("trend_review", "SPY", _df(), 1.0)
    assert r["factor"] == 1.0 and "unavailable" in r["summary"]


def test_review_buy_parses_answers(monkeypatch):
    answers = iter(['{"vote": "OPPOSE", "reason": "stretched"}', 'Here: {"score": 8, "bear_case": "rates"}'])
    monkeypatch.setattr(review, "_ask", lambda prompt, max_tokens=300: next(answers))
    monkeypatch.setattr("news_feed.fetch_recent_headlines", lambda s, n: ["headline"])
    r = review.review_buy("trend_review", "SPY", _df(), 1.0)
    assert r["factor"] == 0.0 and r["quant"]["vote"] == "OPPOSE" and r["risk"]["score"] == 8


def test_roundup_builds_without_store():
    out = roundup.build(None, fetch=lambda s, interval, period: _df())
    assert len(out["markets"]) == 12 and out["markets"][0]["rule_weight"] > 0
    assert "12 markets" in out["summary"] and not out["errors"]
