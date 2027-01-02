"""
Single-tick agent runner — this is what a scheduler (GitHub Actions cron)
calls repeatedly. Each invocation:
  1. loads the named agent's saved state AND current risk profile from
     Supabase (profile is set from the dashboard, read fresh every tick)
  2. fetches the latest candles for each of its symbols (or just its
     primary symbol, if the profile is "aggressive" — see concentrate)
  3. checks stop-loss/take-profit on any open position
  4. asks the strategy for a fresh signal and trades on it (paper or, once
     deliberately enabled, real — see broker.py)
  5. checks the daily-loss circuit breaker (threshold depends on profile)
  6. saves the updated state + a market snapshot back to Supabase, then exits

No infinite loop, no long-running process, no server to keep on.

Usage:
    python main.py --agent trend_majors
"""

import argparse
import json
import sys
from datetime import datetime, timezone

from config import AGENTS_BY_NAME, PAPER_TRADING, LIVE_SANDBOX, MAX_LIVE_ORDER_USD, API_KEY, API_SECRET, RISK_PROFILES, symbol_costs
from data_feed import (get_live_ohlcv, get_live_ohlcv_stock, candles_for_chart, get_live_quote_crypto,
                       get_live_quote_stock, get_live_quote_us, crypto_regime)
from risk_manager import RiskManager
from broker import PaperBroker, build_live_broker
from state_store import SupabaseStateStore
from strategy_params import strategy_with_override


def run_agent(agent_name: str) -> int:
    agent = AGENTS_BY_NAME.get(agent_name)
    if agent is None:
        print(f"Unknown agent '{agent_name}'. Known agents: {list(AGENTS_BY_NAME)}", file=sys.stderr)
        return 1

    store = SupabaseStateStore()
    existing = store.load_state(agent.name)
    today = datetime.now(timezone.utc).date().isoformat()
    live = not PAPER_TRADING

    # --- Risk profile: read fresh every tick, apply on top of the agent's own config ---
    profile_name = store.get_risk_profile(agent.name)
    profile = RISK_PROFILES.get(profile_name, RISK_PROFILES["balanced"])

    effective_risk_per_trade = agent.risk_per_trade * profile["risk_multiplier"]
    effective_stop_loss_pct = agent.stop_loss_pct * profile["stop_loss_multiplier"]
    effective_take_profit_pct = agent.take_profit_pct * profile["take_profit_multiplier"]
    effective_max_daily_loss_pct = profile["max_daily_loss_pct"] if profile["max_daily_loss_pct"] is not None else agent.max_daily_loss_pct
    symbols_to_trade = [agent.symbols[0]] if profile["concentrate"] else agent.symbols

    print(f"[{agent.name}] risk profile: {profile_name} (symbols this tick: {symbols_to_trade})")

    # --- Strategy parameters: nightly-refined override if one is valid, else config.py ---
    # Paper only: the nightly refine step never writes overrides while live
    # trading is on, and this refuses to use one in live mode either.
    override = None if live else store.get_strategy_override(agent.name)
    strategy, strategy_source = strategy_with_override(agent.strategy, override)
    if strategy_source == "override":
        print(f"[{agent.name}] strategy params: nightly override {override['params']}")

    if live:
        if agent.data_source != "crypto":
            print(f"[{agent.name}] refusing: live execution is only wired up for data_source='crypto' agents (see broker.py). This agent trades {agent.data_source} data — stays paper-only.", file=sys.stderr)
            return 1

    live_broker = None
    paper_broker = None
    if live:
        try:
            live_broker = build_live_broker(agent.exchange_id, API_KEY, API_SECRET, PAPER_TRADING, LIVE_SANDBOX)
        except Exception as e:
            print(f"[{agent.name}] refusing/failing to start live broker: {e}", file=sys.stderr)
            return 1
        print(f"[{agent.name}] LIVE mode (sandbox={LIVE_SANDBOX}) — real orders {'(testnet, no real funds)' if LIVE_SANDBOX else 'WILL be sent with real funds'}")
    else:
        paper_broker = PaperBroker(
            starting_balance=agent.starting_balance,
            fee_pct=agent.fee_pct,
            fee_flat=agent.fee_flat,          # real brokerage (config.py, from 23 Dec 2026)
            slippage_pct=agent.slippage_pct,
            state_store=store,
            agent_name=agent.name,
        )

    entry_prices = {}
    if existing and existing.get("entry_prices"):
        raw = existing["entry_prices"]
        entry_prices = json.loads(raw) if isinstance(raw, str) else raw

    paused = bool(existing["paused"]) if existing else False
    stored_day = existing.get("day") if existing else None
    day_start_equity = float(existing["day_start_equity"]) if existing and existing.get("day_start_equity") else None

    if stored_day != today:
        day_start_equity = None
        paused = False

    risk = RiskManager(effective_risk_per_trade, effective_stop_loss_pct, effective_take_profit_pct)

    last_prices = {}
    market_snapshot = {}
    market_note = None

    # Market check (crypto agent): no NEW buys while the whole crypto market looks bad.
    # Sells and stop-losses still run. If the check can't be read, it blocks buys (fails safe).
    buys_allowed, market_check_note = True, None
    if agent.market_check == "crypto_regime":
        try:
            r = crypto_regime(agent.exchange_id)
            buys_allowed = r["risk_on"]
            market_check_note = (f"Market check on: BTC ${r['btc']:,.0f} vs 200-day average ${r['sma200']:,.0f}, "
                                 f"{r['change_30d_pct']:+.1f}% over 30 days. "
                                 + ("Buys allowed." if buys_allowed else "New buys paused until BTC is above its 200-day average and up over 30 days."))
        except Exception as e:
            buys_allowed = False
            market_check_note = f"Market check couldn't read BTC's daily prices ({e}), so new buys are paused this tick."
        print(f"[{agent.name}] {market_check_note}")

    weight_mode = hasattr(strategy, "target_weight") and not live
    if weight_mode:
        last_prices, market_snapshot, market_note = run_weight_symbols(
            agent, strategy, symbols_to_trade, paper_broker, entry_prices, paused, buys_allowed)

    for symbol in ([] if weight_mode else symbols_to_trade):
        try:
            if agent.data_source == "stock":
                df = get_live_ohlcv_stock(symbol, interval=agent.timeframe)
            else:
                df = get_live_ohlcv(agent.exchange_id, symbol, agent.timeframe)
        except Exception as e:
            print(f"[{agent.name}/{symbol}] data fetch failed: {e}", file=sys.stderr)
            continue

        price = df["close"].iloc[-1]

        # Paper fills use live market prices where free data allows:
        #   crypto -> the exchange's live ticker; buys pay the ask, sells get the bid
        #   ASX    -> Yahoo's latest 1-minute price (~20 min delayed), and no fills
        #             at all while the ASX is closed or the price is stale
        quote, tradable = None, True
        if not live:
            try:
                if agent.data_source == "stock":
                    q = get_live_quote_stock(symbol)
                    price = q["last"]
                    print(f"[{agent.name}/{symbol}] live price {price:.4f} ({q['age_min']} min old)")
                else:
                    quote = get_live_quote_crypto(agent.exchange_id, symbol)
                    price = quote["last"]
                    print(f"[{agent.name}/{symbol}] live bid/ask {quote['bid']:.4f}/{quote['ask']:.4f}")
            except Exception as e:
                if agent.data_source == "stock":
                    tradable = False
                    print(f"[{agent.name}/{symbol}] no paper fills this tick: {e}")
                else:
                    print(f"[{agent.name}/{symbol}] live ticker unavailable ({e}); using last candle + slippage")
        last_prices[symbol] = price

        # Market snapshot: current price + % change over the visible window,
        # so the dashboard can show something honest about current conditions
        # without pretending to predict anything.
        first_price = df["close"].iloc[0]
        change_pct = ((price / first_price) - 1) * 100 if first_price else 0.0
        market_snapshot[symbol] = {
            "price": round(float(price), 6),
            "change_pct": round(change_pct, 2),
            # last ~48 hourly candles for the dashboard's candlestick chart
            "candles": candles_for_chart(df, 48),
        }

        if agent.data_source == "stock":
            market_note = "ASX trades ~10am-4pm AEST weekdays — outside those hours this is just the last traded price."

        if not tradable:
            continue

        if paused:
            print(f"[{agent.name}/{symbol}] paused (circuit breaker tripped today) — skipping")
            continue

        held = live_broker.base_holding(symbol) if live else paper_broker.positions.get(symbol, 0.0)

        # Stop-loss / take-profit on any open position
        if held > 0 and symbol in entry_prices:
            sl = risk.stop_loss_price(entry_prices[symbol], "BUY")
            tp = risk.take_profit_price(entry_prices[symbol], "BUY")
            if price <= sl or price >= tp:
                try:
                    if live:
                        order = live_broker.execute(symbol, "SELL", held)
                        filled = order.get("filled") or held
                        store.log_trade(agent.name, symbol, "SELL", filled, price, 0.0, 0.0)
                    else:
                        paper_broker.execute(df.index[-1], symbol, "SELL", held, price, quote)
                    entry_prices.pop(symbol, None)
                    print(f"[{agent.name}/{symbol}] stop/target hit -> SELL {held:.6f} @ {price:.2f}")
                    held = 0.0
                except Exception as e:
                    print(f"[{agent.name}/{symbol}] SELL (stop/target) failed: {e}", file=sys.stderr)

        signal = strategy.generate_signal(df)

        if signal == "BUY" and held == 0 and not buys_allowed:
            print(f"[{agent.name}/{symbol}] BUY signal skipped: market check says no new buys")
        elif signal == "BUY" and held == 0:
            equity = live_broker.equity(symbols_to_trade) if live else paper_broker.equity(last_prices)
            qty = risk.position_size(equity, price)
            if live and qty * price > MAX_LIVE_ORDER_USD:
                qty = MAX_LIVE_ORDER_USD / price  # hard ceiling, independent of risk_per_trade or profile
            try:
                if live:
                    order = live_broker.execute(symbol, "BUY", qty)
                    filled = order.get("filled") or qty
                    store.log_trade(agent.name, symbol, "BUY", filled, price, 0.0, 0.0)
                    entry_prices[symbol] = price
                else:
                    fill = paper_broker.execute(df.index[-1], symbol, "BUY", qty, price, quote)
                    if fill:
                        entry_prices[symbol] = fill["price"]
                print(f"[{agent.name}/{symbol}] BUY {qty:.6f} @ {price:.2f}")
            except Exception as e:
                print(f"[{agent.name}/{symbol}] BUY failed: {e}", file=sys.stderr)

        elif signal == "SELL" and held > 0:
            try:
                if live:
                    order = live_broker.execute(symbol, "SELL", held)
                    filled = order.get("filled") or held
                    store.log_trade(agent.name, symbol, "SELL", filled, price, 0.0, 0.0)
                else:
                    paper_broker.execute(df.index[-1], symbol, "SELL", held, price, quote)
                entry_prices.pop(symbol, None)
                print(f"[{agent.name}/{symbol}] SELL {held:.6f} @ {price:.2f}")
            except Exception as e:
                print(f"[{agent.name}/{symbol}] SELL failed: {e}", file=sys.stderr)
        else:
            print(f"[{agent.name}/{symbol}] signal={signal}, no action")

    if live:
        equity = live_broker.equity(symbols_to_trade) if last_prices else (float(existing["cash"]) if existing else agent.starting_balance)
        cash = live_broker.fetch_free_balance().get("USDT", 0.0)
        positions = {s: live_broker.base_holding(s) for s in agent.symbols}
    else:
        equity = paper_broker.equity(last_prices) if last_prices else (float(existing["cash"]) if existing else agent.starting_balance)
        cash = paper_broker.cash
        positions = paper_broker.positions

    if day_start_equity is None:
        day_start_equity = equity

    drawdown_today = (equity / day_start_equity) - 1
    if drawdown_today <= -effective_max_daily_loss_pct:
        paused = True
        print(f"[{agent.name}] CIRCUIT BREAKER TRIPPED ({profile_name} profile, {effective_max_daily_loss_pct:.0%} threshold): down {drawdown_today:.1%} today. Pausing until tomorrow (UTC).")

    store.save_state(
        agent_name=agent.name,
        cash=cash,
        positions=positions,
        entry_prices=entry_prices,
        paused=paused,
        day=today,
        day_start_equity=day_start_equity,
        market_snapshot=market_snapshot,
        market_note=market_check_note or market_note,
    )

    print(f"[{agent.name}] equity=${equity:,.2f} cash=${cash:,.2f} positions={positions} paused={paused}")
    return 0


SLEEVES_KEY = "_sleeve_cash"      # kept inside entry_prices (JSON), so no table change is needed
REVIEW_KEY = "_review"            # trend_review: today's review verdict per symbol (one set of Claude calls a day)
MIN_TRADE_SHARE = 0.10            # resize only when the slice is at least 10% off its target


def _daily_candles(agent, symbol, days):
    if agent.data_source in ("stock", "mixed"):
        period = "2y" if days > 250 else ("1y" if days > 120 else "6mo")
        return get_live_ohlcv_stock(symbol, interval="1d", period=period)
    return get_live_ohlcv(agent.exchange_id, symbol, "1d", limit=days)


def _live_price(agent, symbol, fallback):
    """(price, quote, tradable, note). Paper fills only at a live price inside the market's hours."""
    if agent.data_source == "mixed" and symbol.endswith("-USD"):
        kind = "crypto"
        pair = symbol.replace("-USD", "/USDT")
    elif agent.data_source == "mixed" and not symbol.endswith(".AX"):
        kind, pair = "us", symbol
    elif agent.data_source in ("stock", "mixed"):
        kind, pair = "asx", symbol
    else:
        kind, pair = "crypto", symbol
    try:
        if kind == "crypto":
            q = get_live_quote_crypto(agent.exchange_id, pair)
            return q["last"], q, True, f"live bid/ask {q['bid']:.4f}/{q['ask']:.4f}"
        q = get_live_quote_us(pair) if kind == "us" else get_live_quote_stock(pair)
        return q["last"], None, True, f"live price {q['last']:.4f} ({q['age_min']} min old)"
    except Exception as e:
        if kind == "crypto":
            return fallback, None, True, f"live ticker unavailable ({e}); using last candle + slippage"
        return fallback, None, False, f"no paper fills this tick: {e}"


def run_weight_symbols(agent, strategy, symbols, broker, entry_prices, paused, buys_allowed):
    """
    Daily target-weight agents (strategy.target_weight): each symbol gets its own
    slice of the agent's money (like the Upgrade and Trend labs), and the slice holds
    weight x its value in that symbol. The weight comes from completed daily
    candles only. No 3%/6% stop or target: the rule itself says when to get out.
    trend_review also asks review.py before any buy, which may block or halve it.
    Paper only. Returns (last_prices, market_snapshot, market_note).
    """
    last_prices, snapshot, frames, quotes, tradable = {}, {}, {}, {}, {}
    market_note = None
    for symbol in symbols:
        try:
            df = _daily_candles(agent, symbol, getattr(strategy, "history_days", 420))
        except Exception as e:
            print(f"[{agent.name}/{symbol}] daily data fetch failed: {e}", file=sys.stderr)
            continue
        price, quote, ok, note = _live_price(agent, symbol, float(df["close"].iloc[-1]))
        print(f"[{agent.name}/{symbol}] {note}")
        frames[symbol], quotes[symbol], tradable[symbol], last_prices[symbol] = df, quote, ok, price
        first = float(df["close"].iloc[-30]) if len(df) >= 30 else float(df["close"].iloc[0])
        snapshot[symbol] = {"price": round(price, 6), "change_pct": round((price / first - 1) * 100, 2) if first else 0.0,
                            "candles": candles_for_chart(df, 48)}
    if agent.data_source == "stock":
        market_note = "ASX trades ~10am-4pm AEST weekdays — outside those hours this is just the last traded price."
    elif agent.data_source == "mixed":
        market_note = ("Each market fills only in its own hours (ASX, US, crypto 24/7). Prices are in each "
                       "market's own currency.")

    # Each symbol's slice of cash. Re-split evenly when they don't add up to the
    # agent's cash (first run on these rules, a balance reset, a profile change).
    sleeves = entry_prices.get(SLEEVES_KEY) if isinstance(entry_prices.get(SLEEVES_KEY), dict) else {}
    if set(sleeves) != set(symbols) or abs(sum(sleeves.values()) - broker.cash) > max(1.0, 0.01 * max(broker.cash, 1.0)):
        sleeves = {s: broker.cash / len(symbols) for s in symbols}
        print(f"[{agent.name}] cash split into slices: {', '.join(f'{s} ${v:,.2f}' for s, v in sleeves.items())}")
    reviews = entry_prices.get(REVIEW_KEY) if isinstance(entry_prices.get(REVIEW_KEY), dict) else {}
    today = datetime.now(timezone.utc).date().isoformat()
    fee_cap = getattr(agent, "max_fee_share", 0.02)

    for symbol in symbols:
        if symbol not in frames:
            continue
        w = strategy.target_weight(frames[symbol])
        price, held = last_prices[symbol], broker.positions.get(symbol, 0.0)
        fee_flat, fee_pct, slip = symbol_costs(agent, symbol)
        sleeve_value = sleeves[symbol] + held * price
        current_value = held * price
        rule_w = w
        wanted = min(w * sleeve_value - current_value, sleeves[symbol] - fee_flat)
        fee_ok = not (fee_flat and fee_flat > fee_cap * max(wanted, 0.0))
        if getattr(agent, "review", False) and wanted > 0 and fee_ok and tradable[symbol] and not paused:
            from review import review_buy
            r = reviews.get(symbol)
            if not r or r.get("day") != today or r.get("rule_weight") != rule_w:
                r = review_buy(agent.name, symbol, frames[symbol], rule_w)
                r.update({"day": today, "rule_weight": rule_w})
                reviews[symbol] = r
            w = rule_w * float(r.get("factor", 1.0))
            print(f"[{agent.name}/{symbol}] review: x{r.get('factor')} ({r.get('summary', '')})")
        target_value = w * sleeve_value
        diff = target_value - current_value
        print(f"[{agent.name}/{symbol}] target weight {w:.2f}{'' if w == rule_w else f' (rule {rule_w:.2f})'} "
              f"(holding ${current_value:,.2f} of a ${sleeve_value:,.2f} slice)")
        if not tradable[symbol] or paused:
            if paused:
                print(f"[{agent.name}/{symbol}] paused (circuit breaker tripped today) — skipping")
            continue
        selling_out = w == 0 and held > 0
        buying_in = w > 0 and held == 0
        if not (selling_out or buying_in or abs(diff) >= MIN_TRADE_SHARE * sleeve_value):
            continue
        broker.fee_flat, broker.fee_pct, broker.slippage_pct = fee_flat, fee_pct, slip
        if diff > 0:
            if not buys_allowed:
                print(f"[{agent.name}/{symbol}] buy skipped: market check says no new buys")
                continue
            spend = min(diff, sleeves[symbol] - fee_flat)
            if spend <= 0 or (fee_flat and fee_flat > fee_cap * spend):
                print(f"[{agent.name}/{symbol}] buy skipped: ${max(spend, 0):,.2f} is too small for the ${fee_flat:.2f} fee "
                      f"(over {fee_cap:.0%} of the trade)")
                continue
            qty = spend / (price * (1 + slip) * (1 + fee_pct))
            cash_before = broker.cash
            fill = broker.execute(frames[symbol].index[-1], symbol, "BUY", qty, price, quotes[symbol])
            if fill:
                sleeves[symbol] -= cash_before - broker.cash
                entry_prices[symbol] = fill["price"]
                print(f"[{agent.name}/{symbol}] BUY {fill['qty']:.6f} @ {fill['price']:.4f} (fee ${fill['fee']:.2f})")
        else:
            qty = held if w == 0 else min(held, -diff / price)
            if fee_flat and w > 0 and fee_flat > fee_cap * qty * price:
                continue
            cash_before = broker.cash
            fill = broker.execute(frames[symbol].index[-1], symbol, "SELL", qty, price, quotes[symbol])
            if fill:
                sleeves[symbol] += broker.cash - cash_before
                if broker.positions.get(symbol, 0.0) <= 1e-12:
                    entry_prices.pop(symbol, None)
                print(f"[{agent.name}/{symbol}] SELL {fill['qty']:.6f} @ {fill['price']:.4f} (fee ${fill['fee']:.2f})")
    broker.fee_flat, broker.fee_pct, broker.slippage_pct = agent.fee_flat, agent.fee_pct, agent.slippage_pct

    entry_prices[SLEEVES_KEY] = {s: round(v, 6) for s, v in sleeves.items()}
    if reviews:
        entry_prices[REVIEW_KEY] = reviews
    return last_prices, snapshot, market_note


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", required=True, help="Agent name from config.AGENTS")
    args = parser.parse_args()
    sys.exit(run_agent(args.agent))
