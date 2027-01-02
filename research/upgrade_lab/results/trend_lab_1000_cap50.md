# Trend lab: the seven trend-following tests, $1,000 account, fee cap 50% (2027-01-02 03:10 UTC)

Paper research only. Daily Yahoo prices (dividends included). Signals on completed days, fills at the next open. Costs: funds $3 a trade + 0.05% spread, crypto 0.1% + 0.1%. One equal slice per market; a fund buy is skipped when the $3 fee would be more than the fee cap of the buy. Holdout = 2025-01-01 to today. Markets: STW.AX (ASX 200 fund), SPY (S&P 500 fund), QQQ (Nasdaq 100 fund), EEM (Emerging markets fund), VGK (Europe fund), GLD (Gold fund), SLV (Silver fund), USO (Oil fund), TLT (Long US bonds fund), IEF (Mid US bonds fund), BTC-USD (Bitcoin), ETH-USD (Ether)

## Core 10 funds (from 2008)

### A-D: rules, whole period / older / holdout

| Rule | Yearly | Worst drop | Sharpe | Calmar | Older: yearly | Holdout: total | Holdout: worst drop | Trades/yr | Fees |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold | 7.3% | 37.2% | 0.6 | 0.2 | 6.6% | 28.0% | 17.2% | 0.5 | $30.0 |
| 200-day trend, weekly look | -1.0% | 42.2% | -0.09 | -0.02 | -1.1% | 0.0% | 12.1% | 15.5 | $885.0 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | -1.2% | 42.5% | -0.12 | -0.03 | -1.3% | 0.1% | 12.3% | 15.8 | $900.0 |
| B: blend of 100/150/200/250-day | -14.0% | 94.4% | -1.82 | -0.15 | -15.2% | -6.3% | 7.5% | 19.2 | $1095.0 |
| D: 200-day + sizing on everything (20%) | -4.6% | 60.2% | -0.7 | -0.08 | -4.6% | -8.7% | 12.5% | 17.2 | $981.0 |
| B+D: blend + sizing | -14.3% | 94.7% | -2.17 | -0.15 | -15.6% | -5.4% | 5.6% | 18.3 | $1044.0 |
| B+C+D: blend + sizing + account loss brake | -12.4% | 91.9% | -2.35 | -0.13 | -13.5% | -4.1% | 4.6% | 17.3 | $987.0 |
| C: 200-day entry, trailing-stop exit | -14.0% | 94.4% | -1.97 | -0.15 | -15.5% | 0.0% | 0.0% | 17.0 | $966.0 |
| Review layer stand-in: B+D + turmoil veto | -13.6% | 93.7% | -2.17 | -0.14 | -14.8% | -4.6% | 4.7% | 18.1 | $1032.0 |

### E: crash checks and every 1-year stretch

| Rule | 2008 crash | 2020 Covid drop | 2022 bear year | 1-year: median | 1-year: worst | 1-year stretches losing 10%+ |
| --- | --- | --- | --- | --- | --- | --- |
| Just hold | -26.9% (drop 37.2%) | -6.2% (drop 21.0%) | -20.3% (drop 25.9%) | 9.6% | -30.1% | 7.0% |
| 200-day trend, weekly look | -6.0% (drop 10.4%) | -5.9% (drop 10.6%) | -13.0% (drop 13.2%) | -1.0% | -17.5% | 10.0% |
| Today's crypto rule (200-day + bets shrink over 40% swings) | -6.7% (drop 10.4%) | -5.9% (drop 10.6%) | -13.2% (drop 13.3%) | -0.8% | -17.8% | 10.0% |
| B: blend of 100/150/200/250-day | -19.1% (drop 20.3%) | -3.2% (drop 5.9%) | -9.4% (drop 9.9%) | -12.1% | -39.1% | 58.0% |
| D: 200-day + sizing on everything (20%) | -16.7% (drop 17.3%) | -4.7% (drop 7.3%) | -13.4% (drop 13.5%) | -3.8% | -17.3% | 22.0% |
| B+D: blend + sizing | -28.9% (drop 28.9%) | -2.3% (drop 4.5%) | -8.4% (drop 8.4%) | -11.1% | -39.4% | 63.0% |
| B+C+D: blend + sizing + account loss brake | -27.6% (drop 27.6%) | -7.7% (drop 8.4%) | -0.5% (drop 1.1%) | -9.6% | -31.6% | 48.0% |
| C: 200-day entry, trailing-stop exit | -26.1% (drop 28.1%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | -73.5% | 27.0% |
| Review layer stand-in: B+D + turmoil veto | -28.9% (drop 28.9%) | -4.8% (drop 6.9%) | 0.0% (drop 0.0%) | -9.4% | -44.5% | 49.0% |

### F: double costs

| Rule | Yearly | Worst drop | Holdout: total |
| --- | --- | --- | --- |
| 200-day trend, weekly look | -7.1% | 76.1% | -13.8% |
| B+D: blend + sizing | -10.2% | 87.0% | -0.7% |
| B+C+D: blend + sizing + account loss brake | -8.1% | 80.0% | -1.6% |

### G: luck check (0 sets of fake prices)

Calmar = yearly return / worst drop. The edge is the rule's Calmar minus just holding's.

| Rule | Edge on real prices | Edge on fake prices: median | Fake sets where the rule beat the real edge |
| --- | --- | --- | --- |
| 200-day trend, weekly look | -0.22 | None | 0 of 0 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | -0.23 | None | 0 of 0 |
| B+D: blend + sizing | -0.35 | None | 0 of 0 |
| B+C+D: blend + sizing + account loss brake | -0.33 | None | 0 of 0 |

## All 12 incl. Bitcoin and Ether (from 2018)

### A-D: rules, whole period / older / holdout

| Rule | Yearly | Worst drop | Sharpe | Calmar | Older: yearly | Holdout: total | Holdout: worst drop | Trades/yr | Fees |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold | 12.6% | 57.3% | 0.53 | 0.22 | 21.0% | -20.3% | 42.5% | 1.4 | $30.17 |
| 200-day trend, weekly look | 11.9% | 36.1% | 0.54 | 0.33 | 19.2% | -16.9% | 36.1% | 23.6 | $487.07 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 7.6% | 25.7% | 0.53 | 0.29 | 11.8% | -9.7% | 25.7% | 37.8 | $509.18 |
| B: blend of 100/150/200/250-day | 9.5% | 49.4% | 0.45 | 0.19 | 17.1% | -22.3% | 38.7% | 49.3 | $872.5 |
| D: 200-day + sizing on everything (20%) | -1.1% | 18.1% | -0.1 | -0.06 | 0.8% | -13.7% | 16.7% | 39.6 | $636.15 |
| B+D: blend + sizing | -6.9% | 45.0% | -0.7 | -0.15 | -5.5% | -21.5% | 23.5% | 54.9 | $855.37 |
| B+C+D: blend + sizing + account loss brake | -9.1% | 55.1% | -1.73 | -0.17 | -9.4% | -16.3% | 17.3% | 46.4 | $764.12 |
| C: 200-day entry, trailing-stop exit | 4.5% | 57.8% | 0.31 | 0.08 | 13.9% | -36.9% | 48.5% | 54.0 | $970.67 |
| Review layer stand-in: B+D + turmoil veto | -7.1% | 45.9% | -0.73 | -0.15 | -5.2% | -23.9% | 25.9% | 56.1 | $882.36 |

### E: crash checks and every 1-year stretch

| Rule | 2008 crash | 2020 Covid drop | 2022 bear year | 1-year: median | 1-year: worst | 1-year stretches losing 10%+ |
| --- | --- | --- | --- | --- | --- | --- |
| Just hold | - | -12.2% (drop 28.2%) | -45.9% (drop 49.1%) | 17.6% | -50.0% | 24.0% |
| 200-day trend, weekly look | - | -13.7% (drop 18.5%) | -14.6% (drop 15.2%) | 9.6% | -24.2% | 18.0% |
| Today's crypto rule (200-day + bets shrink over 40% swings) | - | -10.4% (drop 14.4%) | -11.6% (drop 11.8%) | 5.8% | -16.4% | 9.0% |
| B: blend of 100/150/200/250-day | - | -17.3% (drop 20.6%) | -26.8% (drop 27.4%) | 0.0% | -36.4% | 25.0% |
| D: 200-day + sizing on everything (20%) | - | -11.0% (drop 13.6%) | -10.5% (drop 10.6%) | -0.8% | -14.2% | 8.0% |
| B+D: blend + sizing | - | -13.0% (drop 14.0%) | -18.5% (drop 18.6%) | -8.0% | -19.4% | 36.0% |
| B+C+D: blend + sizing + account loss brake | - | -8.1% (drop 8.9%) | -15.4% (drop 15.5%) | -8.5% | -17.9% | 37.0% |
| C: 200-day entry, trailing-stop exit | - | -11.0% (drop 15.9%) | -15.2% (drop 15.2%) | 1.4% | -41.2% | 40.0% |
| Review layer stand-in: B+D + turmoil veto | - | -11.6% (drop 12.3%) | -19.3% (drop 19.4%) | -8.2% | -19.3% | 42.0% |

### F: double costs

| Rule | Yearly | Worst drop | Holdout: total |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 9.1% | 40.7% | -23.1% |
| B+D: blend + sizing | -7.0% | 51.2% | -12.6% |
| B+C+D: blend + sizing + account loss brake | -8.3% | 51.4% | -6.8% |

### G: luck check (0 sets of fake prices)

Calmar = yearly return / worst drop. The edge is the rule's Calmar minus just holding's.

| Rule | Edge on real prices | Edge on fake prices: median | Fake sets where the rule beat the real edge |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 0.11 | None | 0 of 0 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 0.07 | None | 0 of 0 |
| B+D: blend + sizing | -0.37 | None | 0 of 0 |
| B+C+D: blend + sizing + account loss brake | -0.39 | None | 0 of 0 |

## Errors

none
