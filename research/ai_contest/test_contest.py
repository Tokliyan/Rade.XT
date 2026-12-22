"""
Self-test with fake markets, no internet: Yahoo is replaced by random prices in Yahoo's own shape, then the whole
pipeline runs (fetch_data -> judge.py -> scoreboard). It checks the plumbing, not whether any strategy works.

Usage:  python test_contest.py
"""
import os
import shutil
import sys
import tempfile
import zlib

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_data  # noqa: E402
import run_contest  # noqa: E402

ZONES = {"^N225": "Asia/Tokyo", "^GDAXI": "Europe/Berlin", "JPY=X": "Europe/London", "EURUSD=X": "Europe/London"}
LEVEL = {"QQQ": 300.0, "^GSPC": 4000.0, "^N225": 30000.0, "GC=F": 2000.0, "^GDAXI": 16000.0,
         "JPY=X": 150.0, "EURUSD=X": 1.10}
NOW = pd.Timestamp("2027-01-08 23:00", tz="UTC")


def _ohlc(n, level, vol, rng):
    close = level * np.exp(np.cumsum(rng.normal(0, vol, n)))
    open_ = np.r_[level, close[:-1]] * np.exp(rng.normal(0, vol / 4, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, vol / 2, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, vol / 2, n)))
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": 1.0})


def fake_download(ticker, tries=3, **kw):
    rng = np.random.default_rng(zlib.crc32(ticker.encode()))
    zone = ZONES.get(ticker, "America/New_York")
    if kw.get("interval") == "1d":
        days = pd.bdate_range(kw.get("start", "2011-01-01"), NOW.tz_localize(None).normalize())
        d = _ohlc(len(days), LEVEL[ticker], 0.01, rng)
        d.index = days.tz_localize(zone)
        return _lower(d)
    # 5-minute bars, last 40 days. FX trades around the clock, indices only in their session.
    idx = pd.date_range(NOW - pd.Timedelta(days=40), NOW, freq="5min", tz="UTC")
    idx = idx[idx.dayofweek < 5]
    if ticker == "^GSPC":
        loc = idx.tz_convert("America/New_York")
        idx = idx[((loc.hour * 60 + loc.minute) >= 570) & ((loc.hour * 60 + loc.minute) < 960)]
    elif ticker == "^GDAXI":
        loc = idx.tz_convert("Europe/Berlin")
        idx = idx[((loc.hour * 60 + loc.minute) >= 540) & ((loc.hour * 60 + loc.minute) < 1050)]
    d = _ohlc(len(idx), LEVEL[ticker], 0.0008, rng)
    d.index = idx.tz_convert(zone)
    return _lower(d)


def _lower(d):
    d = d.copy()
    d.columns = [c.lower() for c in d.columns]
    return d


def main():
    tmp = tempfile.mkdtemp(prefix="contest_test_")
    real_download, real_cache = fetch_data._download, fetch_data.CACHE
    try:
        fetch_data._download = fake_download
        fetch_data.CACHE = os.path.join(tmp, "cache")
        data = os.path.join(tmp, "data")
        rep = fetch_data.build(data, now_utc=NOW)
        assert not any("FAILED" in v for v in rep.values()), rep
        # A second run must keep the cache as it was and add nothing twice.
        before = len(pd.read_csv(os.path.join(data, "USDJPY_M5.csv")))
        fetch_data.build(data, now_utc=NOW)
        assert len(pd.read_csv(os.path.join(data, "USDJPY_M5.csv"))) == before
        # Daily bars open at 17:00 New York the day before (21:00 or 22:00 UTC).
        t = pd.to_datetime(pd.read_csv(os.path.join(data, "QQQ_D1.csv"))["time"])
        assert set(t.dt.hour) <= {21, 22}, set(t.dt.hour)

        run_contest.PAPER_START = "2026-12-28"
        res = run_contest.run_all(data, now=NOW.to_pydatetime())
        for s, r in res["strategies"].items():
            assert "error" not in r, (s, r)
            for k in ("unseen", "unseen_double_costs", "paper"):
                assert "error" not in r[k], (s, k, r[k])
            print(f"{s:8s} unseen trades={r['unseen']['trades']:5d}  calmar={r['unseen']['calmar']}  "
                  f"paper trades={r['paper']['trades']}")
        # Fees must go up when costs double.
        for s, r in res["strategies"].items():
            if r["unseen"]["trades"]:
                assert r["unseen_double_costs"]["fees_usd"] >= r["unseen"]["fees_usd"], s
        assert res["strategies"]["grok"]["training"]["trades"] > 0
        md = run_contest.scoreboard_md(res)
        assert "Calmar" in md
        print("\nself-test passed")
    finally:
        fetch_data._download, fetch_data.CACHE = real_download, real_cache
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
