## Diagnosis of the three failures (written after the run; verdicts above stand)

The checks were fixed before the run. They are reported as they came out. What follows
explains each failure; it doesn't change any verdict.

**A3 BIL, 18 identical closes in a row (2011-07-22 to 2011-08-17, price 91.72; 61 runs of 5+).**
This isn't stale data. BIL holds 1-3 month T-bills, and its price doesn't move at
two-decimal precision while bill yields are near zero (2009-2015). No other ETF has a run of 5+.
The check was badly specified for a cash ETF.

**B1 SPY vs ^SP500TR yearly gap, up to -0.92% (1994), -0.65% (1999), +0.52% (2002).**
Over long windows SPY trails the index by about its fee, as it should: -0.11%/yr over
1996-2026, -0.12%/yr over 2016-2020 and -0.10%/yr over 2021-2026. Big single-year gaps
come in up/down pairs around year-end (1994/1995, 2002/2003), which points to closing-price
timing, not missing dividends. Underneath that is something real: **SPY's daily closes on Yahoo
before about 2012 are noisy against the index.** Daily correlation is 0.960 in 1996-2000,
0.977 in 2001-05, 0.989 in 2006-12 and 0.998 since 2013. There are 36 days with a gap over 1%,
mostly 1997-2001 and Sep-Nov 2008. Most come in pairs that cancel the next day
(e.g. 2000-01-06 -1.6%, 2000-01-07 +3.1%). The likely causes are SPY's old 4:15 pm AMEX close and
bad prints, but without an outside source I can't tell which side is wrong on a given day.
Monthly correlation is 0.996 (1996-2001), 0.999 (2002-12) and 0.9998 (2013+); the largest
single-month gap is 1.23%. Effect: small for monthly signals, but it inflates daily
volatility estimates and adds noise to any close-of-t+1 fill before about 2012. The same is
probably true of the other early ETFs (EWJ from 1996, the 2000s launches).

**B2 Adj Close vs Close + distributions, worst NAESX 2000 (0.54%), VUSTX 1992 (0.52%),
PCRIX 2008 (0.36%), VWEHX 1982 (0.34%).** All four fall outside the dates on which those proxies
feed the panel. Over the dates each proxy is actually used, the worst year is FNMIX at 0.244%
and every other proxy is at or below 0.118%. The gaps come from Yahoo's multiplicative
adjustment rounding around large year-end capital-gain distributions. All 18 ETFs are within
0.107%.

**Other things to know (not failures):**
- VDMIX is no longer on Yahoo (that share class was closed). VTMGX, the Admiral shares of the
  same fund, replaces it for 1999-08 to 2001-08.
- Some proxies are less volatile than their ETFs (vol ratio over the pre-holdout overlap):
  IEF/VFITX 0.71, LQD/VFICX 0.66, HYG/VWEHX 0.77. Their pre-launch history understates
  risk; volatility-based sizing will partly correct for this.
- TIP starts 2000-06, GLD 2000-08 and DBC 2002-07, so the panel is 15 assets before then.

## What was done (2026-12-29, approved by the user)
- SPY before 2013-01-02 now comes from ^SP500TR minus SPY's 0.0945%/yr fee, not from SPY's
  noisy early closes (data/universe.py INDEX_OVERRIDE). From 2013 on, the panel uses SPY's own data.
- Amended checks A3', B1', B2' were added to data/checks_p0.py. The original checks and their
  FAIL verdicts stay in the report. All amended checks pass.
- Not fixed: other early ETFs (EWJ from 1996, plus the 2000s launches) may have the same daily
  noise, and they have no clean index on Yahoo to check against.
