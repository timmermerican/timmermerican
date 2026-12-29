"""Performance measures and the deflated Sharpe ratio."""
import numpy as np
import pandas as pd
from scipy.stats import norm

DAYS = 252


def drawdown(r: pd.Series) -> pd.Series:
    nav = (1 + r).cumprod()
    return nav / nav.cummax() - 1


def summary(r: pd.Series, rf: pd.Series, turnover: pd.Series | None = None) -> dict:
    r = r.dropna()
    ex = r - rf.reindex(r.index).fillna(0.0)
    years = len(r) / DAYS
    cagr = (1 + r).prod() ** (1 / years) - 1
    vol = r.std() * np.sqrt(DAYS)
    dd = drawdown(r)
    mdd = dd.min()
    out = {
        "start": r.index[0].date(), "end": r.index[-1].date(),
        "cagr": cagr, "vol": vol,
        "sharpe": ex.mean() / ex.std() * np.sqrt(DAYS),
        "max_dd": mdd,
        "calmar": cagr / abs(mdd) if mdd < 0 else np.nan,
        "ulcer": np.sqrt(((dd * 100) ** 2).mean()),
    }
    if turnover is not None:
        out["turnover_per_yr"] = turnover.reindex(r.index).fillna(0).sum() / years
    return out


def deflated_sharpe(r: pd.Series, rf: pd.Series, n_trials: int, sr_var_trials: float) -> float:
    """Bailey & Lopez de Prado (2014). Probability that the true Sharpe is above the best
    Sharpe expected from n_trials of pure noise. Sharpe figures here are per day;
    sr_var_trials is the variance of the trials' daily Sharpe ratios."""
    ex = (r - rf.reindex(r.index).fillna(0.0)).dropna()
    T = len(ex)
    sr = ex.mean() / ex.std()
    g = 0.5772156649
    if n_trials <= 1:
        sr0 = 0.0
    else:
        sr0 = np.sqrt(sr_var_trials) * ((1 - g) * norm.ppf(1 - 1 / n_trials)
                                        + g * norm.ppf(1 - 1 / (n_trials * np.e)))
    skew, kurt = ex.skew(), ex.kurt() + 3
    z = (sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2)
    return float(norm.cdf(z))
