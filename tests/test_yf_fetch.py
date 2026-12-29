"""Shape handling in the shared Yahoo helper, above all the single-ticker case
(the bug that once silently dropped SPY in the sma-scanner project)."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from data import yf_fetch  # noqa: E402
from data.yf_fetch import FIELDS, split_download  # noqa: E402

IDX = pd.date_range("2024-01-02", periods=3, freq="B", tz="America/New_York")


def frame(tickers, layout):
    data = {(f, t) if layout == "field_ticker" else (t, f): np.arange(3.0) + 1
            for t in tickers for f in FIELDS}
    df = pd.DataFrame(data, index=IDX)
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


@pytest.mark.parametrize("layout", ["field_ticker", "ticker_field"])
def test_single_ticker_multiindex(layout):
    out = split_download(frame(["SPY"], layout), ["SPY"])
    assert list(out) == ["SPY"]
    assert list(out["SPY"].columns) == FIELDS
    assert out["SPY"].index.tz is None


def test_single_ticker_flat_columns():
    flat = pd.DataFrame({f: [1.0, 2.0, 3.0] for f in FIELDS}, index=IDX)
    out = split_download(flat, ["SPY"])
    assert list(out) == ["SPY"] and len(out["SPY"]) == 3


def test_flat_columns_for_many_tickers_is_an_error():
    flat = pd.DataFrame({f: [1.0, 2.0, 3.0] for f in FIELDS}, index=IDX)
    with pytest.raises(ValueError):
        split_download(flat, ["SPY", "IEF"])


@pytest.mark.parametrize("layout", ["field_ticker", "ticker_field"])
def test_multi_ticker_and_missing_ticker_reported(layout):
    out = split_download(frame(["SPY", "IEF"], layout), ["SPY", "IEF", "TLT"])
    assert set(out) == {"SPY", "IEF"}  # TLT absent -> caller sees it as a failure


def test_retry_rounds_and_checkpoint(tmp_path, monkeypatch):
    monkeypatch.setattr(yf_fetch, "RAW", tmp_path)
    calls = []

    def flaky(batch, start, end, threads):
        calls.append(list(batch))
        keep = [t for t in batch if not (t == "SPY" and len(calls) == 1)]
        return frame(keep, "field_ticker") if keep else pd.DataFrame()

    paths = yf_fetch.fetch_prices(["SPY", "IEF"], rounds=((2, 0, True), (1, 0, False)),
                                  downloader=flaky, log=lambda *_: None)
    assert set(paths) == {"SPY", "IEF"}
    assert calls == [["SPY", "IEF"], ["SPY"]]
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.skipif(not os.environ.get("LIVE_YF"), reason="set LIVE_YF=1 to hit Yahoo")
def test_live_single_symbol_download():
    raw = yf_fetch._download(["SPY"], "2024-01-02", "2024-01-10", False)
    out = split_download(raw, ["SPY"])
    assert "SPY" in out and (out["SPY"]["Adj Close"] > 0).all()
