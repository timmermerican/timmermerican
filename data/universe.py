"""Universe, proxies and dates agreed in the Phase 0 pre-brief (2026-12-24)."""

# ETF -> (asset class, proxy chain newest-first). Each proxy's daily total returns
# are used before the next series in the chain begins.
UNIVERSE = {
    "SPY": ("us_equity", ["^SP500TR"]),
    "IWM": ("us_equity", ["NAESX"]),
    "EFA": ("intl_equity", ["VTMGX", "VGTSX"]),
    "EEM": ("intl_equity", ["VEIEX"]),
    "EWJ": ("intl_equity", []),
    "VGK": ("intl_equity", ["VEURX"]),
    "SHY": ("treasury", ["VFISX"]),
    "IEF": ("treasury", ["VFITX"]),
    "TLT": ("treasury", ["VUSTX"]),
    "TIP": ("tips", ["VIPSX"]),
    "LQD": ("credit", ["VFICX"]),
    "HYG": ("credit", ["VWEHX"]),
    "EMB": ("credit", ["FNMIX"]),
    "GLD": ("commodity", ["GC=F"]),
    "DBC": ("commodity", ["PCRIX"]),
    "UUP": ("currency", ["DX-Y.NYB"]),
    "VNQ": ("reit", ["VGSIX"]),
    "BIL": ("cash", ["^IRX"]),
}

# Series that are an index level or a yield, not a fund's Adj Close.
PRICE_ONLY = {"GC=F", "DX-Y.NYB"}      # no income: returns = price change
YIELD_SERIES = {"^IRX"}                # 13-week T-bill discount yield, in percent

DATA_START = "1996-06-03"   # first month every sleeve but TIPS/commodities/EM bonds has data
HOLDOUT_START = "2019-06-01"  # LOCKED: last ~25% of 1996-06..2026-12; not touched before Phase 5
CALENDAR_TICKER = "SPY"       # NYSE trading days

ALL_PROXIES = sorted({p for _, (_, ch) in UNIVERSE.items() for p in ch})
ALL_TICKERS = list(UNIVERSE) + ALL_PROXIES

# Approved 2026-12-29 after the first P0 run: SPY's daily closes on Yahoo before ~2013 are
# noisy against the index (daily corr 0.96-0.99). Before `until`, SPY's returns come from
# the S&P 500 total-return index minus SPY's fee (0.0945%/yr) instead of SPY's own closes.
INDEX_OVERRIDE = {"SPY": {"index": "^SP500TR", "until": "2013-01-01", "fee": 0.000945}}
