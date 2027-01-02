"""
Agent report cards (QuantStats) — part of the Night Run, read-only.

For each agent this rebuilds a daily equity curve from its PAPER trades in
Supabase (cash comes straight from each trade's cash_after; holdings are
replayed from the fills and valued at Yahoo daily closes), then:

  - writes a QuantStats HTML report card per agent into report_cards/
    (the Night Run uploads that folder as the "agent-report-cards" artifact)
  - returns a few headline numbers per agent for the JARVIS report.

It never writes to Supabase, never touches agent settings, and never
places or changes a trade. Every step fails soft: a problem is noted in the
report, never fatal to the Night Run.

Balance resets (the agents went $10,000 -> $10 -> $100 over time) are
detected from the trade log: when a trade's implied starting cash doesn't
follow on from the previous trade's cash_after, the curve restarts there.
"""

import json
import os
from datetime import datetime, timezone

OUT_DIR = "report_cards"
DASHBOARD_JSON = "reports/report_cards.json"   # committed to main; dashboard.html reads it
MAX_POINTS = 150
LOOKBACK_DAYS = 120
MIN_DAYS = 10  # fewer daily points than this and the stats are noise

# Compare each agent against just holding its market.
BENCHMARKS = {
    "asx_bluechip_steady": "^AXJO",
    "asx_smallcap_growth": "^AXJO",
    "news_sentiment_asx": "^AXJO",
    "crypto_store_of_value": "BTC-USD",
    "news_sentiment_crypto": "BTC-USD",
    # the two trend agents: holding all 12 of their markets in equal parts
    "trend_portfolio": "12 markets held",
    "trend_review": "12 markets held",
}
EQUAL_WEIGHT_BENCH = "12 markets held"


def yahoo_symbol(symbol: str) -> str:
    """'BTC/USDT' -> 'BTC-USD' (Yahoo has no USDT pairs; USD tracks it closely)."""
    if "/" in symbol:
        base, _quote = symbol.split("/", 1)
        return f"{base}-USD"
    return symbol


def is_crypto(agent_cfg) -> bool:
    """Seven-day calendar: any crypto symbol (BTC/USDT, or Yahoo's BTC-USD in a mixed agent)."""
    return any("/" in s or s.endswith("-USD") for s in agent_cfg.symbols)


def _ts(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def rebuild_daily_book(trades, starting_balance):
    """
    trades: this agent's rows from the trades table (any order).
    Returns (start_day, start_cash, {day: (cash, {symbol: qty})}) — the
    end-of-day book for every day that had a trade, from the last balance
    reset onward. start_day is the day the current run began and start_cash
    the cash it began with (both None if no trades).
    """
    rows = sorted(trades, key=lambda t: _ts(t["timestamp"]))
    cash, holdings = None, {}
    start_day, start_cash, book = None, None, {}
    for t in rows:
        qty, price = float(t["qty"]), float(t["price"])
        fee, after = float(t.get("fee") or 0), float(t["cash_after"])
        side = str(t["side"]).lower()
        before = after + qty * price + fee if side == "buy" else after - qty * price + fee
        if cash is None or abs(before - cash) > max(1.0, 0.2 * abs(cash)):
            # first trade, or the cash doesn't follow on: a balance reset
            holdings = {}
            start_day = _ts(t["timestamp"]).date()
            start_cash = round(before, 2)
            book = {}
        sym = t["symbol"]
        if side == "buy":
            holdings[sym] = holdings.get(sym, 0.0) + qty
        else:
            holdings[sym] = max(0.0, holdings.get(sym, 0.0) - qty)
            if holdings[sym] < 1e-12:
                holdings.pop(sym)
        cash = after
        book[_ts(t["timestamp"]).date()] = (cash, dict(holdings))
    return start_day, start_cash, book


def equity_series(book, start_day, closes, end_day, starting_balance, crypto, start_cash=None):
    """
    Daily equity from start_day to end_day. closes: DataFrame of daily closes,
    one column per Yahoo symbol. Days with no trade carry the last book
    forward; prices are forward-filled over weekends and holidays.
    """
    import pandas as pd

    freq = "D" if crypto else "B"
    days = pd.date_range(start_day, end_day, freq=freq)
    if closes is not None and len(closes):
        closes = closes.copy()
        closes.index = pd.to_datetime(closes.index).tz_localize(None).normalize()
        closes = closes[~closes.index.duplicated(keep="last")]
        closes = closes.reindex(closes.index.union(days)).sort_index().ffill().reindex(days)

    trade_days = sorted(book)
    cash, holdings = starting_balance, {}
    values, i, missing = [], 0, set()
    for d in days:
        while i < len(trade_days) and pd.Timestamp(trade_days[i]) <= d:
            cash, holdings = book[trade_days[i]]
            i += 1
        held = 0.0
        for sym, q in holdings.items():
            col = yahoo_symbol(sym)
            px = closes[col].get(d) if closes is not None and col in closes else None
            if px is not None and px == px:  # not NaN
                held += q * float(px)
            else:
                missing.add(col)  # never value a holding at 0: the caller skips this card
        values.append(cash + held)
    out = pd.Series(values, index=days, name="equity")
    if start_cash is not None and len(out):
        # anchor on the cash the run started with, so day one's fill counts and the
        # total return matches the live balance against the starting balance
        prev = days[0] - (pd.Timedelta(days=1) if crypto else pd.offsets.BDay(1))
        out = pd.concat([pd.Series([float(start_cash)], index=[prev]), out]).rename("equity")
    out.attrs["missing_prices"] = sorted(missing)
    return out


def _download_closes(symbols, start, end):
    import pandas as pd
    import yfinance as yf

    if not symbols:
        return pd.DataFrame()
    day = lambda d: pd.Timestamp(d).strftime("%Y-%m-%d")  # yfinance wants plain dates, not "... 00:00:00"
    data = yf.download(sorted(symbols), start=day(start), end=day(end), interval="1d",
                       auto_adjust=True, progress=False, threads=False)
    close = data["Close"] if "Close" in data else data
    if isinstance(close, pd.Series):
        close = close.to_frame(sorted(symbols)[0])
    return close


def headline(returns, equity):
    import quantstats as qs

    return {
        "days": int(len(returns)),
        "total_return_pct": round((equity.iloc[-1] / equity.iloc[0] - 1) * 100, 2),
        "max_drawdown_pct": round(abs(float(qs.stats.max_drawdown(returns))) * 100, 2),
        "sharpe": round(float(qs.stats.sharpe(returns)), 2),
        "sortino": round(float(qs.stats.sortino(returns)), 2),
        "best_day_pct": round(float(returns.max()) * 100, 2),
        "worst_day_pct": round(float(returns.min()) * 100, 2),
        "win_days_pct": round(float(qs.stats.win_rate(returns)) * 100, 1),
    }


def golive_row(name, equity, bench_close, end_day, costs_since, min_days, note=None):
    """
    Go-live scorecard for one agent: has it beaten just holding its market,
    after real costs, for at least min_days? The clock only counts days on
    real costs (from costs_since, or the agent's later balance reset).
    """
    import pandas as pd

    since = pd.Timestamp(costs_since)
    row = {"agent": name, "need_days": min_days}
    if equity is None or not len(equity):
        days = max(0, (pd.Timestamp(end_day) - since).days)
        row.update(days=days, status=note or "no data yet", ready=False)
        return row
    start = max(since, equity.index[0])
    days = max(0, (pd.Timestamp(end_day) - start).days)
    base = equity[equity.index <= start]
    base_v = float(base.iloc[-1]) if len(base) else float(equity.iloc[0])
    ret = float(equity.iloc[-1]) / base_v - 1 if base_v else 0.0
    row.update(days=days, since=str(start.date()), return_pct=round(ret * 100, 2))
    if bench_close is not None and bench_close.notna().any():
        b = bench_close.copy()
        b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
        b = b.reindex(b.index.union(equity.index)).ffill()
        b_base = b[b.index <= start].dropna()
        b_end = b.dropna()
        if len(b_base) and len(b_end):
            row["benchmark_return_pct"] = round((float(b_end.iloc[-1]) / float(b_base.iloc[-1]) - 1) * 100, 2)
    beats = "benchmark_return_pct" in row and row["return_pct"] > row["benchmark_return_pct"]
    row["beats_market"] = bool(beats)
    row["ready"] = bool(beats and days >= min_days)
    if row["ready"]:
        row["status"] = "passed: beat the market after costs for 3 months"
    elif days < min_days:
        behind = "benchmark_return_pct" in row and row["return_pct"] < row["benchmark_return_pct"]
        row["status"] = f"not yet: {days} of {min_days} days" + (", behind the market so far" if behind else "")
    else:
        row["status"] = "behind the market after costs"
    return row


def build_cards(store, agents_by_name, now=None, out_dir=OUT_DIR):
    """Returns {"cards": [...], "golive": [...], "errors": [...]}. Never raises."""
    import pandas as pd
    try:
        from config import REAL_COSTS_SINCE, GO_LIVE_MIN_DAYS
    except Exception:
        REAL_COSTS_SINCE, GO_LIVE_MIN_DAYS = "2026-12-23", 90

    now = now or datetime.now(timezone.utc)
    end_day = now.date()
    cards, golive, errors = [], [], []
    os.makedirs(out_dir, exist_ok=True)

    try:
        import quantstats as qs
        qs.extend_pandas()
    except Exception as e:
        return {"cards": [], "golive": [], "errors": [f"QuantStats not available: {e}"]}

    for name, cfg in sorted(agents_by_name.items()):
        try:
            trades = store.trades_for_agent(name)
            start_day, start_cash, book = rebuild_daily_book(trades, cfg.starting_balance)
            if start_day is None:
                cards.append({"agent": name, "note": "no trades yet"})
                golive.append(golive_row(name, None, None, end_day, REAL_COSTS_SINCE, GO_LIVE_MIN_DAYS, "no trades yet"))
                continue
            window_start = (pd.Timestamp(end_day) - pd.Timedelta(days=LOOKBACK_DAYS)).date()
            if start_day < window_start:
                start_day, start_cash = window_start, None   # clipped: start from that day's value
            syms = {yahoo_symbol(s) for _, (_, h) in book.items() for s in h} | {yahoo_symbol(s) for s in cfg.symbols}
            bench_sym = BENCHMARKS.get(name)
            download = syms | ({bench_sym} if bench_sym and bench_sym != EQUAL_WEIGHT_BENCH else set())
            closes = _download_closes(download, pd.Timestamp(start_day) - pd.Timedelta(days=10),
                                      pd.Timestamp(end_day) + pd.Timedelta(days=1))
            if bench_sym == EQUAL_WEIGHT_BENCH and closes is not None and len(closes):
                cols = [yahoo_symbol(s) for s in cfg.symbols if yahoo_symbol(s) in closes]
                if cols:
                    daily = closes[cols].ffill().pct_change().mean(axis=1).fillna(0.0)
                    closes[EQUAL_WEIGHT_BENCH] = (1 + daily).cumprod()
            equity = equity_series(book, start_day, closes, end_day, cfg.starting_balance, is_crypto(cfg), start_cash)
            if equity.attrs.get("missing_prices"):
                note = "no prices for " + ", ".join(equity.attrs["missing_prices"])
                cards.append({"agent": name, "note": note})
                golive.append(golive_row(name, None, None, end_day, REAL_COSTS_SINCE, GO_LIVE_MIN_DAYS, note))
                continue
            bench_close = closes[bench_sym] if bench_sym and bench_sym in closes else None
            golive.append(golive_row(name, equity, bench_close, end_day, REAL_COSTS_SINCE, GO_LIVE_MIN_DAYS))
            returns = equity.pct_change().dropna()
            if len(returns) < MIN_DAYS:
                cards.append({"agent": name, "note": f"only {len(returns)} day(s) of trading so far, needs {MIN_DAYS}"})
                continue

            card = {"agent": name, **headline(returns, equity),
                    "from": str(equity.index[0].date()), "to": str(equity.index[-1].date()),
                    "equity": _points(equity)}
            bench = None
            if bench_sym and bench_sym in closes and closes[bench_sym].notna().any():
                b = closes[bench_sym].copy()
                b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
                bench = b.reindex(b.index.union(equity.index)).ffill().reindex(equity.index).pct_change().dropna()
                card["benchmark"] = bench_sym
                card["benchmark_return_pct"] = round(float((1 + bench).prod() - 1) * 100, 2)
                card["benchmark_equity"] = _points(float(equity.iloc[0]) * (1 + bench).cumprod())

            path = os.path.join(out_dir, f"{name}.html")
            qs.reports.html(returns, benchmark=bench, output=path,
                            title=f"Rade.XT {name} (paper) - {end_day}",
                            periods_per_year=365 if is_crypto(cfg) else 252)
            card["file"] = path
            cards.append(card)
        except Exception as e:
            errors.append(f"{name}: {e}")
    return {"cards": cards, "golive": golive, "errors": errors}


def _points(series):
    """[[date, value], ...] thinned to at most MAX_POINTS for the dashboard chart."""
    step = max(1, -(-len(series) // MAX_POINTS))
    pts = series.iloc[::step]
    if pts.index[-1] != series.index[-1]:
        pts = series.iloc[list(range(0, len(series), step)) + [len(series) - 1]]
    return [[str(d.date()), round(float(v), 4)] for d, v in pts.items()]


def write_dashboard_json(cards, night_report=None, path=DASHBOARD_JSON, now=None):
    """Small JSON the dashboard reads straight from GitHub. Full HTML cards stay in the run artifact."""
    now = now or datetime.now(timezone.utc)
    run = os.getenv("GITHUB_RUN_ID")
    run_url = (f"{os.getenv('GITHUB_SERVER_URL', 'https://github.com')}/{os.getenv('GITHUB_REPOSITORY')}/actions/runs/{run}"
               if run and os.getenv("GITHUB_REPOSITORY") else None)
    payload = {
        "generated_utc": now.strftime("%Y-%m-%d %H:%M"),
        "paper_only": True,
        "full_cards_url": run_url,
        "cards": [{k: v for k, v in c.items() if k != "file"} for c in (cards.get("cards") or [])],
        "golive": cards.get("golive") or [],
        "errors": cards.get("errors") or [],
    }
    if night_report:
        payload["night_run"] = {
            "status": night_report.get("status"),
            "summary": night_report.get("summary"),
            "needs_you": night_report.get("needs_you") or [],
        }
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(payload, f, indent=1, default=str)
    return path


def summary_line(cards):
    parts = []
    for c in cards:
        if "total_return_pct" in c:
            parts.append(f"{c['agent']} {c['total_return_pct']:+.1f}% (worst drop {c['max_drawdown_pct']:.1f}%)")
    return ("report cards: " + ", ".join(parts)) if parts else ""
