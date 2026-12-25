# AI contest strategies: scoreboard

Updated 2026-12-25 03:18 UTC. Paper only. Strategies copied from [Revelio Trading's repo](https://github.com/Revelio-Trading/ai-trading-contest) (MIT) and run by the video's own judge on free Yahoo data. Ranked by Calmar (yearly return / worst drop), like the video. Not financial advice.

## Unseen years (2021 to now)

| Rank | Strategy | Covers | Return a year | Worst drop | Calmar | Calmar, double fees | Trades | Last 2 years | Pause rule |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **claude** | 2026-10-02 to 2026-12-25 | 38.5% | 6.9% | 5.56 | 2.49 | 92 | $778 | on |
| 2 | **chatgpt** | 2026-10-02 to 2026-12-24 | 17.8% | 12.6% | 1.41 | 1.16 | 18 | $383 | on |
| 3 | **grok** | 2021-01-01 to 2026-12-24 | 13.0% | 14.3% | 0.91 | 0.90 | 132 | $4,634 | on |
| 4 | **gemini** | 2021-01-01 to 2026-12-24 | -9.0% | 67.7% | -0.13 | -0.15 | 698 | $2,165 | on |
| | S&P 500 bought and held | 2021-01-04 to 2026-12-24 | 12.4% | 25.4% | 0.49 | | | | |

Claude and ChatGPT trade 5-minute bars, which Yahoo keeps for 60 days only, so their row covers the 5-minute history cached so far, not 2021 onwards. It grows every day. A short window has a noisy Calmar.

## Paper test since 2026-12-22

| Strategy | $100 account now | Return | Worst drop | Trades |
| --- | --- | --- | --- | --- |
| claude | $99.83 | -0.2% | 1.9% | 5 |
| grok | $100.09 | 0.1% | 0.0% | 1 |
| gemini | $99.41 | -0.6% | 1.6% | 1 |
| chatgpt | $100.00 | 0.0% | 0.0% | 0 |
| S&P 500 bought and held | $101.54 | 1.5% | 0.0% | |

## Training years (2012 to 2020, daily strategies)

| Strategy | Return a year | Worst drop | Calmar | Trades |
| --- | --- | --- | --- | --- |
| grok | 10.8% | 18.6% | 0.58 | 216 |
| gemini | 15.4% | 45.4% | 0.34 | 1212 |
| S&P 500 bought and held | 12.7% | 33.9% | 0.38 | |

**Pause rule**: Claude's strategy already switches each of its three trades off while its recent paper results are negative. The column above applies the same idea to every strategy: if its trades over the last two years add up to a loss, it shows "would pause".
