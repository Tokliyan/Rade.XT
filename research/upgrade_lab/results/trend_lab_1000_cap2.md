# Trend lab: the seven trend-following tests, $1,000 account, fee cap 2% (2027-01-02 03:10 UTC)

Paper research only. Daily Yahoo prices (dividends included). Signals on completed days, fills at the next open. Costs: funds $3 a trade + 0.05% spread, crypto 0.1% + 0.1%. One equal slice per market; a fund buy is skipped when the $3 fee would be more than the fee cap of the buy. Holdout = 2025-01-01 to today. Markets: STW.AX (ASX 200 fund), SPY (S&P 500 fund), QQQ (Nasdaq 100 fund), EEM (Emerging markets fund), VGK (Europe fund), GLD (Gold fund), SLV (Silver fund), USO (Oil fund), TLT (Long US bonds fund), IEF (Mid US bonds fund), BTC-USD (Bitcoin), ETH-USD (Ether)

## Core 10 funds (from 2008)

### A-D: rules, whole period / older / holdout

| Rule | Yearly | Worst drop | Sharpe | Calmar | Older: yearly | Holdout: total | Holdout: worst drop | Trades/yr | Fees |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |
| 200-day trend, weekly look | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |
| B: blend of 100/150/200/250-day | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |
| D: 200-day + sizing on everything (20%) | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |
| B+D: blend + sizing | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |
| B+C+D: blend + sizing + account loss brake | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |
| C: 200-day entry, trailing-stop exit | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |
| Review layer stand-in: B+D + turmoil veto | 0.0% | 0.0% | 0.0 | - | 0.0% | 0.0% | 0.0% | 0.0 | $0 |

### E: crash checks and every 1-year stretch

| Rule | 2008 crash | 2020 Covid drop | 2022 bear year | 1-year: median | 1-year: worst | 1-year stretches losing 10%+ |
| --- | --- | --- | --- | --- | --- | --- |
| Just hold | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |
| 200-day trend, weekly look | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |
| B: blend of 100/150/200/250-day | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |
| D: 200-day + sizing on everything (20%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |
| B+D: blend + sizing | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |
| B+C+D: blend + sizing + account loss brake | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |
| C: 200-day entry, trailing-stop exit | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |
| Review layer stand-in: B+D + turmoil veto | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% (drop 0.0%) | 0.0% | 0.0% | 0.0% |

### F: double costs

| Rule | Yearly | Worst drop | Holdout: total |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 0.0% | 0.0% | 0.0% |
| B+D: blend + sizing | 0.0% | 0.0% | 0.0% |
| B+C+D: blend + sizing + account loss brake | 0.0% | 0.0% | 0.0% |

### G: luck check (0 sets of fake prices)

Calmar = yearly return / worst drop. The edge is the rule's Calmar minus just holding's.

| Rule | Edge on real prices | Edge on fake prices: median | Fake sets where the rule beat the real edge |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 0.0 | None | 0 of 0 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 0.0 | None | 0 of 0 |
| B+D: blend + sizing | 0.0 | None | 0 of 0 |
| B+C+D: blend + sizing + account loss brake | 0.0 | None | 0 of 0 |

## All 12 incl. Bitcoin and Ether (from 2018)

### A-D: rules, whole period / older / holdout

| Rule | Yearly | Worst drop | Sharpe | Calmar | Older: yearly | Holdout: total | Holdout: worst drop | Trades/yr | Fees |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold | 7.6% | 55.8% | 0.39 | 0.14 | 18.3% | -37.0% | 53.0% | 0.2 | $0.17 |
| 200-day trend, weekly look | 12.4% | 35.9% | 0.57 | 0.34 | 19.9% | -16.6% | 35.4% | 5.3 | $28.07 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 8.5% | 24.3% | 0.65 | 0.35 | 12.9% | -8.6% | 24.3% | 18.4 | $23.18 |
| B: blend of 100/150/200/250-day | 13.2% | 37.5% | 0.61 | 0.35 | 20.8% | -15.4% | 31.4% | 15.8 | $35.5 |
| D: 200-day + sizing on everything (20%) | 3.1% | 7.9% | 0.68 | 0.4 | 4.7% | -3.5% | 7.7% | 14.4 | $6.15 |
| B+D: blend + sizing | 3.1% | 8.0% | 0.68 | 0.38 | 4.7% | -4.2% | 8.0% | 21.0 | $6.37 |
| B+C+D: blend + sizing + account loss brake | 3.1% | 8.0% | 0.68 | 0.38 | 4.7% | -4.2% | 8.0% | 21.0 | $6.37 |
| C: 200-day entry, trailing-stop exit | 10.0% | 47.2% | 0.48 | 0.21 | 19.2% | -27.6% | 38.0% | 19.9 | $118.67 |
| Review layer stand-in: B+D + turmoil veto | 3.0% | 8.0% | 0.67 | 0.38 | 4.7% | -4.2% | 8.0% | 21.1 | $6.36 |

### E: crash checks and every 1-year stretch

| Rule | 2008 crash | 2020 Covid drop | 2022 bear year | 1-year: median | 1-year: worst | 1-year stretches losing 10%+ |
| --- | --- | --- | --- | --- | --- | --- |
| Just hold | - | -3.0% (drop 10.7%) | -44.9% (drop 46.6%) | 8.4% | -50.6% | 28.0% |
| 200-day trend, weekly look | - | -6.9% (drop 9.2%) | -9.7% (drop 11.0%) | 8.0% | -22.8% | 17.0% |
| Today's crypto rule (200-day + bets shrink over 40% swings) | - | -3.6% (drop 4.7%) | -4.2% (drop 4.7%) | 7.3% | -12.0% | 4.0% |
| B: blend of 100/150/200/250-day | - | -7.9% (drop 10.1%) | -17.0% (drop 18.7%) | 7.2% | -27.3% | 13.0% |
| D: 200-day + sizing on everything (20%) | - | -2.2% (drop 2.7%) | -1.1% (drop 1.2%) | 2.1% | -3.8% | 0.0% |
| B+D: blend + sizing | - | -1.8% (drop 2.4%) | -2.1% (drop 2.2%) | 1.6% | -3.8% | 0.0% |
| B+C+D: blend + sizing + account loss brake | - | -1.8% (drop 2.4%) | -2.1% (drop 2.2%) | 1.6% | -3.8% | 0.0% |
| C: 200-day entry, trailing-stop exit | - | -2.4% (drop 5.3%) | -10.8% (drop 10.8%) | 3.5% | -32.6% | 24.0% |
| Review layer stand-in: B+D + turmoil veto | - | -2.0% (drop 2.5%) | -2.0% (drop 2.2%) | 1.6% | -3.8% | 0.0% |

### F: double costs

| Rule | Yearly | Worst drop | Holdout: total |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 12.0% | 35.8% | -17.0% |
| B+D: blend + sizing | 2.9% | 8.0% | -4.4% |
| B+C+D: blend + sizing + account loss brake | 2.9% | 8.0% | -4.4% |

### G: luck check (0 sets of fake prices)

Calmar = yearly return / worst drop. The edge is the rule's Calmar minus just holding's.

| Rule | Edge on real prices | Edge on fake prices: median | Fake sets where the rule beat the real edge |
| --- | --- | --- | --- |
| 200-day trend, weekly look | 0.2 | None | 0 of 0 |
| Today's crypto rule (200-day + bets shrink over 40% swings) | 0.21 | None | 0 of 0 |
| B+D: blend + sizing | 0.24 | None | 0 of 0 |
| B+C+D: blend + sizing + account loss brake | 0.24 | None | 0 of 0 |

## Errors

none
