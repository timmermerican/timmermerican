"""Phase 0 step 1: download every ETF and proxy through the shared helper."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from data.universe import ALL_TICKERS, UNIVERSE, YIELD_SERIES, PRICE_ONLY  # noqa: E402
from data.yf_fetch import fetch_prices, fetch_actions  # noqa: E402

if __name__ == "__main__":
    refresh = "--refresh" in sys.argv
    paths = fetch_prices(ALL_TICKERS, start="1980-01-01", refresh=refresh)
    print(f"prices: {len(paths)} tickers cached")
    funds = [t for t in ALL_TICKERS if t not in YIELD_SERIES | PRICE_ONLY and not t.startswith("^")]
    fetch_actions(funds, refresh=refresh)
    print(f"actions: {len(funds)} tickers cached")
