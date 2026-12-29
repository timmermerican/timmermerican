"""The three benchmarks, as weight functions for the engine.

Scaling to a target volatility uses one constant multiplier per benchmark, set from the
benchmark's realised volatility over the development period (hindsight, which only makes
the benchmarks harder to beat). It is capped at the maximum leverage."""
import numpy as np
import pandas as pd


def spy(scale=1.0):
    return lambda ret, rf, t: pd.Series({"SPY": scale})


def sixty_forty(scale=1.0):
    return lambda ret, rf, t: pd.Series({"SPY": 0.6 * scale, "IEF": 0.4 * scale})


def spy_sma10(scale=1.0):
    """Hold SPY while its total-return level at month-end is above the mean of the last
    10 month-end levels (including this one); otherwise cash."""
    def fn(ret, rf, t):
        level = (1 + ret["SPY"].fillna(0)).cumprod()
        me = level.groupby(level.index.to_period("M")).last()  # use with freq="M" only
        if len(me) < 10:
            return pd.Series({"SPY": 0.0})
        on = me.iloc[-1] > me.iloc[-10:].mean()
        return pd.Series({"SPY": scale if on else 0.0})
    return fn


def scale_for(r: pd.Series, target_vol: float, max_lev: float = 2.0) -> float:
    return float(min(target_vol / (r.std() * np.sqrt(252)), max_lev))
