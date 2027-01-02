# Event lab: step 1 of the AI research team idea, 15 big US stocks (2027-01-02 02:22 UTC)

Paper research only. 15 big US stocks, daily Yahoo prices (dividends included). Volume spike = at least 2x the previous 30-day average. Every event is bought at the next day's open and held 20 trading days. Costs $3 a trade + 0.05% spread on a $10,000 account split 15 ways (a round trip costs about 1%). Holdout = 2025-01-01 to today.

Earnings estimates from Yahoo: 15 of 15 stocks, 1350 reports (AAPL 88, MSFT 99, NVDA 67, AMZN 83, GOOGL 88, META 58, JPM 99, JNJ 99, XOM 99, PG 99, V 75, UNH 99, HD 99, KO 99, WMT 99)

History starts: AAPL 2009-03-12, MSFT 2009-03-12, NVDA 2009-03-12, AMZN 2009-03-12, GOOGL 2009-03-12, META 2013-07-31, JPM 2009-03-12, JNJ 2009-03-12, XOM 2009-03-12, PG 2009-03-12, V 2009-05-28, UNH 2009-03-12, HD 2009-03-12, KO 2009-03-12, WMT 2009-03-12

## 1. What happened in the 20 days after each kind of event

Excess = the 20-day return after the event minus that stock's normal 20-day return. A real edge needs excess well above ~1% (the trading cost) and a t-stat above ~2.

| Event | Events | Excess: whole | Beat normal | t-stat | Excess: older | Excess: holdout | Holdout events |
| --- | --- | --- | --- | --- | --- | --- | --- |
| earn_beat | 804 | -0.59% | 46.0% | -2.66 | -0.55% | -0.83% | 101 |
| earn_miss | 117 | -1.72% | 44.0% | -2.53 | -1.57% | -1.75% | 15 |
| spike_down | 1160 | 0.02% | 52.0% | 0.07 | -0.06% | 0.74% | 137 |
| spike_up | 975 | -0.38% | 48.0% | -1.55 | -0.34% | -0.71% | 106 |
| spike_up_trend | 809 | -0.47% | 47.0% | -1.84 | -0.44% | -1.25% | 74 |

## 2. $10,000 account: only holding after events vs holding all 15

| Rule | Yearly | Worst drop | Sharpe | Holdout total | Trades/yr | Win rate | Fees | 
| --- | --- | --- | --- | --- | --- | --- | --- |
| hold | 26.8% | 38.5% | 1.09 | 6.9% | 0.8 | - | $45.0 |
| earn_beat | -0.1% | 19.3% | -0.0 | -3.2% | 90.8 | 47.0% | $4848.0 |
| earn_miss | -0.4% | 11.6% | -0.24 | -1.8% | 13.1 | 47.0% | $702.0 |
| spike_down | 2.3% | 23.1% | 0.31 | 11.7% | 84.7 | 56.0% | $4524.0 |
| spike_up | 1.5% | 18.1% | 0.26 | 1.6% | 80.1 | 53.0% | $4278.0 |
| spike_up_trend | 1.7% | 17.0% | 0.34 | 2.5% | 67.1 | 53.0% | $3585.0 |

## Errors

none
