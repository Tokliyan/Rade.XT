"""
Strategy layer.

A "strategy" is just a function: DataFrame of candles -> Signal.
Swap SmaCrossStrategy out for your own idea by matching the same
interface (a `generate_signal(df)` method returning "BUY"/"SELL"/"HOLD").

IMPORTANT: SmaCrossStrategy below is a well-known textbook example
(moving-average crossover), included so the bot has something to run
out of the box. It is not a profitable strategy on its own — on most
assets, most of the time, it roughly breaks even before fees and loses
after them. Treat it as a template to build on and backtest, not
something to trade with real money as-is.
"""

from dataclasses import dataclass
import numpy as np
import pandas as pd


@dataclass
class SmaCrossStrategy:
    fast_period: int = 10
    slow_period: int = 30

    def generate_signal(self, df: pd.DataFrame) -> str:
        if len(df) < self.slow_period + 1:
            return "HOLD"

        fast = df["close"].rolling(self.fast_period).mean()
        slow = df["close"].rolling(self.slow_period).mean()

        prev_diff = fast.iloc[-2] - slow.iloc[-2]
        curr_diff = fast.iloc[-1] - slow.iloc[-1]

        if prev_diff <= 0 and curr_diff > 0:
            return "BUY"
        if prev_diff >= 0 and curr_diff < 0:
            return "SELL"
        return "HOLD"


@dataclass
class RsiMeanReversionStrategy:
    """
    A second, genuinely different approach from SmaCrossStrategy: instead
    of following momentum, this bets that a price that's moved too far
    too fast will snap back. Same caveat as the other strategy — a
    reasonable template to test and refine, not a guaranteed edge.
    """
    period: int = 14
    oversold: float = 30.0
    overbought: float = 70.0

    def generate_signal(self, df: pd.DataFrame) -> str:
        if len(df) < self.period + 1:
            return "HOLD"

        delta = df["close"].diff()
        gains = delta.clip(lower=0).rolling(self.period).mean()
        losses = (-delta.clip(upper=0)).rolling(self.period).mean()

        rs = gains / losses.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        last_rsi = rsi.iloc[-1]

        if pd.isna(last_rsi):
            return "HOLD"
        if last_rsi < self.oversold:
            return "BUY"
        if last_rsi > self.overbought:
            return "SELL"
        return "HOLD"


@dataclass
class NewsSentimentStrategy:
    """
    Instead of reading price patterns, this reads recent news headlines
    for news_symbol and asks Claude to classify overall sentiment,
    mapping that straight to BUY/SELL/HOLD. Same generate_signal(df)
    interface as every other strategy — df is accepted but not used for
    the decision itself, only price/risk management still uses it
    upstream in main.py.

    This is the one strategy in the project that costs real money per
    call (a Claude API request) — see README for the actual $/month
    estimate and why it runs on its own, less-frequent schedule.
    """
    news_symbol: str   # yfinance-style ticker for news, e.g. "WES.AX" or "BTC-USD"
    max_headlines: int = 8

    def generate_signal(self, df) -> str:
        from news_feed import fetch_recent_headlines, classify_sentiment
        try:
            headlines = fetch_recent_headlines(self.news_symbol, self.max_headlines)
        except Exception as e:
            print(f"[{self.news_symbol}] headline fetch failed, defaulting to HOLD: {e}")
            return "HOLD"
        return classify_sentiment(headlines)


# ---------------------------------------------------------------------------
# Daily "target weight" rules (from 2 Jan 2027, picked by Harsh from the
# Upgrade lab: research/upgrade_lab/results/lab.md). Same rules as the lab's
# r_hold / r_donchian / r_trend_voltarget, so live paper trading matches what
# was tested. main.py sees target_weight() and, for these agents:
#   - reads DAILY candles and only ever uses COMPLETED days (today's
#     unfinished candle is dropped), so a decision made on day t's close is
#     traded on day t+1, like the lab's "signal on the close, fill next open"
#   - sizes each symbol's slice of money to the weight (0..1), no 3%/6%
#     stop/target (the rules exit on their own signal)
# generate_signal() still works (BUY when the weight is above 0, else SELL)
# so the older replay tools keep running.
# ---------------------------------------------------------------------------

def completed_daily(df: pd.DataFrame, now=None) -> pd.DataFrame:
    """Drops today's unfinished daily candle (today in the candles' own time
    zone, UTC if they have none)."""
    if df.empty:
        return df
    idx = pd.DatetimeIndex(df.index)
    tz = idx.tz
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    if now.tzinfo is None:
        now = now.tz_localize("UTC")
    today = now.tz_convert(tz).normalize() if tz is not None else now.tz_convert("UTC").tz_localize(None).normalize()
    return df[idx.normalize() < today]


def _on_off(enter: np.ndarray, exit_: np.ndarray) -> np.ndarray:
    w, on = np.zeros(len(enter)), False
    for i in range(len(enter)):
        if not on and enter[i]:
            on = True
        elif on and exit_[i]:
            on = False
        w[i] = 1.0 if on else 0.0
    return w


class _WeightStrategy:
    daily = True            # main.py: fetch daily candles for this agent
    history_days = 420      # enough for a 200-day average + 60-day volatility + weekly checks

    def weights(self, df: pd.DataFrame, now=None) -> pd.Series:   # pragma: no cover - interface
        raise NotImplementedError

    def target_weight(self, df: pd.DataFrame, now=None) -> float:
        done = completed_daily(df, now)
        if done.empty:
            return 0.0
        w = self.weights(done, now)
        v = float(w.iloc[-1]) if len(w) else 0.0
        return 0.0 if np.isnan(v) else max(0.0, min(1.0, v))

    def generate_signal(self, df: pd.DataFrame) -> str:
        return "BUY" if self.target_weight(df) > 0 else "SELL"


@dataclass
class HoldStrategy(_WeightStrategy):
    """Just hold: buy once, never sell (lab: 'hold')."""
    history_days: int = 30

    def weights(self, df, now=None):
        return pd.Series(1.0, index=df.index)


@dataclass
class DonchianBreakoutStrategy(_WeightStrategy):
    """Buy a new 55-day closing high, sell a new 20-day closing low (lab: 'donchian_55_20')."""
    entry_days: int = 55
    exit_days: int = 20
    history_days: int = 200

    def weights(self, df, now=None):
        c = df["close"]
        hi = c.shift(1).rolling(self.entry_days).max()
        lo = c.shift(1).rolling(self.exit_days).min()
        return pd.Series(_on_off((c > hi).to_numpy(), (c < lo).to_numpy()), index=df.index)


@dataclass
class TrendVolTargetStrategy(_WeightStrategy):
    """Hold only while the price is above its 200-day average (2% band either
    side, looked at once a week on the week's last completed day), with the
    position shrunk when the asset is wild: weight = min(1, 40% / the last 60
    days' yearly volatility), in 25% steps (lab: 'trend_voltarget')."""
    sma_days: int = 200
    band: float = 0.02
    vol_target: float = 0.40
    vol_days: int = 60
    history_days: int = 420

    def weights(self, df, now=None):
        c = df["close"]
        m = c.rolling(self.sma_days, min_periods=self.sma_days).mean()
        enter = (c > m * (1 + self.band)) & m.notna()
        exit_ = c < m * (1 - self.band)
        wk = pd.Series(pd.DatetimeIndex(df.index).tz_localize(None).to_period("W") if pd.DatetimeIndex(df.index).tz is not None
                       else pd.DatetimeIndex(df.index).to_period("W"), index=df.index)
        last = (wk != wk.shift(-1)).to_numpy().copy()
        # The newest completed day only counts as its week's last day once that week is over.
        now_ts = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
        if now_ts.tzinfo is None:
            now_ts = now_ts.tz_localize("UTC")
        now_week = now_ts.tz_convert("UTC").tz_localize(None).to_period("W")
        if len(last) and wk.iloc[-1] >= now_week:
            last[-1] = False
        base = _on_off((enter.to_numpy() & last), (exit_.to_numpy() & last))
        idx = pd.DatetimeIndex(df.index)
        ann = 365 if (idx.dayofweek >= 5).any() else 252
        vol = c.pct_change().rolling(self.vol_days).std() * np.sqrt(ann)
        raw = (self.vol_target / vol).clip(upper=1.0).fillna(0.0)
        step = (raw * 4).round() / 4
        return pd.Series(base, index=df.index) * step
