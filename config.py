"""
Defines the trading agents. Each AgentConfig is one independent bot:
its own asset class, symbols, strategy, risk settings, its own slice
of money — and (via Supabase) its own persisted state between runs.

Add a new agent by adding a new AgentConfig to AGENTS below. "More
agents" is just adding entries here — no new plumbing needed.
"""

import os
from dataclasses import dataclass
from typing import List, Protocol


class Strategy(Protocol):
    def generate_signal(self, df) -> str: ...


@dataclass
class AgentConfig:
    name: str                       # unique id — used as the Supabase row key
    symbols: List[str]
    strategy: Strategy
    data_source: str = "crypto"     # "crypto" (ccxt/Binance) or "stock" (yfinance, free ASX/US data)
    exchange_id: str = "binance"    # only used when data_source == "crypto"
    timeframe: str = "1h"           # candle size; for data_source="stock" this is passed to yfinance as interval
    starting_balance: float = 100.0  # bigger numbers, same underlying math
    risk_per_trade: float = 0.02    # fraction of equity risked per trade
    stop_loss_pct: float = 0.03
    take_profit_pct: float = 0.06
    fee_pct: float = 0.001          # % fee per trade (crypto exchanges charge this way)
    fee_flat: float = 0.0           # flat brokerage per trade (ASX brokers charge this way)
    slippage_pct: float = 0.0005    # price moving against each fill when there's no live bid/ask
    market_check: str = ""          # "crypto_regime": no new buys unless BTC is above its 200-day average and up over 30 days
    max_daily_loss_pct: float = 0.08  # circuit breaker: auto-pause for the day past this
    review: bool = False            # trend_review only: quant + risk agents may block or halve a buy (review.py)
    max_fee_share: float = 0.02     # daily-rule agents skip a trade whose flat fee is over this share of it
    backtestable: bool = True  # False for strategies that can't meaningfully replay
                                 # historical data (e.g. anything reading LIVE news —
                                 # there's no way to "see" what a headline said months
                                 # ago, so a rolling-window backtest of it is meaningless,
                                 # not just unavailable yet)


# --- Real trading costs on PAPER trades (from 23 Dec 2026) ---
# ASX: $3 flat brokerage per trade, what Stake and Moomoo charge for ASX
# trades (finder.com.au "Cheapest Stock Brokers Australia 2026", read 23 Dec
# 2026; Superhero is $2, CMC Invest is $0 only on a first buy under $1,000
# and $11 on sells). On a $100 account that's ~3% a side, on purpose.
# Crypto: 0.1% a side, Binance's regular-user spot fee (Binance FAQ, read
# 23 Dec 2026), and buys pay the live ask / sells get the live bid.
# Slippage below is an estimate used only when no live quote is available.
ASX_BROKERAGE_FLAT = 3.0
CRYPTO_FEE_PCT = 0.001
REAL_COSTS_SINCE = "2026-12-23"   # the go-live scorecard only counts days from here
GO_LIVE_MIN_DAYS = 90             # 3 months beating "just hold the market" after costs

# Safety switch: while True, no real orders are ever sent, no matter what
# broker credentials exist. Applies to every agent.
PAPER_TRADING: bool = True

# Real broker/exchange API credentials — only read from environment
# variables, only used if PAPER_TRADING is False (crypto agents only —
# see broker.py; stock agents have no live-execution path built yet).
API_KEY: str = os.getenv("EXCHANGE_API_KEY", "")
API_SECRET: str = os.getenv("EXCHANGE_API_SECRET", "")

# Only needed by the 2 news-sentiment agents below — costs real money per
# call (Claude API), unlike everything else in this project. See README.
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

# --- Live-trading specific settings (only relevant once PAPER_TRADING=False) ---
LIVE_SANDBOX: bool = True
MAX_LIVE_ORDER_USD: float = 20.0

# --- Switchable risk profiles ---
# Chosen per-agent from the dashboard (via the set-risk-profile Edge
# Function), read fresh at the start of every tick. "balanced" is each
# agent's own configured values above, left untouched. The other two
# scale those values — including "aggressive", which concentrates into
# a single symbol and risks much more per trade. One thing that does NOT
# change with profile: a circuit breaker always exists. Aggressive gets a
# higher ceiling (still real risk tolerance), never an unlimited one.
RISK_PROFILES = {
    "conservative": {
        "risk_multiplier": 0.5,     # half the agent's normal risk_per_trade
        "stop_loss_multiplier": 0.7,   # tighter stop
        "take_profit_multiplier": 0.7,
        "max_daily_loss_pct": 0.04,     # lower ceiling than default
        "concentrate": False,
    },
    "balanced": {
        "risk_multiplier": 1.0,
        "stop_loss_multiplier": 1.0,
        "take_profit_multiplier": 1.0,
        "max_daily_loss_pct": None,     # use the agent's own configured value
        "concentrate": False,
    },
    "aggressive": {
        "risk_multiplier": 5.0,     # much bigger bets
        "stop_loss_multiplier": 1.5,   # wider stop, more room to move
        "take_profit_multiplier": 2.5,
        "max_daily_loss_pct": 0.20,     # higher ceiling — still a real cap, not disabled
        "concentrate": True,        # only trades the first symbol in the agent's list
    },
}


def _build_agents() -> List[AgentConfig]:
    # Imported here (not at module top) to avoid a circular import with strategy.py
    from strategy import (NewsSentimentStrategy, HoldStrategy, DonchianBreakoutStrategy,
                          TrendVolTargetStrategy)

    # 2 Jan 2027, Harsh picked all four Upgrade lab changes (research/upgrade_lab/
    # results/lab.md): the 3 price agents move to DAILY rules, and the two ASX
    # price agents get a $10,000 paper balance so a $3 trade costs 0.03%, not 3%.
    # Before: blue chips SMA 10/30 hourly, small caps RSI 14 hourly, crypto
    # SMA 10/30 hourly + the BTC market check, all on $100.

    return [
        # Steady bucket: large, established ASX blue chips. Trend-following —
        # ride the wave once a stock is clearly moving.
        AgentConfig(
            name="asx_bluechip_steady",
            symbols=["CBA.AX", "BHP.AX"],
            strategy=HoldStrategy(),            # lab: nothing active beat just holding these two
            data_source="stock",
            timeframe="1d",
            starting_balance=10_000.0,
            fee_pct=0.0, fee_flat=ASX_BROKERAGE_FLAT, slippage_pct=0.0005,  # big caps: tight spread
        ),
        # High-growth bucket: small, volatile ASX lithium miners — the
        # closest honest stand-in for "IPO-style" risk, since literal
        # pre-listing IPOs have no price history to trade on.
        AgentConfig(
            name="asx_smallcap_growth",
            symbols=["PLS.AX", "LTR.AX"],
            strategy=DonchianBreakoutStrategy(entry_days=55, exit_days=20),   # lab: buy a 55-day high, sell a 20-day low
            data_source="stock",
            timeframe="1d",
            starting_balance=10_000.0,
            risk_per_trade=0.015,
            fee_pct=0.0, fee_flat=ASX_BROKERAGE_FLAT, slippage_pct=0.003,   # small miners: wide spread
        ),
        # Reliability / store-of-value bucket: Bitcoin plus PAXG, a token
        # backed 1:1 by physical gold — real digital "value" assets, both
        # tradeable on the same crypto pipeline as everything else.
        AgentConfig(
            name="crypto_store_of_value",
            symbols=["BTC/USDT", "PAXG/USDT"],
            strategy=TrendVolTargetStrategy(),  # lab: above the 200-day average (weekly look), smaller bets when wild
            data_source="crypto",
            exchange_id="binance",
            timeframe="1d",
            fee_pct=CRYPTO_FEE_PCT, slippage_pct=0.001,
            # market_check="crypto_regime" was on from 23 Dec 2026; the new rule has its own
            # 200-day test per asset and was tested without the extra BTC check, so it's off.
        ),
        # News-sentiment experiment (COSTS MONEY — see README). Price and
        # execution stay on the normal free rails; only the buy/sell
        # decision itself comes from a Claude sentiment call on real
        # headlines instead of a price-pattern rule.
        AgentConfig(
            name="news_sentiment_asx",
            symbols=["WES.AX"],
            strategy=NewsSentimentStrategy(news_symbol="WES.AX"),
            data_source="stock",
            timeframe="1h",
            fee_pct=0.0, fee_flat=ASX_BROKERAGE_FLAT, slippage_pct=0.0005,
            backtestable=False,  # always reads TODAY's news — a rolling-window
                                  # backtest of it would just be asking "what
                                  # does Claude think of today" repeatedly
        ),
        AgentConfig(
            name="news_sentiment_crypto",
            symbols=["BTC/USDT"],
            strategy=NewsSentimentStrategy(news_symbol="BTC-USD"),  # yfinance ticker for news only; price/execution still via Binance above
            data_source="crypto",
            exchange_id="binance",
            timeframe="1h",
            fee_pct=CRYPTO_FEE_PCT, slippage_pct=0.0005,
            backtestable=False,
        ),
    ]


# 12-market trend portfolio (2 Jan 2027, Harsh: "build both" at $1,000 each). The Trend lab
# winner: each market held only while above its 200-day average (weekly look), bets shrunk
# when it swings over 40% a year (research/upgrade_lab/results/trend_lab.md). "mixed" = daily
# Yahoo candles for all 12; fills at the live price in each market's own hours (ASX, US, or
# 24/7 crypto via Binance), $3 a trade for funds, 0.1% for crypto. Prices in each market's
# own currency (USD funds and crypto, AUD for STW), not converted.
TREND_MARKETS = ["STW.AX", "SPY", "QQQ", "EEM", "VGK", "GLD", "SLV", "USO", "TLT", "IEF", "BTC-USD", "ETH-USD"]


def symbol_costs(agent: "AgentConfig", symbol: str):
    """(fee_flat, fee_pct, slippage_pct) for one symbol; mixed agents price crypto and funds differently."""
    if agent.data_source == "mixed":
        if symbol.endswith("-USD"):
            return 0.0, CRYPTO_FEE_PCT, 0.001
        return ASX_BROKERAGE_FLAT, 0.0, 0.0005
    return agent.fee_flat, agent.fee_pct, agent.slippage_pct


def _trend_agents() -> List[AgentConfig]:
    from strategy import TrendVolTargetStrategy
    common = dict(symbols=list(TREND_MARKETS), data_source="mixed", timeframe="1d", starting_balance=1_000.0,
                  fee_flat=ASX_BROKERAGE_FLAT, fee_pct=0.0, slippage_pct=0.0005)
    return [
        AgentConfig(name="trend_portfolio", strategy=TrendVolTargetStrategy(), **common),
        # Same rule; before any buy a quant agent (numbers only) and a separate risk agent
        # (bear case, never sees the quant's answer) may block or halve it. Costs Claude calls.
        AgentConfig(name="trend_review", strategy=TrendVolTargetStrategy(), review=True, **common),
    ]


AGENTS: List[AgentConfig] = _build_agents() + _trend_agents()
AGENTS_BY_NAME = {a.name: a for a in AGENTS}
