"""
Filter Indian stocks by median 1-minute rupee volume, as a slippage proxy.

    python LiquidityFilter/median_rupee_volume.py TV_Filter/EP.txt --min-median 2
    python LiquidityFilter/median_rupee_volume.py TV_Filter/EP.txt --request-delay 1

Reads a TradingView-format watchlist (NSE:AARTIIND,NSE:VEDL,...), pulls 1-minute
candles from Fyers for the last N sessions, and reports the median rupee volume
per minute for each symbol.

WHY THE ZERO-FILL MATTERS
    Candles are built from trades, so a minute with no trades produces no candle
    at all - it is absent from the response, not present as a zero. Taking a
    median over only the returned candles is therefore biased upward, and biased
    hardest on exactly the illiquid names this screen exists to catch. Two stocks
    can show the same median when one trades all 375 minutes and the other trades
    120; the second is the one that hurts.

    So every session is reindexed onto the full 09:15-15:30 grid and untraded
    minutes are filled with zero. `median_lakh` is the honest number - it falls
    to zero once a stock is silent for more than half the session, which is the
    correct verdict for such a name. `median_traded_lakh` is kept alongside it:
    the gap between the two tells you the stock trades in bursts.
"""

import argparse
import csv
import sys
import time
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "config"))
from fyers_auth import get_client  # noqa: E402

CACHE_DIR = Path(__file__).resolve().parent / "cache"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"

SYMBOL_MASTERS = {
    "NSE": "https://public.fyers.in/sym_details/NSE_CM.csv",
    "BSE": "https://public.fyers.in/sym_details/BSE_CM.csv",
}
SYMBOL_MASTER_MAX_AGE_HOURS = 24

# Columns in the headerless Fyers symbol master.
COL_FYERS_TICKER = 9   # NSE:RELIANCE-EQ
COL_SHORT_NAME = 13    # RELIANCE

# Series that trade normally. Anything else is reported rather than dropped:
# NSE 'BE'/'BZ' and BSE 'T'/'MT' are compulsory-delivery segments where intraday
# netting is not permitted, and 'SM'/'ST'/'M' are SME-platform listings. For a
# slippage screen those are disqualifying facts in their own right, quite apart
# from whatever volume number the stock posts.
NORMAL_SERIES = {"EQ", "A", "B"}

# Which series to pick when a name exists in more than one.
SERIES_PREFERENCE = ["EQ", "A", "B", "BE", "BZ", "T", "SM", "ST", "M", "MT"]

# NSE equity session. 09:15 through 15:29 inclusive = 375 one-minute candles.
SESSION_START = "09:15"
SESSION_END = "15:30"

LAKH = 100_000

# The Standard plan allows 50 history requests/minute. Keep a margin below the
# limit to account for other requests using the same Fyers account.
RATE_PER_SECOND = 8
RATE_PER_MINUTE = 45
REQUEST_DELAY_SECONDS = 1.25


class RateLimiter:
    def __init__(
        self, per_second, per_minute,
        min_interval_seconds=REQUEST_DELAY_SECONDS,
    ):
        if min_interval_seconds < 0:
            raise ValueError("min_interval_seconds must be non-negative")
        self.per_second = per_second
        self.per_minute = per_minute
        self.min_interval_seconds = min_interval_seconds
        self.calls = deque()

    def acquire(self):
        while True:
            now = time.monotonic()
            while self.calls and now - self.calls[0] > 60:
                self.calls.popleft()
            last_second = sum(1 for t in self.calls if now - t < 1.0)
            interval_remaining = (
                self.min_interval_seconds - (now - self.calls[-1])
                if self.calls else 0
            )
            if (
                len(self.calls) < self.per_minute
                and last_second < self.per_second
                and interval_remaining <= 0
            ):
                self.calls.append(now)
                return
            time.sleep(max(0.05, interval_remaining))


def load_watchlist(path):
    """TradingView watchlists are comma-separated on one line, sometimes with
    ###SECTION headers interleaved. Newline-separated files work too."""
    raw = Path(path).read_text(encoding="utf-8")
    parts = [p.strip() for chunk in raw.splitlines() for p in chunk.split(",")]

    symbols, seen = [], set()
    for part in parts:
        if not part or part.startswith("###"):
            continue
        if part not in seen:
            seen.add(part)
            symbols.append(part)
    return symbols


def get_symbol_master():
    """Returns {'NSE:RELIANCE': {'EQ': 'NSE:RELIANCE-EQ'}, ...} for both
    exchanges and every series - not just -EQ.

    Restricting this to -EQ is tempting and wrong: it makes SME and
    trade-to-trade names look like lookup failures, so they vanish from the
    report instead of appearing in it as the red flags they are."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    master = {}

    for exchange, url in SYMBOL_MASTERS.items():
        cache_path = CACHE_DIR / f"{exchange}_CM.csv"

        stale = True
        if cache_path.exists():
            age = time.time() - cache_path.stat().st_mtime
            stale = age > SYMBOL_MASTER_MAX_AGE_HOURS * 3600

        if stale:
            print(f"Downloading Fyers {exchange} symbol master...")
            try:
                response = requests.get(url, timeout=60)
                response.raise_for_status()
                cache_path.write_bytes(response.content)
            except requests.RequestException as exc:
                if not cache_path.exists():
                    raise SystemExit(f"Could not fetch {exchange} symbol master: {exc}")
                print(f"  download failed ({exc}); using cached copy")

        with cache_path.open(encoding="utf-8") as handle:
            for row in csv.reader(handle):
                if len(row) <= COL_SHORT_NAME:
                    continue
                ticker = row[COL_FYERS_TICKER].strip()
                if not ticker.startswith(f"{exchange}:") or "-" not in ticker:
                    continue
                series = ticker.rsplit("-", 1)[1]
                key = f"{exchange}:{row[COL_SHORT_NAME].strip().upper()}"
                master.setdefault(key, {})[series] = ticker

    return master


def to_fyers_symbol(tv_symbol, master):
    """TradingView 'NSE:AARTIIND' -> ('NSE:AARTIIND-EQ', 'EQ').

    Mostly a '-EQ' suffix, but TradingView substitutes '_' for characters the
    exchange writes differently (BAJAJ_AUTO vs BAJAJ-AUTO), so try the variants
    rather than silently dropping those names."""
    if ":" in tv_symbol:
        exchange, name = tv_symbol.split(":", 1)
    else:
        exchange, name = "NSE", tv_symbol
    exchange = exchange.strip().upper()
    name = name.strip().upper()

    entry = None
    for candidate in (name, name.replace("_", "-"), name.replace("_", "&")):
        entry = master.get(f"{exchange}:{candidate}")
        if entry:
            break
    if not entry:
        return None, None

    for series in SERIES_PREFERENCE:
        if series in entry:
            return entry[series], series

    series = sorted(entry)[0]
    return entry[series], series


def fetch_candles(fyers, symbol, days_back, limiter, retries=3):
    """Returns a DataFrame of 1-minute candles, or None if the symbol failed."""
    end = datetime.now().date()
    start = end - timedelta(days=days_back)
    payload = {
        "symbol": symbol,
        "resolution": "1",
        "date_format": "1",
        "range_from": start.strftime("%Y-%m-%d"),
        "range_to": end.strftime("%Y-%m-%d"),
        "cont_flag": "1",
    }

    for attempt in range(retries):
        limiter.acquire()
        try:
            response = fyers.history(data=payload)
        except Exception as exc:
            response = {"s": "error", "message": str(exc)}

        if response.get("s") == "ok":
            candles = response.get("candles") or []
            if not candles:
                return pd.DataFrame()
            df = pd.DataFrame(
                candles, columns=["epoch", "open", "high", "low", "close", "volume"]
            )
            df["datetime"] = (
                pd.to_datetime(df["epoch"], unit="s")
                .dt.tz_localize("UTC")
                .dt.tz_convert("Asia/Kolkata")
                .dt.tz_localize(None)
            )
            return df

        message = str(response.get("message", response))
        # Bad symbols will never succeed; only back off on transient failures.
        if "invalid" in message.lower() or "not found" in message.lower():
            return None
        if attempt < retries - 1:
            time.sleep(2 ** attempt)

    print(f"  {symbol}: giving up after {retries} attempts - {message}")
    return None


def analyse(df, sessions, start_time, end_time):
    """Zero-fill each session onto the full minute grid, then take medians."""
    if df is None or df.empty:
        return None

    df = df.copy()
    df["rupee"] = df["close"] * df["volume"]

    # Drop anything outside the regular session; the master lists a second
    # 18:15-19:15 window that has nothing to do with intraday liquidity.
    times = df["datetime"].dt.time
    df = df[
        (times >= pd.Timestamp(start_time).time())
        & (times < pd.Timestamp(end_time).time())
    ]
    if df.empty:
        return None

    df["date"] = df["datetime"].dt.date
    trading_days = sorted(df["date"].unique())[-sessions:]
    if not trading_days:
        return None

    per_minute = []
    for day in trading_days:
        day_df = df[df["date"] == day].set_index("datetime")
        grid = pd.date_range(
            f"{day} {start_time}", f"{day} {end_time}", freq="1min", inclusive="left"
        )
        # Duplicate timestamps would break reindex; keep the last.
        day_df = day_df[~day_df.index.duplicated(keep="last")]
        per_minute.append(day_df["rupee"].reindex(grid, fill_value=0.0).to_numpy())

    all_minutes = np.concatenate(per_minute)
    traded = all_minutes[all_minutes > 0]

    # The mean is reported next to the median as a skew read, not as a second
    # liquidity measure. mean >> median means turnover is concentrated in a few
    # spike minutes - a block deal, a news candle - while the typical minute is
    # far thinner than the average implies. That gap is the whole reason this
    # screen thresholds on the median.
    return {
        "sessions": len(trading_days),
        "median_lakh": float(np.median(all_minutes)) / LAKH,
        "mean_lakh": float(np.mean(all_minutes)) / LAKH,
        "median_traded_lakh": (
            float(np.median(traded)) / LAKH if traded.size else 0.0
        ),
        "mean_traded_lakh": (
            float(np.mean(traded)) / LAKH if traded.size else 0.0
        ),
        "p25_traded_lakh": (
            float(np.percentile(traded, 25)) / LAKH if traded.size else 0.0
        ),
        "coverage": traded.size / all_minutes.size,
        "minutes_traded": int(traded.size),
        "total_minutes": int(all_minutes.size),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Filter stocks by median 1-minute rupee volume."
    )
    parser.add_argument("watchlist", help="TradingView-format watchlist file")
    parser.add_argument(
        "--sessions", type=int, default=5, help="Trading sessions to use (default 5)"
    )
    parser.add_argument(
        "--min-median",
        type=float,
        default=None,
        help="Pass threshold on zero-filled median, in Rs lakh per minute",
    )
    parser.add_argument(
        "--min-coverage",
        type=float,
        default=None,
        help="Pass threshold on minute coverage, 0.0-1.0",
    )
    parser.add_argument("--start-time", default=SESSION_START)
    parser.add_argument("--end-time", default=SESSION_END)
    parser.add_argument(
        "--request-delay",
        type=float,
        default=REQUEST_DELAY_SECONDS,
        help="Minimum seconds between Fyers requests (default 1.25)",
    )
    parser.add_argument(
        "--force-login", action="store_true", help="Ignore the cached token"
    )
    args = parser.parse_args()
    if args.request_delay < 0:
        parser.error("--request-delay must be non-negative")

    tv_symbols = load_watchlist(args.watchlist)
    if not tv_symbols:
        raise SystemExit(f"No symbols found in {args.watchlist}")
    print(f"Loaded {len(tv_symbols)} symbols from {args.watchlist}")

    master = get_symbol_master()
    print(f"Symbol master: {len(master)} NSE equity symbols")

    fyers = get_client(force_login=args.force_login)
    limiter = RateLimiter(
        RATE_PER_SECOND, RATE_PER_MINUTE, args.request_delay
    )

    rows = screen_symbols(
        fyers, tv_symbols, master, limiter,
        sessions=args.sessions,
        start_time=args.start_time,
        end_time=args.end_time,
    )

    write_results(rows, args)


def screen_symbols(fyers, tv_symbols, master, limiter, sessions=5,
                   start_time=SESSION_START, end_time=SESSION_END, cache=None):
    """Screen a list of TradingView symbols and return one row per symbol.

    `cache` is an optional dict keyed on the Fyers ticker. Watchlists in this
    repo overlap heavily, so passing a shared cache across a multi-watchlist run
    avoids re-fetching the same symbol and keeps the run inside the rate limit.
    """
    # Ask for enough calendar days to contain `sessions` trading days even with
    # a long weekend and a holiday or two in the way.
    days_back = sessions * 2 + 10
    rows = []

    for index, tv_symbol in enumerate(tv_symbols, start=1):
        fyers_symbol, series = to_fyers_symbol(tv_symbol, master)
        label = f"{tv_symbol} [{series}]" if series and series not in NORMAL_SERIES else tv_symbol

        base = {"tv_symbol": tv_symbol, "fyers_symbol": fyers_symbol, "series": series}

        if not fyers_symbol:
            print(f"[{index}/{len(tv_symbols)}] {label}", flush=True)
            rows.append({**base, "status": "unmapped"})
            continue

        if cache is not None and fyers_symbol in cache:
            print(f"[{index}/{len(tv_symbols)}] {label} (cached)", flush=True)
            rows.append({**base, **cache[fyers_symbol]})
            continue

        print(f"[{index}/{len(tv_symbols)}] {label}", flush=True)
        df = fetch_candles(fyers, fyers_symbol, days_back, limiter)

        if df is None:
            result = {"status": "error"}
        else:
            stats = analyse(df, sessions, start_time, end_time)
            result = {"status": "no_data"} if stats is None else {"status": "ok", **stats}

        if cache is not None:
            cache[fyers_symbol] = result
        rows.append({**base, **result})

    return rows


def safe_stem(text):
    """Watchlist names carry spaces, slashes and colons ('EP:06/08/2026'), none
    of which survive as a filename."""
    cleaned = "".join(c if c.isalnum() or c in " -_" else "_" for c in text)
    return "_".join(cleaned.split()) or "watchlist"


def write_results(rows, args):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # Pipeline runs pass an explicit label so the file names the source AND the
    # target; standalone runs fall back to the input file name.
    label = getattr(args, "label", None)
    stem = safe_stem(label) if label else Path(args.watchlist).stem
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    frame = pd.DataFrame(rows)

    # None of the metric columns exist if every symbol failed, so seed them
    # rather than let the threshold and sort steps blow up on a KeyError.
    for column in ("median_lakh", "mean_lakh", "median_traded_lakh",
                   "mean_traded_lakh", "p25_traded_lakh", "coverage",
                   "minutes_traded", "total_minutes", "sessions"):
        if column not in frame:
            frame[column] = np.nan

    ok = frame["status"] == "ok"

    # A restricted series fails regardless of its volume: on a compulsory-
    # delivery or SME line the volume number is not the binding problem.
    normal = frame["series"].isin(NORMAL_SERIES)

    passed = ok & normal
    if args.min_median is not None:
        passed &= frame.get("median_lakh", 0) >= args.min_median
    if args.min_coverage is not None:
        passed &= frame.get("coverage", 0) >= args.min_coverage
    frame["passed"] = passed

    # Worst first - the point of the report is the names you should drop.
    frame = frame.sort_values(
        ["status", "median_lakh"], ascending=[True, True], na_position="first"
    )

    csv_path = OUTPUT_DIR / f"{stem}_liquidity_{stamp}.csv"
    for column in ("median_lakh", "mean_lakh", "median_traded_lakh",
                   "mean_traded_lakh", "p25_traded_lakh"):
        if column in frame:
            frame[column] = frame[column].round(2)
    if "coverage" in frame:
        frame["coverage"] = frame["coverage"].round(3)
    frame.to_csv(csv_path, index=False)

    survivors = frame.loc[frame["passed"], "tv_symbol"].tolist()
    txt_path = OUTPUT_DIR / f"{stem}_passed_{stamp}.txt"
    txt_path.write_text(",".join(survivors), encoding="utf-8")

    print(f"\n{'=' * 60}")
    print(f"analysed : {int(ok.sum())}")
    for label in ("unmapped", "error", "no_data"):
        count = int((frame["status"] == label).sum())
        if count:
            print(f"{label:9}: {count}")
    if args.min_median is not None or args.min_coverage is not None:
        print(f"passed   : {len(survivors)} of {int(ok.sum())}")
    print(f"\nCSV      : {csv_path}")
    print(f"Watchlist: {txt_path}")

    restricted = frame.loc[ok & ~normal]
    if not restricted.empty:
        print("\nRestricted series (failed regardless of volume):")
        for _, row in restricted.iterrows():
            print(f"  {row['tv_symbol']:24} {row['series']}")

    unmapped = frame.loc[frame["status"] == "unmapped", "tv_symbol"].tolist()
    if unmapped:
        print(f"\nUnmapped (check these by hand): {', '.join(unmapped)}")

    return frame


if __name__ == "__main__":
    main()
