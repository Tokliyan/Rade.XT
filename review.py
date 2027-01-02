"""
Review layer for the trend_review paper agent (2 Jan 2027, from the "AI research team"
videos Harsh shared). The trend rule proposes a buy; two separate Claude agents then look
at that one market, each in its own call, so neither can echo the other:

  quant agent  sees ONLY numbers (trend, momentum, swings, volume, drawdown) and answers
               SUPPORT or OPPOSE
  risk agent   sees recent headlines and plain price facts, never the quant's answer, and
               builds the strongest bear case, scored 0-10

They can only make the buy smaller, never bigger, and never touch a sell:
  quant OPPOSE and bear score >= 7  -> block (x0)
  one of the two                    -> halve (x0.5)
  neither                           -> the rule's buy as is (x1)

If a call fails (no key, outage), the rule's buy goes ahead unchanged and the note says so,
so the twin only differs from trend_portfolio when the agents actually spoke. Paper only.
Cost: two small Claude calls per proposed buy per day (see README).
"""
import json
import math
import re

import numpy as np
import pandas as pd

MODEL = "claude-haiku-4-5-20251001"     # same model as the news agents
BLOCK_SCORE = 7

NAMES = {
    "STW.AX": "SPDR S&P/ASX 200 fund (Australian shares)", "SPY": "SPDR S&P 500 fund (US shares)",
    "QQQ": "Invesco Nasdaq 100 fund (US tech shares)", "EEM": "iShares emerging markets fund",
    "VGK": "Vanguard Europe fund", "GLD": "SPDR gold fund", "SLV": "iShares silver fund",
    "USO": "United States Oil fund", "TLT": "iShares 20+ year US Treasury bond fund",
    "IEF": "iShares 7-10 year US Treasury bond fund", "BTC-USD": "Bitcoin", "ETH-USD": "Ether",
}


def quant_numbers(df: pd.DataFrame) -> dict:
    c = df["close"].astype(float)
    out = {"price": round(float(c.iloc[-1]), 4)}
    if len(c) >= 200:
        m200 = float(c.tail(200).mean())
        out["pct_above_200_day_average"] = round(100 * (c.iloc[-1] / m200 - 1), 1)
    for n in (20, 60, 250):
        if len(c) > n:
            out[f"return_{n}_days_pct"] = round(100 * (c.iloc[-1] / c.iloc[-1 - n] - 1), 1)
    r = c.pct_change().dropna()
    ann = 365 if (pd.DatetimeIndex(df.index).dayofweek >= 5).any() else 252
    if len(r) >= 60:
        out["yearly_swings_last_60_days_pct"] = round(100 * float(r.tail(60).std()) * math.sqrt(ann), 1)
    if len(r) >= 250:
        out["yearly_swings_last_year_pct"] = round(100 * float(r.tail(250).std()) * math.sqrt(ann), 1)
    hi = float(c.tail(250).max())
    out["pct_below_1_year_high"] = round(100 * (1 - c.iloc[-1] / hi), 1)
    if "volume" in df and df["volume"].tail(31).notna().all() and float(df["volume"].tail(31).iloc[:-1].mean()) > 0:
        v = df["volume"].astype(float)
        out["volume_vs_30_day_average"] = round(float(v.iloc[-1] / v.tail(31).iloc[:-1].mean()), 2)
    return out


def _ask(prompt: str, max_tokens: int = 300) -> str:
    import anthropic
    client = anthropic.Anthropic()   # reads ANTHROPIC_API_KEY
    msg = client.messages.create(model=MODEL, max_tokens=max_tokens,
                                 messages=[{"role": "user", "content": prompt}])
    return msg.content[0].text


def _json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else {}


def quant_agent(symbol: str, numbers: dict) -> dict:
    prompt = (
        "You are a quant analyst. Judge ONLY from these numbers; you have no news and no opinions "
        "from anyone else. A simple trend rule wants to buy this market now. Say whether the numbers "
        "support that buy.\n\n"
        f"Numbers: {json.dumps(numbers)}\n\n"
        'Reply with JSON only: {"vote": "SUPPORT" or "OPPOSE", "reason": "<one sentence>"}'
    )
    d = _json(_ask(prompt, 150))
    vote = str(d.get("vote", "")).upper()
    if vote not in ("SUPPORT", "OPPOSE"):
        raise ValueError(f"unclear quant vote: {d}")
    return {"vote": vote, "reason": str(d.get("reason", ""))[:300]}


def risk_agent(symbol: str, facts: dict, headlines: list) -> dict:
    prompt = (
        "You are a risk analyst whose only job is the bear case. Another team wants to buy "
        f"{NAMES.get(symbol, symbol)} now. You have not seen their reasons and must not guess them. "
        "Build the strongest honest case that it falls over the next month, then score how serious "
        "that case is from 0 (nothing real) to 10 (strong, specific reasons).\n\n"
        f"Price facts: {json.dumps(facts)}\n"
        "Recent headlines:\n" + ("\n".join(f"- {h}" for h in headlines) if headlines else "- none found") + "\n\n"
        'Reply with JSON only: {"score": <0-10>, "bear_case": "<two sentences at most>"}'
    )
    d = _json(_ask(prompt, 250))
    score = float(d.get("score"))
    if not (0 <= score <= 10) or np.isnan(score):
        raise ValueError(f"bad bear score: {d}")
    return {"score": score, "bear_case": str(d.get("bear_case", ""))[:400]}


def combine(quant_vote: str, bear_score: float) -> float:
    votes_against = int(quant_vote == "OPPOSE") + int(bear_score >= BLOCK_SCORE)
    return {0: 1.0, 1: 0.5, 2: 0.0}[votes_against]


def review_buy(agent_name: str, symbol: str, df: pd.DataFrame, rule_weight: float) -> dict:
    """Returns {"factor": 0 | 0.5 | 1, "quant": {...}, "risk": {...}, "summary": str}. Never raises."""
    try:
        from strategy import completed_daily
        done = completed_daily(df)
        numbers = quant_numbers(done)
        quant = quant_agent(symbol, numbers)
        try:
            from news_feed import fetch_recent_headlines
            headlines = fetch_recent_headlines(symbol, 8)
        except Exception:
            headlines = []
        facts = {k: numbers[k] for k in ("price", "return_20_days_pct", "pct_below_1_year_high") if k in numbers}
        risk = risk_agent(symbol, facts, headlines)
        factor = combine(quant["vote"], risk["score"])
        word = {1.0: "buy as the rule says", 0.5: "buy halved", 0.0: "buy blocked"}[factor]
        return {"factor": factor, "quant": quant, "risk": risk, "headlines": len(headlines),
                "summary": f"{word}: quant {quant['vote'].lower()}, bear case {risk['score']:g}/10"}
    except Exception as e:
        return {"factor": 1.0, "error": str(e)[:200],
                "summary": "review unavailable, rule's buy used as is"}
