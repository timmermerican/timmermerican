"""The one shared Yahoo Finance helper. No other script calls yfinance directly.

Discipline (ported from the sma-scanner project's yfinance_utils.py):
- small batches, low concurrency, a pause between every batch;
- checkpoint each ticker to disk after every batch (atomic .tmp -> os.replace);
- several retry rounds, each with longer pauses and less concurrency;
- the single-symbol batch case is normalised explicitly (yf.download returns a
  differently shaped frame for one ticker);
- metadata calls (dividends / splits) are kept apart from bulk price downloads;
- auto_adjust=False, keep both Close and Adj Close; Date tz-naive on read.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pandas as pd

CACHE = Path(__file__).resolve().parent / "cache"
RAW = CACHE / "raw"
ACTIONS = CACHE / "actions"
FIELDS = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]


def safe_name(ticker: str) -> str:
    return ticker.replace("^", "IDX_").replace("=", "_").replace("/", "_")


def atomic_write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_parquet(tmp)
    os.replace(tmp, path)


def _naive(idx: pd.Index) -> pd.DatetimeIndex:
    idx = pd.DatetimeIndex(idx)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    return idx.normalize()


def split_download(raw: pd.DataFrame, tickers: list[str]) -> dict[str, pd.DataFrame]:
    """Turn whatever yf.download returned into {ticker: frame with FIELDS columns}.

    Handles: flat columns (old single-ticker shape), MultiIndex (field, ticker),
    and MultiIndex (ticker, field). Tickers with no usable rows are left out, so
    the caller can see them as failures instead of silently losing them.
    """
    out: dict[str, pd.DataFrame] = {}
    if raw is None or raw.empty:
        return out
    cols = raw.columns
    if not isinstance(cols, pd.MultiIndex):
        if len(tickers) != 1:
            raise ValueError("flat columns returned for a multi-ticker request")
        frames = {tickers[0]: raw}
    else:
        lvl0 = set(map(str, cols.get_level_values(0)))
        field_level = 0 if lvl0 & set(FIELDS) else 1
        tick_level = 1 - field_level
        frames = {}
        for t in tickers:
            if t not in set(cols.get_level_values(tick_level)):
                continue
            frames[t] = raw.xs(t, axis=1, level=tick_level)
    for t, f in frames.items():
        f = f.copy()
        missing = [c for c in FIELDS if c not in f.columns]
        if missing:
            raise ValueError(f"{t}: missing fields {missing}")
        f = f[FIELDS]
        f.index = _naive(f.index)
        f.index.name = "Date"
        f = f.dropna(subset=["Close", "Adj Close"], how="all")
        f = f[~f.index.duplicated(keep="last")].sort_index()
        if len(f):
            out[t] = f
    return out


def _download(tickers, start, end, threads):
    import yfinance as yf

    return yf.download(
        tickers, start=start, end=end, auto_adjust=False, actions=False,
        progress=False, threads=threads, group_by="column",
    )


def fetch_prices(tickers, start="1980-01-01", end=None, batch_size=4,
                 rounds=((4, 2.0, True), (2, 6.0, False), (1, 15.0, False)),
                 refresh=False, downloader=_download, log=print) -> dict[str, Path]:
    """Download daily OHLC + Adj Close for tickers, checkpointing each one.

    rounds: (batch_size, pause_seconds, threads) per retry round; later rounds use
    smaller batches, longer pauses and no threading. Returns {ticker: parquet path};
    raises if anything is still missing after the last round.
    """
    done: dict[str, Path] = {}
    todo = []
    for t in tickers:
        p = RAW / f"{safe_name(t)}.parquet"
        if p.exists() and not refresh:
            done[t] = p
        else:
            todo.append(t)
    for r, (bs, pause, threads) in enumerate(rounds, 1):
        if not todo:
            break
        log(f"round {r}: {len(todo)} tickers, batch={bs}, pause={pause}s, threads={threads}")
        failed = []
        for i in range(0, len(todo), bs):
            batch = todo[i:i + bs]
            try:
                frames = split_download(downloader(batch, start, end, threads), batch)
            except Exception as e:  # network / parse error: retry whole batch later
                log(f"  batch {batch} error: {e!r}")
                frames = {}
            for t in batch:
                if t in frames:
                    p = RAW / f"{safe_name(t)}.parquet"
                    atomic_write_parquet(frames[t], p)
                    done[t] = p
                else:
                    failed.append(t)
            time.sleep(pause)
        todo = failed
    if todo:
        raise RuntimeError(f"no data after all retry rounds: {todo}")
    return done


def read_prices(ticker: str) -> pd.DataFrame:
    df = pd.read_parquet(RAW / f"{safe_name(ticker)}.parquet")
    df.index = _naive(df.index)
    df.index.name = "Date"
    return df


def fetch_actions(tickers, pause=1.5, refresh=False, log=print) -> None:
    """Metadata path, separate from bulk prices: dividends and splits per ticker."""
    import yfinance as yf

    for t in tickers:
        p = ACTIONS / f"{safe_name(t)}.parquet"
        if p.exists() and not refresh:
            continue
        for attempt in range(3):
            try:
                tk = yf.Ticker(t)
                div = tk.dividends.rename("Dividends")
                spl = tk.splits.rename("Splits")
                df = pd.concat([div, spl], axis=1).fillna(0.0)
                df.index = _naive(df.index)
                df.index.name = "Date"
                atomic_write_parquet(df, p)
                break
            except Exception as e:
                log(f"  actions {t} attempt {attempt + 1}: {e!r}")
                time.sleep(pause * (attempt + 2))
        time.sleep(pause)


def read_actions(ticker: str) -> pd.DataFrame:
    df = pd.read_parquet(ACTIONS / f"{safe_name(ticker)}.parquet")
    df.index = _naive(df.index)
    return df
