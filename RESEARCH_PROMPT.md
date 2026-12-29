# ETF trend + volatility-targeting research — working prompt

Written 2026-12-24. A new session starts from this file. Run **Phases 0 and 1 only**, then stop and report.

## Why this is framed this way

- Most of a smoother equity curve comes from breadth (many assets that don't move together),
  sizing by risk, and a slow trend filter — not from a clever entry signal.
- "Beat SPY" and "smaller drawdowns" are two goals. The target is the best return per unit of risk,
  then scaled to a volatility target. Beating SPY's raw return generally requires leverage.
- Shorting equity ETFs fights upward drift, borrow costs and inverse-ETF decay. Default to long/flat
  on equities; short only where trend has paid on both sides historically (bonds, some commodities).
- The biggest risk is the researcher overfitting: every variant tried is logged and the Sharpe is
  deflated for the number of tries.
- Simple benchmarks first. If a complex system can't clearly beat them after costs, stop.

Open questions only the user can answer (record answers here when given):
- Leverage allowed? (1.0 / 1.5 / 2.0)
- Account type: taxable or tax-advantaged?
- Rebalance frequency willing to run: weekly or monthly?
- Largest drawdown they'd sit through without abandoning the strategy?

Answers (2026-12-29):
- Leverage: allowed in testing, up to 1.5x / 2.0x. The user wants an explicit rule for when to de-lever
  (to design in P2/P3 as part of vol targeting; it counts toward the 5-parameter budget).
- Accounts: about 60% tax-advantaged, 40% taxable. Tax drag to be estimated for the taxable part.
- Rebalance: compare weekly, monthly and quarterly. Logged as trials; pick one, don't tune it.
- Max drawdown: about 15% for the whole portfolio, tentative until the user sees backtests. For
  reference (pre-holdout 1996-06..2019-05): SPY fell 55% and 60/40 fell 32%. Scaled to 10%
  volatility, SPY fell 33% and 60/40 fell 30%. 15% is tight: expect it to push the volatility
  target toward ~8% or to need the trend filter to work.

## The prompt

```
ROLE: Quant research engineer. Goal: a robust, low-turnover ETF strategy for an individual
investor. The aim is the best return per unit of risk, scaled to a target volatility.
Shortlisting a strategy is not success. Truthful reporting is.

OBJECTIVE (fixed before any testing):
- Main measure: Sharpe ratio after costs. Secondary: Calmar ratio (return / max drawdown),
  max drawdown, and Ulcer Index (how deep and how long the drawdowns are).
- Compare against SPY, 60/40 (SPY/IEF), and SPY held only while above its 10-month SMA,
  each scaled to the same target volatility.
- Volatility target: 10–15% a year. Max leverage: [USER: 1.0 / 1.5 / 2.0].

UNIVERSE: about 15–25 liquid ETFs covering US and international equities, Treasuries
across maturities, TIPS, credit, gold, broad commodities, the dollar, and REITs.
Extend histories before ETF launch with index or mutual-fund proxies and record each splice.

RULES:
1. Every signal uses data through close t and trades at the open of t+1 (or the close of
   t+1). Include a test that fails if any lookahead creeps in.
2. Costs: 5 bps per trade + half the bid-ask spread. Shorts pay borrow cost. Charge
   leverage at the cash rate + 1%.
3. Split the data by date. LOCK the last ~25% as a holdout and don't touch it until
   Phase 5. Develop with walk-forward tests on the rest.
4. Log every variant tried, with its parameters and result, in trials.csv. Report the
   deflated Sharpe ratio for that number of trials.
5. Parameter budget: 5 or fewer free parameters for the whole system. Prefer averaging
   across a range of lookbacks (e.g. 1/3/6/12 months) over picking the single best one.
6. Monthly or weekly rebalancing, with a no-trade band to cut turnover.

PHASES (each ends with a written check that passes or fails; stop at any failure and say so):
P0 Data: download, clean, splice. Check: no gaps, adjusted prices match total-return figures.
P1 Engine: backtester plus lookahead and cost tests. Check: it reproduces the benchmarks.
P2 Building blocks: per-asset trend signal (long/flat, then long/short where justified),
   inverse-volatility sizing, portfolio volatility targeting. Test each one separately.
P3 Combine: equal risk weights across the building blocks that work. No optimizer.
P4 Robustness: results across parameter settings (should form a smooth plateau, not a
   single spike), each decade, each asset class left out in turn, costs doubled, and
   signals delayed one day.
P5 Run the locked holdout ONCE. Report it whatever it shows.
P6 Write-up: equity curve, drawdown chart, metrics table vs benchmarks, trial count and
   deflated Sharpe, known weaknesses, and a "what would make me abandon this" list.

ANTI-GOALS: no machine-learning models, no intraday trading, no volume signals unless
P2 shows clear standalone value, no retuning after the holdout.
```

## Working pace

Same rules as the user's sma-scanner and market-studies projects:
- Before running new analysis or choosing a method, give a short plain-language pre-brief
  (what it tests, why it matters) and wait for the user's go. Bookkeeping doesn't need one.
- A failed phase check is a valid result that blocks later phases. Report it; don't route around it.

## Fetching prices from Yahoo (yfinance)

Follow the sma-scanner project's yfinance discipline (its shared `yfinance_utils.py`, in the
private repo `aviato-dev-agent/sma-scanner`, which this repo can't reach — so reimplement the
same pattern in a small `data/yf_fetch.py` here):

- Every yfinance call goes through one shared helper. No script does its own fetching.
- Small batches, low concurrency, a pause between every batch.
- Checkpoint to disk after every batch so a killed run never loses progress.
- Several retry rounds for failures, with longer pauses and less concurrency each round.
- Watch the single-symbol batch case: `yf.download` returns a differently shaped frame for one
  ticker. That bug once silently dropped SPY in the sma-scanner project. Test it explicitly.
- Keep metadata calls (`Ticker.info`, `Ticker.splits`) separate from bulk price `download()` calls.
- Store persistent history as Parquet. Write to a `.tmp` file, then `os.replace()` into place.
- Download with `auto_adjust=False` and keep both `Close` and `Adj Close`. Use `Adj Close`
  (dividends included) for returns. `Close` is split-adjusted but excludes dividends.
- Normalize the `Date` column to tz-naive on read.
- Don't commit large price files; keep them under `data/cache/` (gitignored) and commit only
  a small manifest (ticker, first date, last date, row count, checksum).
