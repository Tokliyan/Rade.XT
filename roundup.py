"""
8am Sydney roundup for the two trend agents (free: no Claude calls). For each of the 12
markets: price, distance from its 200-day average, the rule's target weight, what each
agent holds, and trend_review's latest quant/risk verdict. Writes reports/roundup.json for
the dashboard. Reads Supabase and Yahoo; never trades, never writes to Supabase.
"""
import json
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from config import AGENTS_BY_NAME, TREND_MARKETS
from data_feed import get_live_ohlcv_stock
from strategy import completed_daily

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports", "roundup.json")
AGENTS = ("trend_portfolio", "trend_review")


def _json(v, default):
    if isinstance(v, str):
        try:
            return json.loads(v)
        except Exception:
            return default
    return v if v is not None else default


def build(store=None, fetch=get_live_ohlcv_stock, now=None):
    now = now or datetime.now(timezone.utc)
    states = {}
    if store is not None:
        states = {r["agent_name"]: r for r in store.all_agent_state() if r.get("agent_name") in AGENTS}
    strat = AGENTS_BY_NAME["trend_portfolio"].strategy
    markets, errors = [], []
    for sym in TREND_MARKETS:
        row = {"symbol": sym}
        try:
            df = fetch(sym, interval="1d", period="2y")
            done = completed_daily(df, now)
            c = done["close"]
            m200 = float(c.tail(200).mean())
            row.update({"price": round(float(c.iloc[-1]), 4), "as_of": str(done.index[-1].date()),
                        "vs_200_day_pct": round(100 * (float(c.iloc[-1]) / m200 - 1), 1),
                        "change_20_days_pct": round(100 * (float(c.iloc[-1]) / float(c.iloc[-21]) - 1), 1),
                        "rule_weight": strat.target_weight(df, now)})
        except Exception as e:
            errors.append(f"{sym}: {e}")
        for a in AGENTS:
            st = states.get(a) or {}
            pos = _json(st.get("positions"), {})
            snap = _json(st.get("market_snapshot"), {})
            q = float(pos.get(sym) or 0)
            px = float((snap.get(sym) or {}).get("price") or row.get("price") or 0)
            row[f"{a}_value"] = round(q * px, 2)
            if a == "trend_review":
                rv = (_json(st.get("entry_prices"), {}).get("_review") or {}).get(sym)
                if rv:
                    row["review"] = {k: rv.get(k) for k in ("day", "factor", "summary", "quant", "risk")}
        markets.append(row)
    agents = {}
    for a in AGENTS:
        st = states.get(a) or {}
        cash = float(st.get("cash") or AGENTS_BY_NAME[a].starting_balance)
        held = sum(m.get(f"{a}_value", 0) for m in markets)
        agents[a] = {"equity": round(cash + held, 2), "cash": round(cash, 2), "start": AGENTS_BY_NAME[a].starting_balance}
    up = [m["symbol"] for m in markets if m.get("rule_weight", 0) > 0]
    sydney = now.astimezone(ZoneInfo("Australia/Sydney"))
    summary = (f"{len(up)} of {len(markets)} markets are in an uptrend the rule would hold"
               + (f" ({', '.join(up)})" if up else "") + ". "
               + " ".join(f"{a}: ${v['equity']:,.2f}." for a, v in agents.items()))
    return {"generated_utc": now.strftime("%Y-%m-%d %H:%M"), "sydney": sydney.strftime("%a %d %b, %I:%M %p"),
            "paper_only": True, "summary": summary, "agents": agents, "markets": markets, "errors": errors}


def main():
    store = None
    if os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_KEY"):
        from state_store import SupabaseStateStore
        store = SupabaseStateStore()
    out = build(store)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1, default=str)
    print(out["summary"])
    for e in out["errors"]:
        print("error:", e)


if __name__ == "__main__":
    main()
