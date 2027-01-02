"""
Trend lab (paper research only): the seven trend-following tests Harsh picked on 2 Jan 2027.

  A  many markets    the trend rule on 12 markets at once vs just holding them all
  B  blend           100/150/200/250-day averages vote, vs the 200-day alone
  C  loss limits     halve every bet while the account is 15% below its peak (back to full
                     once within 10%), and a trailing stop (3 x ATR below the best close since
                     buying) vs the trend exit
  D  sizing          smaller bets when a market is wild (weight = min(1, 20% / its yearly
                     volatility)) on every market
  E  crash checks    2008, the 2020 Covid drop, 2022, and every 1-year stretch from any start
  F  double costs    fees and spreads twice as high
  G  luck check      the same rules on fake prices (each market's daily moves shuffled), where
                     any real trend is destroyed: a rule that also "wins" there is luck

Fixed before running: every setting below. Signals use completed days only, trades fill at
the market's next open with spread + fees (US/ASX funds $3 a trade + 0.05%, crypto 0.1% +
0.1%). $10,000 account, one equal slice per market, no rebalancing between slices. Prices in
each market's own currency (no AUD conversion). Holdout = 2025-01-01 to today.

Two baskets: "core 10" (funds only, from 2008) and "all 12" (adds BTC and ETH, from 2018).

Never places orders, never touches Supabase or the live agents.
"""
import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_lab as lab  # noqa: E402

MARKETS = {
    "STW.AX": "ASX 200 fund", "SPY": "S&P 500 fund", "QQQ": "Nasdaq 100 fund", "EEM": "Emerging markets fund",
    "VGK": "Europe fund", "GLD": "Gold fund", "SLV": "Silver fund", "USO": "Oil fund",
    "TLT": "Long US bonds fund", "IEF": "Mid US bonds fund", "BTC-USD": "Bitcoin", "ETH-USD": "Ether",
}
CRYPTO = {"BTC-USD", "ETH-USD"}
BASKETS = {
    "core10": {"label": "Core 10 funds (from 2008)", "symbols": [s for s in MARKETS if s not in CRYPTO], "start": "2008-01-02"},
    "all12": {"label": "All 12 incl. Bitcoin and Ether (from 2018)", "symbols": list(MARKETS), "start": "2018-09-01"},
}
BALANCE = 10_000.0
HOLDOUT = pd.Timestamp(lab.HOLDOUT_START)
RESIZE = 0.10                     # same as live main.py: resize a slice only when it's 10% off target
CRASHES = {"2008 crash": ("2008-01-01", "2009-03-31"), "2020 Covid drop": ("2020-02-15", "2020-04-30"),
           "2022 bear year": ("2022-01-01", "2022-12-31")}
SHUFFLES = 20
FEE_CAP = 0.02                    # like live main.py: skip a buy whose flat fee is over 2% of it (--fee-cap)


def costs(sym, mult=1.0):
    if sym in CRYPTO:
        return 0.0, 0.001 * mult, 0.001 * mult
    return 3.0 * mult, 0.0, 0.0005 * mult


# ------------------------------------------------------------------ rules (weights decided at each completed close)

def sma(s, n):
    return s.rolling(n, min_periods=n).mean()


def weekly_last(idx):
    wk = pd.Series(idx.to_period("W"), index=idx)
    return (wk != wk.shift(-1)).to_numpy()


def trend_w(df, n=200, band=0.02):
    c = df["close"]
    m = sma(c, n)
    last = weekly_last(df.index)
    enter = ((c > m * (1 + band)) & m.notna()).to_numpy() & last
    exit_ = (c < m * (1 - band)).to_numpy() & last
    return pd.Series(lab._state_machine(pd.Series(enter), pd.Series(exit_), df.index).to_numpy(), index=df.index)


def blend_w(df):
    return sum(trend_w(df, n) for n in (100, 150, 200, 250)) / 4.0


def vol_scale(df, target):
    ann = 365 if (df.index.dayofweek >= 5).any() else 252
    vol = df["close"].pct_change().rolling(60).std() * math.sqrt(ann)
    raw = (target / vol).clip(upper=1.0).fillna(0.0)
    return (raw * 4).round() / 4


def chandelier_w(df, n=200, band=0.02, k=3.0):
    """Enter like trend_w; exit when the close falls k x ATR(20) below the best close since entry."""
    c, h, l = df["close"].to_numpy(), df["high"].to_numpy(), df["low"].to_numpy()
    m = sma(df["close"], n).to_numpy()
    prev = np.concatenate([[np.nan], c[:-1]])
    tr = np.nanmax(np.vstack([h - l, np.abs(h - prev), np.abs(l - prev)]), axis=0)
    atr = pd.Series(tr).rolling(20).mean().to_numpy()
    last = weekly_last(df.index)
    w, on, best = np.zeros(len(c)), False, 0.0
    for i in range(len(c)):
        if np.isnan(m[i]) or np.isnan(atr[i]):
            continue
        if on:
            best = max(best, c[i])
            if c[i] < best - k * atr[i]:
                on = False
        elif last[i] and c[i] > m[i] * (1 + band):
            on, best = True, c[i]
        w[i] = 1.0 if on else 0.0
    return pd.Series(w, index=df.index)


def risk_veto(df):
    """A rule-based stand-in for the video's risk agent (no AI): it blocks the bet while the
    market is in turmoil, i.e. its last 20 days' swings are over twice its usual (1-year) swings."""
    r = df["close"].pct_change()
    short, long_ = r.rolling(20).std(), r.rolling(250).std()
    return (~(short > 2 * long_)).astype(float)


RULES = {
    "hold": ("Just hold", lambda df: pd.Series(1.0, index=df.index), False),
    "trend200": ("200-day trend, weekly look", lambda df: trend_w(df), False),
    "trend200_vol40": ("Today's crypto rule (200-day + bets shrink over 40% swings)", lambda df: trend_w(df) * vol_scale(df, 0.40), False),
    "blend": ("B: blend of 100/150/200/250-day", blend_w, False),
    "trend200_vol20": ("D: 200-day + sizing on everything (20%)", lambda df: trend_w(df) * vol_scale(df, 0.20), False),
    "blend_vol20": ("B+D: blend + sizing", lambda df: blend_w(df) * vol_scale(df, 0.20), False),
    "blend_vol20_brake": ("B+C+D: blend + sizing + account loss brake", lambda df: blend_w(df) * vol_scale(df, 0.20), True),
    "chandelier": ("C: 200-day entry, trailing-stop exit", chandelier_w, False),
    "blend_vol20_veto": ("Review layer stand-in: B+D + turmoil veto", lambda df: blend_w(df) * vol_scale(df, 0.20) * risk_veto(df), False),
}


# ------------------------------------------------------------------ portfolio simulator

def simulate(data, rule, start, end=None, cost_mult=1.0, brake=False, balance=None):
    balance = BALANCE if balance is None else balance
    syms = list(data)
    frames = {}
    for s in syms:
        df = data[s]
        w = rule(df).shift(1)                       # decided at the previous completed close
        d = df[(df.index >= start) & ((df.index <= end) if end is not None else True)].copy()
        d["w"] = w.reindex(d.index).fillna(0.0)
        frames[s] = d
    dates = sorted(set().union(*[f.index for f in frames.values()]))
    dates = pd.DatetimeIndex(dates)
    per = balance / len(syms)
    cash = {s: per for s in syms}
    qty = {s: 0.0 for s in syms}
    cost_basis = {s: 0.0 for s in syms}
    last_close = {s: np.nan for s in syms}
    rows = {s: frames[s].to_dict("index") for s in syms}
    eq_hist, trades, peak, factor = [], [], balance, 1.0
    for d in dates:
        if brake and eq_hist:
            dd = 1 - eq_hist[-1] / peak
            if factor == 1.0 and dd >= 0.15:
                factor = 0.5
            elif factor == 0.5 and dd < 0.10:
                factor = 1.0
        for s in syms:
            r = rows[s].get(d)
            if r is None:
                continue
            o, c = r["open"], r["close"]
            fee_flat, fee_pct, slip = costs(s, cost_mult)
            tgt = float(r["w"]) * factor
            value = cash[s] + qty[s] * o
            cur = qty[s] * o / value if value > 0 else 0.0
            trade = (tgt == 0 and qty[s] > 0) or (tgt > 0 and qty[s] == 0) or abs(tgt - cur) >= RESIZE
            if trade and value > 2 * max(fee_flat, 0.01):
                diff = tgt * value - qty[s] * o
                if diff > 0:
                    px = o * (1 + slip)
                    spend = min(diff, cash[s] - fee_flat)
                    if spend > 0 and (fee_flat == 0 or fee_flat <= FEE_CAP * spend):
                        q = spend / (px * (1 + fee_pct))
                        fee = fee_flat + q * px * fee_pct
                        cash[s] -= q * px + fee
                        qty[s] += q
                        cost_basis[s] += q * px + fee
                        trades.append({"date": d, "side": "BUY", "fee": fee})
                elif diff < 0 and qty[s] > 0:
                    px = o * (1 - slip)
                    q = qty[s] if tgt == 0 else min(qty[s], -diff / o)
                    fee = fee_flat + q * px * fee_pct
                    proceeds = q * px - fee
                    if proceeds > 0:
                        part = cost_basis[s] * q / qty[s]
                        cash[s] += proceeds
                        qty[s] -= q
                        cost_basis[s] -= part
                        closed = qty[s] <= 1e-12
                        if closed:
                            qty[s], cost_basis[s] = 0.0, 0.0
                        trades.append({"date": d, "side": "SELL", "fee": fee, "pnl": proceeds - part, "closed": closed})
            last_close[s] = c
        eq = sum(cash[s] + qty[s] * (last_close[s] if not np.isnan(last_close[s]) else 0.0) for s in syms)
        eq_hist.append(eq)
        peak = max(peak, eq)
    return pd.Series(eq_hist, index=dates), trades


def window(eq, lo, hi):
    e = eq[(eq.index >= pd.Timestamp(lo)) & (eq.index <= pd.Timestamp(hi))]
    if len(e) < 5:
        return None
    return {"return_pct": round(100 * (e.iloc[-1] / e.iloc[0] - 1), 1),
            "worst_drop_pct": round(100 * float((1 - e / e.cummax()).max()), 1)}


def rolling_year(eq):
    e = eq.resample("ME").last().dropna()
    r = (e.shift(-12) / e - 1).dropna()
    if not len(r):
        return None
    return {"periods": int(len(r)), "median_pct": round(100 * float(r.median()), 1),
            "worst_pct": round(100 * float(r.min()), 1), "lost_10pct_or_more_share": round(100 * float((r <= -0.10).mean()), 0)}


def shuffle_data(data, seed):
    """Fake prices: each market's daily moves (open-to-open etc. kept together) in random order."""
    rng = np.random.default_rng(seed)
    out = {}
    for s, df in data.items():
        c = df["close"].to_numpy()
        ret = np.diff(np.log(c))
        gap_o = np.log(df["open"].to_numpy()[1:] / c[:-1])
        hi = np.log(df["high"].to_numpy()[1:] / c[1:])
        lo = np.log(df["low"].to_numpy()[1:] / c[1:])
        p = rng.permutation(len(ret))
        new_c = c[0] * np.exp(np.concatenate([[0.0], np.cumsum(ret[p])]))
        new_o = np.concatenate([[df["open"].iloc[0]], new_c[:-1] * np.exp(gap_o[p])])
        new_h = np.concatenate([[df["high"].iloc[0]], new_c[1:] * np.exp(hi[p])])
        new_l = np.concatenate([[df["low"].iloc[0]], new_c[1:] * np.exp(lo[p])])
        out[s] = pd.DataFrame({"open": new_o, "high": np.maximum(new_h, np.maximum(new_o, new_c)),
                               "low": np.minimum(new_l, np.minimum(new_o, new_c)), "close": new_c}, index=df.index)
    return out


def full_metrics(eq, tr):
    return {"whole": lab.metrics(eq, tr), "older": lab.metrics(eq, tr, None, HOLDOUT),
            "holdout": lab.metrics(eq, tr, HOLDOUT, None)}


# ------------------------------------------------------------------ report

def write_md(res, path):
    f = lab.fmt
    L = [f"# Trend lab: the seven trend-following tests, ${res['balance']:,.0f} account, fee cap {round(100 * res['fee_cap'])}% ({res['generated_utc']} UTC)", "",
         "Paper research only. Daily Yahoo prices (dividends included). Signals on completed days, fills at the next open. "
         "Costs: funds $3 a trade + 0.05% spread, crypto 0.1% + 0.1%. One equal slice per market; a fund buy is skipped when the $3 fee "
         "would be more than the fee cap of the buy. "
         f"Holdout = {lab.HOLDOUT_START} to today. Markets: " + ", ".join(f"{k} ({v})" for k, v in MARKETS.items()), ""]
    for bk, b in res["baskets"].items():
        L += [f"## {b['label']}", "", "### A-D: rules, whole period / older / holdout", "",
              "| Rule | Yearly | Worst drop | Sharpe | Calmar | Older: yearly | Holdout: total | Holdout: worst drop | Trades/yr | Fees |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for rk, r in b["rules"].items():
            w, o, h = r["whole"], r["older"], r["holdout"]
            L.append(f"| {r['label']} | {f(w, 'cagr_pct', '%')} | {f(w, 'max_drawdown_pct', '%')} | {f(w, 'sharpe')} | {f(w, 'calmar')} | "
                     f"{f(o, 'cagr_pct', '%')} | {f(h, 'total_return_pct', '%')} | {f(h, 'max_drawdown_pct', '%')} | "
                     f"{f(w, 'trades_per_year')} | ${f(w, 'fees_paid')} |")
        L += ["", "### E: crash checks and every 1-year stretch", "",
              "| Rule | " + " | ".join(CRASHES) + " | 1-year: median | 1-year: worst | 1-year stretches losing 10%+ |",
              "| --- | " + " | ".join("---" for _ in CRASHES) + " | --- | --- | --- |"]
        for rk, e in b["crashes"].items():
            cells = []
            for name in CRASHES:
                x = e["windows"].get(name)
                cells.append("-" if not x else f"{x['return_pct']}% (drop {x['worst_drop_pct']}%)")
            ry = e["rolling_year"] or {}
            L.append(f"| {b['rules'][rk]['label']} | " + " | ".join(cells) +
                     f" | {ry.get('median_pct', '-')}% | {ry.get('worst_pct', '-')}% | {ry.get('lost_10pct_or_more_share', '-')}% |")
        L += ["", "### F: double costs", "", "| Rule | Yearly | Worst drop | Holdout: total |", "| --- | --- | --- | --- |"]
        for rk, r in b["double_costs"].items():
            L.append(f"| {b['rules'][rk]['label']} | {f(r['whole'], 'cagr_pct', '%')} | {f(r['whole'], 'max_drawdown_pct', '%')} | "
                     f"{f(r['holdout'], 'total_return_pct', '%')} |")
        g = b["luck"]
        L += ["", f"### G: luck check ({g['shuffles']} sets of fake prices)", "",
              "Calmar = yearly return / worst drop. The edge is the rule's Calmar minus just holding's.", "",
              "| Rule | Edge on real prices | Edge on fake prices: median | Fake sets where the rule beat the real edge |",
              "| --- | --- | --- | --- |"]
        for rk, x in g["rules"].items():
            L.append(f"| {b['rules'][rk]['label']} | {x['real_edge']} | {x['fake_edge_median']} | {x['fake_beat_real']} of {g['shuffles']} |")
        L.append("")
    L += ["## Errors", ""] + ([f"- {e}" for e in res["errors"]] or ["none"])
    with open(path, "w") as fh:
        fh.write("\n".join(L) + "\n")


def calmar(eq):
    m = lab.metrics(eq, [])
    return m["calmar"] if m and m.get("calmar") is not None else 0.0


def main():
    global BALANCE, FEE_CAP
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--shuffles", type=int, default=SHUFFLES)
    ap.add_argument("--balance", type=float, default=10_000.0)
    ap.add_argument("--fee-cap", type=float, default=0.02)
    args = ap.parse_args()
    BALANCE, FEE_CAP = args.balance, args.fee_cap
    suffix = "" if (args.balance == 10_000 and args.fee_cap == 0.02) else f"_{int(args.balance)}_cap{int(round(args.fee_cap * 100))}"
    os.makedirs(args.out, exist_ok=True)
    res = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "paper_only": True,
           "markets": MARKETS, "baskets": {}, "errors": [], "balance": args.balance, "fee_cap": args.fee_cap}
    data = {}
    for s in MARKETS:
        try:
            df = lab.fetch_daily(s, start="2004-01-01")
            data[s] = df
            print(f"{s}: {len(df)} days from {df.index[0].date()}")
        except Exception as e:
            res["errors"].append(str(e))
    for bk, spec in BASKETS.items():
        syms = [s for s in spec["symbols"] if s in data]
        missing = [s for s in spec["symbols"] if s not in data]
        if missing:
            res["errors"].append(f"{bk}: missing {missing}")
        d = {s: data[s] for s in syms}
        start = pd.Timestamp(spec["start"])
        b = {"label": spec["label"], "symbols": syms, "rules": {}, "crashes": {}, "double_costs": {}}
        curves = {}
        for rk, (label, rule, brake) in RULES.items():
            eq, tr = simulate(d, rule, start, brake=brake)
            curves[rk] = eq
            b["rules"][rk] = {"label": label, **full_metrics(eq, tr)}
            b["crashes"][rk] = {"windows": {n: window(eq, lo, hi) for n, (lo, hi) in CRASHES.items()},
                                "rolling_year": rolling_year(eq)}
            print(f"{bk}/{rk}: {b['rules'][rk]['whole']}")
        for rk in ("trend200", "blend_vol20", "blend_vol20_brake"):
            label, rule, brake = RULES[rk]
            eq, tr = simulate(d, rule, start, cost_mult=2.0, brake=brake)
            b["double_costs"][rk] = full_metrics(eq, tr)
        # G: luck check on fake prices
        luck_rules = ("trend200", "trend200_vol40", "blend_vol20", "blend_vol20_brake")
        real = {rk: calmar(curves[rk]) - calmar(curves["hold"]) for rk in luck_rules}
        fake = {rk: [] for rk in luck_rules}
        for k in range(args.shuffles):
            fd = shuffle_data(d, seed=1000 + k)
            hold_c = calmar(simulate(fd, RULES["hold"][1], start)[0])
            for rk in luck_rules:
                label, rule, brake = RULES[rk]
                fake[rk].append(calmar(simulate(fd, rule, start, brake=brake)[0]) - hold_c)
        b["luck"] = {"shuffles": args.shuffles, "rules": {
            rk: {"real_edge": round(real[rk], 2), "fake_edge_median": round(float(np.median(fake[rk])), 2) if fake[rk] else None,
                 "fake_beat_real": int(sum(x >= real[rk] for x in fake[rk]))} for rk in luck_rules}}
        res["baskets"][bk] = b
    with open(os.path.join(args.out, f"trend_lab{suffix}.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    write_md(res, os.path.join(args.out, f"trend_lab{suffix}.md"))
    print(open(os.path.join(args.out, f"trend_lab{suffix}.md")).read())


if __name__ == "__main__":
    main()
