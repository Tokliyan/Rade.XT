# AI contest strategies (paper only)

The four trading strategies that ChatGPT, Claude, Gemini and Grok built in Revelio Trading's video
"I made four of the smartest AIs compete", copied unchanged from the video's public repo
<https://github.com/Revelio-Trading/ai-trading-contest> (MIT licence, commit `bdf40d9`, see `LICENSE-revelio.txt`).

Never touches Supabase, the five agents, the dashboard, API keys or the paper/live switch. No secrets and no
paid API calls. It runs on its own workflow, **AI Contest Strategies**, every weekday at 23:30 UTC, and on demand.

| File | What it is |
| --- | --- |
| `strategies/*.py` | The four strategies, exactly as in the video's repo. |
| `judge.py` | The video's backtest program, unchanged: realistic spread, commission and overnight fees, stops filled at the next price, scoring by Calmar. |
| `markets.csv` | The video's trading costs. |
| `fetch_data.py` | Builds the judge's price files from free Yahoo data, and keeps a growing cache of 5-minute bars in `cache/`. |
| `run_contest.py` | Runs each strategy, writes `results/scoreboard.md` and `results/scoreboard.json`. |
| `test_contest.py` | Self-test on fake prices, no internet. |

## The four strategies

| | Markets | Idea | Video's unseen years (2021-2026) |
| --- | --- | --- | --- |
| Claude | USDJPY, EURUSD, 5-minute | Buy USDJPY 9:30-9:55 Tokyo on Japanese payment days, short it 9:55-10:30; short EURUSD 9:00-13:00 London every weekday. Pauses a trade while its recent paper results are negative. | 1st, Calmar 1.53 |
| Grok | QQQ, daily | A third of the account in for each of the 50, 150 and 200-day averages the price is above. No leverage. | 2nd, Calmar 0.92 |
| Gemini | S&P 500, Nikkei, gold, daily | Buy index days that close near their low, sell on a close in the upper half or after 2 days; on gold the opposite. | 3rd, Calmar 0.79 |
| ChatGPT | S&P 500, DAX, 5-minute | Opening range breakout in the direction of the first 30 minutes, out 2.5 hours after the open. | 5th, Calmar 0.34 |

## What the scoreboard shows

- **Unseen years**: 2021 to now, scored like the video, at normal and double fees.
- **Paper test since 22 Dec 2026**: a fresh account, shown as a $100 Rade.XT-style account.
- **Training years**: 2012-2020, the years the AIs built on (daily strategies only).
- **S&P 500 bought and held** as the line to beat, price only, like the video.
- **Pause rule**: Claude's idea applied to all four. If a strategy's trades over the last two years add up to a loss, it shows "would pause".

## Differences from the video, and limits

1. **Free data.** The video used Dukascopy prices it can't share. This uses Yahoo: QQQ, ^GSPC, ^N225, GC=F (gold
   futures for spot gold), ^GDAXI, JPY=X and EURUSD=X. Results won't match the video exactly.
2. **5-minute history is short.** Yahoo keeps 5-minute bars for 60 days. Claude's and ChatGPT's "unseen" rows cover
   only the cached 5-minute history, which grows by a day every run. Claude's own pause switch needs 140 past
   payment-day signals (about 18 months) before it can ever switch a yen trade off.
3. **Same size as the video.** The sizes are the video's (`SIZE_TIMES`), set so each had a 34% worst drop in training.
   That is heavy leverage for Claude, Gemini and ChatGPT. To trade smaller, lower `SIZE_TIMES` in a strategy file.
4. **Not live.** These are scored from finished bars after the fact. Nothing here can place an order. Moving one into
   the live agent loop would need a 5-minute run at exact times (the Tokyo fix is at 9:55), which the 30-minute
   Heartbeat can't do.

Not financial advice. A backtest is not a promise.
