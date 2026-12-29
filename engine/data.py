"""Panel loader. The holdout (from HOLDOUT_START) is cut off unless explicitly unlocked."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from data.universe import HOLDOUT_START, UNIVERSE  # noqa: E402

CACHE = ROOT / "data" / "cache"


class HoldoutLocked(Exception):
    pass


def load_panel(allow_holdout: bool = False):
    """Returns (daily total returns per ETF, daily cash return). Pre-holdout only by default.

    allow_holdout=True is for Phase 5 only, run once."""
    ret = pd.read_parquet(CACHE / "returns.parquet")
    rf = pd.read_parquet(CACHE / "rf.parquet")["rf"]
    if not allow_holdout:
        cut = pd.Timestamp(HOLDOUT_START)
        ret, rf = ret.loc[ret.index < cut], rf.loc[rf.index < cut]
    rf = rf.fillna(0.0)
    return ret, rf


def asset_class(ticker: str) -> str:
    return UNIVERSE[ticker][0]
