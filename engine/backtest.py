"""Daily backtester with a built-in one-day execution lag.

Timing (rule 1 of the research prompt):
- On each signal date t the weight function gets only data through the close of t
  (returns.loc[:t], rf.loc[:t]); it cannot see later rows.
- The trade executes at the close of t+1, so the new weights first earn day t+2's return.

Costs (rule 2):
- Each trade pays commission (5 bps of traded notional) + half the bid-ask spread (per ETF).
- Long exposure above 100% is borrowed at the cash rate + 1%/yr; uninvested cash earns the
  cash rate. Short positions pay a borrow fee, and their proceeds earn nothing
  (retail-style, conservative).
- Optional no-trade band: an asset is traded only if its weight is off target by more than band.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

# Half bid-ask spread in bps, typical recent quotes for these ETFs (an assumption; spreads
# were wider in the 1990s-2000s, which the P4 doubled-costs test covers).
HALF_SPREAD_BPS = {
    "SPY": 0.2, "IWM": 0.3, "EFA": 0.5, "EEM": 0.5, "EWJ": 0.8, "VGK": 0.8,
    "SHY": 0.6, "IEF": 0.5, "TLT": 0.4, "TIP": 0.5, "LQD": 0.5, "HYG": 0.6, "EMB": 0.6,
    "GLD": 0.3, "DBC": 2.5, "UUP": 2.0, "VNQ": 0.6, "BIL": 0.6,
}


@dataclass
class Costs:
    commission_bps: float = 5.0
    half_spread_bps: dict = field(default_factory=lambda: dict(HALF_SPREAD_BPS))
    spread_mult: float = 1.0          # P4: set to 2 with commission 10 to double costs
    leverage_spread: float = 0.01     # paid over the cash rate on borrowed money, per year
    short_borrow: float = 0.005       # per year on short notional
    default_half_spread_bps: float = 1.0

    def per_unit(self, cols) -> np.ndarray:
        hs = np.array([self.half_spread_bps.get(c, self.default_half_spread_bps) for c in cols])
        return (self.commission_bps + self.spread_mult * hs) / 1e4


ZERO_COSTS = Costs(commission_bps=0.0, half_spread_bps={}, default_half_spread_bps=0.0,
                   leverage_spread=0.0, short_borrow=0.0)


def signal_dates(index: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
    """Last trading day of each week ('W'), month ('M') or quarter ('Q')."""
    s = pd.Series(index, index=index)
    key = {"W": index.to_period("W-FRI"), "M": index.to_period("M"), "Q": index.to_period("Q")}[freq]
    return pd.DatetimeIndex(s.groupby(key).max().values)


@dataclass
class Result:
    returns: pd.Series        # daily net portfolio return
    weights: pd.DataFrame     # end-of-day weights after any trade
    turnover: pd.Series       # traded notional / NAV on execution days
    costs: pd.Series          # trading costs as a fraction of NAV
    financing: pd.Series      # cash interest minus leverage and borrow charges

    @property
    def nav(self) -> pd.Series:
        return (1 + self.returns).cumprod()


WeightFn = Callable[[pd.DataFrame, pd.Series, pd.Timestamp], pd.Series]


def run(returns: pd.DataFrame, rf: pd.Series, weight_fn: WeightFn, freq: str = "M",
        costs: Costs | None = None, band: float = 0.0, start=None, max_leverage: float = 2.0,
        lag_days: int = 1) -> Result:
    """lag_days: trading days between the signal close and the execution close (default 1).
    P4 uses lag_days=2 for the delayed-signal test."""
    costs = costs or Costs()
    returns = returns.loc[start:] if start is not None else returns
    rf = rf.reindex(returns.index).fillna(0.0)
    idx, cols = returns.index, list(returns.columns)
    R = returns.to_numpy(dtype=float)
    RF = rf.to_numpy(dtype=float)
    unit_cost = costs.per_unit(cols)
    sig = set(signal_dates(idx, freq))

    n, k = R.shape
    w = np.zeros(k)
    out_r = np.zeros(n)
    out_w = np.zeros((n, k))
    out_to = np.zeros(n)
    out_c = np.zeros(n)
    out_f = np.zeros(n)
    pending: dict[int, np.ndarray] = {}

    for i in range(n):
        r = R[i]
        if i > 0:
            held = w != 0
            if np.isnan(r[held]).any():
                bad = [cols[j] for j in np.where(held & np.isnan(r))[0]]
                raise ValueError(f"{idx[i].date()}: holding assets with no return: {bad}")
            rr = np.where(np.isnan(r), 0.0, r)
            gross = float(w @ rr)
            long_ = w[w > 0].sum()
            short_ = -w[w < 0].sum()
            spare = 1.0 - long_
            fin = RF[i] * max(spare, 0.0) - (RF[i] + costs.leverage_spread / 252) * max(-spare, 0.0) \
                - short_ * costs.short_borrow / 252
            port = gross + fin
            w = w * (1 + rr) / (1 + port)
            out_f[i] = fin
        else:
            port = 0.0
        if i in pending:
            tgt = pending.pop(i)
            live = ~np.isnan(r)
            if (tgt[~live] != 0).any():
                bad = [cols[j] for j in np.where(~live & (tgt != 0))[0]]
                raise ValueError(f"{idx[i].date()}: target weight on assets with no data: {bad}")
            if band > 0:
                tgt = np.where(np.abs(tgt - w) > band, tgt, w)
            dw = np.abs(tgt - w)
            c = float(dw @ unit_cost)
            out_to[i] = dw.sum()
            out_c[i] = c
            port = (1 + port) * (1 - c) - 1
            w = tgt.copy()
        out_r[i] = port
        out_w[i] = w
        if idx[i] in sig and i + lag_days < n:
            tw = weight_fn(returns.iloc[: i + 1], rf.iloc[: i + 1], idx[i])
            tw = tw.reindex(cols).fillna(0.0).to_numpy(dtype=float)
            gross_exp = np.abs(tw).sum()
            if gross_exp > max_leverage + 1e-9:
                tw = tw * max_leverage / gross_exp
            pending[i + lag_days] = tw

    return Result(pd.Series(out_r, idx, name="ret"), pd.DataFrame(out_w, idx, cols),
                  pd.Series(out_to, idx, name="turnover"), pd.Series(out_c, idx, name="cost"),
                  pd.Series(out_f, idx, name="financing"))
