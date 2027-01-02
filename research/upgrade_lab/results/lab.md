# Rade.XT upgrade lab (2027-01-02 01:39 UTC)

Paper research only. Daily Yahoo prices (dividends included), real costs from config.py (ASX $3 a trade + spread, crypto 0.1% + spread), signals on the close, fills at the next open. Holdout = 2025-01-01 to today. Settings fixed in advance; nothing tuned on this data except the walk-forward row, which only uses earlier years.

## Live paper record (Supabase)

| Agent | Trades | Round trips | Win rate | Avg win | Avg loss | Fees paid | Equity now | Profile |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| asx_bluechip_steady | 11 | 5 | 60% | 5.34% | -3.49% | $0.66 | $103.64 | balanced |
| asx_smallcap_growth | 34 | 17 | 29% | 8.33% | -4.51% | $1.49 | $99.96 | aggressive |
| crypto_store_of_value | 8 | 4 | 50% | 4.24% | -2.11% | $0.5 | $102.96 | balanced |
| news_sentiment_asx | 0 | 0 | - | - | - | $0.0 | $100.0 | balanced |
| news_sentiment_crypto | 2 | 1 | 100% | 5.78% | - | $0.14 | $103.85 | balanced |

## ASX blue chips (CBA, BHP)

### $100 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 13.3% | 35.9% | 0.74 | 13.6% | 22.9% | 13.0% | 27.2% | 0.1 | - | $6.0 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | -13.8% | 94.2% | -0.76 | -15.4% | 0.0% | 0.0% | -92.8% | 1.8 | 0.0% | $96.0 | 18% |
| Video's rule: 20/50-day average crossover | -13.8% | 95.4% | -0.64 | -15.4% | 0.0% | 0.0% | -82.5% | 2.2 | 10.0% | $120.0 | 62% |
| 50/200-day crossover (golden cross) | -4.6% | 74.5% | -0.2 | -2.2% | -38.0% | 51.9% | -9.1% | 3.2 | 21.0% | $171.0 | 66% |
| Above 200-day average (2% band), checked daily | -13.0% | 94.3% | -0.84 | -14.5% | 0.0% | 0.0% | -28.5% | 2.2 | 15.0% | $120.0 | 68% |
| Above 200-day average (2% band), checked weekly | -12.7% | 94.0% | -0.71 | -14.1% | 0.0% | 0.0% | -25.6% | 2.3 | 14.0% | $126.0 | 67% |
| 12-month momentum, checked monthly | -12.8% | 93.0% | -0.58 | -8.6% | -64.2% | 70.2% | -25.4% | 3.1 | 21.0% | $168.0 | 72% |
| Breakout: 55-day high in, 20-day low out | -13.6% | 92.8% | -0.94 | -15.2% | 0.0% | 0.0% | -79.1% | 1.8 | 6.0% | $96.0 | 43% |
| Dip-buy in an uptrend (RSI 2) | -13.9% | 94.7% | -0.71 | -15.5% | 0.0% | 0.0% | -92.5% | 1.9 | 0.0% | $102.0 | 10% |
| Weekly trend 200 + whole-market filter | -13.1% | 92.0% | -0.86 | -14.6% | 0.0% | 0.0% | -91.4% | 1.9 | 6.0% | $102.0 | 53% |
| Weekly trend 200 + smaller bets when wild | -13.9% | 95.2% | -0.62 | -15.5% | 0.0% | 0.0% | -25.6% | 2.4 | 10.0% | $129.0 | 67% |

### $10,000 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 13.7% | 35.9% | 0.75 | 14.0% | 22.9% | 13.0% | 35.3% | 0.1 | - | $6.0 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | 0.4% | 18.1% | 0.11 | 0.4% | 1.4% | 7.9% | 2.4% | 20.6 | 47.0% | $1110.0 | 18% |
| Video's rule: 20/50-day average crossover | 1.7% | 29.6% | 0.19 | 3.2% | -18.5% | 23.0% | -10.4% | 11.9 | 43.0% | $639.0 | 62% |
| 50/200-day crossover (golden cross) | 6.8% | 36.5% | 0.52 | 7.4% | 3.3% | 15.4% | 16.6% | 3.4 | 53.0% | $183.0 | 66% |
| Above 200-day average (2% band), checked daily | 3.2% | 32.5% | 0.3 | 3.6% | 0.4% | 18.1% | 11.3% | 7.0 | 29.0% | $378.0 | 68% |
| Above 200-day average (2% band), checked weekly | 3.5% | 31.8% | 0.32 | 4.0% | -1.0% | 19.7% | 7.8% | 5.7 | 31.0% | $306.0 | 67% |
| 12-month momentum, checked monthly | 6.5% | 30.7% | 0.5 | 7.3% | 1.0% | 17.2% | 9.6% | 3.6 | 42.0% | $192.0 | 72% |
| Breakout: 55-day high in, 20-day low out | -1.3% | 31.0% | -0.06 | -0.2% | -17.1% | 20.3% | -8.9% | 12.6 | 36.0% | $678.0 | 43% |
| Dip-buy in an uptrend (RSI 2) | 0.1% | 21.9% | 0.04 | -0.0% | 2.0% | 3.8% | 0.8% | 28.1 | 57.0% | $1512.0 | 10% |
| Weekly trend 200 + whole-market filter | 2.4% | 26.3% | 0.26 | 3.7% | -15.5% | 25.0% | -5.7% | 14.7 | 38.0% | $792.0 | 53% |
| Weekly trend 200 + smaller bets when wild | 3.6% | 31.7% | 0.33 | 4.1% | -0.8% | 19.6% | 7.8% | 5.8 | 31.0% | $315.0 | 67% |

Walk-forward trend length ($10,000): yearly 1.0%, worst drop 30.0%, holdout -3.6%. Lengths picked by year: {2014: 150, 2015: 150, 2016: 150, 2017: 250, 2018: 250, 2019: 250, 2020: 250, 2021: 50, 2022: 50, 2023: 100, 2024: 250, 2025: 100, 2026: 250}

## ASX 200 fund (IOZ) - comparison

### $100 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 8.7% | 35.7% | 0.65 | 8.8% | 16.7% | 13.3% | 13.1% | 0.1 | - | $3.0 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | -19.5% | 96.2% | -1.04 | -22.1% | emptied | emptied | -56.1% | 2.3 | 0.0% | $102.0 | 30% |
| Video's rule: 20/50-day average crossover | -17.3% | 94.4% | -1.02 | -19.7% | 0.0% | 0.0% | -40.9% | 2.1 | 12.0% | $96.0 | 69% |
| 50/200-day crossover (golden cross) | -3.6% | 55.2% | -0.22 | -3.0% | -15.1% | 23.5% | -12.2% | 1.5 | 27.0% | $69.0 | 80% |
| Above 200-day average (2% band), checked daily | 0.9% | 24.4% | 0.14 | 2.2% | -14.0% | 21.7% | -21.7% | 1.7 | 42.0% | $75.0 | 78% |
| Above 200-day average (2% band), checked weekly | 0.4% | 28.6% | 0.09 | 1.1% | -8.0% | 18.2% | -12.7% | 1.5 | 45.0% | $69.0 | 78% |
| 12-month momentum, checked monthly | 0.9% | 48.4% | 0.14 | -0.2% | 16.7% | 13.3% | 13.1% | 1.1 | 25.0% | $51.0 | 81% |
| Breakout: 55-day high in, 20-day low out | -20.3% | 96.7% | -0.97 | -23.0% | emptied | emptied | -49.9% | 2.3 | 6.0% | $102.0 | 46% |
| Dip-buy in an uptrend (RSI 2) | -20.8% | 97.0% | -0.82 | -23.6% | emptied | emptied | -96.2% | 2.1 | 0.0% | $96.0 | 11% |
| Weekly trend 200 + whole-market filter | -17.7% | 94.9% | -1.03 | -20.1% | 0.0% | 0.0% | -90.5% | 2.3 | 6.0% | $102.0 | 70% |
| Weekly trend 200 + smaller bets when wild | 0.4% | 28.6% | 0.09 | 1.1% | -8.0% | 18.2% | -12.7% | 1.5 | 45.0% | $69.0 | 78% |

### $10,000 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 8.9% | 35.7% | 0.67 | 9.0% | 16.7% | 13.3% | 16.6% | 0.1 | - | $3.0 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | 0.8% | 11.9% | 0.19 | 0.7% | 3.3% | 5.8% | 3.3% | 9.5 | 46.0% | $426.0 | 30% |
| Video's rule: 20/50-day average crossover | 2.2% | 24.5% | 0.27 | 2.7% | -2.3% | 12.5% | -2.5% | 5.3 | 49.0% | $237.0 | 69% |
| 50/200-day crossover (golden cross) | 2.0% | 35.9% | 0.23 | 2.0% | 3.7% | 13.3% | 3.6% | 1.5 | 45.0% | $69.0 | 80% |
| Above 200-day average (2% band), checked daily | 5.6% | 14.3% | 0.57 | 6.4% | -0.3% | 13.5% | -0.4% | 1.7 | 67.0% | $75.0 | 78% |
| Above 200-day average (2% band), checked weekly | 5.0% | 16.8% | 0.52 | 5.6% | 2.9% | 13.5% | 2.7% | 1.5 | 73.0% | $69.0 | 78% |
| 12-month momentum, checked monthly | 4.2% | 35.7% | 0.4 | 3.6% | 16.7% | 13.3% | 16.6% | 1.1 | 50.0% | $51.0 | 81% |
| Breakout: 55-day high in, 20-day low out | 1.0% | 22.7% | 0.17 | 1.9% | -8.8% | 17.5% | -8.9% | 6.1 | 44.0% | $273.0 | 46% |
| Dip-buy in an uptrend (RSI 2) | -0.8% | 14.9% | -0.15 | -0.0% | -11.6% | 14.1% | -11.5% | 15.6 | 60.0% | $702.0 | 11% |
| Weekly trend 200 + whole-market filter | 3.5% | 19.7% | 0.41 | 4.0% | -0.0% | 12.6% | -0.4% | 8.3 | 34.0% | $375.0 | 70% |
| Weekly trend 200 + smaller bets when wild | 5.0% | 16.8% | 0.52 | 5.6% | 2.9% | 13.5% | 2.7% | 1.5 | 73.0% | $69.0 | 78% |

Walk-forward trend length ($10,000): yearly 5.5%, worst drop 15.1%, holdout 2.9%. Lengths picked by year: {2016: 250, 2017: 250, 2018: 250, 2019: 200, 2020: 150, 2021: 100, 2022: 100, 2023: 100, 2024: 100, 2025: 200, 2026: 200}

## ASX lithium miners (PLS, LTR)

### $100 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 22.3% | 93.9% | 0.65 | 24.1% | 10.4% | 78.1% | 11.1% | 0.1 | - | $6.0 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | -13.7% | 92.9% | -0.76 | -15.3% | 0.0% | 0.0% | -92.5% | 1.7 | 7.0% | $93.0 | 7% |
| Video's rule: 20/50-day average crossover | -12.4% | 96.2% | -0.14 | -13.9% | 0.0% | 0.0% | 43.6% | 1.7 | 13.0% | $90.0 | 48% |
| 50/200-day crossover (golden cross) | 23.5% | 76.7% | 0.67 | 21.3% | 102.8% | 40.0% | 44.5% | 1.9 | 41.0% | $102.0 | 47% |
| Above 200-day average (2% band), checked daily | -14.0% | 95.7% | -0.11 | -15.7% | 0.8% | 32.9% | 19.5% | 2.3 | 10.0% | $123.0 | 47% |
| Above 200-day average (2% band), checked weekly | -12.7% | 94.6% | -0.34 | -14.2% | 0.0% | 0.0% | 31.1% | 1.3 | 8.0% | $72.0 | 48% |
| 12-month momentum, checked monthly | -9.1% | 96.9% | 0.15 | -8.4% | -27.8% | 67.4% | -23.9% | 1.6 | 14.0% | $84.0 | 53% |
| Breakout: 55-day high in, 20-day low out | -12.9% | 94.9% | -0.2 | -14.4% | 0.0% | 0.0% | 2.2% | 2.0 | 28.0% | $108.0 | 31% |
| Dip-buy in an uptrend (RSI 2) | -13.5% | 92.7% | -0.9 | -15.1% | 0.0% | 0.0% | -94.7% | 1.8 | 0.0% | $96.0 | 9% |
| Weekly trend 200 + whole-market filter | -12.2% | 91.5% | -0.49 | -13.6% | 0.0% | 0.0% | -55.7% | 1.4 | 8.0% | $78.0 | 34% |
| Weekly trend 200 + smaller bets when wild | -13.0% | 93.5% | -0.49 | -14.5% | 0.0% | 0.0% | -64.0% | 2.1 | 20.0% | $114.0 | 24% |

### $10,000 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 22.7% | 93.9% | 0.66 | 24.5% | 10.4% | 78.1% | 18.1% | 0.1 | - | $6.0 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | -0.6% | 43.1% | 0.05 | -0.8% | 1.8% | 8.6% | 1.6% | 20.4 | 43.0% | $1101.0 | 7% |
| Video's rule: 20/50-day average crossover | 8.9% | 83.5% | 0.42 | 5.1% | 108.8% | 29.0% | 105.4% | 10.8 | 33.0% | $582.0 | 48% |
| 50/200-day crossover (golden cross) | 26.9% | 76.4% | 0.72 | 25.1% | 101.2% | 40.4% | 60.0% | 2.6 | 43.0% | $138.0 | 47% |
| Above 200-day average (2% band), checked daily | 24.5% | 71.2% | 0.69 | 24.1% | 64.2% | 43.9% | 72.4% | 7.3 | 29.0% | $396.0 | 47% |
| Above 200-day average (2% band), checked weekly | 21.2% | 66.5% | 0.63 | 20.3% | 65.4% | 43.3% | 64.6% | 4.8 | 30.0% | $258.0 | 48% |
| 12-month momentum, checked monthly | 22.3% | 76.3% | 0.64 | 27.2% | -20.2% | 61.2% | -12.8% | 2.9 | 23.0% | $156.0 | 53% |
| Breakout: 55-day high in, 20-day low out | 27.8% | 63.0% | 0.7 | 28.7% | 47.2% | 38.8% | 65.5% | 7.6 | 43.0% | $408.0 | 31% |
| Dip-buy in an uptrend (RSI 2) | 3.8% | 51.8% | 0.28 | 2.8% | 24.9% | 14.8% | 25.1% | 21.0 | 58.0% | $1134.0 | 9% |
| Weekly trend 200 + whole-market filter | 2.7% | 90.2% | 0.29 | 0.8% | 42.3% | 41.7% | 42.4% | 14.0 | 33.0% | $756.0 | 34% |
| Weekly trend 200 + smaller bets when wild | 10.3% | 55.3% | 0.54 | 9.6% | 33.8% | 31.5% | 33.2% | 44.4 | 12.0% | $2394.0 | 24% |

Walk-forward trend length ($10,000): yearly 26.0%, worst drop 72.8%, holdout 47.9%. Lengths picked by year: {2014: 150, 2015: 150, 2016: 100, 2017: 200, 2018: 200, 2019: 200, 2020: 50, 2021: 50, 2022: 250, 2023: 50, 2024: 50, 2025: 250, 2026: 250}

## Bitcoin + gold token (BTC, PAXG)

### $100 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 21.2% | 67.4% | 0.65 | 46.5% | -38.7% | 56.5% | -7.8% | 0.3 | - | $0.1 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | 2.2% | 12.8% | 0.35 | 4.7% | -6.2% | 12.8% | -4.7% | 27.9 | 37.0% | $7.25 | 15% |
| Video's rule: 20/50-day average crossover | 21.2% | 52.8% | 0.77 | 27.6% | 15.2% | 24.4% | 31.3% | 16.8 | 36.0% | $13.48 | 55% |
| 50/200-day crossover (golden cross) | 18.4% | 49.1% | 0.66 | 42.8% | -40.7% | 46.7% | 5.3% | 3.7 | 67.0% | $3.89 | 62% |
| Above 200-day average (2% band), checked daily | 28.6% | 50.6% | 0.91 | 44.2% | -2.8% | 24.1% | 23.4% | 6.4 | 38.0% | $8.04 | 62% |
| Above 200-day average (2% band), checked weekly | 26.5% | 51.6% | 0.85 | 43.2% | -9.6% | 24.2% | 25.6% | 4.6 | 53.0% | $5.33 | 64% |
| 12-month momentum, checked monthly | 34.8% | 47.5% | 0.94 | 63.3% | -24.9% | 44.1% | 11.3% | 3.4 | 36.0% | $3.92 | 70% |
| Breakout: 55-day high in, 20-day low out | 20.7% | 30.3% | 0.89 | 36.9% | -17.9% | 25.7% | 1.6% | 13.1 | 56.0% | $12.29 | 36% |
| Dip-buy in an uptrend (RSI 2) | 3.1% | 26.4% | 0.35 | 3.8% | 3.6% | 5.5% | 1.8% | 38.4 | 62.0% | $14.14 | 9% |
| Weekly trend 200 + whole-market filter | 23.9% | 56.6% | 0.81 | 39.6% | -11.6% | 23.5% | 7.6% | 12.5 | 37.0% | $11.49 | 51% |
| Weekly trend 200 + smaller bets when wild | 21.5% | 34.4% | 0.9 | 33.1% | -2.9% | 20.9% | 29.5% | 21.2 | 33.0% | $6.22 | 58% |

### $10,000 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 21.2% | 67.4% | 0.65 | 46.5% | -38.7% | 56.5% | -7.8% | 0.3 | - | $9.99 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | 2.2% | 12.8% | 0.35 | 4.7% | -6.2% | 12.8% | -4.7% | 27.9 | 37.0% | $725.49 | 15% |
| Video's rule: 20/50-day average crossover | 21.2% | 52.8% | 0.77 | 27.6% | 15.2% | 24.4% | 31.3% | 16.8 | 36.0% | $1348.45 | 55% |
| 50/200-day crossover (golden cross) | 18.4% | 49.1% | 0.66 | 42.8% | -40.7% | 46.7% | 5.3% | 3.7 | 67.0% | $389.37 | 62% |
| Above 200-day average (2% band), checked daily | 28.6% | 50.6% | 0.91 | 44.2% | -2.8% | 24.1% | 23.4% | 6.4 | 38.0% | $803.51 | 62% |
| Above 200-day average (2% band), checked weekly | 26.5% | 51.6% | 0.85 | 43.2% | -9.6% | 24.2% | 25.6% | 4.6 | 53.0% | $533.45 | 64% |
| 12-month momentum, checked monthly | 34.8% | 47.5% | 0.94 | 63.3% | -24.9% | 44.1% | 11.3% | 3.4 | 36.0% | $391.99 | 70% |
| Breakout: 55-day high in, 20-day low out | 20.7% | 30.3% | 0.89 | 36.9% | -17.9% | 25.7% | 1.6% | 13.1 | 56.0% | $1229.26 | 36% |
| Dip-buy in an uptrend (RSI 2) | 3.1% | 26.4% | 0.35 | 3.8% | 3.6% | 5.5% | 1.8% | 38.4 | 62.0% | $1414.44 | 9% |
| Weekly trend 200 + whole-market filter | 23.9% | 56.6% | 0.81 | 39.6% | -11.6% | 23.5% | 7.6% | 12.5 | 37.0% | $1149.15 | 51% |
| Weekly trend 200 + smaller bets when wild | 21.5% | 34.4% | 0.9 | 33.1% | -2.9% | 20.9% | 29.5% | 21.2 | 33.0% | $621.71 | 58% |

Walk-forward trend length ($10,000): yearly -1.2%, worst drop 26.2%, holdout -2.4%. Lengths picked by year: {2025: 100, 2026: 250, 2027: 200}

## Bitcoin only (longer history) - comparison

### $100 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 58.7% | 83.4% | 1.03 | 87.7% | -50.0% | 65.5% | -50.1% | 0.1 | - | $0.1 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | 1.3% | 22.9% | 0.17 | 3.9% | -18.8% | 22.9% | -18.8% | 13.6 | 40.0% | $12.94 | 8% |
| Video's rule: 20/50-day average crossover | 56.0% | 72.6% | 1.15 | 69.7% | 7.2% | 32.6% | 7.0% | 7.9 | 43.0% | $709.31 | 57% |
| 50/200-day crossover (golden cross) | 45.5% | 69.4% | 0.96 | 72.8% | -59.5% | 64.0% | -59.6% | 1.9 | 55.0% | $155.8 | 62% |
| Above 200-day average (2% band), checked daily | 61.2% | 66.9% | 1.17 | 80.1% | -10.8% | 28.2% | -11.0% | 3.6 | 38.0% | $462.22 | 61% |
| Above 200-day average (2% band), checked weekly | 62.3% | 64.3% | 1.18 | 83.9% | -20.7% | 31.0% | -20.9% | 2.4 | 50.0% | $380.94 | 62% |
| 12-month momentum, checked monthly | 68.3% | 69.7% | 1.21 | 94.3% | -29.2% | 46.9% | -29.3% | 1.0 | 50.0% | $224.61 | 71% |
| Breakout: 55-day high in, 20-day low out | 51.0% | 57.1% | 1.21 | 70.0% | -26.9% | 34.9% | -26.9% | 6.6 | 61.0% | $477.68 | 39% |
| Dip-buy in an uptrend (RSI 2) | 4.0% | 49.4% | 0.28 | 3.9% | 9.4% | 8.1% | 9.4% | 19.9 | 69.0% | $28.02 | 9% |
| Weekly trend 200 + whole-market filter | 56.4% | 70.8% | 1.12 | 75.0% | -17.5% | 27.1% | -17.6% | 4.7 | 26.0% | $503.93 | 60% |
| Weekly trend 200 + smaller bets when wild | 44.7% | 41.3% | 1.25 | 59.7% | -19.2% | 31.0% | -19.4% | 24.5 | 14.0% | $172.27 | 45% |

### $10,000 account

| Rule | Whole: yearly | Whole: worst drop | Sharpe | Older: yearly | Holdout: total | Holdout: worst drop | Fresh start 2025: total | Trades/yr | Win rate | Fees | Time in market |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Just hold (buy once, never sell) | 58.7% | 83.4% | 1.03 | 87.7% | -50.0% | 65.5% | -50.1% | 0.1 | - | $9.99 | 100% |
| Today's rules on daily bars (SMA 10/30, -3% stop, +6% target) | 1.3% | 22.9% | 0.17 | 3.9% | -18.8% | 22.9% | -18.8% | 13.6 | 40.0% | $1293.95 | 8% |
| Video's rule: 20/50-day average crossover | 56.0% | 72.6% | 1.15 | 69.7% | 7.2% | 32.6% | 7.0% | 7.9 | 43.0% | $70931.09 | 57% |
| 50/200-day crossover (golden cross) | 45.5% | 69.4% | 0.96 | 72.8% | -59.5% | 64.0% | -59.6% | 1.9 | 55.0% | $15579.54 | 62% |
| Above 200-day average (2% band), checked daily | 61.2% | 66.9% | 1.17 | 80.1% | -10.8% | 28.2% | -11.0% | 3.6 | 38.0% | $46222.28 | 61% |
| Above 200-day average (2% band), checked weekly | 62.3% | 64.3% | 1.18 | 83.9% | -20.7% | 31.0% | -20.9% | 2.4 | 50.0% | $38094.45 | 62% |
| 12-month momentum, checked monthly | 68.3% | 69.7% | 1.21 | 94.3% | -29.2% | 46.9% | -29.3% | 1.0 | 50.0% | $22461.0 | 71% |
| Breakout: 55-day high in, 20-day low out | 51.0% | 57.1% | 1.21 | 70.0% | -26.9% | 34.9% | -26.9% | 6.6 | 61.0% | $47768.44 | 39% |
| Dip-buy in an uptrend (RSI 2) | 4.0% | 49.4% | 0.28 | 3.9% | 9.4% | 8.1% | 9.4% | 19.9 | 69.0% | $2801.51 | 9% |
| Weekly trend 200 + whole-market filter | 56.4% | 70.8% | 1.12 | 75.0% | -17.5% | 27.1% | -17.6% | 4.7 | 26.0% | $50393.0 | 60% |
| Weekly trend 200 + smaller bets when wild | 44.7% | 41.3% | 1.25 | 59.7% | -19.2% | 31.0% | -19.4% | 24.5 | 14.0% | $17226.77 | 45% |

Walk-forward trend length ($10,000): yearly 30.8%, worst drop 61.0%, holdout -10.1%. Lengths picked by year: {2020: 200, 2021: 200, 2022: 100, 2023: 100, 2024: 100, 2025: 100, 2026: 250, 2027: 200}

## Errors

none
