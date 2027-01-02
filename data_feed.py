"""
Market data access.

get_live_ohlcv() pulls real candles via ccxt — this needs internet access
to the exchange itself (e.g. binance.com), so it only works wherever you
actually run the bot, not inside a sandboxed dev environment.

get_synthetic_ohlcv() generates a fake-but-plausible price series so you
can develop and backtest the strategy logic without hitting any API.
"""

import numpy as np
import pandas as pd


# GitHub's hosted runners sit in the US, where Binance answers HTTP 451
# ("restricted location") and refuses every request. When the configured
# exchange fails we fall back to exchanges that serve US-hosted callers.
# Paper trading only: prices differ from Binance by a fraction of a percent,
# which is fine for paper fills. The live broker (broker.py) is NOT touched
# by this; it always uses the exchange configured on the agent.
FALLBACK_EXCHANGES = ["kraken", "coinbase"]


def _source_candidates(exchange_id: str, symbol: str):
    """(exchange, symbol) pairs to try in order, de-duplicated. A USDT pair
    is also tried as the USD pair, since some fallback exchanges only list USD."""
    seen, out = set(), []
    symbols = [symbol]
    if symbol.endswith("/USDT"):
        symbols.append(symbol.replace("/USDT", "/USD"))
    for ex in [exchange_id] + FALLBACK_EXCHANGES:
        for sym in symbols:
            if (ex, sym) not in seen:
                seen.add((ex, sym))
                out.append((ex, sym))
    return out


def _with_fallback(exchange_id: str, symbol: str, fetch):
    """Calls fetch(exchange_id, symbol) for each candidate until one works.
    Raises one error naming every attempt if none do."""
    errors = []
    for ex, sym in _source_candidates(exchange_id, symbol):
        try:
            result = fetch(ex, sym)
            if (ex, sym) != (exchange_id, symbol):
                print(f"[data_feed] {symbol}: {exchange_id} unavailable, using {ex} {sym}")
            return result
        except Exception as e:  # network, geo-block, bad symbol: try the next source
            errors.append(f"{ex} {sym}: {str(e).splitlines()[0][:120] if str(e) else type(e).__name__}")
    raise RuntimeError("all data sources failed -> " + " | ".join(errors))


def get_live_ohlcv(exchange_id: str, symbol: str, timeframe: str, limit: int = 500) -> pd.DataFrame:
    return _with_fallback(exchange_id, symbol, lambda ex, sym: _fetch_ohlcv(ex, sym, timeframe, limit))


def _fetch_ohlcv(exchange_id: str, symbol: str, timeframe: str, limit: int) -> pd.DataFrame:
    import ccxt  # imported here so this file still loads without ccxt configured

    exchange_class = getattr(ccxt, exchange_id)
    exchange = exchange_class({"enableRateLimit": True})
    raw = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    if not raw:
        raise ValueError("no candles returned")
    df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    return df.set_index("timestamp")


def get_live_ohlcv_paginated(exchange_id: str, symbol: str, timeframe: str, days: int) -> pd.DataFrame:
    return _with_fallback(exchange_id, symbol, lambda ex, sym: _fetch_paginated(ex, sym, timeframe, days))


def _fetch_paginated(exchange_id: str, symbol: str, timeframe: str, days: int) -> pd.DataFrame:
    """
    Stitches together `days` worth of history from an exchange whose
    single-request limit is smaller than that. Binance caps one call at
    1000 candles — ~41 days at 1h — so 6 months (~180 days) needs about
    5 chained calls, each picking up where the last left off via ccxt's
    `since` parameter. Used for the 6-month replay tool; the regular live
    tick and weekly backtest stats don't need this much history.
    """
    import ccxt

    exchange_class = getattr(ccxt, exchange_id)
    exchange = exchange_class({"enableRateLimit": True})

    timeframe_ms = exchange.parse_timeframe(timeframe) * 1000
    since = exchange.milliseconds() - days * 24 * 60 * 60 * 1000
    now = exchange.milliseconds()
    all_candles = []
    max_calls = 20  # safety cap, not a tuning knob — 20x1000 candles at 1h is ~2.7 years, far more than ever needed

    for _ in range(max_calls):
        batch = exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=since, limit=1000)
        if not batch:
            break
        all_candles.extend(batch)
        last_ts = batch[-1][0]
        since = last_ts + timeframe_ms
        if since >= now or len(batch) < 1000:
            break

    if not all_candles:
        raise ValueError(f"No candles returned for {symbol} on {exchange_id} — check the symbol is correct.")

    df = pd.DataFrame(all_candles, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df = df.drop_duplicates(subset="timestamp").sort_values("timestamp").reset_index(drop=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    return df.set_index("timestamp")


def get_live_ohlcv_stock(ticker: str, interval: str = "1h", period: str = "1mo") -> pd.DataFrame:
    """
    Free stock candles via yfinance — an unofficial wrapper around Yahoo
    Finance, no account or API key needed. Works for ASX tickers using the
    ".AX" suffix (e.g. "CBA.AX") as well as US tickers.

    Two honest limitations: yfinance is unofficial, so it's occasionally
    flaky (Yahoo changes things without notice now and then). And outside
    market hours (ASX: ~10am-4pm AEST weekdays) this just returns whatever
    the last available bar was — not an error, just no new data, so the
    strategy will naturally see nothing has changed and do nothing until
    the market's open again.
    """
    import yfinance as yf

    df = yf.Ticker(ticker).history(period=period, interval=interval)
    if df.empty:
        raise ValueError(f"No data returned for {ticker} — check the ticker is correct and the market has traded recently.")
    df.columns = [c.lower() for c in df.columns]
    return df[["open", "high", "low", "close", "volume"]]


def get_synthetic_ohlcv(symbol: str, periods: int = 1000, seed: int | None = None,
                         start_price: float = 100.0, freq: str = "h") -> pd.DataFrame:
    """
    Generates a random-walk-with-drift price series for backtesting the
    plumbing. This is NOT real market data and has no predictive value —
    it exists purely so the bot's logic can be exercised end to end.
    """
    rng = np.random.default_rng(seed if seed is not None else abs(hash(symbol)) % (2**32))
    returns = rng.normal(loc=0.0002, scale=0.01, size=periods)
    price = start_price * np.exp(np.cumsum(returns))

    high = price * (1 + np.abs(rng.normal(0, 0.003, periods)))
    low = price * (1 - np.abs(rng.normal(0, 0.003, periods)))
    open_ = price * (1 + rng.normal(0, 0.001, periods))
    volume = rng.uniform(100, 1000, periods)

    idx = pd.date_range(end=pd.Timestamp.utcnow(), periods=periods, freq=freq)
    df = pd.DataFrame({
        "open": open_, "high": high, "low": low, "close": price, "volume": volume
    }, index=idx)
    return df


def candles_for_chart(df: pd.DataFrame, n: int = 48) -> list:
    """
    Compact the last `n` candles into [unix_seconds, open, high, low, close]
    rows so they can ride along inside agent_state.market_snapshot and be
    drawn as candlesticks on the dashboard. Pure formatting — never raises
    on odd data, just returns whatever clean rows it can.
    """
    rows = []
    try:
        tail = df.tail(n)
        for ts, r in tail.iterrows():
            t = pd.Timestamp(ts)
            if t.tzinfo is None:
                t = t.tz_localize("UTC")
            o, h, l, c = (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]))
            if any(pd.isna(x) for x in (o, h, l, c)):
                continue
            rows.append([int(t.timestamp()), round(o, 6), round(h, 6), round(l, 6), round(c, 6)])
    except Exception:
        return []
    return rows


# ------------------------------------------------------------ live quotes
# Used by main.py to price PAPER fills on live market prices (free sources only).

ASX_OPEN_MINUTES = (10 * 60, 16 * 60)   # 10:00-16:00 Sydney time, Mon-Fri
ASX_MAX_QUOTE_AGE_MIN = 40              # Yahoo's free ASX prices run ~20 min behind


def get_live_quote_crypto(exchange_id: str, symbol: str) -> dict:
    """Live bid/ask/last from the exchange's public ticker (no API key)."""
    def fetch(ex, sym):
        import ccxt
        t = getattr(ccxt, ex)({"enableRateLimit": True}).fetch_ticker(sym)
        bid, ask, last = t.get("bid"), t.get("ask"), t.get("last")
        if not (bid and ask and last):
            raise ValueError(f"{ex} {sym}: incomplete ticker")
        return {"bid": float(bid), "ask": float(ask), "last": float(last), "source": ex}
    return _with_fallback(exchange_id, symbol, fetch)


def asx_session_open(now=None) -> bool:
    """True during normal ASX trading hours (Sydney time, weekdays). Holidays are
    caught by quote freshness in get_live_quote_stock, not by a calendar."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    now = (now or datetime.now(ZoneInfo("UTC"))).astimezone(ZoneInfo("Australia/Sydney"))
    minutes = now.hour * 60 + now.minute
    return now.weekday() < 5 and ASX_OPEN_MINUTES[0] <= minutes < ASX_OPEN_MINUTES[1]


def get_live_quote_stock(ticker: str, now=None) -> dict:
    """
    Latest traded price from Yahoo's 1-minute bars (free; ~20 min delayed on
    the ASX). Raises if the market isn't open or the last bar is stale, so the
    caller makes no paper fill on an old price (nights, weekends, holidays).
    """
    import yfinance as yf
    from datetime import datetime, timezone
    now = now or datetime.now(timezone.utc)
    if not asx_session_open(now):
        raise ValueError("ASX is closed")
    bars = yf.Ticker(ticker).history(period="1d", interval="1m")
    if bars.empty:
        raise ValueError(f"no 1-minute bars for {ticker} today")
    last_ts = pd.Timestamp(bars.index[-1])
    if last_ts.tzinfo is None:
        last_ts = last_ts.tz_localize("UTC")
    age_min = (pd.Timestamp(now) - last_ts).total_seconds() / 60
    if age_min > ASX_MAX_QUOTE_AGE_MIN:
        raise ValueError(f"{ticker}: last trade {age_min:.0f} min ago (holiday or halt?)")
    return {"last": float(bars["Close"].iloc[-1]), "age_min": round(age_min, 1), "source": "yahoo"}


US_OPEN_MINUTES = (9 * 60 + 30, 16 * 60)   # 9:30-16:00 New York time, Mon-Fri


def us_session_open(now=None) -> bool:
    """True during normal US stock market hours (New York time, weekdays)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    now = (now or datetime.now(ZoneInfo("UTC"))).astimezone(ZoneInfo("America/New_York"))
    minutes = now.hour * 60 + now.minute
    return now.weekday() < 5 and US_OPEN_MINUTES[0] <= minutes < US_OPEN_MINUTES[1]


def get_live_quote_us(ticker: str, now=None) -> dict:
    """Latest US fund/stock price from Yahoo's 1-minute bars. Raises when the US market
    is closed or the last bar is stale, so no paper fill uses an old price."""
    import yfinance as yf
    from datetime import datetime, timezone
    now = now or datetime.now(timezone.utc)
    if not us_session_open(now):
        raise ValueError("US market is closed")
    bars = yf.Ticker(ticker).history(period="1d", interval="1m")
    if bars.empty:
        raise ValueError(f"no 1-minute bars for {ticker} today")
    last_ts = pd.Timestamp(bars.index[-1])
    if last_ts.tzinfo is None:
        last_ts = last_ts.tz_localize("UTC")
    age_min = (pd.Timestamp(now) - last_ts).total_seconds() / 60
    if age_min > ASX_MAX_QUOTE_AGE_MIN:
        raise ValueError(f"{ticker}: last trade {age_min:.0f} min ago (holiday or halt?)")
    return {"last": float(bars["Close"].iloc[-1]), "age_min": round(age_min, 1), "source": "yahoo"}


def crypto_regime(exchange_id: str = "binance", now=None) -> dict:
    """
    The crypto market check: risk-on when BTC's last COMPLETED daily close is
    above its 200-day average AND higher than 30 days before. Same rule as
    research/agent_variants (regime_gate). Free public candles, no API key.
    """
    df = get_live_ohlcv(exchange_id, "BTC/USDT", "1d", limit=260)
    closes = df["close"].iloc[:-1]           # drop today's unfinished candle
    if len(closes) < 201:
        raise ValueError(f"only {len(closes)} daily candles")
    last, sma200, ago30 = float(closes.iloc[-1]), float(closes.tail(200).mean()), float(closes.iloc[-31])
    on = last > sma200 and last > ago30
    return {"risk_on": on, "btc": last, "sma200": round(sma200, 2), "change_30d_pct": round((last / ago30 - 1) * 100, 2)}
