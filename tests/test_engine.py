"""Phase 1 tests: lookahead, execution timing, costs, financing, holdout lock, benchmarks."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import backtest as bt  # noqa: E402
from engine import benchmarks as bm  # noqa: E402
from engine import reference as ref  # noqa: E402
from engine.backtest import Costs, ZERO_COSTS, run  # noqa: E402

DAYS = pd.bdate_range("2001-01-01", periods=600)


def synth(seed=0, k=3):
    rng = np.random.default_rng(seed)
    ret = pd.DataFrame(rng.normal(0.0003, 0.01, (len(DAYS), k)), DAYS, [f"A{i}" for i in range(k)])
    rf = pd.Series(0.0001, DAYS)
    return ret, rf


def trend_fn(ret, rf, t):
    """A normal strategy: long the assets whose last-60-day return is positive."""
    s = (1 + ret.iloc[-60:]).prod() - 1
    return (s > 0).astype(float) / len(s)


# ---------- lookahead ----------
def outputs_through(res, day):
    return pd.concat([res.returns.loc[:day], res.weights.loc[:day]], axis=1)


def lookahead_violations(runner, fn, freq="W"):
    """Perturb all returns after a cut day; every output up to the cut must be unchanged.
    Returns the number of cut days where earlier outputs changed (0 = no lookahead)."""
    ret, rf = synth(1)
    base = runner(ret, rf, fn, freq=freq, costs=Costs())
    bad = 0
    for cut in DAYS[[150, 301, 452]]:
        alt = ret.copy()
        alt.loc[alt.index > cut] = -alt.loc[alt.index > cut] * 3 + 0.01
        res = runner(alt, rf, fn, freq=freq, costs=Costs())
        if not np.allclose(outputs_through(base, cut), outputs_through(res, cut), atol=0, rtol=0):
            bad += 1
    return bad


def test_engine_has_no_lookahead():
    assert lookahead_violations(run, trend_fn) == 0


def test_lookahead_detector_catches_a_leaky_engine():
    """Meta-test: an engine that hands the weight function the whole history must be caught."""
    def leaky_run(ret, rf, fn, **kw):
        peek = lambda r, f, t: fn(ret.loc[:t + pd.Timedelta(days=30)], rf, t)  # sees 30 days ahead
        return run(ret, rf, peek, **kw)
    assert lookahead_violations(leaky_run, trend_fn) > 0


def test_weight_fn_only_sees_data_through_signal_day():
    ret, rf = synth()
    seen = []

    def spy_fn(r, f, t):
        seen.append((t, r.index[-1], f.index[-1]))
        return pd.Series({"A0": 1.0})
    run(ret, rf, spy_fn, freq="M")
    assert seen and all(t == a == b for t, a, b in seen)


def test_trade_first_earns_two_days_after_signal():
    ret = pd.DataFrame({"A": 0.0}, index=DAYS)
    rf = pd.Series(0.0, DAYS)
    sig = bt.signal_dates(DAYS, "M")[2]
    i = DAYS.get_loc(sig)
    ret.iloc[i + 1, 0] = 0.05   # move on the execution day: must NOT be earned
    ret.iloc[i + 2, 0] = 0.02   # move the day after execution: must be earned
    fn = lambda r, f, t: pd.Series({"A": 1.0 if t >= sig else 0.0})
    res = run(ret, rf, fn, freq="M", costs=ZERO_COSTS)
    assert res.returns.iloc[i + 1] == 0.0
    assert res.returns.iloc[i + 2] == pytest.approx(0.02)
    lag2 = run(ret, rf, fn, freq="M", costs=ZERO_COSTS, lag_days=2)
    assert lag2.returns.iloc[i + 2] == 0.0


# ---------- costs and financing ----------
def day_after_last_trade(res):
    """Weights drift between rebalances; right after a trade they are exactly on target."""
    ex = res.turnover.index[res.turnover > 0][-1] if (res.turnover > 0).any() else None
    return res.returns.index.get_loc(ex) + 1

def flat(rf_daily=0.0001):
    return pd.DataFrame({"SPY": 0.0, "DBC": 0.0}, index=DAYS), pd.Series(rf_daily, DAYS)


def test_trade_cost_is_commission_plus_half_spread():
    ret, rf = flat(0.0)
    res = run(ret, rf, lambda r, f, t: pd.Series({"SPY": 1.0}), freq="M")
    first = res.costs[res.costs > 0]
    assert first.iloc[0] == pytest.approx((5 + 0.2) / 1e4)
    assert len(first) == 1  # flat prices: weights never drift, no later trades


def test_switch_costs_both_legs_and_doubling():
    ret, rf = flat(0.0)
    fn = lambda r, f, t: pd.Series({"SPY": 1.0} if t.month % 2 else {"DBC": 1.0})
    c1 = run(ret, rf, fn, freq="M").costs
    c2 = run(ret, rf, fn, freq="M", costs=Costs(commission_bps=10, spread_mult=2)).costs
    switch = c1[c1 > 0].iloc[1]
    assert switch == pytest.approx((5 + 0.2) / 1e4 + (5 + 2.5) / 1e4)
    assert c2.sum() == pytest.approx(2 * c1.sum())


def test_no_trade_band_skips_small_trades():
    ret, rf = flat(0.0)
    fn = lambda r, f, t: pd.Series({"SPY": 0.50 if t.month % 2 else 0.52})
    banded = run(ret, rf, fn, freq="M", band=0.05)
    assert (banded.turnover > 0).sum() == 1


def test_cash_earns_rf_and_leverage_pays_rf_plus_spread():
    ret, rf = flat(0.0001)
    cash = run(ret, rf, lambda r, f, t: pd.Series(dtype=float), freq="M")
    assert cash.returns.iloc[5] == pytest.approx(0.0001)
    lev = run(ret, rf, lambda r, f, t: pd.Series({"SPY": 2.0}), freq="M", costs=Costs(commission_bps=0, half_spread_bps={}, default_half_spread_bps=0))
    late = lev.returns.iloc[day_after_last_trade(lev)]
    assert late == pytest.approx(-(0.0001 + 0.01 / 252))


def test_short_pays_borrow_and_proceeds_earn_nothing():
    ret, rf = flat(0.0001)
    res = run(ret, rf, lambda r, f, t: pd.Series({"SPY": -1.0}), freq="M",
              costs=Costs(commission_bps=0, half_spread_bps={}, default_half_spread_bps=0))
    assert res.returns.iloc[day_after_last_trade(res)] == pytest.approx(0.0001 - 0.005 / 252)


def test_leverage_cap():
    ret, rf = flat(0.0)
    res = run(ret, rf, lambda r, f, t: pd.Series({"SPY": 3.0, "DBC": 1.0}), freq="M", max_leverage=2.0)
    ex = res.turnover.index[res.turnover > 0][-1]
    assert res.weights.loc[ex].abs().sum() == pytest.approx(2.0)


def test_refuses_weight_on_asset_without_data():
    ret, rf = synth()
    ret.loc[:DAYS[300], "A2"] = np.nan
    with pytest.raises(ValueError):
        run(ret, rf, lambda r, f, t: pd.Series({"A2": 1.0}), freq="M")


# ---------- holdout lock and benchmarks on the real panel ----------
CACHE = Path(__file__).resolve().parent.parent / "data" / "cache" / "returns.parquet"
real = pytest.mark.skipif(not CACHE.exists(), reason="panel not built (run data/build.py)")


@real
def test_holdout_is_locked_by_default():
    from data.universe import HOLDOUT_START
    from engine.data import load_panel
    ret, rf = load_panel()
    assert ret.index.max() < pd.Timestamp(HOLDOUT_START)
    assert rf.index.max() < pd.Timestamp(HOLDOUT_START)


@real
@pytest.mark.parametrize("name", ["spy", "sixty_forty", "spy_sma10"])
@pytest.mark.parametrize("scale", [1.0, 0.6, 1.4])
def test_engine_reproduces_benchmarks(name, scale):
    from engine.data import load_panel
    ret, rf = load_panel()
    ret = ret[["SPY", "IEF"]]
    fn = getattr(bm, name)(scale)
    res = run(ret, rf, fn, freq="M", costs=ZERO_COSTS)
    if name == "spy_sma10":
        tg = ref.sma10_targets(ret, scale)
    elif name == "spy":
        tg = ref.constant_targets(ret, {"SPY": scale})
    else:
        tg = ref.constant_targets(ret, {"SPY": 0.6 * scale, "IEF": 0.4 * scale})
    nav_ref = ref.periodic_nav(ret, rf, tg)
    assert np.allclose(res.nav.values, nav_ref.values, rtol=1e-10, atol=0)
