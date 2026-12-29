"""Independent reference calculations used to check the engine (Phase 1 check).

No day-by-day drift bookkeeping: between two execution days the portfolio's growth is
sum_j w_j * prod(1 + r_j) + cash * prod(1 + rf), with cash = 1 - sum_j w_j.
Valid with zero trading costs and zero leverage spread."""
import numpy as np
import pandas as pd


def month_end_signals(index):
    s = pd.Series(index, index=index)
    return pd.DatetimeIndex(s.groupby(index.to_period("M")).max().values)


def exec_days(index, signals, lag=1):
    pos = index.get_indexer(signals)
    pos = pos[pos + lag < len(index)] + lag
    return index[pos]


def periodic_nav(ret: pd.DataFrame, rf: pd.Series, targets: pd.DataFrame) -> pd.Series:
    """targets: rows indexed by execution day, columns = assets, values = weights set at
    that day's close. Returns daily NAV (1.0 before the first execution grows at rf)."""
    rf = rf.reindex(ret.index).fillna(0.0)
    nav = pd.Series(np.nan, index=ret.index)
    ex = list(targets.index)
    # before the first execution: all cash
    pre = ret.index <= ex[0]
    nav[pre] = (1 + rf[pre]).cumprod().values / (1 + rf.iloc[0])  # day 0 return is 0
    level = nav[ex[0]]
    bounds = ex + [ret.index[-1]]
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b <= a:
            continue
        seg = ret.loc[a:b].iloc[1:]
        w = targets.loc[a]
        growth = sum(w[c] * (1 + seg[c].fillna(0)).cumprod() for c in w.index if w[c] != 0)
        cash = 1 - w.sum()
        growth = (growth if not isinstance(growth, int) else 0) + cash * (1 + rf.loc[seg.index]).cumprod()
        nav.loc[seg.index] = level * growth.values
        level = nav.loc[b]
    return nav


def sma10_targets(ret, scale=1.0):
    level = (1 + ret["SPY"].fillna(0)).cumprod()
    me = level.groupby(level.index.to_period("M")).last()
    on = (me > me.rolling(10).mean()).astype(float) * scale
    on[me.rolling(10).count() < 10] = 0.0
    sig = month_end_signals(ret.index)
    on.index = sig
    ex = exec_days(ret.index, sig)
    on = on.iloc[: len(ex)]
    on.index = ex
    return on.to_frame("SPY")


def constant_targets(ret, weights: dict):
    ex = exec_days(ret.index, month_end_signals(ret.index))
    return pd.DataFrame([weights] * len(ex), index=ex)
