# AI contest strategies: scoreboard

Updated 2026-12-22 02:49 UTC. Paper only. Strategies copied from [Revelio Trading's repo](https://github.com/Revelio-Trading/ai-trading-contest) (MIT) and run by the video's own judge on free Yahoo data. Ranked by Calmar (yearly return / worst drop), like the video. Not financial advice.

## Unseen years (2021 to now)

| Rank | Strategy | Covers | Return a year | Worst drop | Calmar | Calmar, double fees | Trades | Last 2 years | Pause rule |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **claude** | 2026-10-02 to 2026-12-22 | 41.2% | 6.8% | 6.10 | 2.95 | 87 | $797 | on |
| 2 | **chatgpt** | 2026-10-02 to 2026-12-21 | 18.5% | 12.6% | 1.47 | 1.20 | 18 | $383 | on |
| 3 | **grok** | 2021-01-01 to 2026-12-21 | 13.1% | 14.3% | 0.91 | 0.91 | 130 | $4,656 | on |
| 4 | **gemini** | 2021-01-01 to 2026-12-21 | -9.1% | 67.7% | -0.13 | -0.15 | 697 | $2,142 | on |
| | S&P 500 bought and held | 2021-01-04 to 2026-12-21 | 12.2% | 25.4% | 0.48 | | | | |

Claude and ChatGPT trade 5-minute bars, which Yahoo keeps for 60 days only, so their row covers the 5-minute history cached so far, not 2021 onwards. It grows every day. A short window has a noisy Calmar.

## Paper test since 2026-12-22

| Strategy | $100 account now | Return | Worst drop | Trades |
| --- | --- | --- | --- | --- |
| claude | $100.00 | 0.0% | 0.0% | 0 |
| grok | no new bars yet | | | |
| gemini | no new bars yet | | | |
| chatgpt | no new bars yet | | | |

## Training years (2012 to 2020, daily strategies)

| Strategy | Return a year | Worst drop | Calmar | Trades |
| --- | --- | --- | --- | --- |
| grok | 10.8% | 18.6% | 0.58 | 216 |
| gemini | 15.4% | 45.4% | 0.34 | 1212 |
| S&P 500 bought and held | 12.7% | 33.9% | 0.38 | |

**Pause rule**: Claude's strategy already switches each of its three trades off while its recent paper results are negative. The column above applies the same idea to every strategy: if its trades over the last two years add up to a loss, it shows "would pause".
