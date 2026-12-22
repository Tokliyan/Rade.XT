"""
Builds the price files that judge.py reads, from free Yahoo Finance data (yfinance, no key).

The video used Dukascopy prices that it can't share. This swaps in the closest free version:

    judge name   Yahoo ticker   timeframe   used by
    QQQ          QQQ            D1          Grok
    US500        ^GSPC          D1, M5      Gemini (D1), ChatGPT (M5), the buy-and-hold benchmark
    JP225        ^N225          D1          Gemini
    XAUUSD       GC=F           D1          Gemini (gold futures stand in for spot gold)
    DE40         ^GDAXI         M5          ChatGPT
    USDJPY       JPY=X          M5          Claude
    EURUSD       EURUSD=X       M5          Claude
    fx_daily     EURUSD=X, JPY=X            turns yen and euro results into US dollars

Daily bars go back to 2012, so Grok's and Gemini's tests cover the same years as the video.
Yahoo keeps 5-minute bars for 60 days only. So every run also adds the new 5-minute bars to
cache/ (one csv per market per month), and the intraday history grows from the first run on.

Usage:  python fetch_data.py --out data          (writes data/<MARKET>_<TF>.csv and data/fx_daily.csv)
"""
import argparse
import os
import shutil
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
NY = "America/New_York"

DAILY = {"QQQ": "QQQ", "US500": "^GSPC", "JP225": "^N225", "XAUUSD": "GC=F"}
INTRADAY = {"USDJPY": "JPY=X", "EURUSD": "EURUSD=X", "US500": "^GSPC", "DE40": "^GDAXI"}
FX = {"EUR": "EURUSD=X", "JPY": "JPY=X"}
DAILY_START = "2011-01-01"   # a year before 2012, so the 200-day average is ready when the training years start


def _download(ticker, tries=3, **kw):
    import yfinance as yf
    last = None
    for i in range(tries):
        try:
            d = yf.Ticker(ticker).history(auto_adjust=False, actions=False, **kw)
            if d is not None and not d.empty:
                d.columns = [str(c).lower() for c in d.columns]
                return d[["open", "high", "low", "close"] + (["volume"] if "volume" in d.columns else [])]
            last = "empty"
        except Exception as e:  # Yahoo is flaky now and then: wait and try again
            last = e
        time.sleep(3 * (i + 1))
    raise RuntimeError(f"{ticker}: no data ({last})")


def _clean(d):
    d = d.dropna(subset=["open", "high", "low", "close"])
    d = d[(d[["open", "high", "low", "close"]] > 0).all(axis=1)].copy()
    # Yahoo sometimes gives a high below the open or close (rounding): widen it so the bar is consistent
    d["high"] = d[["open", "high", "low", "close"]].max(axis=1)
    d["low"] = d[["open", "high", "low", "close"]].min(axis=1)
    if "volume" not in d.columns:
        d["volume"] = 0.0
    return d


def daily_bars(ticker, now_utc):
    """Daily bars stamped as judge.py wants: a day's bar opens at 17:00 New York on the calendar day before
    and closes at 17:00 New York on its own day. A day whose bar hasn't closed yet is left out."""
    d = _clean(_download(ticker, start=DAILY_START, interval="1d"))
    days = pd.DatetimeIndex(d.index).tz_localize(None).normalize()
    opens = (days - pd.Timedelta(days=1) + pd.Timedelta(hours=17)).tz_localize(
        NY, ambiguous=np.ones(len(days), dtype=bool), nonexistent="shift_forward").tz_convert("UTC")
    closes = opens + pd.Timedelta(days=1)
    d.index = opens
    d = d[np.asarray(closes <= now_utc)]
    d = d[~d.index.duplicated(keep="last")].sort_index()
    return d


def intraday_bars(ticker, now_utc):
    """The last 60 days of 5-minute bars in UTC, without the bar that is still running."""
    d = _clean(_download(ticker, period="60d", interval="5m"))
    idx = pd.DatetimeIndex(d.index)
    idx = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
    d.index = idx
    d = d[np.asarray(idx + pd.Timedelta(minutes=5) <= now_utc)]
    d = d[d.index.minute % 5 == 0]
    return d[~d.index.duplicated(keep="last")].sort_index()


def _write(df, path):
    out = df[["open", "high", "low", "close", "volume"]].copy()
    out.insert(0, "time", pd.DatetimeIndex(out.index).tz_convert("UTC").strftime("%Y-%m-%d %H:%M:%S"))
    out.to_csv(path, index=False, float_format="%.6f")


def _read_cache(market):
    parts = sorted(f for f in os.listdir(CACHE) if f.startswith(f"{market}_M5_") and f.endswith(".csv")) \
        if os.path.isdir(CACHE) else []
    frames = [pd.read_csv(os.path.join(CACHE, f)) for f in parts]
    if not frames:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    d = pd.concat(frames)
    d.index = pd.to_datetime(d.pop("time"), utc=True)
    return d


def update_cache(market, fresh):
    """Adds new 5-minute bars to cache/<MARKET>_M5_<YYYY-MM>.csv. A bar already in the cache is kept as it
    was, so a later download can't rewrite history. Returns every cached bar."""
    old = _read_cache(market)
    new = fresh[~fresh.index.isin(old.index)]
    allb = pd.concat([old, new]).sort_index()
    allb = allb[~allb.index.duplicated(keep="first")]
    os.makedirs(CACHE, exist_ok=True)
    months = allb.index.strftime("%Y-%m")
    for m in sorted(set(new.index.strftime("%Y-%m"))):
        _write(allb[months == m], os.path.join(CACHE, f"{market}_M5_{m}.csv"))
    return allb


def fx_daily(now_utc):
    cols = {}
    for code, tkr in FX.items():
        d = _clean(_download(tkr, start=DAILY_START, interval="1d"))
        s = d["close"]
        s.index = pd.DatetimeIndex(s.index).tz_localize(None).normalize()
        cols[code] = 1.0 / s if tkr == "JPY=X" else s      # JPY=X is yen per dollar: one yen in dollars is 1/that
    fx = pd.DataFrame(cols).sort_index().ffill().dropna()
    fx = fx[~fx.index.duplicated(keep="last")]
    fx = fx[fx.index < now_utc.tz_localize(None).normalize()]  # today's rate isn't final yet
    out = fx.copy()
    out.insert(0, "date", out.index.strftime("%Y-%m-%d"))
    return out


def build(out_dir, now_utc=None, skip_intraday=False):
    now_utc = now_utc or pd.Timestamp.now(tz="UTC")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copy(os.path.join(HERE, "markets.csv"), os.path.join(out_dir, "markets.csv"))   # the video's trading costs
    report = {}
    fx_daily(now_utc).to_csv(os.path.join(out_dir, "fx_daily.csv"), index=False, float_format="%.8f")
    for market, tkr in DAILY.items():
        try:
            d = daily_bars(tkr, now_utc)
            _write(d, os.path.join(out_dir, f"{market}_D1.csv"))
            report[f"{market}_D1"] = f"{d.index[0]:%Y-%m-%d} to {d.index[-1]:%Y-%m-%d}, {len(d)} bars"
        except Exception as e:
            report[f"{market}_D1"] = f"FAILED: {e}"
    for market, tkr in INTRADAY.items():
        try:
            fresh = pd.DataFrame() if skip_intraday else intraday_bars(tkr, now_utc)
            d = update_cache(market, fresh) if len(fresh) else _read_cache(market)
            if len(d):
                _write(d, os.path.join(out_dir, f"{market}_M5.csv"))
                report[f"{market}_M5"] = f"{d.index[0]:%Y-%m-%d} to {d.index[-1]:%Y-%m-%d}, {len(d)} bars"
            else:
                report[f"{market}_M5"] = "no bars"
        except Exception as e:
            report[f"{market}_M5"] = f"FAILED: {e}"
    for k, v in report.items():
        print(f"[data] {k:10s} {v}")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=os.path.join(HERE, "data"))
    a = p.parse_args()
    build(a.out)
