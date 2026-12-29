"""Phase 0 step 2: clean, align to the NYSE calendar, splice proxies, write the panel.

Outputs (data/cache, gitignored):
  returns.parquet  daily total returns per ETF, spliced (rows = SPY trading days)
  source.parquet   which series supplied each ETF's return on each day
  rf.parquet       daily cash return from the 13-week T-bill yield (^IRX)
Committed:
  data/manifest.csv  per raw series: first/last date, rows, sha256 of the parquet
  data/splices.csv   per splice: ETF, proxy, dates used, pre-holdout overlap stats
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from data.universe import (UNIVERSE, INDEX_OVERRIDE, PRICE_ONLY, YIELD_SERIES, DATA_START,  # noqa: E402
                           HOLDOUT_START, CALENDAR_TICKER, ALL_TICKERS)
from data.yf_fetch import CACHE, RAW, read_prices, safe_name, atomic_write_parquet  # noqa: E402

MAX_FILL = 5  # trading days a price may be carried forward over a missing quote


def calendar() -> pd.DatetimeIndex:
    spy = read_prices(CALENDAR_TICKER)
    # end at the last day every ETF has a quote
    end = min(read_prices(t).index[-1] for t in UNIVERSE)
    return spy.loc[DATA_START:end].index


def series_returns(ticker: str, cal: pd.DatetimeIndex):
    """Daily total returns on the calendar, plus gap stats, from the series' first date."""
    p = read_prices(ticker)
    if ticker in YIELD_SERIES:
        y = p["Close"].reindex(cal).ffill(limit=MAX_FILL)
        days = pd.Series(cal, index=cal).diff().dt.days
        r = (y.shift() / 100.0) * days / 360.0
        level = y
    else:
        col = "Close" if ticker in PRICE_ONLY else "Adj Close"
        px = p[col]
        px = px[px > 0]
        level = px.reindex(cal)
        r = level.ffill(limit=MAX_FILL).pct_change(fill_method=None)
    first = p.index[0]
    live = cal[cal >= first]
    missing = level.reindex(live).isna()
    runs = (missing != missing.shift()).cumsum()[missing]
    longest = int(runs.value_counts().max()) if len(runs) else 0
    r = r[cal > first]
    return r, {"missing_days": int(missing.sum()), "longest_gap": longest,
               "unfilled_returns": int(r.loc[r.index > live[0]].isna().sum()) if len(live) else 0}


def overlap_stats(etf_r: pd.Series, prx_r: pd.Series) -> dict:
    both = pd.concat([etf_r, prx_r], axis=1, sort=True).loc[:pd.Timestamp(HOLDOUT_START) - pd.Timedelta(days=1)].dropna()
    m = (1 + both).resample("ME").prod() - 1
    m = m.iloc[1:-1]  # drop partial first/last months
    if len(m) < 12:
        return {"overlap_months": len(m)}
    a, b = m.iloc[:, 0], m.iloc[:, 1]
    return {
        "overlap_months": len(m),
        "monthly_corr": round(a.corr(b), 4),
        "ann_ret_etf": round((1 + a).prod() ** (12 / len(a)) - 1, 4),
        "ann_ret_proxy": round((1 + b).prod() ** (12 / len(b)) - 1, 4),
        "vol_ratio_proxy_etf": round(b.std() / a.std(), 3),
        "tracking_err_ann": round((a - b).std() * np.sqrt(12), 4),
    }


def main():
    cal = calendar()
    gaps, rets = {}, {}
    for t in ALL_TICKERS:
        rets[t], gaps[t] = series_returns(t, cal)

    out, src, splices = {}, {}, []
    for etf, (_, chain) in UNIVERSE.items():
        r = rets[etf].copy()
        s = pd.Series(np.where(r.notna(), etf, None), index=r.index, dtype=object)
        r = r.reindex(cal)
        s = s.reindex(cal)
        newer = etf
        for prx in chain:
            pr = rets[prx].reindex(cal)
            start = r.first_valid_index()
            fill = (cal < start) & pr.notna().values
            if fill.any():
                splices.append({"etf": etf, "proxy": prx, "spliced_onto": newer,
                                "proxy_used_from": cal[fill][0].date(),
                                "proxy_used_to": cal[fill][-1].date(),
                                **overlap_stats(rets[newer], rets[prx])})
            r[fill] = pr[fill]
            s[fill] = prx
            newer = prx
        if etf in INDEX_OVERRIDE:
            o = INDEX_OVERRIDE[etf]
            ir = rets[o["index"]].reindex(cal) - o["fee"] / 252
            use = (cal < pd.Timestamp(o["until"])) & ir.notna().values
            label = f'{o["index"]} minus {o["fee"]:.4%}/yr'
            splices.append({"etf": etf, "proxy": label, "spliced_onto": etf,
                            "proxy_used_from": cal[use][0].date(), "proxy_used_to": cal[use][-1].date(),
                            **overlap_stats(rets[etf].loc[o["until"]:], ir.loc[o["until"]:])})
            r[use] = ir[use]
            s[use] = label
        out[etf], src[etf] = r, s

    ret = pd.DataFrame(out)
    source = pd.DataFrame(src)
    rf = rets["^IRX"].reindex(cal).rename("rf")
    atomic_write_parquet(ret, CACHE / "returns.parquet")
    atomic_write_parquet(source.astype(str), CACHE / "source.parquet")
    atomic_write_parquet(rf.to_frame(), CACHE / "rf.parquet")

    man = []
    for t in ALL_TICKERS:
        f = RAW / f"{safe_name(t)}.parquet"
        d = read_prices(t)
        man.append({"ticker": t, "first_date": d.index[0].date(), "last_date": d.index[-1].date(),
                    "rows": len(d), **gaps[t],
                    "sha256": hashlib.sha256(f.read_bytes()).hexdigest()[:16]})
    man = pd.DataFrame(man)
    man["panel_use"] = ""
    for r in splices:
        name = r["proxy"].split(" minus ")[0]
        note = f'{r["etf"]} returns {r["proxy_used_from"]}..{r["proxy_used_to"]}'
        if name in INDEX_OVERRIDE.get(r["etf"], {}).get("index", ""):
            note += f' (index minus fee {INDEX_OVERRIDE[r["etf"]]["fee"]:.4%}/yr, replaces SPY closes)'
        man.loc[man.ticker == name, "panel_use"] = note
    man.to_csv(ROOT / "data" / "manifest.csv", index=False)
    pd.DataFrame(splices).to_csv(ROOT / "data" / "splices.csv", index=False)
    print(f"panel {ret.shape}, {cal[0].date()}..{cal[-1].date()}")
    print(ret.apply(lambda c: c.first_valid_index().date()).to_string())


if __name__ == "__main__":
    main()
