# Trading Bot — autonomous, multi-agent, free to run

Three independent paper-trading agents, each with its own strategy and
symbols, running unattended on a schedule and checkpointing their state
to Supabase between runs — so there's no server to keep on and nothing
you have to pay for.

**Read this whole file before running anything live. Automated trading can
lose real money quickly — the code runs exactly what you tell it to, with
no judgment of its own.**

## How the pieces fit

```
GitHub Actions (free cron)
        |
        v
  main.py --agent <name>   <-- one single "tick": fetch price, decide, trade, exit
        |
        v
     Supabase              <-- remembers cash/positions/pauses between runs
        |
        v
  dashboard.html            <-- you open this every couple of days to check in
```

| File | Purpose |
|---|---|
| `config.py` | Defines the 3 agents: symbols, strategy, risk settings, the global `PAPER_TRADING` switch |
| `strategy.py` | `SmaCrossStrategy` (trend-following) and `RsiMeanReversionStrategy` (bets on snap-backs) |
| `risk_manager.py` | Position sizing + stop-loss/take-profit |
| `broker.py` | `PaperBroker` (simulated fills), `LiveBroker` (guarded stub, unwired on purpose) |
| `state_store.py` | Reads/writes each agent's state and trade log to Supabase |
| `data_feed.py` | Live candles via ccxt, or synthetic data for offline testing |
| `backtester.py` / `demo_backtest.py` | Replay a strategy over historical (or synthetic) data |
| `main.py` | The single-tick runner GitHub Actions calls on a schedule |
| `daily_digest.py`, `fundamentals.py` | Daily AI digest + company numbers for the dashboard (v3) |
| `.github/workflows/trading-bot.yml` | The free scheduler — runs all 3 agents every 30 min |
| `.github/workflows/heartbeat.yml` | Starts `trading-bot.yml` on every :00 and :30, because GitHub's own cron only fires a few times a day |
| `supabase_schema.sql` | Run once in Supabase to create the two tables |
| `dashboard.html` | Standalone check-in page — deploy on Netlify like leadlensai |

## The 5 agents it ships with

Split across genuinely different asset classes, not just different coins:

- **asx_bluechip_steady** — SMA crossover (trend-following) on CBA.AX,
  BHP.AX — large, established ASX companies. The "steady" bucket.
- **asx_smallcap_growth** — RSI mean-reversion on PLS.AX, LTR.AX — small,
  volatile ASX lithium miners. The closest honest stand-in for "IPO-style"
  high growth/high risk — literal pre-listing IPOs have no price history
  to trade on, so this uses small, newer-ish, high-volatility stocks
  instead of pretending to simulate something that isn't simulatable.
- **crypto_store_of_value** — SMA crossover on BTC/USDT, PAXG/USDT (a
  token backed 1:1 by physical gold) — the "hold value" bucket, both
  digital and physical, both on the same crypto pipeline as before.
- **news_sentiment_asx** / **news_sentiment_crypto** — the odd ones out:
  instead of a price-pattern rule, these ask Claude to read real recent
  headlines (free, via yfinance's news feed) and classify sentiment as
  the buy/sell signal. **This is the only part of the project that costs
  real money** — see "News agents" below.

Stock data comes free from Yahoo Finance via `yfinance` — no account, no
API key. Two things worth knowing: it's an unofficial wrapper so it's
occasionally flaky, and the ASX only trades ~10am-4pm AEST on weekdays —
outside those hours a stock agent's tick just sees the same last price
again and does nothing, which is harmless but means don't expect action
from the ASX agents overnight or on weekends.

Different strategy logic and/or different symbols per agent, each with
its own simulated balance, so you can compare which approach actually
holds up over time. Add a 4th by adding one more `AgentConfig` to
`config.py` — the scheduler and dashboard pick it up automatically once
you also add its name to the workflow's `matrix.agent` list.

## Setup (do this once)

1. **Supabase** — open your existing project's SQL editor and run
   `supabase_schema.sql`. Then grab two things from Project Settings → API:
   - the **service role key** (secret — write access, bypasses RLS)
   - the **anon public key** (safe to expose — read-only, per the schema's policies)

2. **GitHub repo** — push this project to a **public** GitHub repo (public =
   unlimited free Actions minutes; private repos get a limited free
   quota). No secrets are ever committed, so public is fine.
   In the repo's Settings → Secrets and variables → Actions, add:
   - `SUPABASE_URL` — your project URL
   - `SUPABASE_KEY` — the **service role** key from step 1

3. **Enable the workflow** — it starts running automatically on the cron
   schedule once it's on the default branch. You can also trigger it
   manually from the Actions tab any time ("Run workflow" button).
   
   One GitHub quirk worth knowing: scheduled workflows get disabled if a
   repo sees no commits for 60 days. Any small commit resets that clock.

4. **Dashboard** — open `dashboard.html`, fill in `SUPABASE_URL` and
   `SUPABASE_ANON_KEY` (the anon key from step 1, **not** the service
   key). No backend or server needed to host it — it's a static file
   that talks to Supabase directly from the browser. Cheapest path
   since the repo already exists: enable **GitHub Pages** (repo →
   Settings → Pages → Deploy from branch → `main` → `/`), which serves
   it free from the same repo with no extra signup. Netlify (like
   leadlensai) or Render's **Static Site** type work identically if you'd
   rather use those — just skip Render's "Create new service" flow,
   that's for long-running processes this doesn't have. Bookmark
   whichever URL you land on — that's your check-in page.

## Before you touch real money

1. **Backtest on real historical data, not just the synthetic demo.** Pull
   real candles (`data_feed.get_live_ohlcv`) or load a CSV you already have,
   and run `backtester.run_backtest` on a long, varied time period.
2. **Watch for overfitting.** If you tweak a strategy until backtest
   returns look amazing, you've probably just fit noise in that specific
   history. Test on data the strategy hasn't "seen."
3. **Let it paper trade for a real stretch of time** — weeks, not days —
   before ever considering flipping `PAPER_TRADING` to `False`.
4. **`LiveBroker` is deliberately unfinished.** Wiring real order-sending
   is left as a manual step — via `ccxt`'s `create_order()` for crypto
   exchanges, or a broker SDK like `alpaca-py` for stocks — tested against
   that exchange's sandbox/testnet endpoint first.
5. **Most exchanges/brokers require you to be 18+** to open an account and
   trade with real funds; a custodial account with a parent/guardian is
   the usual route otherwise.
6. **Nothing here is financial advice.** Both included strategies are
   templates to test and refine, not proven money-makers — the honest
   synthetic-data demo results (some agents up, some down) are the point:
   treat any backtest as a hypothesis, not a result to trust outright.

## Going live — the actual next steps, in order

**Only `crypto_store_of_value` has a live-execution path.** The two ASX
agents are paper-only for now — `main.py` will refuse to run either of
them live, since there's no real ASX broker wired up (that'd need a
separate Australian broker with API access, its own account, and its own
integration work — a real project on its own, not started here).

1. **Finish and run the paper setup above first.** Everything below builds
   on top of it — same agents, same Supabase, same dashboard.

2. **Testnet next — costs nothing, needs no account verification.**
   Sign up free at your exchange's sandbox — for Binance,
   testnet.binance.vision — and generate a testnet API key (fake balance,
   real order mechanics). Add it to GitHub Secrets as `EXCHANGE_API_KEY` /
   `EXCHANGE_API_SECRET`, then set `PAPER_TRADING = False` in `config.py`
   (leave `LIVE_SANDBOX = True`). Push. This proves the whole "fully
   automated, actually placing orders" pipeline end to end, with zero
   money and zero age/KYC restriction.

3. **Real money is a separate, later decision — gated on purpose.** When
   (if) you get there: you'll need a verified 18+ account, or a parent
   holding one on your behalf. Generate a real API key with **TRADE
   permissions only — never enable withdrawal** on it, so a leaked key
   can't drain funds, only trade badly. Set `LIVE_SANDBOX = False` and the
   `CONFIRM_LIVE_TRADING` GitHub secret to exactly `YES-I-UNDERSTAND` —
   three separate switches have to agree before a single real order goes
   out. Start with an amount you'd be fine losing entirely, because that's
   the realistic range of outcomes for an unproven strategy.

`MAX_LIVE_ORDER_USD` in `config.py` (default $20) is a hard ceiling on any
single live order regardless of what the risk manager calculates — a second,
blunter safety net for a first real deployment. Raise it only once you've
watched it behave correctly for a while.

## Market conditions, historical ranges, and risk profiles

Three additions on top of the original setup:

- **Market conditions** — each agent card shows the live price and %
  change for its symbols, pulled fresh every tick. For the ASX agents
  this also notes when the market's closed, since outside ~10am-4pm AEST
  weekdays you're just seeing the last traded price.
- **Historical range** — instead of a fake "projected value," each card
  shows the real spread of outcomes when this exact strategy was replayed
  over actual past price data in overlapping 14-day windows (e.g. "-13%
  to +11%, typical -1%, n=48 windows"). This is honest history, explicitly
  not a prediction — a strategy that ranged wildly in the past will very
  likely keep doing so, and a narrow historical range is not a promise
  either. Computed by `backtest_stats.py`, refreshed weekly by its own
  workflow (`.github/workflows/backtest-stats.yml`).
- **Risk profile buttons** — Safe / Balanced / All-in on each card, live
  from the dashboard. Safe halves the normal bet size and tightens stops.
  All-in concentrates into a single symbol and risks far more per trade —
  a real "bet it all" mode, not a cosmetic label. One thing that does NOT
  change: a daily circuit breaker always exists, even in All-in mode (just
  with a higher ceiling — 20% instead of the normal 8%). Read fresh at the
  start of every tick, so a change takes effect within one run, no
  redeploy needed.

### Extra one-time setup for this part

1. **Run the updated `supabase_schema.sql` again** — it's additive
   (`if not exists` throughout), safe to re-run on a project that already
   has the original tables. This adds `agent_settings`, `backtest_stats`,
   and two new columns on `agent_state`.

2. **Deploy the Edge Function** — this is what lets the public dashboard
   safely change a risk profile without ever holding a write-capable key:
   - Supabase Dashboard → **Edge Functions** → **Deploy a new function** → **Via Editor**
   - Name it exactly `set-risk-profile`
   - Paste in the contents of `supabase/functions/set-risk-profile/index.ts`, click Deploy
   - Still on that function's page: **Manage** → **Secrets**, add:
     - `SUPABASE_URL` — your project URL
     - `SUPABASE_SERVICE_ROLE_KEY` — the same service role key from GitHub Secrets

3. **Run `backtest_stats.py` once manually** so the historical-range panel
   has something to show immediately, instead of waiting for Sunday:
   repo → Actions → "Backtest Stats" → Run workflow.

Nothing else changes — same GitHub Secrets, same dashboard URL, same
30-minute schedule for the actual trading.

## News agents — the paid part

`news_sentiment_asx` and `news_sentiment_crypto` run on their own workflow
(`.github/workflows/news-agents.yml`), separate from the free ones, every
30 minutes — deliberately, so cost is easy to reason about on its own.

**Real cost estimate, at current Claude Haiku 4.5 pricing ($1 input /
$5 output per million tokens):** each sentiment check is roughly
$0.0015. Two agents, every 30 minutes, is about **$4-5/month**. Checking
more often doesn't meaningfully help — news doesn't publish every 5
minutes any more than price patterns change that fast — so there's no
reason to run these more frequently than the free agents.

### Extra setup for this part

1. Get an API key from [console.anthropic.com](https://console.anthropic.com)
2. Add it as a GitHub secret named `ANTHROPIC_API_KEY`
3. That's it — `news-agents.yml` already references that secret

If the key is ever missing or a call fails for any reason, the strategy
fails safe to HOLD rather than crashing the tick — see `news_feed.py`.

## Six-month closed-box replay

A separate, standalone tool (`six_month_replay.py`) that replays each
eligible agent's exact strategy against ~6 months of real historical
price data, once per risk profile — 3 agents x 3 profiles = 9 real
results from one run, in well under a minute.

**Only 3 of the 5 agents are eligible** — `asx_bluechip_steady`,
`asx_smallcap_growth`, `crypto_store_of_value`. The two news-sentiment
agents can't be replayed this way: they read today's live news, and
there's no way to "see" what a headline said 6 months ago, so testing
them against old data would just repeat today's answer 6 months in a
row — the same reason they're excluded from the weekly historical-range
stats.

**Completely separate from the live system, by design** — writes
nothing to Supabase, doesn't touch live agent state, has zero effect on
the real 15/30-minute schedule. It reuses the exact same `PaperBroker`
and `RiskManager` as everything else, via the same `run_backtest()`
function `backtest_stats.py` already calls — the only things different
are the time span (6 months instead of 14 days) and testing all 3 risk
profiles instead of one.

Run it: repo → Actions → "Six Month Replay" → Run workflow. Results
print in the log and also get saved as a downloadable artifact
(`six_month_replay_results.csv`) at the bottom of that run's page.

**What this actually tells you, and what it doesn't:** re-running the
identical 6 months through the identical rule always gives the identical
answer — there's no randomness to "run a few times" for the same window.
What varies here is risk profile (genuinely different bet sizing and
stops) and, if the underlying data goes back far enough, an optional
second historical window. Real history, real math — but still one
specific slice of the past, not a guarantee about the future.

## Candlestick charts, daily digest and fundamentals (v3)

Three dashboard additions, all display-only — none of them changes what the bots trade.

- **Candlestick charts** — every tick, `main.py` saves the last 48 hourly candles per symbol inside `agent_state.market_snapshot`, and the dashboard draws them (green = closed up, red = closed down; a dashed line marks your entry price while a position is open). No new table.
- **AI daily digest** — `daily_digest.py` runs once a day (`daily-digest.yml`), collects equity and last-24h trades from Supabase and has Claude Haiku write 3-5 plain sentences about them. It is told to use only the supplied numbers and give no advice. No API key or an API error → a plain templated summary is saved instead. Cost: a fraction of a cent per day.
- **Fundamentals** — `fundamentals.py` (same daily workflow) stores P/E, market cap, dividend yield, margins, beta and the 52-week range for the ASX symbols, shown in a collapsible "Fundamentals" row on each card. Free, from Yahoo Finance via yfinance.

One-time setup: run the "v3 additions" block at the bottom of `supabase_schema.sql` in the Supabase SQL editor (it creates `daily_digests` and `fundamentals`; safe to re-run), add `.github/workflows/daily-digest.yml`, then run the **Daily Digest** workflow once from the Actions tab. Until the tables exist the dashboard simply hides those two panels. Charts appear after the next trading tick.

## Night Run — nightly tests, review and auto-refine

`.github/workflows/night-run.yml` runs `nightly_review.py` at 4:30am Sydney:

1. **Tests**: `pytest tests/` (core trading logic + the refine gate). A failure is reported, not hidden.
2. **Data**: last 24h of trades and every agent's equity, open positions, circuit-breaker state, and whether its 15-minute ticks are still landing.
3. **Refine**: for the 3 price-pattern agents, an 8-generation genetic search on ~4 months, checked once on the ~2 months it never saw. New settings are **auto-applied to the paper agents** only if they pass every gate: inside safe bounds, at least 3 trades on unseen data, train/test gap under 10 points, at least +1.0 better than the current settings on unseen data, and no change to that agent in the last 3 days. They're written to `agent_overrides` (with `previous_params`), which `main.py` reads every tick. Never applied while `PAPER_TRADING` is False; the news agents are never touched.
4. **Report**: POSTs a summary to JARVIS → Daily Status → Night run.

To roll an agent back to its `config.py` settings: delete its row in `agent_overrides`.

One-time setup: run the `agent_overrides` block at the end of `supabase_schema.sql`, and add a `NIGHT_RUN_TOKEN` repository secret (same value as in JARVIS's Render environment).

## AI contest strategies (paper only)

`research/ai_contest/` paper-tests the four strategies that ChatGPT, Claude, Gemini and Grok built in Revelio
Trading's video, copied from the video's public repo (MIT) and run by the video's own judge on free Yahoo data.
The **AI Contest Strategies** workflow runs every weekday and commits `research/ai_contest/results/scoreboard.md`:
ranked by Calmar like the video, with double-fee results, an S&P 500 buy-and-hold line, a paper test since
22 Dec 2026 shown as a $100 account, and a pause flag when a strategy's last two years add up to a loss.
It never touches Supabase, the five agents, the dashboard, API keys or the paper/live switch. Details and limits
are in `research/ai_contest/README.md`.

## The built-in safety rails

- **Three separate switches gate real money** — `PAPER_TRADING`,
  `LIVE_SANDBOX`, and the `CONFIRM_LIVE_TRADING` secret all have to
  deliberately agree before a real order can go out (see `broker.py`'s
  `build_live_broker`). Flipping one by accident isn't enough.
- **A hard dollar ceiling per live order** (`MAX_LIVE_ORDER_USD`) on top of
  the percentage-based risk sizing.

- **Per-agent daily circuit breaker** (`max_daily_loss_pct`, default 8%) —
  if an agent's equity drops more than that in one UTC day, it auto-pauses
  itself until the next day and the pause shows up on the dashboard.
- **Stop-loss / take-profit** on every open position, persisted across runs
  so it still fires even if a scheduled run happens hours after entry.
- **`fail-fast: false`** in the workflow — one agent erroring on a bad API
  response doesn't take the other two down with it.
- **RLS on Supabase** — the anon key baked into `dashboard.html` is
  physically incapable of writing to your tables, only reading, so there's
  no way for the public dashboard to corrupt the bot's state even by accident.

## Extending it

- **More agents:** add an `AgentConfig` in `config.py` + its name in the
  workflow's `matrix.agent` list.
- **Different asset classes:** stocks (Alpaca, Interactive Brokers) or
  forex (OANDA) need their own data-feed/broker adapters, but can reuse
  the same `generate_signal(df)` / `execute(...)` interfaces.
- **Alerts:** a Discord or Telegram webhook call at the end of `main.py`
  (on a circuit-breaker trip, or on any error) means silence between
  check-ins actually means "fine," not "broken and nobody noticed."
