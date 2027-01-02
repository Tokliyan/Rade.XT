"""
Event lab (paper research only) - step 1 of the "AI research team" idea.

The video's quant agent looks at hard numbers on event days: trading volume
against its 30-day average, and reported earnings against analyst estimates.
Before building any agents around that, this asks the plain question on real
history: did those event days tell you anything about the next 20 trading days
on big ASX stocks, after real costs, compared with just holding them?

Fixed before running (nothing tuned):
  - 15 big ASX stocks (today's large caps: that's hindsight, it flatters holding
    AND the rules equally, but means these all survived)
  - volume spike = volume at least 2x its previous 30-day average
  - every event is traded from the NEXT day's open and held 20 trading days
  - costs: $3 a trade + 0.05% spread, on a $10,000 account split 15 ways
  - holdout = 2025-01-01 to today

Signals:
  spike_up       big-volume day that closed up        -> buy, hold 20 days
  spike_down     big-volume day that closed down      -> buy the dip, hold 20 days
  spike_up_trend spike_up while above the 200-day average
  earn_beat      reported earnings beat the estimate  -> buy, hold 20 days (where Yahoo has data)
  earn_miss      reported earnings missed             -> buy, hold 20 days (for contrast)

Two views:
  1. Event study: average 20-day return after each kind of event MINUS the
     stock's average 20-day return on any day (so a rising market doesn't count
     as an edge), with how often it was positive and a t-stat. Older vs holdout.
  2. Portfolio: a $10,000 account that only holds a stock for 20 days after its
     event, against holding all 15 the whole time.

Never places orders, never touches Supabase or the live agents.
"""
import argparse
import json
import math
import os
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_lab as lab  # noqa: E402

WATCHLIST = ["CBA.AX", "BHP.AX", "CSL.AX", "NAB.AX", "WBC.AX", "ANZ.AX", "WES.AX", "MQG.AX",
             "FMG.AX", "RIO.AX", "TLS.AX", "WOW.AX", "GMG.AX", "TCL.AX", "WDS.AX"]
WATCHLISTS = {
    "asx": WATCHLIST,
    # 15 big US stocks across sectors (today's giants: hindsight, as with the ASX list)
    "us": ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "JNJ", "XOM", "PG",
           "V", "UNH", "HD", "KO", "WMT"],
}
TITLES = {"asx": "15 big ASX stocks", "us": "15 big US stocks"}
HOLD_DAYS = 20
SPIKE = 2.0
VOL_DAYS = 30
FEE_FLAT, SLIP = 3.0, 0.0005
BALANCE = 10_000.0
HOLDOUT = pd.Timestamp(lab.HOLDOUT_START)


def fetch(sym, start="2008-01-01", tries=3):
    import yfinance as yf
    last = None
    for i in range(tries):
        try:
            df = yf.Ticker(sym).history(start=start, interval="1d", auto_adjust=True)
            if len(df):
                df.columns = [c.lower() for c in df.columns]
                df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
                df = df[["open", "high", "low", "close", "volume"]].dropna()
                return df[(df["close"] > 0) & (df["open"] > 0)]
        except Exception as e:  # pragma: no cover - network
            last = e
        time.sleep(3 * (i + 1))
    raise RuntimeError(f"no data for {sym}: {last}")


def fetch_earnings(sym):
    """Reported vs estimated EPS by date from Yahoo, or an empty frame."""
    import yfinance as yf
    try:
        e = yf.Ticker(sym).get_earnings_dates(limit=100)
    except Exception:
        return pd.DataFrame()
    if e is None or e.empty:
        return pd.DataFrame()
    e = e.copy()
    e.index = pd.to_datetime(e.index).tz_localize(None).normalize()
    cols = {c.lower(): c for c in e.columns}
    est, rep = cols.get("eps estimate"), cols.get("reported eps")
    if not est or not rep:
        return pd.DataFrame()
    e = e[[est, rep]].dropna()
    e.columns = ["estimate", "reported"]
    return e


# ------------------------------------------------------------------ signals (decided at day t's close)

def events(df, earn=None):
    v, c = df["volume"], df["close"]
    avg = v.shift(1).rolling(VOL_DAYS, min_periods=VOL_DAYS).mean()
    spike = (v >= SPIKE * avg) & avg.notna() & (avg > 0)
    up, down = c > c.shift(1), c < c.shift(1)
    above = c > c.rolling(200, min_periods=200).mean()
    ev = {
        "spike_up": spike & up,
        "spike_down": spike & down,
        "spike_up_trend": spike & up & above,
    }
    if earn is not None and len(earn):
        beat = pd.Series(False, index=df.index)
        miss = pd.Series(False, index=df.index)
        for d, row in earn.iterrows():
            # the first trading day on/after the report date (ASX reports come out before or during the session)
            i = df.index.searchsorted(d)
            if i >= len(df):
                continue
            if row["reported"] > row["estimate"]:
                beat.iloc[i] = True
            elif row["reported"] < row["estimate"]:
                miss.iloc[i] = True
        ev["earn_beat"], ev["earn_miss"] = beat, miss
    return ev


def hold_weights(flag, days=HOLD_DAYS):
    """1 for `days` trading days after each event (measured from the next day's open)."""
    f = flag.to_numpy(dtype=bool)
    w, left = np.zeros(len(f)), 0
    for i in range(len(f)):
        if f[i] and left == 0:
            left = days
        w[i] = 1.0 if left > 0 else 0.0
        if left > 0:
            left -= 1
    return pd.Series(w, index=flag.index)


def forward_returns(df, days=HOLD_DAYS):
    """Return from the next day's open to the close `days` trading days later."""
    o, c = df["open"], df["close"]
    return c.shift(-days) / o.shift(-1) - 1


# ------------------------------------------------------------------ views

def event_study(data, all_events):
    out = {}
    for kind in sorted({k for ev in all_events.values() for k in ev}):
        for part, lo, hi in (("whole", None, None), ("older", None, HOLDOUT), ("holdout", HOLDOUT, None)):
            ex = []
            for sym, df in data.items():
                if kind not in all_events[sym]:
                    continue
                fwd = forward_returns(df)
                m = fwd.notna()
                if lo is not None:
                    m &= df.index >= lo
                if hi is not None:
                    m &= df.index < hi
                base = fwd[m].mean()
                flag = all_events[sym][kind] & m
                ex += list((fwd[flag] - base).dropna())
            ex = np.array(ex)
            n = len(ex)
            out.setdefault(kind, {})[part] = {
                "events": n,
                "excess_20d_pct": round(100 * ex.mean(), 2) if n else None,
                "beat_normal_pct": round(100 * (ex > 0).mean(), 0) if n else None,
                "t_stat": round(ex.mean() / (ex.std(ddof=1) / math.sqrt(n)), 2) if n > 2 and ex.std(ddof=1) > 0 else None,
            }
    return out


def portfolio(data, all_events, kind, start, starts):
    sleeves, trades = [], []
    per = BALANCE / len(data)
    for sym, df in data.items():
        d2 = df[df.index >= max(start, starts[sym])]
        if kind == "hold":
            w = pd.Series(1.0, index=df.index)
        elif kind in all_events[sym]:
            w = hold_weights(all_events[sym][kind])
        else:
            w = pd.Series(0.0, index=df.index)
        eq, tr = lab.simulate_sleeve(d2, w, per, FEE_FLAT, 0.0, SLIP)
        sleeves.append(eq)
        trades += tr
    eq = pd.concat(sleeves, axis=1).ffill().bfill().sum(axis=1)
    return {"whole": lab.metrics(eq, trades), "older": lab.metrics(eq, trades, None, HOLDOUT),
            "holdout": lab.metrics(eq, trades, HOLDOUT, None)}


def write_md(res, path):
    L = [f"# Event lab: step 1 of the AI research team idea, {res.get('title', '15 big ASX stocks')} ({res['generated_utc']} UTC)", "",
         f"Paper research only. {res.get('title', '15 big ASX stocks')}, daily Yahoo prices (dividends included). "
         f"Volume spike = at least {SPIKE:g}x the previous {VOL_DAYS}-day average. Every event is bought at the next "
         f"day's open and held {HOLD_DAYS} trading days. Costs $3 a trade + 0.05% spread on a $10,000 account split 15 ways "
         f"(a round trip costs about 1%). Holdout = {lab.HOLDOUT_START} to today.", "",
         f"Earnings estimates from Yahoo: {res['earnings_coverage']}", "",
         "History starts: " + ", ".join(f"{k} {v}" for k, v in res["starts"].items()), "",
         "## 1. What happened in the 20 days after each kind of event", "",
         "Excess = the 20-day return after the event minus that stock's normal 20-day return. "
         "A real edge needs excess well above ~1% (the trading cost) and a t-stat above ~2.", "",
         "| Event | Events | Excess: whole | Beat normal | t-stat | Excess: older | Excess: holdout | Holdout events |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, r in res["event_study"].items():
        w, o, h = r["whole"], r["older"], r["holdout"]
        f = lambda x, s="": "-" if x is None else f"{x}{s}"
        L.append(f"| {k} | {w['events']} | {f(w['excess_20d_pct'], '%')} | {f(w['beat_normal_pct'], '%')} | "
                 f"{f(w['t_stat'])} | {f(o['excess_20d_pct'], '%')} | {f(h['excess_20d_pct'], '%')} | {h['events']} |")
    L += ["", "## 2. $10,000 account: only holding after events vs holding all 15", "",
          "| Rule | Yearly | Worst drop | Sharpe | Holdout total | Trades/yr | Win rate | Fees | ",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, r in res["portfolio"].items():
        w, h = r["whole"], r["holdout"]
        L.append(f"| {k} | {lab.fmt(w, 'cagr_pct', '%')} | {lab.fmt(w, 'max_drawdown_pct', '%')} | {lab.fmt(w, 'sharpe')} | "
                 f"{lab.fmt(h, 'total_return_pct', '%')} | {lab.fmt(w, 'trades_per_year')} | {lab.fmt(w, 'win_rate_pct', '%')} | "
                 f"${lab.fmt(w, 'fees_paid')} |")
    L += ["", "## Errors", ""] + ([f"- {e}" for e in res["errors"]] or ["none"])
    with open(path, "w") as fh:
        fh.write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--market", choices=sorted(WATCHLISTS), default="asx")
    args = ap.parse_args()
    watch = WATCHLISTS[args.market]
    suffix = "" if args.market == "asx" else f"_{args.market}"
    os.makedirs(args.out, exist_ok=True)
    res = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "paper_only": True,
           "market": args.market, "title": TITLES[args.market], "watchlist": watch, "errors": []}
    data, earn = {}, {}
    for s in watch:
        try:
            data[s] = fetch(s)
        except Exception as e:
            res["errors"].append(str(e))
            continue
        earn[s] = fetch_earnings(s)
        print(f"{s}: {len(data[s])} days from {data[s].index[0].date()}, {len(earn[s])} earnings rows")
    with_earn = {s: len(e) for s, e in earn.items() if len(e)}
    res["earnings_coverage"] = (f"{len(with_earn)} of {len(data)} stocks, {sum(with_earn.values())} reports"
                                + (f" ({', '.join(f'{s} {n}' for s, n in with_earn.items())})" if with_earn else ""))
    all_events = {s: events(df, earn.get(s)) for s, df in data.items()}
    # each stock starts once it has ~300 trading days of history (for the 200-day average)
    starts = {s: df.index[min(len(df) - 1, 300)] for s, df in data.items()}
    res["starts"] = {s: d.strftime("%Y-%m-%d") for s, d in starts.items()}
    res["event_study"] = event_study({s: df[df.index >= starts[s]] for s, df in data.items()},
                                     {s: {k: v[v.index >= starts[s]] for k, v in ev.items()} for s, ev in all_events.items()})
    kinds = ["hold"] + sorted({k for ev in all_events.values() for k in ev})
    # portfolio: stocks with a short history (later start) keep their slice in cash until they start
    start = min(starts.values())
    res["portfolio_start"] = start.strftime("%Y-%m-%d")
    res["portfolio"] = {k: portfolio(data, all_events, k, start, starts) for k in kinds}
    with open(os.path.join(args.out, f"event_lab{suffix}.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    write_md(res, os.path.join(args.out, f"event_lab{suffix}.md"))
    print(open(os.path.join(args.out, f"event_lab{suffix}.md")).read())


if __name__ == "__main__":
    main()
