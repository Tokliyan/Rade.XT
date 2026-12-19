====================================================================================================
[check-2026-12-20] TEST A: widened search. 45 markets, 9 strategy families, 12 runs per variant, 1,000 bots, 1998 -> 2026-12-19
Pass rule: >= +6.5% in a 5-month period, net of trading costs ($100 version: flat $2 per trade). Holdout = 2018-01 onward.
====================================================================================================

1) THE FROZEN TEN  (fair test: picked in Jan 2018 from older data only, then run untouched; headline run seed 1000, cull 0.1)
   21 five-month windows from 2018-01-01.  Ten-bot portfolio passes in 6 of 21 windows (on $100 with $2 fees: 5).  Mean per 5 months +11.0% (after $2 fees +7.2%); worst -12.2%, best +104.2%; total +358.3%.
   For comparison just holding the S&P 500 passes 8 of 21 (mean +5.4% per 5 months); an equal mix of all markets passes 5 (mean +4.6%).
   #1  [trend    |BTC        |gate:macro] passes  7/21 ($100:  7)  mean +12.5%  worst -28.8%  best +143.2%  holding that market passes 8/21
        Holds BTC while its 120-day average is above its 513-day average (trend following); steps aside when today's reading of the 60-day move in 10-year yields is more than 1.5 std below its norm. Position 77% of the account, stop-loss 25%.
   #2  [trend    |BTC        |gate:macro] passes  6/21 ($100:  6)  mean +12.7%  worst -21.7%  best +136.3%  holding that market passes 8/21
        Holds BTC while its 120-day average is above its 513-day average (trend following); steps aside when today's reading of the 60-day move in 10-year yields is more than 1.8 std below its norm. Position 75% of the account, stop-loss 25%.
   #3  [trend    |BTC        |gate:macro] passes  6/21 ($100:  6)  mean +9.2%  worst -20.0%  best +102.3%  holding that market passes 8/21
        Holds BTC while its 109-day average is above its 435-day average (trend following); steps aside when today's reading of the 60-day move in 10-year yields is more than 1.8 std above its norm. Position 75% of the account, stop-loss 19%.
   #4  [tsmom    |BTC        |gate:news ] passes  6/21 ($100:  5)  mean +15.3%  worst -13.8%  best +143.9%  holding that market passes 8/21
        Holds BTC while its 183-day return is above -0.6% (momentum); steps aside when the 5-day average of tariff/sanctions news is more than 1.4 std below its norm. Position 78% of the account, stop-loss 6%.
   #5  [tsmom    |BTC        |gate:news ] passes  5/21 ($100:  4)  mean +12.2%  worst -19.3%  best +143.2%  holding that market passes 8/21
        Holds BTC while its 206-day return is above 1.3% (momentum); steps aside when the 20-day average of interest-rate/inflation news is more than 1.4 std below its norm. Position 77% of the account, stop-loss 5%.
   #6  [tsmom    |BTC        |gate:news ] passes  7/21 ($100:  5)  mean +14.8%  worst -17.9%  best +137.5%  holding that market passes 8/21
        Holds BTC while its 183-day return is above 1.3% (momentum); steps aside when the 20-day average of interest-rate/inflation news is more than 1.5 std below its norm. Position 75% of the account, stop-loss 5%.
   #7  [regime   |ETH        |gate:news ] passes  6/21 ($100:  6)  mean +8.9%  worst -34.1%  best +139.3%  holding that market passes 11/21
        Holds ETH all the time (risk-off timing); steps aside when the 5-day average of tariff/sanctions news is more than 1.5 std below its norm. Position 88% of the account, stop-loss 7%.
   #8  [regime   |ETH        |gate:news ] passes  8/21 ($100:  7)  mean +18.0%  worst -28.4%  best +233.7%  holding that market passes 11/21
        Holds ETH all the time (risk-off timing); steps aside when the 5-day average of tariff/sanctions news is more than 1.5 std below its norm. Position 75% of the account, stop-loss 11%.
   #9  [regime   |ETH        |gate:news ] passes  5/21 ($100:  5)  mean +4.8%  worst -21.1%  best +80.9%  holding that market passes 11/21
        Holds ETH all the time (risk-off timing); steps aside when today's reading of health/pandemic news is more than 2.2 std below its norm. Position 58% of the account, stop-loss 6%.
   #10 [breakout |BTC        |gate:none ] passes  4/21 ($100:  0)  mean +1.3%  worst -9.6%  best +14.0%  holding that market passes 8/21
        Buys BTC on a new 200-day high, sells on a new 5-day low (breakout). Position 44% of the account, stop-loss 3%.

   Across all 12 runs, the Frozen Ten portfolio passes 29% of windows (median; range 24% to 33%); mean per 5 months +8.5%; after $2 fees +1.8%.

2) HALL OF FAME  (hindsight list: the bots with the best pass record over their own lives, pooled over 12 runs; expect luck in here)
   #1  [breakout |EWZ        |gate:news ] passed 8/9 of its own periods ($100: 8), mean +17.3%; seen in 6 of 12 runs; VERDICT LUCKY?
        Buys EWZ on a new 5-day high, sells on a new 200-day low (breakout); steps aside when the 5-day average of financial-crisis news is more than 2.2 std below its norm. Position 82% of the account, stop-loss 5%.
        checks: after selection +30% of 44 later periods pass (mean -0.7%); all history +44% vs +50% for holding the market; passes in 18 years
        good: passes spread over 18 different years of history
        warnings: after selection it passes 30% of 44 later periods, mean -0.7% (holding EWZ: 41%, mean +1.9%); over all history 44% (mean +2.8%) vs 50% (mean +6.0%) for just holding EWZ
   #2  [voltiming|EWT        |gate:none ] passed 4/4 of its own periods ($100: 2), mean +14.3%; seen in 1 of 12 runs; VERDICT LUCKY?
        Holds EWT only while its 24-day volatility is under 38% a year (calm-market timing). Position 78% of the account, stop-loss 3%.
        checks: after selection n/a of 0 later periods pass (mean n/a); all history +35% vs +43% for holding the market; passes in 16 years
        good: passes spread over 16 different years of history
        warnings: only 0 later periods to check; over all history 35% (mean +2.5%) vs 43% (mean +4.9%) for just holding EWT
   #3  [xsmom    |XLK        |gate:macro] passed 4/4 of its own periods ($100: 0), mean +8.6%; seen in 2 of 12 runs; VERDICT LUCKY?
        Holds XLK while it ranks in the top 45% of all markets by 60-day return (rotation); steps aside when the 5-day average of the VIX fear index is more than 0.5 std above its norm. Position 95% of the account, stop-loss 12%.
        checks: after selection n/a of 0 later periods pass (mean n/a); all history +26% vs +55% for holding the market; passes in 14 years
        good: passes spread over 14 different years of history
        warnings: only 0 later periods to check; over all history 26% (mean +1.5%) vs 55% (mean +5.2%) for just holding XLK; most passes disappear with $2 fees on $100
   #4  [trend    |EWZ        |gate:none ] passed 8/10 of its own periods ($100: 8), mean +15.7%; seen in 5 of 12 runs; VERDICT LUCKY?
        Holds EWZ while its 23-day average is above its 49-day average (trend following). Position 92% of the account, stop-loss 7%.
        checks: after selection +17% of 47 later periods pass (mean +0.6%); all history +27% vs +50% for holding the market; passes in 12 years
        good: passes spread over 12 different years of history
        warnings: after selection it passes 17% of 47 later periods, mean +0.6% (holding EWZ: 45%, mean +3.7%); over all history 27% (mean +3.2%) vs 50% (mean +6.0%) for just holding EWZ
   #5  [regime   |EWZ        |gate:news ] passed 7/9 of its own periods ($100: 6), mean +11.9%; seen in 3 of 12 runs; VERDICT LUCKY?
        Holds EWZ while above its 179-day average (risk-off timing); steps aside when the 20-day average of health/pandemic news is more than 2.1 std below its norm. Position 84% of the account, stop-loss 23%.
        checks: after selection +25% of 48 later periods pass (mean +0.6%); all history +31% vs +50% for holding the market; passes in 12 years
        good: passes spread over 12 different years of history
        warnings: after selection it passes 25% of 48 later periods, mean +0.6% (holding EWZ: 46%, mean +4.0%); over all history 31% (mean +2.0%) vs 50% (mean +6.0%) for just holding EWZ
   #6  [breakout |EWW        |gate:none ] passed 5/6 of its own periods ($100: 3), mean +9.5%; seen in 3 of 12 runs; VERDICT LUCKY?
        Buys EWW on a new 10-day high, sells on a new 120-day low (breakout). Position 90% of the account, stop-loss 6%.
        checks: after selection +40% of 45 later periods pass (mean +1.7%); all history +45% vs +45% for holding the market; passes in 21 years
        good: passes spread over 21 different years of history
        warnings: after selection it passes 40% of 45 later periods, mean +1.7% (holding EWW: 42%, mean +3.0%); over all history 45% (mean +2.3%) vs 45% (mean +4.6%) for just holding EWW; makes very few trades per period, so little evidence
   #7  [tsmom    |XLV        |gate:macro] passed 5/6 of its own periods ($100: 3), mean +6.2%; seen in 1 of 12 runs; VERDICT LUCKY?
        Holds XLV while its 98-day return is above -2.0% (momentum); steps aside when the 20-day average of a jump in the VIX is more than 1.9 std above its norm. Position 95% of the account, stop-loss 12%.
        checks: after selection +19% of 26 later periods pass (mean -0.6%); all history +20% vs +38% for holding the market; passes in 10 years
        good: passes spread over 10 different years of history
        warnings: after selection it passes 19% of 26 later periods, mean -0.6% (holding XLV: 31%, mean +4.2%); over all history 20% (mean -0.9%) vs 38% (mean +3.8%) for just holding XLV; makes very few trades per period, so little evidence
   #8  [breakout |ETH        |gate:macro] passed 6/8 of its own periods ($100: 2), mean +14.5%; seen in 2 of 12 runs; VERDICT LUCKY?
        Buys ETH on a new 13-day high, sells on a new 13-day low (breakout); steps aside when the 5-day average of the 60-day move in 10-year yields is more than 1.5 std below its norm. Position 46% of the account, stop-loss 3%.
        checks: after selection +25% of 8 later periods pass (mean +1.3%); all history +52% vs +52% for holding the market; passes in 7 years
        good: passes spread over 7 different years of history
        warnings: after selection it passes 25% of 8 later periods, mean +1.3% (holding ETH: 50%, mean +10.0%); over all history 52% (mean +7.0%) vs 52% (mean +26.5%) for just holding ETH; crypto: results hang on boom years; most passes disappear with $2 fees on $100
   #9  [breakout |BOVESPA    |gate:none ] passed 6/8 of its own periods ($100: 4), mean +8.9%; seen in 3 of 12 runs; VERDICT LUCKY?
        Buys BOVESPA on a new 50-day high, sells on a new 200-day low (breakout). Position 88% of the account, stop-loss 2%.
        checks: after selection +18% of 40 later periods pass (mean +0.9%); all history +28% vs +55% for holding the market; passes in 13 years
        good: passes spread over 13 different years of history
        warnings: after selection it passes 18% of 40 later periods, mean +0.9% (holding BOVESPA: 50%, mean +3.4%); over all history 28% (mean +2.1%) vs 55% (mean +6.0%) for just holding BOVESPA; makes very few trades per period, so little evidence
   #10 [voltiming|GOLD       |gate:none ] passed 6/8 of its own periods ($100: 2), mean +6.8%; seen in 5 of 12 runs; VERDICT LUCKY?
        Holds GOLD only while its 46-day volatility is under 25% a year (calm-market timing). Position 74% of the account, stop-loss 11%.
        checks: after selection n/a of 0 later periods pass (mean n/a); all history +34% vs +39% for holding the market; passes in 15 years
        good: passes spread over 15 different years of history
        warnings: only 0 later periods to check; over all history 34% (mean +2.6%) vs 39% (mean +5.0%) for just holding GOLD; most passes disappear with $2 fees on $100

3) LUCK BASELINE  (same system, same rules, on FAKE markets where the real returns were shuffled in blocks: no edge exists there)
   Hall of Fame top-10: average share of periods passed    real median 0.75 (runs 0.70..0.80) | fake markets median 0.70 (runs 0.59..0.82)
   Bots passing >= 60% of their periods (count)            real median 74 (runs 30..184) | fake markets median 34 (runs 16..210)
   All bot-periods that pass +6.5% (share)                 real median 0.06 (runs 0.05..0.08) | fake markets median 0.05 (runs 0.03..0.10)
   Frozen Ten portfolio: share of windows passing          real median 0.29 (runs 0.24..0.33) | fake markets median 0.21 (runs 0.00..0.62)
   Frozen Ten portfolio: mean 5-month return               real median +8.5% (runs +4.5%..+12.7%) | fake markets median +2.2% (runs -1.6%..+18.7%)
   Selection skill t-stat, holdout (above +3 = real)       real median +1.1 (runs +0.8..+1.9) | fake markets median +0.9 (runs -1.4..+3.9)

4) DOES NEWS HELP?  (same seeds, three settings)
   news + macro gates           Frozen Ten passes   29% of windows, mean +8.5% per 5m (+1.8% after $2 fees) | Hall-of-Fame top-10 pass rate 75% | all bot-periods passing 6.0% | selection t train +1.6, holdout +1.1
   macro gates only (no news)   Frozen Ten passes   29% of windows, mean +8.6% per 5m (+0.7% after $2 fees) | Hall-of-Fame top-10 pass rate 74% | all bot-periods passing 6.5% | selection t train +1.5, holdout +0.9
   no gates at all              Frozen Ten passes   29% of windows, mean +10.4% per 5m (+5.3% after $2 fees) | Hall-of-Fame top-10 pass rate 77% | all bot-periods passing 7.2% | selection t train +1.7, holdout +1.2
   Gate usage in the main variant: 55% of all bots ever born carry a gate; among Hall-of-Fame bots: 60% (top 30).

5) NEEDS YOUR ATTENTION
   CANDIDATES (kept passing after they were selected, beat just holding the market, spread over 4+ years, survive $2 fees): 1
     - [breakout|BTC] Buys BTC on a new 40-day high, sells on a new 60-day low (breakout). Position 84% of the account, stop-loss 6%.  | later periods +67% of 9, all history +57% vs market +54%
   WATCH (decent but not proven): 0
   WARNING: 10 of the Hall-of-Fame top 10 look like luck (their record does not hold outside the periods they were picked on).

6) REPEAT OFFENDERS  (family x market combos where ALL bots of that type beat just holding the market, period after period, across every run; 405 combos tested, need t > 3.7)
   pairs     GBPUSD       54 periods  all-bot mean -0.2% vs holding -0.4% -> excess +0.3% per 5m (t=+0.3)  passes 0% of the time vs 11% for holding  
   reversion GBPUSD       54 periods  all-bot mean -0.2% vs holding -0.4% -> excess +0.2% per 5m (t=+0.3)  passes 0% of the time vs 11% for holding  
   tsmom     GBPUSD       54 periods  all-bot mean -0.4% vs holding -0.4% -> excess +0.0% per 5m (t=+0.0)  passes 0% of the time vs 11% for holding  
   xsmom     GBPUSD       54 periods  all-bot mean -0.6% vs holding -0.4% -> excess -0.1% per 5m (t=-0.2)  passes 0% of the time vs 11% for holding  
   pairs     EURUSD       54 periods  all-bot mean -0.2% vs holding +0.0% -> excess -0.2% per 5m (t=-0.3)  passes 0% of the time vs 17% for holding  
   reversion EURUSD       54 periods  all-bot mean -0.2% vs holding +0.0% -> excess -0.3% per 5m (t=-0.3)  passes 0% of the time vs 17% for holding  
   trend     EURUSD       54 periods  all-bot mean -0.2% vs holding +0.0% -> excess -0.2% per 5m (t=-0.3)  passes 0% of the time vs 17% for holding  
   tsmom     EURUSD       54 periods  all-bot mean -0.3% vs holding +0.0% -> excess -0.3% per 5m (t=-0.3)  passes 0% of the time vs 17% for holding  
   reversion AUDUSD       48 periods  all-bot mean -0.2% vs holding +0.2% -> excess -0.4% per 5m (t=-0.4)  passes 0% of the time vs 19% for holding  
   regime    GBPUSD       54 periods  all-bot mean -0.7% vs holding -0.4% -> excess -0.2% per 5m (t=-0.4)  passes 0% of the time vs 11% for holding  
   Combos clearing the bar: 0 of 405.  (With 405 tries, a few at t>2.5 are expected by luck alone.)

7) WHICH 5-MONTH PERIODS PRODUCE PASSES  (share of ALL bots passing, per period, vs what markets did)
   from 2020-07-01: 23.3% of bots pass | S&P 500 +17.5%  Bitcoin +103.8%  average bot +8.5%
   from 2023-11-01: 21.2% of bots pass | S&P 500 +23.7%  Bitcoin +96.7%  average bot +7.5%
   from 2020-12-01: 19.9% of bots pass | S&P 500 +14.2%  Bitcoin +207.5%  average bot +14.1%
   from 2009-04-01: 19.2% of bots pass | S&P 500 +23.1%  Bitcoin n/a  average bot +3.1%
   from 2019-04-01: 17.8% of bots pass | S&P 500 +2.1%  Bitcoin +134.7%  average bot +5.8%
   from 2007-03-01: 17.3% of bots pass | S&P 500 +4.5%  Bitcoin n/a  average bot +3.0%
   from 2024-09-01: 16.8% of bots pass | S&P 500 +6.9%  Bitcoin +75.6%  average bot +4.6%
   from 2005-12-01: 16.6% of bots pass | S&P 500 +3.2%  Bitcoin n/a  average bot +2.6%
   Correlation between 'share of bots passing' and the S&P 500's return in that period: +0.54  (high = passes mostly ride the market)
   Most recent periods: 2024-04-01: 1.7% pass; 2024-09-01: 16.8% pass; 2025-02-01: 4.5% pass; 2025-07-01: 5.6% pass; 2025-12-01: 5.4% pass; 2026-05-01: 8.0% pass

Total time 137s