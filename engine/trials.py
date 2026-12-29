"""Append-only log of every strategy variant tried (rule 4). Benchmarks go to
reports/benchmarks.csv instead, so the trial count stays honest."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "trials.csv"
FIELDS = ["logged_at", "phase", "kind", "name", "params", "start", "end",
          "cagr", "vol", "sharpe", "max_dd", "calmar", "ulcer", "turnover_per_yr"]


def log(phase: str, kind: str, name: str, params: dict, metrics: dict, path: Path = PATH) -> None:
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        row = {"logged_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "phase": phase, "kind": kind, "name": name,
               "params": json.dumps(params, sort_keys=True)}
        for k in FIELDS[5:]:
            v = metrics.get(k, "")
            row[k] = round(v, 6) if isinstance(v, float) else v
        w.writerow(row)


def strategy_trial_count(path: Path = PATH) -> int:
    if not path.exists():
        return 0
    with path.open() as f:
        return sum(1 for r in csv.DictReader(f) if r["kind"] == "strategy")
