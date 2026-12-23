# Agent variant tests (2026-12-23 02:37 UTC)

Paper research only. Real costs (ASX $3 a trade + spread, crypto 0.1% + spread). Yahoo hourly history, filters fixed in advance. 'Just holding' has no costs.

## asx_bluechip_steady

| Version | Return | Worst drop | Older half | Newer half | Trades | Buys blocked | Costs paid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline (emptied: CBA.AX, BHP.AX) | -92.4% | 92.4% | -92.4% | +0.0% | 30 | 0 | 90.0 |
| old_costs | -9.9% | 14.3% | -6.7% | -3.4% | 406 | 0 | 12.43 |
| trend (emptied: CBA.AX, BHP.AX) | -97.4% | 97.4% | -48.0% | -95.0% | 32 | 63 | 96.0 |
| kronos (emptied: CBA.AX, BHP.AX) | -92.6% | 92.6% | -92.6% | +0.0% | 30 | 11 | 90.0 |
| just_holding | +31.8% | 14.2% | +20.3% | +9.6% |  |  |  |

## asx_smallcap_growth

| Version | Return | Worst drop | Older half | Newer half | Trades | Buys blocked | Costs paid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline (emptied: PLS.AX, LTR.AX) | -93.0% | 93.0% | -93.0% | +0.0% | 32 | 0 | 96.0 |
| old_costs | -38.8% | 43.9% | -25.6% | -17.8% | 730 | 0 | 14.98 |
| kronos (emptied: PLS.AX, LTR.AX) | -95.8% | 95.8% | -95.8% | +0.0% | 32 | 117 | 96.0 |
| just_holding | -33.9% | 72.6% | -29.3% | -6.6% |  |  |  |

## crypto_store_of_value

| Version | Return | Worst drop | Older half | Newer half | Trades | Buys blocked | Costs paid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | -51.2% | 51.8% | -31.5% | -28.8% | 1339 | 0 | 32.8 |
| regime | -25.5% | 25.6% | -17.7% | -9.4% | 400 | 470 | 11.51 |
| kronos | -32.4% | 35.3% | -19.9% | -15.6% | 763 | 288 | 20.84 |
| just_holding | -7.9% | 39.3% | +29.9% | -29.1% |  |  |  |

Kronos-mini on CPU: loaded in 2s; 706 forecasts, 0.2s each

## News coverage (Scrapling, ASX announcements, last 30 days)

- {'code': 'WES', 'yfinance_headlines': 10, 'asx_announcements_30d': 5, 'asx_price_sensitive_30d': 0, 'asx_latest': [('2026-12-14', 'Wesfarmers cyber security update'), ('2026-12-10', 'Wesfarmers cyber security update'), ('2026-12-08', '2026 Tax Contribution Report')], 'http_status': 200}
- {'code': 'CBA', 'yfinance_headlines': 10, 'asx_announcements_30d': 5, 'asx_price_sensitive_30d': 0, 'asx_latest': [('2026-12-16', 'Dividend/Distribution - CBAPM'), ('2026-12-16', 'Dividend/Distribution - CBAPL'), ('2026-12-16', 'Dividend/Distribution - CBAPK')], 'http_status': 200}
- {'code': 'BHP', 'yfinance_headlines': 10, 'asx_announcements_30d': 1, 'asx_price_sensitive_30d': 0, 'asx_latest': [('2026-12-03', 'BHP approves Vicuna Stage 1 copper project and investment')], 'http_status': 200}
- {'code': 'PLS', 'yfinance_headlines': 10, 'asx_announcements_30d': 5, 'asx_price_sensitive_30d': 0, 'asx_latest': [('2026-12-21', 'Becoming a substantial holder from MS'), ('2026-12-17', 'Ceasing to be a substantial holder from MS'), ('2026-12-17', 'Change in substantial holding from MUFG')], 'http_status': 200}
- {'code': 'LTR', 'yfinance_headlines': 10, 'asx_announcements_30d': 5, 'asx_price_sensitive_30d': 1, 'asx_latest': [('2026-12-11', 'Ceasing to be a substantial holder'), ('2026-12-10', 'Change in substantial holding'), ('2026-12-04', 'S&P DJI Announces December 2026 Quarterly Rebalance')], 'http_status': 200}
