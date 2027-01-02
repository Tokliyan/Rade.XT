"""
Upgrade lab (paper research only).

Two questions, answered with data:

  1. How has each live paper agent REALLY done?  (read-only from Supabase:
     round trips, win rate, fees paid, current equity)
  2. Which changes would make the price agents better?  Replays simple,
     well-known rules on long DAILY histories from Yahoo, with the same real
     costs as config.py (ASX $3 a trade + spread, crypto 0.1% + spread), and
     judges every one against just holding the same assets.

Rules of the test, fixed before it runs:
  - Every rule uses textbook settings chosen in advance. Nothing is tuned on
    the test data, except the one walk-forward test, which only ever picks a
    setting using years BEFORE the year it trades.
  - Signals use the day's close; trades fill at the NEXT day's open, with
    spread/slippage against us and the agent's real brokerage.
  - Results are shown for the whole history, the older part, and a holdout
    (2025-01-01 to today) that no rule was designed on.
  - Shown at two account sizes: $100 (today's paper balance) and $10,000,
    because a $3 flat fee is 3% of $100 but 0.03% of $10,000.

Never places orders, never writes to Supabase, never changes the live agents,
their settings, the dashboard or the paper/live switch.
"""
import argparse
import json
import math
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from config import AGENTS_BY_NAME, ASX_BROKERAGE_FLAT, CRYPTO_FEE_PCT  # noqa: E402

HOLDOUT_START = "2025-01-01"
BALANCES = (100.0, 10_000.0)
YAHOO = {"BTC/USDT": "BTC-USD", "PAXG/USDT": "PAXG-USD"}


# ------------------------------------------------------------------ universes

@dataclass
class Universe:
    key: str
    label: str
    symbols: list
    market: str          # index used for the market filter
    fee_flat: float
    fee_pct: float
    slippage_pct: float
    agent: str = ""      # live agent this universe belongs to ("" = comparison only)


def universes():
    a = AGENTS_BY_NAME
    bc, sc, cr = a["asx_bluechip_steady"], a["asx_smallcap_growth"], a["crypto_store_of_value"]
    return [
        Universe("bluechip", "ASX blue chips (CBA, BHP)", ["CBA.AX", "BHP.AX"], "^AXJO",
                 bc.fee_flat, bc.fee_pct, bc.slippage_pct, bc.name),
        Universe("asx200_etf", "ASX 200 fund (IOZ) - comparison", ["IOZ.AX"], "^AXJO",
                 ASX_BROKERAGE_FLAT, 0.0, 0.0005),
        Universe("smallcap", "ASX lithium miners (PLS, LTR)", ["PLS.AX", "LTR.AX"], "^AXJO",
                 sc.fee_flat, sc.fee_pct, sc.slippage_pct, sc.name),
        Universe("crypto", "Bitcoin + gold token (BTC, PAXG)", ["BTC-USD", "PAXG-USD"], "BTC-USD",
                 cr.fee_flat, cr.fee_pct, cr.slippage_pct, cr.name),
        Universe("btc_only", "Bitcoin only (longer history) - comparison", ["BTC-USD"], "BTC-USD",
                 0.0, CRYPTO_FEE_PCT, 0.001),
    ]


# ------------------------------------------------------------------ data

def fetch_daily(sym, start="2008-01-01", tries=3):
    import yfinance as yf
    last = None
    for i in range(tries):
        try:
            df = yf.Ticker(sym).history(start=start, interval="1d", auto_adjust=True)
            if len(df):
                df.columns = [c.lower() for c in df.columns]
                df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
                df = df[["open", "high", "low", "close"]].dropna()
                df = df[(df["open"] > 0) & (df["close"] > 0)]
                return df[~df.index.duplicated(keep="last")]
        except Exception as e:  # pragma: no cover - network
            last = e
        time.sleep(3 * (i + 1))
    raise RuntimeError(f"no Yahoo data for {sym}: {last}")


# ------------------------------------------------------------------ indicators

def sma(s, n):
    return s.rolling(n, min_periods=n).mean()


def rsi(s, n):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


# ------------------------------------------------------------------ rules
# Each rule: (df, market_df) -> Series of target weight in [0, 1], decided at
# the close of each day using only data up to that day. The simulator fills
# the change at the next day's open.

def r_hold(df, mkt):
    return pd.Series(1.0, index=df.index)


def _state_machine(enter, exit_, index):
    w, on = np.zeros(len(index)), False
    e, x = enter.to_numpy(dtype=bool), exit_.to_numpy(dtype=bool)
    for i in range(len(index)):
        if not on and e[i]:
            on = True
        elif on and x[i]:
            on = False
        w[i] = 1.0 if on else 0.0
    return pd.Series(w, index=index)


def r_sma_cross(fast, slow):
    def rule(df, mkt):
        c = df["close"]
        f, s = sma(c, fast), sma(c, slow)
        return ((f > s) & s.notna()).astype(float)
    rule.__name__ = f"sma_{fast}_{slow}"
    return rule


def r_current_daily(df, mkt):
    """Today's agent logic moved to daily bars: SMA10/30 cross to enter, cross down,
    -3% stop or +6% target to exit, ~67% of the sleeve per buy (2% risk / 3% stop)."""
    c = df["close"].to_numpy()
    f, s = sma(df["close"], 10).to_numpy(), sma(df["close"], 30).to_numpy()
    w, on, entry = np.zeros(len(c)), False, 0.0
    for i in range(1, len(c)):
        if np.isnan(s[i - 1]):
            continue
        up = f[i - 1] <= s[i - 1] and f[i] > s[i]
        dn = f[i - 1] >= s[i - 1] and f[i] < s[i]
        if on:
            if dn or c[i] <= entry * 0.97 or c[i] >= entry * 1.06:
                on = False
        elif up:
            on, entry = True, c[i]
        w[i] = 0.667 if on else 0.0
    return pd.Series(w, index=df.index)


def r_trend(n=200, band=0.02, weekly=False):
    def rule(df, mkt):
        c = df["close"]
        m = sma(c, n)
        enter, exit_ = c > m * (1 + band), c < m * (1 - band)
        if weekly:   # only look on the last trading day of each week
            wk = pd.Series(df.index.to_period("W"), index=df.index)
            last = wk != wk.shift(-1)
            enter, exit_ = enter & last, exit_ & last
        return _state_machine(enter & m.notna(), exit_, df.index)
    rule.__name__ = f"trend_{n}{'_weekly' if weekly else ''}"
    return rule


def r_tsmom(df, mkt):
    """12-month momentum, checked once a month: hold if up over the last year."""
    c = df["close"]
    ret = c / c.shift(252) - 1
    mo = pd.Series(df.index.to_period("M"), index=df.index)
    last = mo != mo.shift(-1)
    w, cur = np.zeros(len(c)), 0.0
    r, l = ret.to_numpy(), last.to_numpy()
    for i in range(len(c)):
        if l[i] and not np.isnan(r[i]):
            cur = 1.0 if r[i] > 0 else 0.0
        w[i] = cur
    return pd.Series(w, index=df.index)


def r_donchian(df, mkt):
    """Breakout: buy a new 55-day high, sell a new 20-day low."""
    c = df["close"]
    hi, lo = c.shift(1).rolling(55).max(), c.shift(1).rolling(20).min()
    return _state_machine(c > hi, c < lo, df.index)


def r_rsi2_pullback(df, mkt):
    """Buy a short dip inside an uptrend (RSI(2) < 10 and above the 200-day average),
    sell when the price gets back above its 5-day average."""
    c = df["close"]
    m200, m5, r2 = sma(c, 200), sma(c, 5), rsi(c, 2)
    return _state_machine((c > m200) & (r2 < 10), (c > m5) | (c < m200), df.index)


def r_trend_market(df, mkt):
    """Trend 200 on the asset AND the whole market (ASX 200 or Bitcoin) above its 200-day average."""
    w = r_trend(200, 0.02, weekly=True)(df, mkt)
    if mkt is None:
        return w
    mc = mkt["close"].reindex(df.index).ffill()
    ok = (mc > sma(mkt["close"], 200).reindex(df.index).ffill()).astype(float)
    return w * ok


def r_trend_voltarget(df, mkt, target=0.40):
    """Trend 200 (weekly check) with the position shrunk when the asset is wild:
    weight = min(1, 40% / last 60 days' yearly volatility), moved only in 25% steps."""
    base = r_trend(200, 0.02, weekly=True)(df, mkt)
    ann = 365 if (df.index.dayofweek >= 5).any() else 252
    vol = df["close"].pct_change().rolling(60).std() * math.sqrt(ann)
    raw = (target / vol).clip(upper=1.0).fillna(0.0)
    step = (raw * 4).round() / 4
    return base * step


RULES = {
    "hold": ("Just hold (buy once, never sell)", r_hold),
    "current_daily": ("Today's rules on daily bars (SMA 10/30, -3% stop, +6% target)", r_current_daily),
    "sma_20_50": ("Video's rule: 20/50-day average crossover", r_sma_cross(20, 50)),
    "sma_50_200": ("50/200-day crossover (golden cross)", r_sma_cross(50, 200)),
    "trend_200": ("Above 200-day average (2% band), checked daily", r_trend(200, 0.02)),
    "trend_200_weekly": ("Above 200-day average (2% band), checked weekly", r_trend(200, 0.02, weekly=True)),
    "tsmom_12m": ("12-month momentum, checked monthly", r_tsmom),
    "donchian_55_20": ("Breakout: 55-day high in, 20-day low out", r_donchian),
    "rsi2_pullback": ("Dip-buy in an uptrend (RSI 2)", r_rsi2_pullback),
    "trend_market": ("Weekly trend 200 + whole-market filter", r_trend_market),
    "trend_voltarget": ("Weekly trend 200 + smaller bets when wild", r_trend_voltarget),
}


# ------------------------------------------------------------------ simulator

def simulate_sleeve(df, weights, cash0, fee_flat, fee_pct, slip):
    """One symbol, one slice of money. Returns (equity Series at close, trades list)."""
    o, c = df["open"].to_numpy(), df["close"].to_numpy()
    w = weights.reindex(df.index).fillna(0.0).to_numpy()
    cash, qty = cash0, 0.0
    eq = np.zeros(len(c))
    trades, entry_cost, entry_qty = [], 0.0, 0.0
    for i in range(len(c)):
        if i > 0:
            tgt = w[i - 1]
            value = cash + qty * o[i]
            cur = (qty * o[i]) / value if value > 0 else 0.0
            busted = fee_flat > 0 and value < 2 * fee_flat   # can't pay brokerage any more: stuck
            if abs(tgt - cur) > 0.02 and value > 0 and not busted:
                want = tgt * value
                diff = want - qty * o[i]
                if diff > 0:   # buy
                    px = o[i] * (1 + slip)
                    spend = min(diff, cash - fee_flat)
                    if spend > 0:
                        q = spend / (px * (1 + fee_pct))
                        fee = fee_flat + q * px * fee_pct
                        cash -= q * px + fee
                        qty += q
                        entry_cost += q * px + fee
                        entry_qty += q
                        trades.append({"date": df.index[i], "side": "BUY", "fee": fee})
                elif qty > 0:  # sell
                    px = o[i] * (1 - slip)
                    q = min(qty, -diff / o[i]) if tgt > 0 else qty
                    fee = fee_flat + q * px * fee_pct
                    proceeds = q * px - fee
                    if proceeds <= 0:       # selling would cost more than it brings in
                        eq[i] = cash + qty * c[i]
                        continue
                    cost_part = entry_cost * (q / entry_qty) if entry_qty > 0 else 0.0
                    cash += proceeds
                    qty -= q
                    entry_cost -= cost_part
                    entry_qty -= q
                    trades.append({"date": df.index[i], "side": "SELL", "fee": fee,
                                   "pnl": proceeds - cost_part, "closed": qty <= 1e-12})
                    if qty <= 1e-12:
                        qty, entry_cost, entry_qty = 0.0, 0.0, 0.0
        eq[i] = cash + qty * c[i]
    return pd.Series(eq, index=df.index), trades


def run_universe(u, data, rule, balance, start):
    sleeves, all_trades = [], []
    mkt = data.get(u.market)
    per = balance / len(u.symbols)
    for s in u.symbols:
        df = data[s]
        w = rule(df, mkt)
        d2 = df[df.index >= start]
        eq, tr = simulate_sleeve(d2, w, per, u.fee_flat, u.fee_pct, u.slippage_pct)
        sleeves.append(eq)
        all_trades += tr
    eq = pd.concat(sleeves, axis=1).ffill().bfill().sum(axis=1)
    exposure = []
    for s in u.symbols:
        w = rule(data[s], mkt)
        exposure.append(w[w.index >= start].mean())
    return eq, all_trades, float(np.mean(exposure))


def metrics(eq, trades, lo=None, hi=None):
    e, base = eq, float(eq.iloc[0]) if len(eq) else 0.0
    if lo is not None:
        e = e[e.index >= lo]
    if hi is not None:
        e = e[e.index < hi]
    if len(e) < 30:
        return None
    if e.iloc[0] < 0.05 * base or e.iloc[0] <= 0:   # account already (nearly) emptied before this part
        return {"emptied": True, "total_return_pct": None, "cagr_pct": None, "max_drawdown_pct": None,
                "from": e.index[0].strftime("%Y-%m-%d"), "to": e.index[-1].strftime("%Y-%m-%d")}
    t = [x for x in trades if (lo is None or x["date"] >= lo) and (hi is None or x["date"] < hi)]
    years = (e.index[-1] - e.index[0]).days / 365.25
    start_v = e.iloc[0]
    total = e.iloc[-1] / start_v - 1
    cagr = (e.iloc[-1] / start_v) ** (1 / years) - 1 if years > 0 and e.iloc[-1] > 0 else -1.0
    dd = float((1 - e / e.cummax()).max())
    r = e.pct_change().dropna()
    per_year = len(r) / years if years > 0 else 252
    sharpe = float(r.mean() / r.std() * math.sqrt(per_year)) if r.std() > 0 else 0.0
    closed = [x for x in t if x.get("closed")]
    wins = [x for x in closed if x["pnl"] > 0]
    return {
        "total_return_pct": round(total * 100, 1),
        "cagr_pct": round(cagr * 100, 1),
        "max_drawdown_pct": round(dd * 100, 1),
        "sharpe": round(sharpe, 2),
        "calmar": round(cagr / dd, 2) if dd > 0 else None,
        "trades": len(t),
        "trades_per_year": round(len(t) / years, 1) if years > 0 else None,
        "round_trips": len(closed),
        "win_rate_pct": round(100 * len(wins) / len(closed), 0) if closed else None,
        "fees_paid": round(sum(x["fee"] for x in t), 2),
        "years": round(years, 1),
        "from": e.index[0].strftime("%Y-%m-%d"),
        "to": e.index[-1].strftime("%Y-%m-%d"),
    }


# ------------------------------------------------------------------ walk-forward

WF_LENGTHS = (50, 100, 150, 200, 250)


def walk_forward(u, data, balance, start, train_years=4):
    """Each calendar year, pick the trend length that did best (Calmar) over the
    previous train_years, then trade the next year with it. Stitch those years."""
    runs = {n: run_universe(u, data, r_trend(n, 0.02, weekly=True), balance, start)[0] for n in WF_LENGTHS}
    rets = {n: e.pct_change().fillna(0.0) for n, e in runs.items()}
    years = sorted(set(runs[200].index.year))
    stitched, picks = [], {}
    for y in years:
        tr_lo, tr_hi = pd.Timestamp(f"{y - train_years}-01-01"), pd.Timestamp(f"{y}-01-01")
        if tr_lo < pd.Timestamp(start):
            continue
        best, best_score = None, -1e9
        for n, e in runs.items():
            m = metrics(e, [], tr_lo, tr_hi)
            if m and m["calmar"] is not None and m["calmar"] > best_score:
                best, best_score = n, m["calmar"]
        if best is None:
            continue
        picks[int(y)] = best
        r = rets[best]
        stitched.append(r[r.index.year == y])
    if not stitched:
        return None
    r = pd.concat(stitched)
    eq = balance * (1 + r).cumprod()
    return eq, picks


# ------------------------------------------------------------------ live record (read-only)

def live_record():
    if not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_KEY")):
        return {"note": "Supabase not available to this run; live record skipped"}
    from state_store import SupabaseStateStore
    store = SupabaseStateStore()
    out = {}
    states = {r["agent_name"]: r for r in store.all_agent_state()}
    for name, cfg in AGENTS_BY_NAME.items():
        rows = store.trades_for_agent(name)
        held, cost, rts, fees = {}, {}, [], 0.0
        for t in rows:
            q, px, fee = float(t["qty"]), float(t["price"]), float(t.get("fee") or 0.0)
            fees += fee
            s = t["symbol"]
            if t["side"] == "BUY":
                held[s] = held.get(s, 0.0) + q
                cost[s] = cost.get(s, 0.0) + q * px + fee
            elif held.get(s, 0) > 0:
                frac = min(1.0, q / held[s])
                c_part = cost[s] * frac
                pnl = q * px - fee - c_part
                held[s] -= q
                cost[s] -= c_part
                rts.append({"symbol": s, "pnl": round(pnl, 4), "pct": round(100 * pnl / c_part, 2) if c_part else None,
                            "closed_at": t["timestamp"][:10]})
        st = states.get(name) or {}
        snap = st.get("market_snapshot") or {}
        if isinstance(snap, str):
            try:
                snap = json.loads(snap)
            except Exception:
                snap = {}
        pos = st.get("positions") or {}
        if isinstance(pos, str):
            pos = json.loads(pos)
        equity = float(st.get("cash") or 0.0) + sum(float(q) * float((snap.get(s) or {}).get("price") or 0.0)
                                                   for s, q in pos.items())
        wins = [r for r in rts if r["pnl"] > 0]
        try:
            profile = store.get_risk_profile(name)
        except Exception:
            profile = "unknown"
        out[name] = {
            "trades": len(rows),
            "first_trade": rows[0]["timestamp"][:10] if rows else None,
            "last_trade": rows[-1]["timestamp"][:10] if rows else None,
            "round_trips": len(rts),
            "win_rate_pct": round(100 * len(wins) / len(rts)) if rts else None,
            "avg_win_pct": round(float(np.mean([r["pct"] for r in wins if r["pct"] is not None])), 2) if wins else None,
            "avg_loss_pct": round(float(np.mean([r["pct"] for r in rts if r["pnl"] <= 0 and r["pct"] is not None])), 2)
            if any(r["pnl"] <= 0 for r in rts) else None,
            "fees_paid": round(fees, 2),
            "equity_now": round(equity, 2) if st else None,
            "open_positions": {s: q for s, q in pos.items() if float(q) > 0},
            "risk_profile": profile,
            "override": (store.get_strategy_override(name) or {}).get("params"),
            "recent_round_trips": rts[-8:],
        }
    return out


# ------------------------------------------------------------------ report

def fmt(m, k, suffix=""):
    if m and m.get("emptied"):
        return "emptied"
    if not m or m.get(k) is None:
        return "-"
    return f"{m[k]}{suffix}"


def write_report(res, out_dir):
    L = [f"# Rade.XT upgrade lab ({res['generated_utc']} UTC)", "",
         "Paper research only. Daily Yahoo prices (dividends included), real costs from config.py "
         "(ASX $3 a trade + spread, crypto 0.1% + spread), signals on the close, fills at the next open. "
         f"Holdout = {HOLDOUT_START} to today. Settings fixed in advance; nothing tuned on this data "
         "except the walk-forward row, which only uses earlier years.", ""]
    lr = res.get("live_record") or {}
    if lr and "note" not in lr:
        L += ["## Live paper record (Supabase)", "",
              "| Agent | Trades | Round trips | Win rate | Avg win | Avg loss | Fees paid | Equity now | Profile |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for n, r in lr.items():
            L.append(f"| {n} | {r['trades']} | {r['round_trips']} | {fmt(r, 'win_rate_pct', '%')} | "
                     f"{fmt(r, 'avg_win_pct', '%')} | {fmt(r, 'avg_loss_pct', '%')} | ${r['fees_paid']} | "
                     f"{'$' + str(r['equity_now']) if r['equity_now'] is not None else '-'} | {r['risk_profile']} |")
        L.append("")
    elif lr:
        L += [f"_{lr['note']}_", ""]
    for uk, ur in res["universes"].items():
        L += [f"## {ur['label']}", ""]
        for bal, rows in ur["by_balance"].items():
            L += [f"### ${float(bal):,.0f} account", "",
                  "| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
            for rk, r in rows.items():
                w, o, h, fr = r["whole"], r["older"], r["holdout"], r["fresh_holdout"]
                L.append(f"| {r['label']} | {fmt(w, 'cagr_pct', '%')} | {fmt(w, 'max_drawdown_pct', '%')} | {fmt(w, 'sharpe')} | "
                         f"{fmt(o, 'cagr_pct', '%')} | {fmt(h, 'total_return_pct', '%')} | {fmt(h, 'max_drawdown_pct', '%')} | "
                         f"{fmt(fr, 'total_return_pct', '%')} | "
                         f"{fmt(w, 'trades_per_year')} | {fmt(w, 'win_rate_pct', '%')} | ${fmt(w, 'fees_paid')} | "
                         f"{round(100 * r['exposure'])}% |")
            L.append("")
        wf = ur.get("walk_forward")
        if wf:
            L += [f"Walk-forward trend length ($10,000): yearly {fmt(wf['whole'], 'cagr_pct', '%')}, worst drop "
                  f"{fmt(wf['whole'], 'max_drawdown_pct', '%')}, holdout {fmt(wf['holdout'], 'total_return_pct', '%')}. "
                  f"Lengths picked by year: {wf['picks']}", ""]
    L += ["## Errors", ""] + ([f"- {e}" for e in res["errors"]] or ["none"])
    with open(os.path.join(out_dir, "lab.md"), "w") as f:
        f.write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "research", "upgrade_lab", "results"))
    ap.add_argument("--skip-live", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    res = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "paper_only": True,
           "holdout_start": HOLDOUT_START, "universes": {}, "errors": []}

    if not args.skip_live:
        try:
            res["live_record"] = live_record()
        except Exception as e:
            res["errors"].append(f"live record: {e}")

    us = universes()
    syms = sorted({s for u in us for s in u.symbols + [u.market]})
    data = {}
    for s in syms:
        try:
            data[s] = fetch_daily(s)
            print(f"{s}: {len(data[s])} days from {data[s].index[0].date()}")
        except Exception as e:
            res["errors"].append(str(e))

    for u in us:
        if any(s not in data for s in u.symbols):
            res["errors"].append(f"{u.key}: missing data, skipped")
            continue
        # start once every symbol has 1 year of history for the longest rule (252 + 200 days warm-up)
        first = max(data[s].index[0] for s in u.symbols)
        idx = data[u.symbols[0]].index
        start = idx[min(len(idx) - 1, idx.searchsorted(first) + 260)]
        ur = {"label": u.label, "agent": u.agent, "symbols": u.symbols, "start": start.strftime("%Y-%m-%d"),
              "by_balance": {}}
        for bal in BALANCES:
            rows = {}
            for rk, (label, rule) in RULES.items():
                try:
                    eq, tr, expo = run_universe(u, data, rule, bal, start)
                    feq, ftr, _ = run_universe(u, data, rule, bal, max(start, pd.Timestamp(HOLDOUT_START)))
                    rows[rk] = {"label": label, "exposure": expo,
                                "fresh_holdout": metrics(feq, ftr),
                                "whole": metrics(eq, tr),
                                "older": metrics(eq, tr, None, pd.Timestamp(HOLDOUT_START)),
                                "holdout": metrics(eq, tr, pd.Timestamp(HOLDOUT_START), None)}
                except Exception as e:
                    res["errors"].append(f"{u.key}/{rk}/{bal}: {e}")
            ur["by_balance"][str(int(bal))] = rows
        try:
            wf = walk_forward(u, data, 10_000.0, start)
            if wf:
                eq, picks = wf
                ur["walk_forward"] = {"picks": picks, "whole": metrics(eq, []),
                                      "holdout": metrics(eq, [], pd.Timestamp(HOLDOUT_START), None)}
        except Exception as e:
            res["errors"].append(f"{u.key}/walk_forward: {e}")
        res["universes"][u.key] = ur

    with open(os.path.join(args.out, "lab.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    write_report(res, args.out)
    print(open(os.path.join(args.out, "lab.md")).read())


if __name__ == "__main__":
    main()
