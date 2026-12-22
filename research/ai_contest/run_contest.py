"""
Runs the four AI-built strategies from Revelio Trading's video through the video's own judge (judge.py),
on free Yahoo data, and writes a scoreboard ranked the way the video ranked them: by Calmar ratio
(yearly return divided by the worst drop), not by money made.

Three tests per strategy, all paper, nothing is sent anywhere:

  training   2012 to 2020, the years the AIs built on (daily strategies only: Grok, Gemini)
  unseen     2021 to now, scored like the video. Claude's and ChatGPT's strategies need 5-minute bars,
             which Yahoo only keeps for 60 days, so for them this covers the cached 5-minute history only.
  paper      a fresh account from PAPER_START on, the forward test that grows every day

Each test is also run with double trading costs, because the video showed the winner's return halving
when fees doubled. And each strategy gets a pause check like the one Claude built in: if its trades over
the last two years add up to a loss, it shows as "would pause".

Usage:  python run_contest.py --data data            (after fetch_data.py)
"""
import argparse
import json
import math
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import judge  # noqa: E402  (the video's own backtest program, unchanged)

PAPER_START = "2026-12-22"       # the day these were added to Rade.XT
TRAIN_END = "2021-01-01"         # the video's split: built on 2012-2020, scored on 2021 onwards
UNSEEN_START = "2021-01-01"
PAUSE_DAYS = 730                 # the pause check looks at the last two years of trades
RADE_ACCOUNT = 100.0             # Rade.XT's paper agents start with $100; the judge uses $10,000. Same % either way.

STRATEGIES = {
    "claude": "Clock and calendar forex (USDJPY Tokyo fix, EURUSD London morning)",
    "grok": "Nasdaq 100 (QQQ) above 50/150/200-day averages, a third each",
    "gemini": "Buy the dip on S&P 500 and Nikkei, buy strength on gold",
    "chatgpt": "Opening range breakout on S&P 500 and DAX",
}
INTRADAY = {"claude", "chatgpt"}


def _cost_dir(data_dir, times):
    """A copy of the data folder whose markets.csv has the spread and commission multiplied by `times`.
    The price files are linked, not copied."""
    tmp = tempfile.mkdtemp(prefix=f"costs{times}_")
    for f in os.listdir(data_dir):
        if f.endswith(".csv") and f != "markets.csv":
            os.symlink(os.path.abspath(os.path.join(data_dir, f)), os.path.join(tmp, f))
    m = pd.read_csv(os.path.join(HERE, "markets.csv"))
    for c in ("spread_fixed", "spread_pct", "commission_usd_per_lot"):
        m[c] = m[c] * times
    m.to_csv(os.path.join(tmp, "markets.csv"), index=False)
    return tmp


def _feeds_ok(path, data_dir):
    mod = judge._load_strategy(path)
    missing = [f"{m}_{tf}" for m, tf in mod.DATA if not os.path.exists(os.path.join(data_dir, f"{m}_{tf}.csv"))]
    return missing


def _first_bar(data_dir, strategy):
    mod = judge._load_strategy(os.path.join(HERE, "strategies", f"{strategy}.py"))
    firsts = []
    for m, tf in mod.DATA:
        t = pd.read_csv(os.path.join(data_dir, f"{m}_{tf}.csv"), usecols=["time"], nrows=1)["time"].iloc[0]
        firsts.append(pd.Timestamp(t, tz="UTC"))
    return max(firsts)


def run_one(strategy, data_dir, start=None, end=None):
    path = os.path.join(HERE, "strategies", f"{strategy}.py")
    eng = judge.Engine(path, data_dir, end=end, start=start).run()
    rep = judge.score_report(eng)
    o = rep["overall"]
    trades = eng.all_trades()
    closed = [t for t in trades if t.exit_ns is not None]
    net = [(t.exit_ns, t.gross - t.commission - t.financing) for t in closed]
    cut = eng.t1 - PAUSE_DAYS * judge.DAY_NS
    recent = [v for ns, v in net if ns >= cut]
    wins = sum(1 for _, v in net if v > 0)
    return {
        "from": judge._ts(eng.t0).strftime("%Y-%m-%d"),
        "to": judge._ts(eng.t1).strftime("%Y-%m-%d"),
        "years": round(o["years"], 2),
        "start_value": judge.START_CASH,
        "end_value": round(o["end_value"], 2),
        "rade_100_account": round(RADE_ACCOUNT * o["end_value"] / judge.START_CASH, 2),
        "total_return_pct": round(o["total_return"] * 100, 2),
        "yearly_return_pct": round(o["cagr"] * 100, 2),
        "max_drawdown_pct": round(o["max_drawdown"] * 100, 2),
        "calmar": None if math.isinf(o["calmar"]) else round(o["calmar"], 2),
        "trades": o["trades"],
        "win_rate_pct": round(100 * wins / len(net), 1) if net else None,
        "fees_usd": round(sum(t.commission for t in trades), 2),
        "last_2y_result_usd": round(sum(recent), 2),
        "would_pause": bool(recent) and sum(recent) <= 0,
        "account_dead": eng.dead,
        "by_year": [{"year": r["year"], "return_pct": round(r["total_return"] * 100, 1)} for r in rep["by_year"]],
    }


def benchmark(data_dir, start=None, end=None):
    """The S&P 500 bought and held: price only, no costs, like the video's benchmark."""
    p = os.path.join(data_dir, "US500_D1.csv")
    if not os.path.exists(p):
        return None
    d = pd.read_csv(p)
    t = pd.to_datetime(d["time"], utc=True) + pd.Timedelta(days=1)       # the moment each daily bar closes
    s = pd.Series(d["close"].to_numpy(), index=t)
    if start:
        s = s[s.index > pd.Timestamp(start, tz="UTC")]
    if end:
        s = s[s.index <= pd.Timestamp(end, tz="UTC")]
    if len(s) < 2:
        return None
    ns = s.index.as_unit("ns").asi8 if hasattr(s.index, "as_unit") else s.index.asi8
    o = judge.measure(ns, s.to_numpy(dtype="float64"))
    return {"from": f"{s.index[0]:%Y-%m-%d}", "to": f"{s.index[-1]:%Y-%m-%d}",
            "yearly_return_pct": round(o["cagr"] * 100, 2), "max_drawdown_pct": round(o["max_drawdown"] * 100, 2),
            "calmar": round(o["calmar"], 2) if not math.isinf(o["calmar"]) else None,
            "total_return_pct": round(o["total_return"] * 100, 2)}


def _safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        msg = str(e).splitlines()[0][:200]
        if "no bars on or after the start date" in msg:
            return {"error": "no new bars yet"}
        return {"error": msg}


def run_all(data_dir, now=None):
    now = now or datetime.now(timezone.utc)
    double = _cost_dir(data_dir, 2)
    out = {"generated_utc": now.strftime("%Y-%m-%d %H:%M"), "paper_start": PAPER_START,
           "source": "https://github.com/Revelio-Trading/ai-trading-contest (MIT), run on free Yahoo data",
           "strategies": {}, "benchmark": {}}
    try:
        for s, desc in STRATEGIES.items():
            path = os.path.join(HERE, "strategies", f"{s}.py")
            row = {"what": desc, "timeframe": "5-minute" if s in INTRADAY else "daily"}
            missing = _feeds_ok(path, data_dir)
            if missing:
                row["error"] = "missing price files: " + ", ".join(missing)
                out["strategies"][s] = row
                continue
            if s in INTRADAY:
                # Only the cached 5-minute history exists. Leave 3 days for the strategy's warm-up bars.
                first = _first_bar(data_dir, s) + pd.Timedelta(days=3)
                unseen_from = max(pd.Timestamp(UNSEEN_START, tz="UTC"), first).strftime("%Y-%m-%d")
            else:
                row["training"] = _safe(run_one, s, data_dir, end=TRAIN_END)
                unseen_from = UNSEEN_START
            row["unseen"] = _safe(run_one, s, data_dir, start=unseen_from)
            row["unseen_double_costs"] = _safe(run_one, s, double, start=unseen_from)
            row["paper"] = _safe(run_one, s, data_dir, start=PAPER_START)
            out["strategies"][s] = row
            print(f"[contest] {s}: done")
        out["benchmark"]["training"] = benchmark(data_dir, start="2012-01-01", end=TRAIN_END)
        out["benchmark"]["unseen"] = benchmark(data_dir, start=UNSEEN_START)
        out["benchmark"]["paper"] = benchmark(data_dir, start=PAPER_START)
    finally:
        shutil.rmtree(double, ignore_errors=True)
    return out


def _cell(r, key, fmt="{:.1f}%"):
    if not r or "error" in r or r.get(key) is None:
        return "-"
    return fmt.format(r[key])


def scoreboard_md(res):
    lines = [f"# AI contest strategies: scoreboard",
             "",
             f"Updated {res['generated_utc']} UTC. Paper only. Strategies copied from "
             f"[Revelio Trading's repo]({res['source'].split(' ')[0]}) (MIT) and run by the video's own judge on free "
             f"Yahoo data. Ranked by Calmar (yearly return / worst drop), like the video. Not financial advice.",
             "",
             "## Unseen years (2021 to now)",
             "",
             "| Rank | Strategy | Covers | Return a year | Worst drop | Calmar | Calmar, double fees | Trades | Last 2 years | Pause rule |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    rows = []
    for s, r in res["strategies"].items():
        u = r.get("unseen") or {}
        d2 = r.get("unseen_double_costs") or {}
        score = u.get("calmar") if u.get("yearly_return_pct", -1) > 0 else 0
        rows.append((score if score is not None else 0, s, r, u, d2))
    rows.sort(key=lambda x: -x[0])
    for i, (_, s, r, u, d2) in enumerate(rows, 1):
        if "error" in r or "error" in u:
            lines.append(f"| - | {s} | {(r.get('error') or u.get('error'))} | | | | | | | |")
            continue
        pause = "would pause" if u.get("would_pause") else "on"
        lines.append(f"| {i} | **{s}** | {u['from']} to {u['to']} | {_cell(u, 'yearly_return_pct')} | "
                     f"{_cell(u, 'max_drawdown_pct')} | {_cell(u, 'calmar', '{:.2f}')} | {_cell(d2, 'calmar', '{:.2f}')} | "
                     f"{u['trades']} | ${u['last_2y_result_usd']:,.0f} | {pause} |")
    b = res["benchmark"].get("unseen")
    if b:
        lines.append(f"| | S&P 500 bought and held | {b['from']} to {b['to']} | {b['yearly_return_pct']:.1f}% | "
                     f"{b['max_drawdown_pct']:.1f}% | {b['calmar']} | | | | |")
    lines += ["",
              "Claude and ChatGPT trade 5-minute bars, which Yahoo keeps for 60 days only, so their row covers the "
              "5-minute history cached so far, not 2021 onwards. It grows every day. A short window has a noisy Calmar.",
              "",
              "## Paper test since " + res["paper_start"],
              "",
              "| Strategy | $100 account now | Return | Worst drop | Trades |",
              "| --- | --- | --- | --- | --- |"]
    for s, r in res["strategies"].items():
        p = r.get("paper") or {}
        if "error" in r or "error" in p:
            lines.append(f"| {s} | {(r.get('error') or p.get('error'))} | | | |")
            continue
        lines.append(f"| {s} | ${p['rade_100_account']:.2f} | {_cell(p, 'total_return_pct')} | "
                     f"{_cell(p, 'max_drawdown_pct')} | {p['trades']} |")
    b = res["benchmark"].get("paper")
    if b:
        lines.append(f"| S&P 500 bought and held | ${RADE_ACCOUNT * (1 + b['total_return_pct'] / 100):.2f} | "
                     f"{b['total_return_pct']:.1f}% | {b['max_drawdown_pct']:.1f}% | |")
    lines += ["",
              "## Training years (2012 to 2020, daily strategies)",
              "",
              "| Strategy | Return a year | Worst drop | Calmar | Trades |",
              "| --- | --- | --- | --- | --- |"]
    for s, r in res["strategies"].items():
        t = r.get("training")
        if not t:
            continue
        if "error" in t:
            lines.append(f"| {s} | {t['error']} | | | |")
            continue
        lines.append(f"| {s} | {_cell(t, 'yearly_return_pct')} | {_cell(t, 'max_drawdown_pct')} | "
                     f"{_cell(t, 'calmar', '{:.2f}')} | {t['trades']} |")
    b = res["benchmark"].get("training")
    if b:
        lines.append(f"| S&P 500 bought and held | {b['yearly_return_pct']:.1f}% | {b['max_drawdown_pct']:.1f}% | {b['calmar']} | |")
    lines += ["",
              "**Pause rule**: Claude's strategy already switches each of its three trades off while its recent paper "
              "results are negative. The column above applies the same idea to every strategy: if its trades over the "
              "last two years add up to a loss, it shows \"would pause\".",
              ""]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=os.path.join(HERE, "data"))
    p.add_argument("--out", default=os.path.join(HERE, "results"))
    a = p.parse_args(argv)
    res = run_all(a.data)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "scoreboard.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    md = scoreboard_md(res)
    with open(os.path.join(a.out, "scoreboard.md"), "w") as fh:
        fh.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
