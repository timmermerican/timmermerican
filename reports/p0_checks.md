# Phase 0 checks
Panel: 18 ETFs x 7692 NYSE days, 1996-06-03 to 2026-12-28.

## A. No gaps
- **A1 panel has a return every day after each ETF's start: PASS** (NaNs after start: 0)
- **A2 longest run of missing quotes in any raw series <= 3 days: PASS** (max 1, VUSTX; GC=F misses 19 NYSE days in total, filled from the prior close)
- **A3 no stale-price run of 5+ identical ETF closes: FAIL** (longest 18, BIL)
- **A4 no daily return beyond +/-40%: PASS** (largest 22.8%; 10 days beyond 15%, listed below)

| date | ETF | return | source |
|---|---|---|---|
| 2008-10-13 | EEM | +22.8% | EEM |
| 2008-10-28 | EEM | +20.9% | EEM |
| 2008-12-01 | VNQ | -19.5% | VNQ |
| 2020-03-16 | VNQ | -17.7% | VNQ |
| 2008-11-24 | VNQ | +17.0% | VNQ |
| 2009-03-23 | VNQ | +16.2% | VNQ |
| 2008-10-15 | EEM | -16.2% | EEM |
| 2008-10-13 | EFA | +15.9% | EFA |
| 2008-10-13 | EWJ | +15.8% | EWJ |
| 2008-10-28 | VNQ | +15.6% | VNQ |

## B. Adjusted prices match total-return figures
- **B1 SPY vs ^SP500TR, each year 1994-2026 within [-0.45%, +0.25%]: FAIL** (mean -0.126%/yr, range -0.924% to +0.516%; SPY fee is 0.0945%)

| year | SPY | ^SP500TR | diff |
|---|---|---|---|
| 1994 | +0.40% | +1.32% | -0.924% |
| 1995 | +38.05% | +37.58% | +0.473% |
| 1996 | +22.50% | +22.96% | -0.464% |
| 1997 | +33.48% | +33.36% | +0.112% |
| 1998 | +28.69% | +28.58% | +0.113% |
| 1999 | +20.39% | +21.04% | -0.652% |
| 2000 | -9.74% | -9.10% | -0.637% |
| 2001 | -11.76% | -11.89% | +0.127% |
| 2002 | -21.58% | -22.10% | +0.516% |
| 2003 | +28.18% | +28.68% | -0.503% |
| 2004 | +10.70% | +10.88% | -0.184% |
| 2005 | +4.83% | +4.91% | -0.084% |
| 2006 | +15.85% | +15.79% | +0.051% |
| 2007 | +5.15% | +5.49% | -0.347% |
| 2008 | -36.80% | -37.00% | +0.203% |
| 2009 | +26.35% | +26.46% | -0.112% |
| 2010 | +15.06% | +15.06% | -0.007% |
| 2011 | +1.89% | +2.11% | -0.217% |
| 2012 | +15.99% | +16.00% | -0.013% |
| 2013 | +32.31% | +32.39% | -0.081% |
| 2014 | +13.46% | +13.69% | -0.225% |
| 2015 | +1.23% | +1.38% | -0.150% |
| 2016 | +12.00% | +11.96% | +0.038% |
| 2017 | +21.71% | +21.83% | -0.126% |
| 2018 | -4.57% | -4.38% | -0.185% |
| 2019 | +31.22% | +31.49% | -0.263% |
| 2020 | +18.33% | +18.40% | -0.067% |
| 2021 | +28.73% | +28.71% | +0.023% |
| 2022 | -18.18% | -18.11% | -0.064% |
| 2023 | +26.18% | +26.29% | -0.112% |
| 2024 | +24.89% | +25.02% | -0.133% |
| 2025 | +17.72% | +17.88% | -0.161% |
| 2026 | +9.51% | +9.63% | -0.120% |

- **B2 Adj Close vs Close + distributions, every year within 0.25% for every fund: FAIL** (worst 0.540%, NAESX 2000)

| ticker | worst year gap | in year | avg income/yr (Adj minus Close return) | distributions |
|---|---|---|---|---|
| SPY | 0.042% | 2020 | +1.97% | 137 |
| IWM | 0.024% | 2009 | +1.39% | 108 |
| EFA | 0.059% | 2012 | +2.77% | 48 |
| EEM | 0.048% | 2012 | +2.04% | 48 |
| EWJ | 0.107% | 2000 | +1.48% | 51 |
| VGK | 0.066% | 2008 | +3.60% | 65 |
| SHY | 0.003% | 2008 | +1.94% | 293 |
| IEF | 0.015% | 2003 | +2.97% | 294 |
| TLT | 0.042% | 2011 | +3.49% | 292 |
| TIP | 0.020% | 2011 | +3.09% | 204 |
| LQD | 0.028% | 2003 | +4.27% | 293 |
| HYG | 0.055% | 2009 | +6.28% | 236 |
| EMB | 0.018% | 2022 | +4.75% | 229 |
| GLD | 0.000% | 2004 | +0.00% | 0 |
| DBC | 0.045% | 2006 | +1.12% | 9 |
| UUP | 0.018% | 2024 | +1.00% | 9 |
| VNQ | 0.070% | 2020 | +4.39% | 89 |
| BIL | 0.002% | 2024 | +1.42% | 131 |
| FNMIX | 0.244% | 2000 | +7.82% | 441 |
| NAESX | 0.540% | 2000 | +2.52% | 93 |
| PCRIX | 0.356% | 2008 | +9.40% | 93 |
| VEIEX | 0.051% | 2011 | +2.57% | 150 |
| VEURX | 0.137% | 2011 | +3.07% | 86 |
| VFICX | 0.061% | 1995 | +5.27% | 412 |
| VFISX | 0.040% | 1995 | +3.43% | 432 |
| VFITX | 0.055% | 1995 | +4.54% | 437 |
| VGSIX | 0.226% | 2009 | +5.01% | 123 |
| VGTSX | 0.078% | 2011 | +2.71% | 79 |
| VIPSX | 0.035% | 2004 | +3.41% | 89 |
| VTMGX | 0.095% | 2011 | +2.74% | 80 |
| VUSTX | 0.522% | 1992 | +6.38% | 505 |
| VWEHX | 0.335% | 1982 | +9.00% | 561 |

- **B3 panel returns equal ETF Adj Close returns on ETF days: PASS** (max diff 0.0e+00)
- **B4 every splice: proxy vs ETF monthly correlation >= 0.85 before the holdout: PASS** (lowest 0.854, BIL/^IRX)

| ETF | proxy | proxy used | monthly corr | ETF ann. ret | proxy ann. ret | vol ratio | tracking err |
|---|---|---|---|---|---|---|---|
| SPY | ^SP500TR minus 0.0945%/yr | 1996-06-04 to 2012-12-31 | 1.000 | +13.63% | +13.65% | 1.00 | 0.26% |
| IWM | NAESX | 1996-06-04 to 2000-05-26 | 0.991 | +7.97% | +8.89% | 0.98 | 2.64% |
| EFA | VTMGX | 1999-08-18 to 2001-08-27 | 0.996 | +5.33% | +5.60% | 0.99 | 1.51% |
| EFA | VGTSX | 1996-06-04 to 1999-08-17 | 0.993 | +4.04% | +4.37% | 1.02 | 2.09% |
| EEM | VEIEX | 1996-06-04 to 2003-04-14 | 0.981 | +10.51% | +10.70% | 0.97 | 4.31% |
| VGK | VEURX | 1996-06-04 to 2005-03-10 | 0.998 | +4.75% | +4.65% | 0.99 | 1.22% |
| SHY | VFISX | 1996-06-04 to 2002-07-30 | 0.951 | +1.98% | +2.27% | 1.22 | 0.54% |
| IEF | VFITX | 1996-06-04 to 2002-07-30 | 0.981 | +4.76% | +3.96% | 0.71 | 2.14% |
| TLT | VUSTX | 1996-06-04 to 2002-07-30 | 0.989 | +6.25% | +5.99% | 0.85 | 2.60% |
| TIP | VIPSX | 2000-06-30 to 2003-12-05 | 0.991 | +3.82% | +3.63% | 0.99 | 0.76% |
| LQD | VFICX | 1996-06-04 to 2002-07-30 | 0.871 | +5.60% | +5.06% | 0.66 | 3.87% |
| HYG | VWEHX | 1996-06-04 to 2007-04-11 | 0.881 | +5.26% | +6.03% | 0.77 | 5.50% |
| EMB | FNMIX | 1996-06-04 to 2007-12-19 | 0.875 | +5.78% | +6.66% | 0.89 | 5.61% |
| GLD | GC=F | 2000-08-31 to 2004-11-18 | 0.996 | +7.09% | +7.52% | 1.01 | 1.64% |
| DBC | PCRIX | 2002-07-02 to 2006-02-06 | 0.911 | -2.20% | -2.63% | 1.04 | 8.14% |
| UUP | DX-Y.NYB | 1996-06-04 to 2007-03-01 | 0.990 | +0.67% | +1.35% | 0.99 | 1.15% |
| VNQ | VGSIX | 1996-06-04 to 2004-09-29 | 0.999 | +8.65% | +8.59% | 1.00 | 0.80% |
| BIL | ^IRX | 1996-06-04 to 2007-05-30 | 0.854 | +0.60% | +0.69% | 0.79 | 0.20% |

## Result as first specified: FAIL: A3 no stale-price run of 5+ identical ETF closes, B1 SPY vs ^SP500TR, each year 1994-2026 within [-0.45%, +0.25%], B2 Adj Close vs Close + distributions, every year within 0.25% for every fund

## Amended checks (approved 2026-12-29, after the first run)
A3, B1 and B2 failed the first run (verdicts kept above). On 2026-12-29 the user approved:
1. A3': leave BIL out of the stale-price check. Its flat runs are a real T-bill price at near-zero rates, not stale data.
2. B2': check proxies only over the dates the panel uses them. All proxy failures fell outside those dates.
3. B1': compare SPY with ^SP500TR monthly, not yearly or daily. Yearly gaps reflected closing-price timing at year-end, not missing dividends.
4. Data fix: SPY before 2013-01-02 = ^SP500TR minus SPY's 0.0945%/yr fee, because Yahoo's daily SPY closes before ~2013 are noisy against the index (daily corr 0.96-0.99). The splice and fee are recorded in data/manifest.csv and data/splices.csv. Full diagnosis: reports/p0_diagnosis.md.

- **A3' no stale-price run of 5+ identical closes, cash ETF (BIL) excluded: PASS** (longest 4, SHY)
- **B1' panel SPY on its own data (2013+): monthly corr with ^SP500TR >= 0.999 and trails by 0-0.25%/yr: PASS** (corr 0.99980, gap -0.112%/yr; before 2013-01-02 the panel uses ^SP500TR minus SPY's fee)
- **B2' Adj Close vs Close + distributions within 0.25% per year, for ETFs (all years) and for proxies over the dates the panel uses them: PASS** (worst proxy FNMIX 0.244%; ETFs checked in B2 above, worst 0.107%)

## Result with the amended checks: PASS
