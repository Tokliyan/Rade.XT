"""
Resets ONE paper agent to its config.py starting_balance: all cash, no
positions, no stored entry prices or slices. Paper only (refuses if
PAPER_TRADING is off). Used on 2 Jan 2027 to move the two ASX price agents
from $100 to $10,000 (Harsh's pick from the Upgrade lab). The report cards
treat this as a balance reset and start a fresh curve from it.

Usage (GitHub Actions "Reset Paper Balance", manual):
    python reset_paper_balance.py --agent asx_bluechip_steady
"""
import argparse
import json
import sys
from datetime import datetime, timezone

from config import AGENTS_BY_NAME, PAPER_TRADING


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True)
    a = ap.parse_args()
    if not PAPER_TRADING:
        print("refusing: PAPER_TRADING is off — a reset only ever touches paper balances", file=sys.stderr)
        return 1
    agent = AGENTS_BY_NAME.get(a.agent)
    if agent is None:
        print(f"unknown agent {a.agent!r}", file=sys.stderr)
        return 1
    from state_store import SupabaseStateStore
    store = SupabaseStateStore()
    before = store.load_state(agent.name) or {}
    print(f"[{agent.name}] before: cash={before.get('cash')} positions={before.get('positions')}")
    snapshot = before.get("market_snapshot")
    snapshot = json.loads(snapshot) if isinstance(snapshot, str) and snapshot else (snapshot or {})
    store.save_state(
        agent_name=agent.name,
        cash=float(agent.starting_balance),
        positions={},
        entry_prices={},
        paused=False,
        day=datetime.now(timezone.utc).date().isoformat(),
        day_start_equity=float(agent.starting_balance),
        market_snapshot=snapshot,
    )
    after = store.load_state(agent.name) or {}
    print(f"[{agent.name}] after: cash={after.get('cash')} positions={after.get('positions')}")
    return 0 if float(after.get("cash") or 0) == float(agent.starting_balance) else 1


if __name__ == "__main__":
    sys.exit(main())
