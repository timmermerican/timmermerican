"""Phase 1 check: the engine passes its tests and reproduces the benchmarks.
Writes reports/p1_checks.md and reports/benchmarks.csv. Development period only."""
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import benchmarks as bm, reference as ref  # noqa: E402
from engine.backtest import run, ZERO_COSTS, Costs  # noqa: E402
from engine.data import load_panel  # noqa: E402
from engine.metrics import summary  # noqa: E402

EVAL_START = "1997-04-02"  # first day all three benchmarks are invested (SMA needs 10 month-ends)
lines, failures = [], []


def out(s=""):
    lines.append(s)


def verdict(name, ok, detail=""):
    out(f"- **{name}: {'PASS' if ok else 'FAIL'}** {detail}")
    if not ok:
        failures.append(name)


def main():
    out("# Phase 1 checks")
    t = subprocess.run([sys.executable, "-m", "pytest", "-q", str(ROOT / "tests")],
                       capture_output=True, text=True, cwd=ROOT)
    tail = t.stdout.strip().splitlines()[-1]
    verdict("C1 unit tests (lookahead, timing, costs, financing, holdout lock, benchmark reproduction)",
            t.returncode == 0, f"({tail})")

    ret, rf = load_panel()
    out(f"Development data only: {ret.index[0].date()} to {ret.index[-1].date()} (holdout locked).")
    sub = ret[["SPY", "IEF"]]
    makers = {"SPY": (bm.spy, lambda k: ref.constant_targets(sub, {"SPY": k})),
              "60/40": (bm.sixty_forty, lambda k: ref.constant_targets(sub, {"SPY": .6 * k, "IEF": .4 * k})),
              "SPY>10mo SMA": (bm.spy_sma10, lambda k: ref.sma10_targets(sub, k))}

    # scales: unscaled, and to 10% / 15% vol from each benchmark's own realised vol
    base = {n: run(sub, rf, f(1.0), costs=ZERO_COSTS).returns.loc[EVAL_START:] for n, (f, _) in makers.items()}
    scales = {n: {"1x": 1.0, "10%": bm.scale_for(r, 0.10), "15%": bm.scale_for(r, 0.15)} for n, r in base.items()}

    worst = 0.0
    for n, (f, rfn) in makers.items():
        for k in scales[n].values():
            nav = run(sub, rf, f(k), costs=ZERO_COSTS).nav
            nref = ref.periodic_nav(sub, rf, rfn(k))
            worst = max(worst, float((nav / nref - 1).abs().max()))
    verdict("C2 engine NAV matches the independent reference for all 3 benchmarks x 3 scalings (zero costs)",
            worst < 1e-10, f"(largest relative gap {worst:.1e})")

    spy_direct = (1 + ret["SPY"].loc[EVAL_START:]).prod() ** (252 / len(ret.loc[EVAL_START:])) - 1
    spy_eng = summary(base["SPY"], rf)["cagr"]
    verdict("C3 unscaled SPY CAGR from the engine equals SPY's own compounded return",
            abs(spy_eng - spy_direct) < 1e-12, f"({spy_eng:.4%} vs {spy_direct:.4%})")

    rows = []
    for n, (f, _) in makers.items():
        for lab, k in scales[n].items():
            res = run(sub, rf, f(k), costs=Costs())
            r = res.returns.loc[EVAL_START:]
            m = summary(r, rf, res.turnover)
            gross = summary(run(sub, rf, f(k), costs=ZERO_COSTS).returns.loc[EVAL_START:], rf)
            rows.append({"benchmark": n, "scaling": lab, "leverage": round(k, 3), **m,
                         "cost_drag_per_yr": gross["cagr"] - m["cagr"]})
    tab = pd.DataFrame(rows)
    tab.to_csv(ROOT / "reports" / "benchmarks.csv", index=False)
    ok = tab.loc[tab.scaling != "1x", "vol"].sub(tab.loc[tab.scaling != "1x", "scaling"]
                                                   .str.rstrip("%").astype(float) / 100).abs().max() < 0.005
    verdict("C4 scaled benchmarks land within 0.5 pts of their volatility target after costs", ok)
    out()
    out(f"## Benchmarks, {EVAL_START} to {ret.index[-1].date()}, monthly rebalance, full costs")
    out("Costs: 5 bps commission + half spread, cash rate + 1% on borrowed money. Scaling is one "
        "constant multiplier per benchmark, set from its own realised volatility over this period.")
    out()
    out("| benchmark | scaling | leverage | CAGR | vol | Sharpe | max DD | Calmar | Ulcer | turnover/yr | drag from trading + borrowing /yr |")
    out("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in tab.itertuples():
        out(f"| {r.benchmark} | {r.scaling} | {r.leverage:.2f} | {r.cagr:.2%} | {r.vol:.1%} | {r.sharpe:.2f} | "
            f"{r.max_dd:.1%} | {r.calmar:.2f} | {r.ulcer:.1f} | {r.turnover_per_yr:.2f} | {r.cost_drag_per_yr:.3%} |")
    out()
    out(f"## Result: {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    (ROOT / "reports" / "p1_checks.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
