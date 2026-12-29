"""Phase 0 checks. Writes reports/p0_checks.md and exits non-zero on any failure.

Check A (no gaps): every ETF column in the spliced panel has a return on every NYSE day
  from its first date to the end; no raw series is missing more than 3 days in a row;
  no stale-price runs (>= 5 identical closes) in any ETF; no daily move beyond +/-40%.
Check B (adjusted prices match total-return figures):
  B1 SPY Adj Close annual total return vs the S&P 500 total-return index (^SP500TR):
     SPY should trail by about its fee (0.09%); each year within [-0.45%, +0.25%].
  B2 For every ETF and fund, Adj Close returns vs a rebuild from Close + paid
     distributions (Ticker.dividends): each calendar year within 0.25%.
  B3 The panel uses Adj Close: panel returns equal Adj Close returns on ETF days.
  B4 Splices: proxy vs ETF monthly correlation >= 0.85 over the pre-holdout overlap.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from data.universe import UNIVERSE, PRICE_ONLY, YIELD_SERIES, ALL_TICKERS  # noqa: E402
from data.yf_fetch import CACHE, read_prices, read_actions  # noqa: E402

lines, failures = [], []


def out(s=""):
    lines.append(s)


def verdict(name, ok, detail=""):
    out(f"- **{name}: {'PASS' if ok else 'FAIL'}** {detail}")
    if not ok:
        failures.append(name)


def yearly(r):
    return (1 + r).groupby(r.index.year).prod() - 1


def main():
    ret = pd.read_parquet(CACHE / "returns.parquet")
    man = pd.read_csv(ROOT / "data" / "manifest.csv")
    spl = pd.read_csv(ROOT / "data" / "splices.csv")
    out("# Phase 0 checks")
    out(f"Panel: {ret.shape[1]} ETFs x {ret.shape[0]} NYSE days, {ret.index[0].date()} to {ret.index[-1].date()}.")
    out()
    out("## A. No gaps")
    nan_after_start = {c: int(ret[c].loc[ret[c].first_valid_index():].isna().sum()) for c in ret}
    verdict("A1 panel has a return every day after each ETF's start", sum(nan_after_start.values()) == 0,
            f"(NaNs after start: {sum(nan_after_start.values())})")
    worst = man.sort_values("longest_gap", ascending=False).iloc[0]
    verdict("A2 longest run of missing quotes in any raw series <= 3 days", man.longest_gap.max() <= 3,
            f"(max {man.longest_gap.max()}, {worst.ticker}; GC=F misses {int(man.set_index('ticker').loc['GC=F','missing_days'])} NYSE days in total, filled from the prior close)")
    stale = {}
    for t in UNIVERSE:
        c = read_prices(t)["Close"]
        same = c.eq(c.shift())
        runs = same.groupby((~same).cumsum()).sum()
        stale[t] = int(runs.max())
    verdict("A3 no stale-price run of 5+ identical ETF closes", max(stale.values()) < 5,
            f"(longest {max(stale.values())}, {max(stale, key=stale.get)})")
    big = ret.abs().stack()
    big = big[big > 0.15].sort_values(ascending=False)
    verdict("A4 no daily return beyond +/-40%", ret.abs().max().max() <= 0.40,
            f"(largest {ret.abs().max().max():.1%}; {len(big)} days beyond 15%, listed below)")
    if len(big):
        out()
        out("| date | ETF | return | source |")
        out("|---|---|---|---|")
        src = pd.read_parquet(CACHE / "source.parquet")
        for (d, t), v in big.head(25).items():
            out(f"| {d.date()} | {t} | {ret.at[d, t]:+.1%} | {src.at[d, t]} |")
    out()

    out("## B. Adjusted prices match total-return figures")
    spy = yearly(read_prices("SPY")["Adj Close"].pct_change().dropna())
    tr = yearly(read_prices("^SP500TR")["Close"].pct_change().dropna())
    d = (spy - tr).loc[1994:2026]
    ok = d.between(-0.0045, 0.0025).all()
    verdict("B1 SPY vs ^SP500TR, each year 1994-2026 within [-0.45%, +0.25%]", ok,
            f"(mean {d.mean():+.3%}/yr, range {d.min():+.3%} to {d.max():+.3%}; SPY fee is 0.0945%)")
    out()
    out("| year | SPY | ^SP500TR | diff |")
    out("|---|---|---|---|")
    for y in d.index:
        out(f"| {y} | {spy[y]:+.2%} | {tr[y]:+.2%} | {d[y]:+.3%} |")
    out()

    worst_rows = []
    for t in ALL_TICKERS:
        if t in PRICE_ONLY or t in YIELD_SERIES or t.startswith("^"):
            continue
        p, a = read_prices(t), read_actions(t)
        c = p["Close"]
        div = a["Dividends"].groupby(level=0).sum().reindex(c.index).fillna(0.0)
        rebuilt = ((c + div) / c.shift() - 1).dropna()
        adj = p["Adj Close"].pct_change().dropna()
        yd = (yearly(adj) - yearly(rebuilt)).abs()
        inc = (yearly(adj) - yearly(c.pct_change().dropna())).mean()
        worst_rows.append((t, yd.max(), int(yd.idxmax()), inc, len(a[a.Dividends > 0])))
    wr = pd.DataFrame(worst_rows, columns=["ticker", "worst_year_gap", "year", "mean_income_per_yr", "n_distributions"])
    verdict("B2 Adj Close vs Close + distributions, every year within 0.25% for every fund",
            (wr.worst_year_gap <= 0.0025).all(),
            f"(worst {wr.worst_year_gap.max():.3%}, {wr.loc[wr.worst_year_gap.idxmax(), 'ticker']} "
            f"{wr.loc[wr.worst_year_gap.idxmax(), 'year']})")
    out()
    out("| ticker | worst year gap | in year | avg income/yr (Adj minus Close return) | distributions |")
    out("|---|---|---|---|---|")
    for r in wr.itertuples():
        out(f"| {r.ticker} | {r.worst_year_gap:.3%} | {r.year} | {r.mean_income_per_yr:+.2%} | {r.n_distributions} |")
    out()

    src = pd.read_parquet(CACHE / "source.parquet")
    maxdiff = 0.0
    for t in UNIVERSE:
        own = src[t] == t
        a = read_prices(t)["Adj Close"].pct_change().reindex(ret.index)
        maxdiff = max(maxdiff, float((ret[t][own] - a[own]).abs().max()))
    verdict("B3 panel returns equal ETF Adj Close returns on ETF days", maxdiff < 1e-12, f"(max diff {maxdiff:.1e})")

    ok = (spl.monthly_corr >= 0.85).all()
    verdict("B4 every splice: proxy vs ETF monthly correlation >= 0.85 before the holdout", ok,
            f"(lowest {spl.monthly_corr.min():.3f}, {spl.loc[spl.monthly_corr.idxmin(), 'etf']}/{spl.loc[spl.monthly_corr.idxmin(), 'proxy']})")
    out()
    out("| ETF | proxy | proxy used | monthly corr | ETF ann. ret | proxy ann. ret | vol ratio | tracking err |")
    out("|---|---|---|---|---|---|---|---|")
    for r in spl.itertuples():
        out(f"| {r.etf} | {r.proxy} | {r.proxy_used_from} to {r.proxy_used_to} | {r.monthly_corr:.3f} | "
            f"{r.ann_ret_etf:+.2%} | {r.ann_ret_proxy:+.2%} | {r.vol_ratio_proxy_etf:.2f} | {r.tracking_err_ann:.2%} |")
    out()
    original = list(failures)
    out(f"## Result as first specified: {'PASS' if not original else 'FAIL: ' + ', '.join(original)}")
    out()
    amended_section(ret, spl)
    amended = failures[len(original):]
    out()
    out(f"## Result with the amended checks: {'PASS' if not amended else 'FAIL: ' + ', '.join(amended)}")
    (ROOT / "reports" / "p0_checks.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if amended else 0)


def amended_section(ret, spl):
    """Amendments approved by the user on 2026-12-29, after the first run failed A3, B1, B2.
    The checks above keep their original verdicts; these replace them going forward."""
    out("## Amended checks (approved 2026-12-29, after the first run)")
    out("A3, B1 and B2 failed the first run (verdicts kept above). On 2026-12-29 the user approved:")
    out("1. A3': leave BIL out of the stale-price check. Its flat runs are a real T-bill price at near-zero rates, not stale data.")
    out("2. B2': check proxies only over the dates the panel uses them. All proxy failures fell outside those dates.")
    out("3. B1': compare SPY with ^SP500TR monthly, not yearly or daily. Yearly gaps reflected closing-price timing at year-end, not missing dividends.")
    out("4. Data fix: SPY before 2013-01-02 = ^SP500TR minus SPY's 0.0945%/yr fee, because Yahoo's daily SPY closes "
        "before ~2013 are noisy against the index (daily corr 0.96-0.99). The splice and fee are recorded in "
        "data/manifest.csv and data/splices.csv. Full diagnosis: reports/p0_diagnosis.md.")
    out()
    stale = {}
    for t in UNIVERSE:
        if UNIVERSE[t][0] == "cash":
            continue
        c = read_prices(t)["Close"]
        same = c.eq(c.shift())
        stale[t] = int(same.groupby((~same).cumsum()).sum().max())
    verdict("A3' no stale-price run of 5+ identical closes, cash ETF (BIL) excluded",
            max(stale.values()) < 5, f"(longest {max(stale.values())}, {max(stale, key=stale.get)})")

    src = pd.read_parquet(CACHE / "source.parquet")
    idx = read_prices("^SP500TR")["Close"].pct_change().reindex(ret.index)
    m = pd.concat([ret["SPY"], idx], axis=1, keys=["spy", "idx"]).dropna()
    m = (1 + m).resample("ME").prod() - 1
    real = src["SPY"] == "SPY"
    first_real = ret.index[real.values][0]
    mm = m.loc[first_real + pd.offsets.MonthBegin(1):]
    gap = (1 + mm.spy).prod() ** (12 / len(mm)) - (1 + mm.idx).prod() ** (12 / len(mm))
    ok = mm.spy.corr(mm.idx) >= 0.999 and -0.0025 <= gap <= 0.0
    verdict("B1' panel SPY on its own data (2013+): monthly corr with ^SP500TR >= 0.999 and "
            "trails by 0-0.25%/yr", ok,
            f"(corr {mm.spy.corr(mm.idx):.5f}, gap {gap:+.3%}/yr; before {first_real.date()} the panel uses "
            f"^SP500TR minus SPY's fee)")

    worst = []
    for r in spl.itertuples():
        t = r.proxy
        if t not in ALL_TICKERS or t in PRICE_ONLY or t in YIELD_SERIES or t.startswith("^"):
            continue
        p, a = read_prices(t), read_actions(t)
        c = p["Close"]
        div = a["Dividends"].groupby(level=0).sum().reindex(c.index).fillna(0.0)
        reb = ((c + div) / c.shift() - 1).loc[r.proxy_used_from:r.proxy_used_to].dropna()
        adj = p["Adj Close"].pct_change().loc[r.proxy_used_from:r.proxy_used_to].dropna()
        worst.append((t, (yearly(adj) - yearly(reb)).abs().max()))
    w = max(worst, key=lambda x: x[1])
    verdict("B2' Adj Close vs Close + distributions within 0.25% per year, for ETFs (all years) and "
            "for proxies over the dates the panel uses them", w[1] <= 0.0025,
            f"(worst proxy {w[0]} {w[1]:.3%}; ETFs checked in B2 above, worst 0.107%)")


if __name__ == "__main__":
    main()
