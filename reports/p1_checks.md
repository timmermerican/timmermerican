# Phase 1 checks
- **C1 unit tests (lookahead, timing, costs, financing, holdout lock, benchmark reproduction): PASS** (28 passed, 1 skipped in 6.61s)
Development data only: 1996-06-03 to 2019-05-31 (holdout locked).
- **C2 engine NAV matches the independent reference for all 3 benchmarks x 3 scalings (zero costs): PASS** (largest relative gap 1.0e-13)
- **C3 unscaled SPY CAGR from the engine equals SPY's own compounded return: PASS** (7.8970% vs 7.8970%)
- **C4 scaled benchmarks land within 0.5 pts of their volatility target after costs: PASS** 

## Benchmarks, 1997-04-02 to 2019-05-31, monthly rebalance, full costs
Costs: 5 bps commission + half spread, cash rate + 1% on borrowed money. Scaling is one constant multiplier per benchmark, set from its own realised volatility over this period.

| benchmark | scaling | leverage | CAGR | vol | Sharpe | max DD | Calmar | Ulcer | turnover/yr | drag from trading + borrowing /yr |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | 1x | 1.00 | 7.90% | 19.1% | 0.39 | -55.3% | 0.14 | 17.1 | 0.00 | 0.000% |
| SPY | 10% | 0.53 | 5.43% | 9.9% | 0.38 | -32.6% | 0.17 | 8.0 | 0.11 | 0.006% |
| SPY | 15% | 0.79 | 6.86% | 14.9% | 0.38 | -46.1% | 0.15 | 13.0 | 0.07 | 0.004% |
| 60/40 | 1x | 1.00 | 7.50% | 10.6% | 0.54 | -32.3% | 0.23 | 6.9 | 0.24 | 0.014% |
| 60/40 | 10% | 0.94 | 7.19% | 10.0% | 0.54 | -30.5% | 0.24 | 6.4 | 0.23 | 0.013% |
| 60/40 | 15% | 1.41 | 9.09% | 15.1% | 0.52 | -43.9% | 0.21 | 10.6 | 0.33 | 0.465% |
| SPY>10mo SMA | 1x | 1.00 | 8.43% | 12.9% | 0.54 | -21.1% | 0.40 | 6.6 | 1.17 | 0.066% |
| SPY>10mo SMA | 10% | 0.78 | 7.08% | 10.0% | 0.53 | -16.7% | 0.42 | 5.1 | 0.95 | 0.053% |
| SPY>10mo SMA | 15% | 1.17 | 9.26% | 15.0% | 0.53 | -24.3% | 0.38 | 7.9 | 1.42 | 0.215% |

## Result: PASS
