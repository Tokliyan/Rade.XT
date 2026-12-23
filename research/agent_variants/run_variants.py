"""
Agent variant tests (paper research only).

Replays the real agents (their strategy classes, risk rules and REAL costs from
config.py: ASX $3 a trade + spread, crypto 0.1% + spread) on Yahoo's free hourly
history (the last ~2 years, Yahoo's limit), with and without four ideas:

  trend    blue chips only buy when the stock's daily close > 50 > 150 > 200-day average
  kronos   a buy also needs Kronos-mini (free, CPU) to forecast a higher close in 5 days
           (the "2-of-3 vote" minus the news vote: past headlines can't be replayed)
  regime   crypto only buys when BTC is above its 200-day average and up over 30 days
           (a simple, replayable stand-in for the crypto regime skill, whose 6-part
           score uses live-only data)
  news     coverage check: ASX announcements via Scrapling vs today's yfinance headlines

Every filter's settings are fixed before the run (nothing is tuned), so the whole
window is unseen by them. Results are split into the older and newer half so a
one-off lucky stretch shows up. Daily inputs only use days before the bar (no peeking).

Never touches Supabase, the live agents, settings or the dashboard.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from broker import PaperBroker          # noqa: E402
from config import AGENTS_BY_NAME       # noqa: E402
from risk_manager import RiskManager    # noqa: E402

YAHOO = {"BTC/USDT": "BTC-USD", "PAXG/USDT": "PAXG-USD"}
WINDOW = 200   # bars handed to the strategy; enough for SMA30 / RSI14 to be exact


def ysym(s):
    return YAHOO.get(s, s)


def fetch_hourly(sym):
    import yfinance as yf
    df = yf.Ticker(sym).history(period="730d", interval="1h")
    df.columns = [c.lower() for c in df.columns]
    return df[["open", "high", "low", "close", "volume"]].dropna()


def fetch_daily(sym, start="2014-01-01"):
    import yfinance as yf
    df = yf.Ticker(sym).history(start=start, interval="1d")
    df.columns = [c.lower() for c in df.columns]
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    return df[["open", "high", "low", "close", "volume"]].dropna()


# ---------------------------------------------------------------- gates (by date, prior day only)

def trend_gate(daily):
    c = daily["close"]
    s50, s150, s200 = c.rolling(50).mean(), c.rolling(150).mean(), c.rolling(200).mean()
    ok = (c > s50) & (s50 > s150) & (s150 > s200)
    return ok.shift(1).fillna(False)          # date d uses day d-1's close


def regime_gate(btc_daily):
    c = btc_daily["close"]
    ok = (c > c.rolling(200).mean()) & (c.pct_change(30) > 0)
    return ok.shift(1).fillna(False)


def gate_at(gate, ts):
    d = pd.Timestamp(ts).tz_localize(None).normalize() if pd.Timestamp(ts).tzinfo else pd.Timestamp(ts).normalize()
    i = gate.index.searchsorted(d, side="right") - 1
    return bool(gate.iloc[i]) if i >= 0 else False


class KronosVote:
    """Kronos-mini forecast on DAILY bars ending the day before. Cached per (symbol, day)."""

    def __init__(self, kronos_dir, lookback=250, pred_len=5, samples=3):
        sys.path.insert(0, kronos_dir)
        import torch
        from model import Kronos, KronosTokenizer, KronosPredictor
        torch.manual_seed(0)
        self.torch = torch
        tok = KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-2k")
        mdl = Kronos.from_pretrained("NeoQuasar/Kronos-mini")
        try:
            self.pred = KronosPredictor(mdl, tok, device="cpu", max_context=512)
        except TypeError:
            self.pred = KronosPredictor(mdl, tok, max_context=512)
        self.lookback, self.pred_len, self.samples = lookback, pred_len, samples
        self.cache, self.calls, self.seconds = {}, 0, 0.0

    def up(self, sym, daily, ts):
        d = pd.Timestamp(ts).tz_localize(None).normalize() if pd.Timestamp(ts).tzinfo else pd.Timestamp(ts).normalize()
        key = (sym, d)
        if key in self.cache:
            return self.cache[key]
        hist = daily[daily.index < d].tail(self.lookback)
        if len(hist) < 60:
            self.cache[key] = False
            return False
        t0 = time.time()
        self.torch.manual_seed(int(d.strftime("%Y%m%d")))
        x = hist[["open", "high", "low", "close", "volume"]].reset_index(drop=True)
        x_ts = pd.Series(hist.index)
        y_ts = pd.Series(pd.bdate_range(d, periods=self.pred_len))
        kw = dict(df=x, x_timestamp=x_ts, y_timestamp=y_ts, pred_len=self.pred_len,
                  T=1.0, top_p=0.9, sample_count=self.samples)
        try:
            out = self.pred.predict(**kw, verbose=False)
        except TypeError:
            out = self.pred.predict(**kw)
        self.calls += 1
        self.seconds += time.time() - t0
        ok = float(out["close"].iloc[-1]) > float(hist["close"].iloc[-1])
        self.cache[key] = ok
        return ok


# ---------------------------------------------------------------- replay

def replay(agent, sym, hourly, allow_buy=None, old_costs=False):
    """One symbol with its share of the agent's balance, real costs. Returns daily equity + trades."""
    bal = agent.starting_balance / len(agent.symbols)
    if old_costs:   # the flat 0.1% the agents paid before 23 Dec, for comparison
        b = PaperBroker(starting_balance=bal, fee_pct=0.001, log_path=None)
    else:
        b = PaperBroker(starting_balance=bal, fee_pct=agent.fee_pct, fee_flat=agent.fee_flat,
                        slippage_pct=agent.slippage_pct, log_path=None)
    risk = RiskManager(agent.risk_per_trade, agent.stop_loss_pct, agent.take_profit_pct)
    strat = agent.strategy
    pos, entry, trades, blocked, fees = False, None, 0, 0, 0.0
    eq = {}
    closes = hourly["close"].values
    dead = False
    for i in range(31, len(hourly)):
        ts, price = hourly.index[i], float(closes[i])
        if not dead and not pos and b.cash < 2 * max(agent.fee_flat, 0.01):
            dead = True   # costs have emptied this share of the account; it can't trade any more
        if dead:
            eq[pd.Timestamp(ts).tz_localize(None).normalize() if pd.Timestamp(ts).tzinfo else ts] = max(0.0, b.cash)
            continue
        if pos:
            if price <= risk.stop_loss_price(entry, "BUY") or price >= risk.take_profit_price(entry, "BUY"):
                f = b.execute(ts, sym, "SELL", b.positions.get(sym, 0.0), price)
                fees += f["fee"] if f else 0
                pos, entry, trades = False, None, trades + 1
        sig = strat.generate_signal(hourly.iloc[max(0, i - WINDOW): i + 1])
        if sig == "BUY" and not pos:
            if allow_buy is None or allow_buy(ts):
                f = b.execute(ts, sym, "BUY", risk.position_size(b.equity({sym: price}), price), price)
                if f:
                    fees += f["fee"]
                    pos, entry, trades = True, f["price"], trades + 1
            else:
                blocked += 1
        elif sig == "SELL" and pos:
            f = b.execute(ts, sym, "SELL", b.positions.get(sym, 0.0), price)
            fees += f["fee"] if f else 0
            pos, entry, trades = False, None, trades + 1
        eq[pd.Timestamp(ts).tz_localize(None).normalize() if pd.Timestamp(ts).tzinfo else ts] = b.equity({sym: price})
    s = pd.Series(eq).clip(lower=0.0)
    s = s.groupby(level=0).last()
    return s, trades, blocked, fees, dead


def stats(eq):
    eq = eq.dropna()
    if len(eq) < 2:
        return {}
    dd = float((1 - eq / eq.cummax()).max()) if eq.cummax().iloc[-1] > 0 else 1.0
    mid = eq.index[len(eq) // 2]
    first, second = eq[eq.index <= mid], eq[eq.index >= mid]
    r = lambda x: round((x.iloc[-1] / x.iloc[0] - 1) * 100, 2) if x.iloc[0] > 0 else None
    return {"from": str(eq.index[0].date()), "to": str(eq.index[-1].date()),
            "return_pct": r(eq), "max_drawdown_pct": round(dd * 100, 2),
            "older_half_pct": r(first), "newer_half_pct": r(second)}


def run_agent(name, variants, hourly, daily, kronos=None):
    agent = AGENTS_BY_NAME[name]
    out = {}
    for v in variants:
        curves, trades, blocked, fees, dead = [], 0, 0, 0.0, []
        for s in agent.symbols:
            y = ysym(s)
            gate = None
            if v == "trend":
                g = trend_gate(daily[y])
                gate = lambda ts, g=g: gate_at(g, ts)
            elif v == "regime":
                g = regime_gate(daily["BTC-USD"])
                gate = lambda ts, g=g: gate_at(g, ts)
            elif v == "kronos":
                if kronos is None:
                    continue
                gate = lambda ts, y=y: kronos.up(y, daily[y], ts)
            c, t, bl, f, dd = replay(agent, s, hourly[y], gate, old_costs=(v == "old_costs"))
            curves.append(c)
            if dd:
                dead.append(s)
            trades, blocked, fees = trades + t, blocked + bl, fees + f
        if not curves:
            out[v] = {"skipped": "Kronos not available"}
            continue
        total = pd.concat(curves, axis=1).sort_index().ffill().dropna().sum(axis=1)
        out[v] = {**stats(total), "trades": trades, "buys_blocked": blocked, "costs_paid": round(fees, 2),
                  "emptied_by_costs": dead}
    # just holding the same symbols, equal split, no costs
    hold = []
    for s in agent.symbols:
        c = hourly[ysym(s)]["close"]
        c.index = [pd.Timestamp(t).tz_localize(None).normalize() for t in c.index]
        c = c.groupby(level=0).last()
        hold.append(c / c.iloc[0] * (agent.starting_balance / len(agent.symbols)))
    out["just_holding"] = stats(pd.concat(hold, axis=1).sort_index().ffill().dropna().sum(axis=1))
    return out


# ---------------------------------------------------------------- news coverage (Scrapling)

def news_coverage(codes=("WES", "CBA", "BHP", "PLS", "LTR"), days=30):
    rows = []
    try:
        from scrapling.fetchers import Fetcher
    except Exception as e:
        return {"error": f"Scrapling not available: {e}"}
    import yfinance as yf
    cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=days)
    for code in codes:
        row = {"code": code}
        try:
            yn = yf.Ticker(f"{code}.AX").news or []
            row["yfinance_headlines"] = len(yn)
        except Exception as e:
            row["yfinance_error"] = str(e)[:120]
        url = f"https://asx.api.markitdigital.com/asx-research/1.0/companies/{code.lower()}/announcements"
        try:
            page = Fetcher.get(url, stealthy_headers=True, timeout=30)
            data = json.loads(page.body if isinstance(page.body, (str, bytes)) else page.text)
            items = (data.get("data") or {}).get("items") or []
            recent = [it for it in items if pd.Timestamp(it.get("date")) >= cutoff] if items and items[0].get("date") else items
            row["asx_announcements_30d"] = len(recent)
            row["asx_price_sensitive_30d"] = sum(1 for it in recent if it.get("isPriceSensitive"))
            row["asx_latest"] = [(it.get("date", "")[:10], (it.get("headline") or "")[:90]) for it in recent[:3]]
            row["http_status"] = getattr(page, "status", None)
        except Exception as e:
            row["asx_error"] = f"{type(e).__name__}: {str(e)[:160]}"
        rows.append(row)
    return {"window_days": days, "rows": rows}


# ---------------------------------------------------------------- main

def write_md(res, path):
    L = [f"# Agent variant tests ({res['generated_utc']} UTC)", "",
         "Paper research only. Real costs (ASX $3 a trade + spread, crypto 0.1% + spread). Yahoo hourly history, "
         "filters fixed in advance. 'Just holding' has no costs.", ""]
    for name, r in res["agents"].items():
        L += [f"## {name}", "", "| Version | Return | Worst drop | Older half | Newer half | Trades | Buys blocked | Costs paid |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for v, s in r.items():
            if s.get("return_pct") is None:
                L.append(f"| {v} | {s.get('skipped', 'no data')} | | | | | | |")
                continue
            note = f" (emptied: {', '.join(s['emptied_by_costs'])})" if s.get("emptied_by_costs") else ""
            fmt = lambda x: "n/a" if x is None else f"{x:+.1f}%"
            L.append(f"| {v}{note} | {fmt(s['return_pct'])} | {s['max_drawdown_pct']:.1f}% | {fmt(s['older_half_pct'])} | "
                     f"{fmt(s['newer_half_pct'])} | {s.get('trades', '')} | {s.get('buys_blocked', '')} | {s.get('costs_paid', '')} |")
        L.append("")
    if res.get("kronos"):
        L += [f"Kronos-mini on CPU: {res['kronos']}", ""]
    n = res.get("news") or {}
    L += ["## News coverage (Scrapling, ASX announcements, last 30 days)", ""]
    for row in n.get("rows", []):
        L.append(f"- {row}")
    if n.get("error"):
        L.append(f"- {n['error']}")
    open(path, "w").write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kronos-dir", default="")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    plan = {"asx_bluechip_steady": ["baseline", "old_costs", "trend", "kronos"],
            "asx_smallcap_growth": ["baseline", "old_costs", "kronos"],
            "crypto_store_of_value": ["baseline", "regime", "kronos"]}
    syms = sorted({ysym(s) for n in plan for s in AGENTS_BY_NAME[n].symbols} | {"BTC-USD"})
    hourly, daily = {}, {}
    for s in syms:
        hourly[s] = fetch_hourly(s)
        daily[s] = fetch_daily(s)
        print(f"{s}: {len(hourly[s])} hourly bars from {hourly[s].index[0]}, {len(daily[s])} daily")

    kronos, kinfo = None, None
    if a.kronos_dir:
        try:
            t0 = time.time()
            kronos = KronosVote(a.kronos_dir)
            kinfo = f"loaded in {time.time() - t0:.0f}s"
        except Exception as e:
            kinfo = f"could not load: {type(e).__name__}: {e}"
            print(kinfo)

    res = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "agents": {}}
    for name, variants in plan.items():
        print(f"\n=== {name} ===")
        res["agents"][name] = run_agent(name, variants, hourly, daily, kronos)
        print(json.dumps(res["agents"][name], indent=1))
    if kronos:
        kinfo += f"; {kronos.calls} forecasts, {kronos.seconds / max(1, kronos.calls):.1f}s each"
    res["kronos"] = kinfo
    res["news"] = news_coverage()
    print(json.dumps(res["news"], indent=1, default=str))

    json.dump(res, open(os.path.join(a.out, "variants.json"), "w"), indent=1, default=str)
    write_md(res, os.path.join(a.out, "variants.md"))
    print(open(os.path.join(a.out, "variants.md")).read())


if __name__ == "__main__":
    main()
