# Trend lab: the seven trend-following tests (2027-01-02 02:52 UTC)

Paper research only. Daily Yahoo prices (dividends included). Signals on completed days, fills at the next open. Costs: funds $3 a trade + 0.05% spread, crypto 0.1% + 0.1%. $10,000 account, one equal slice per market. Holdout = 2025-01-01 to today. Markets: STW.AX (ASX 200 fund), SPY (S&P 500 fund), QQQ (Nasdaq 100 fund), EEM (Emerging markets fund), VGK (Europe fund), GLD (Gold fund), SLV (Silver fund), USO (Oil fund), TLT (Long US bonds fund), IEF (Mid US bonds fund), BTC-USD (Bitcoin), ETH-USD (Ether)

## Core 10 funds (from 2008)

### A-D: rules, whole period / older / holdout

| Rule | Yearly | Worst drop | Sharpe | Calmar | Older: yearly | Holdout: total | Holdout: worst drop | Trades/yr | Fees |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold | 7.3% | 37.2% | 0.6 | 0.2 | 6.6% | 28.0% | 17.2% | 0.5 | $30.0 |
| 200-day trend, weekly look | 4.6% | 16.9% | 0.59 | 0.27 | 4.2% | 16.6% | 11.7% | 18.8 | $1071.0 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 4.5% | 16.9% | 0.58 | 0.27 | 4.1% | 16.4% | 10.6% | 19.8 | $1128.0 |
| B: blend of 100/150/200/250-day | 3.6% | 22.9% | 0.48 | 0.16 | 3.3% | 13.5% | 10.0% | 50.6 | $2886.0 |
| D: 200-day + sizing on everything (20%) | 3.9% | 11.4% | 0.58 | 0.34 | 3.7% | 12.5% | 8.3% | 34.0 | $1935.0 |
| B+D: blend + sizing | 2.9% | 16.3% | 0.46 | 0.18 | 2.7% | 11.1% | 8.5% | 60.2 | $3432.0 |
| B+C+D: blend + sizing + account loss brake | 2.2% | 15.9% | 0.38 | 0.14 | 1.8% | 11.6% | 8.2% | 59.1 | $3369.0 |
| C: 200-day entry, trailing-stop exit | 2.0% | 21.5% | 0.28 | 0.09 | 1.3% | 17.0% | 15.3% | 87.0 | $4959.0 |
| Review layer stand-in: B+D + turmoil veto | 2.9% | 17.1% | 0.46 | 0.17 | 2.7% | 9.9% | 8.6% | 61.2 | $3486.0 |

### E: crash checks and every 1-year stretch

| Rule | 2008 crash | 2020 Covid drop | 2022 bear year | 1-year: median | 1-year: worst | 1-year stretches losing 10%+ |
| --- | --- | --- | --- | --- | --- | --- |
| Just hold | -26.7% (drop 37.2%) | -6.2% (drop 21.0%) | -20.3% (drop 25.9%) | 9.6% | -30.1% | 7.0% |
| 200-day trend, weekly look | -0.9% (drop 8.1%) | -7.3% (drop 11.8%) | -8.8% (drop 9.0%) | 4.7% | -13.3% | 1.0% |
| Today's crypto rule (200-day + bets shrink over 40% swings) | -0.9% (drop 8.1%) | -7.4% (drop 11.8%) | -8.9% (drop 9.1%) | 4.6% | -13.3% | 1.0% |
| B: blend of 100/150/200/250-day | -3.1% (drop 9.6%) | -8.0% (drop 12.2%) | -9.3% (drop 9.5%) | 3.5% | -16.4% | 1.0% |
| D: 200-day + sizing on everything (20%) | -1.3% (drop 7.0%) | -7.1% (drop 10.4%) | -8.8% (drop 8.9%) | 4.4% | -9.0% | 0.0% |
| B+D: blend + sizing | -3.4% (drop 8.7%) | -7.9% (drop 10.8%) | -9.3% (drop 9.5%) | 3.1% | -9.5% | 0.0% |
| B+C+D: blend + sizing + account loss brake | -3.4% (drop 8.7%) | -7.3% (drop 10.3%) | -9.0% (drop 9.2%) | 2.3% | -10.1% | 0.0% |
| C: 200-day entry, trailing-stop exit | -4.9% (drop 10.4%) | -0.9% (drop 5.2%) | -7.1% (drop 7.6%) | 0.7% | -11.2% | 0.0% |
| Review layer stand-in: B+D + turmoil veto | -3.4% (drop 8.7%) | -5.0% (drop 6.5%) | -9.5% (drop 9.7%) | 2.7% | -10.3% | 0.0% |

### F: double costs

| Rule | Yearly | Worst drop | Holdout: total |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 4.0% | 19.5% | 14.5% |
| B+D: blend + sizing | 1.9% | 17.6% | 7.7% |
| B+C+D: blend + sizing + account loss brake | -0.1% | 18.2% | -4.1% |

### G: luck check (20 sets of fake prices)

Calmar = yearly return / worst drop. The edge is the rule's Calmar minus just holding's.

| Rule | Edge on real prices | Edge on fake prices: median | Fake sets where the rule beat the real edge |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 0.07 | -0.15 | 1 of 20 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 0.07 | -0.15 | 1 of 20 |
| B+D: blend + sizing | -0.02 | -0.22 | 1 of 20 |
| B+C+D: blend + sizing + account loss brake | -0.06 | -0.22 | 1 of 20 |

## All 12 incl. Bitcoin and Ether (from 2018)

### A-D: rules, whole period / older / holdout

| Rule | Yearly | Worst drop | Sharpe | Calmar | Older: yearly | Holdout: total | Holdout: worst drop | Trades/yr | Fees |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold | 12.8% | 56.9% | 0.54 | 0.23 | 21.3% | -19.8% | 42.0% | 1.4 | $31.67 |
| 200-day trend, weekly look | 14.8% | 33.4% | 0.66 | 0.44 | 21.5% | -8.4% | 29.1% | 24.6 | $763.73 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 11.4% | 17.6% | 0.82 | 0.65 | 14.9% | 1.7% | 17.1% | 39.2 | $753.85 |
| B: blend of 100/150/200/250-day | 14.8% | 37.7% | 0.67 | 0.39 | 21.8% | -10.0% | 27.1% | 67.3 | $1642.02 |
| D: 200-day + sizing on everything (20%) | 6.3% | 10.6% | 0.88 | 0.6 | 7.1% | 7.8% | 8.2% | 52.5 | $1015.47 |
| B+D: blend + sizing | 5.2% | 12.1% | 0.75 | 0.43 | 6.2% | 4.5% | 8.7% | 83.8 | $1635.67 |
| B+C+D: blend + sizing + account loss brake | 5.2% | 12.1% | 0.75 | 0.43 | 6.2% | 4.5% | 8.7% | 83.8 | $1635.67 |
| C: 200-day entry, trailing-stop exit | 11.1% | 43.4% | 0.52 | 0.26 | 19.6% | -22.8% | 34.7% | 112.6 | $3505.68 |
| Review layer stand-in: B+D + turmoil veto | 5.3% | 12.2% | 0.77 | 0.43 | 6.5% | 3.4% | 8.5% | 85.3 | $1668.58 |

### E: crash checks and every 1-year stretch

| Rule | 2008 crash | 2020 Covid drop | 2022 bear year | 1-year: median | 1-year: worst | 1-year stretches losing 10%+ |
| --- | --- | --- | --- | --- | --- | --- |
| Just hold | - | -12.2% (drop 28.1%) | -45.4% (drop 48.7%) | 17.4% | -49.5% | 24.0% |
| 200-day trend, weekly look | - | -11.6% (drop 16.5%) | -11.9% (drop 12.5%) | 10.9% | -21.0% | 12.0% |
| Today's crypto rule (200-day + bets shrink over 40% swings) | - | -8.6% (drop 12.7%) | -8.1% (drop 8.3%) | 10.6% | -11.6% | 3.0% |
| B: blend of 100/150/200/250-day | - | -12.5% (drop 16.8%) | -18.6% (drop 20.0%) | 10.6% | -27.5% | 12.0% |
| D: 200-day + sizing on everything (20%) | - | -7.2% (drop 10.2%) | -6.4% (drop 6.5%) | 6.7% | -6.9% | 0.0% |
| B+D: blend + sizing | - | -7.0% (drop 9.5%) | -7.5% (drop 7.7%) | 5.4% | -8.2% | 0.0% |
| B+C+D: blend + sizing + account loss brake | - | -7.0% (drop 9.5%) | -7.5% (drop 7.7%) | 5.4% | -8.2% | 0.0% |
| C: 200-day entry, trailing-stop exit | - | -3.0% (drop 8.0%) | -12.2% (drop 12.3%) | 7.3% | -32.3% | 21.0% |
| Review layer stand-in: B+D + turmoil veto | - | -6.0% (drop 6.7%) | -7.7% (drop 7.9%) | 6.2% | -8.3% | 0.0% |

### F: double costs

| Rule | Yearly | Worst drop | Holdout: total |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 14.1% | 33.5% | -9.7% |
| B+D: blend + sizing | 4.1% | 11.6% | 0.9% |
| B+C+D: blend + sizing + account loss brake | 4.1% | 11.6% | 0.9% |

### G: luck check (20 sets of fake prices)

Calmar = yearly return / worst drop. The edge is the rule's Calmar minus just holding's.

| Rule | Edge on real prices | Edge on fake prices: median | Fake sets where the rule beat the real edge |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 0.21 | -0.22 | 0 of 20 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 0.42 | -0.07 | 0 of 20 |
| B+D: blend + sizing | 0.2 | -0.2 | 2 of 20 |
| B+C+D: blend + sizing + account loss brake | 0.2 | -0.22 | 2 of 20 |

## Errors

none
