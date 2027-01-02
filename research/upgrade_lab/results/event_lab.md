# Event lab: step 1 of the AI research team idea, 15 big ASX stocks (2027-01-02 02:22 UTC)

Paper research only. 15 big ASX stocks, daily Yahoo prices (dividends included). Volume spike = at least 2x the previous 30-day average. Every event is bought at the next day's open and held 20 trading days. Costs $3 a trade + 0.05% spread on a $10,000 account split 15 ways (a round trip costs about 1%). Holdout = 2025-01-01 to today.

Earnings estimates from Yahoo: 5 of 15 stocks, 7 reports (BHP.AX 1, NAB.AX 1, WBC.AX 1, FMG.AX 2, WDS.AX 2)

History starts: CBA.AX 2009-03-10, BHP.AX 2009-03-10, CSL.AX 2009-03-10, NAB.AX 2009-03-10, WBC.AX 2009-03-10, ANZ.AX 2009-03-10, WES.AX 2009-03-10, MQG.AX 2009-03-10, FMG.AX 2009-03-10, RIO.AX 2009-03-10, TLS.AX 2009-03-10, WOW.AX 2009-03-10, GMG.AX 2009-03-10, TCL.AX 2009-03-10, WDS.AX 2009-03-10

## 1. What happened in the 20 days after each kind of event

Excess = the 20-day return after the event minus that stock's normal 20-day return. A real edge needs excess well above ~1% (the trading cost) and a t-stat above ~2.

| Event | Events | Excess: whole | Beat normal | t-stat | Excess: older | Excess: holdout | Holdout events |
| --- | --- | --- | --- | --- | --- | --- | --- |
| earn_beat | 0 | - | - | - | - | - | 0 |
| earn_miss | 6 | -5.07% | 33.0% | -1.85 | -5.12% | - | 0 |
| spike_down | 1556 | 0.15% | 52.0% | 0.75 | 0.23% | -0.4% | 171 |
| spike_up | 1345 | 0.04% | 49.0% | 0.19 | 0.12% | -0.68% | 149 |
| spike_up_trend | 951 | -0.51% | 48.0% | -2.37 | -0.48% | -1.13% | 100 |

## 2. $10,000 account: only holding after events vs holding all 15

| Rule | Yearly | Worst drop | Sharpe | Holdout total | Trades/yr | Win rate | Fees | 
| --- | --- | --- | --- | --- | --- | --- | --- |
| hold | 15.5% | 34.5% | 0.93 | -0.6% | 0.8 | - | $45.0 |
| earn_beat | 0.0% | 0.0% | 0.0 | 0.0% | 0.0 | - | $0 |
| earn_miss | -0.1% | 1.8% | -0.25 | 0.0% | 0.7 | 33.0% | $36.0 |
| spike_down | 0.6% | 30.7% | 0.11 | -13.7% | 106.9 | 52.0% | $5712.0 |
| spike_up | 0.4% | 33.0% | 0.09 | -10.2% | 101.5 | 50.0% | $5424.0 |
| spike_up_trend | -0.9% | 21.2% | -0.19 | -7.3% | 73.6 | 48.0% | $3930.0 |

## Errors

none
