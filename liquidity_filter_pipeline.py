"""
Liquidity Filter Pipeline
=========================

Fully automated: pulls source watchlists from TradingView, screens each one on
median 1-minute rupee volume, and writes the survivors back to a target
TradingView watchlist - clearing the target first.

    python liquidity_filter_pipeline.py --min-median 3 --min-coverage 0.6
    python liquidity_filter_pipeline.py --min-median 3 --request-delay 1.25

CONFIGURATION
-------------
config/liquidity_filter_pipeline.txt, one mapping per line:

    A:A_Filtered
    B:B_Filtered
    Penny Stocks:Penny Filtered:min_median=1,min_coverage=0.5

The optional third field overrides the command-line thresholds for that line.

WORKFLOW
--------
1. Parse the config.
2. Export every unique source watchlist from TradingView
   (ExportFromTradingview/exportfromtradingview.py).
3. Screen each source with LiquidityFilter/median_rupee_volume.py. One Fyers
   login and one symbol master for the whole run; results are cached per symbol
   so watchlists that overlap do not re-fetch the same candles.
4. Write survivors to ImportToTV/{target}.txt and push them to TradingView with
   --clear-watchlist (ImportToTV/import_to_tv.py). A target whose screen passed
   nothing is explicitly emptied instead.

The target always ends up reflecting the current run. The one exception is a
source that could not be exported or came back empty - that is a fetch failure
rather than a result, so the target is left alone rather than wiped on the
strength of a broken run.

A per-watchlist diagnostics CSV is written to LiquidityFilter/output/ so the
numbers behind every pass/fail decision stay inspectable after the run.
"""

import argparse
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

REPO_ROOT = Path(__file__).resolve().parent

# The export and import scripts address everything by relative path, so the
# pipeline has to run from the repo root regardless of where it was invoked.
os.chdir(REPO_ROOT)

sys.path.insert(0, str(REPO_ROOT / "LiquidityFilter"))
sys.path.insert(0, str(REPO_ROOT / "config"))

from fyers_auth import get_client  # noqa: E402
import median_rupee_volume as screen  # noqa: E402

CONFIG_PATH = REPO_ROOT / "config" / "liquidity_filter_pipeline.txt"
EXPORT_DIR = REPO_ROOT / "ExportFromTradingview"
IMPORT_DIR = REPO_ROOT / "ImportToTV"

NUMERIC_OVERRIDES = {"min_median": float, "min_coverage": float, "sessions": int}


def parse_config(path):
    """Returns [(source, target, {override: value}), ...]."""
    if not path.exists():
        raise SystemExit(
            f"Config not found: {path}\n"
            f"Create it with one mapping per line:\n"
            f"  A:A_Filtered\n"
            f"  B:B_Filtered"
        )

    mappings = []
    seen_targets = {}

    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        parts = [p.strip() for p in line.split(":")]
        if len(parts) < 2 or not parts[0] or not parts[1]:
            print(f"  line {line_number}: expected 'Source:Target', got {line!r} - skipped")
            continue

        source, target = parts[0], parts[1]
        overrides = {}

        if len(parts) > 2:
            spec = ":".join(parts[2:])
            if "=" not in spec:
                print(f"  line {line_number}: cannot parse {spec!r} as overrides - skipped")
                continue
            for chunk in spec.split(","):
                if "=" not in chunk:
                    continue
                key, _, value = chunk.partition("=")
                key, value = key.strip(), value.strip()
                if key not in NUMERIC_OVERRIDES:
                    print(f"  line {line_number}: unknown override {key!r} - ignored")
                    continue
                try:
                    overrides[key] = NUMERIC_OVERRIDES[key](value)
                except ValueError:
                    print(f"  line {line_number}: {key}={value!r} is not a number - ignored")

        # Two sources writing to one target would leave whichever ran last,
        # silently discarding the other. Better to say so than to pick one.
        if target in seen_targets:
            print(
                f"  line {line_number}: target {target!r} already used by "
                f"{seen_targets[target]!r} - skipped"
            )
            continue
        seen_targets[target] = source

        mappings.append((source, target, overrides))
        suffix = f"  ({overrides})" if overrides else ""
        print(f"  {source} -> {target}{suffix}")

    return mappings


def run_script(script_path, argv):
    """Execute a repo script as if from the command line, matching the pattern
    the other pipelines in this repo use."""
    original_argv = sys.argv.copy()
    sys.argv = argv
    try:
        namespace = {"__name__": "__main__", "__file__": str(script_path)}
        with open(script_path, encoding="utf-8") as handle:
            exec(handle.read(), namespace)
    finally:
        sys.argv = original_argv


def export_sources(sources):
    print(f"Exporting {len(sources)} source watchlist(s) from TradingView...")
    run_script(
        REPO_ROOT / "ExportFromTradingview" / "exportfromtradingview.py",
        ["exportfromtradingview.py"] + sources,
    )


def import_targets(targets):
    print(f"Importing {len(targets)} target watchlist(s) to TradingView...")
    run_script(
        REPO_ROOT / "ImportToTV" / "import_to_tv.py",
        ["import_to_tv.py", "--clear-watchlist"] + targets,
    )


def clear_targets(targets):
    """Empty watchlists whose screen returned no survivors.

    import_to_tv.py refuses to act on an empty symbol file, and rightly so -
    that guard is what stops the merge and stockscans pipelines from wiping a
    watchlist when their input file is missing. So rather than loosen it for
    everyone, call clear_watchlist() directly for this one case.

    Only reached when the screen actually ran and genuinely produced zero
    survivors. A source that failed to export is never cleared: that is a
    fetch failure, not a result, and clearing on it would destroy good data.
    """
    sys.path.insert(0, str(REPO_ROOT / "ImportToTV"))
    import import_to_tv as tv

    print(f"Clearing {len(targets)} target watchlist(s) with no survivors...")
    mappings = tv.fetch_watchlist_mappings()
    details = tv.fetch_watchlist_details()

    cleared, failed = [], []
    for target in targets:
        watchlist_id = mappings.get(target)
        color = (details.get(target) or {}).get("color")

        if not watchlist_id and not color:
            print(f"  {target}: not found on TradingView - skipped")
            failed.append(target)
            continue

        if tv.clear_watchlist(watchlist_id, color=color, watchlist_name=target):
            cleared.append(target)
        else:
            failed.append(target)

    return cleared, failed


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--min-median", type=float, default=None,
                        help="Zero-filled median threshold, Rs lakh per minute")
    parser.add_argument("--min-coverage", type=float, default=None,
                        help="Minute coverage threshold, 0.0-1.0")
    parser.add_argument("--sessions", type=int, default=5)
    parser.add_argument("--start-time", default=screen.SESSION_START)
    parser.add_argument("--end-time", default=screen.SESSION_END)
    parser.add_argument(
        "--request-delay",
        type=float,
        default=screen.REQUEST_DELAY_SECONDS,
        help="Minimum seconds between Fyers requests (default 1.25)",
    )
    parser.add_argument("--force-login", action="store_true")
    parser.add_argument("--dry-run", action="store_true",
                        help="Screen and write files, but do not touch TradingView")
    args = parser.parse_args()
    if args.request_delay < 0:
        parser.error("--request-delay must be non-negative")

    started = time.time()
    print("=" * 70)
    print("LIQUIDITY FILTER PIPELINE")
    print("=" * 70)

    print(f"\nConfig: {CONFIG_PATH}")
    mappings = parse_config(CONFIG_PATH)
    if not mappings:
        raise SystemExit("No valid mappings. Nothing to do.")

    # Without a threshold every symbol passes, so the pipeline would clear each
    # target and refill it with an unfiltered copy of the source - silently
    # wrong, and destructive. Refuse rather than do that.
    has_global = args.min_median is not None or args.min_coverage is not None
    unthresholded = [
        target for _, target, overrides in mappings
        if not has_global and not ({"min_median", "min_coverage"} & overrides.keys())
    ]
    if unthresholded:
        raise SystemExit(
            "\nNo threshold set for: " + ", ".join(unthresholded) + "\n"
            "Every symbol would pass and the target would be overwritten with an\n"
            "unfiltered copy of the source. Pass --min-median and/or --min-coverage,\n"
            "or set them per line in the config.\n\n"
            "To pick values, run the standalone screen with no thresholds first:\n"
            "  python LiquidityFilter/median_rupee_volume.py TV_Filter/A.txt"
        )

    sources = list(dict.fromkeys(source for source, _, _ in mappings))

    print(f"\n{'=' * 70}\nSTEP 1: Export from TradingView\n{'=' * 70}")
    export_sources(sources)

    print(f"\n{'=' * 70}\nSTEP 2: Screen liquidity\n{'=' * 70}")
    master = screen.get_symbol_master()
    print(f"Symbol master: {len(master)} symbols")

    fyers = get_client(force_login=args.force_login)
    limiter = screen.RateLimiter(
        screen.RATE_PER_SECOND, screen.RATE_PER_MINUTE, args.request_delay
    )
    candle_cache = {}

    ready, to_clear, skipped = [], [], []
    for source, target, overrides in mappings:
        print(f"\n--- {source} -> {target} ---")

        export_path = EXPORT_DIR / f"{source}.txt"
        if not export_path.exists():
            print(f"  export missing ({export_path.name}) - check the name on TradingView")
            skipped.append((target, "export missing"))
            continue

        tv_symbols = screen.load_watchlist(export_path)
        if not tv_symbols:
            print("  source is empty - skipped")
            skipped.append((target, "source empty"))
            continue

        sessions = overrides.get("sessions", args.sessions)
        rows = screen.screen_symbols(
            fyers, tv_symbols, master, limiter,
            sessions=sessions,
            start_time=args.start_time,
            end_time=args.end_time,
            cache=candle_cache,
        )

        result_args = SimpleNamespace(
            watchlist=str(export_path),
            label=f"{source}__{target}",
            min_median=overrides.get("min_median", args.min_median),
            min_coverage=overrides.get("min_coverage", args.min_coverage),
        )
        frame = screen.write_results(rows, result_args)

        survivors = frame.loc[frame["passed"], "tv_symbol"].tolist()
        print(f"  {len(survivors)} of {len(tv_symbols)} passed")

        # A screen that legitimately passes nothing means the target should end
        # up empty, not holding last run's symbols. Routed to an explicit clear
        # because import_to_tv.py will not act on an empty file.
        if not survivors:
            print(f"  NOTHING PASSED - '{target}' will be cleared")
            to_clear.append(target)
            continue

        IMPORT_DIR.mkdir(parents=True, exist_ok=True)
        (IMPORT_DIR / f"{target}.txt").write_text(",".join(survivors), encoding="utf-8")
        ready.append(target)

    print(f"\n{'=' * 70}\nSTEP 3: Import to TradingView\n{'=' * 70}")
    cleared, clear_failed = [], []
    if args.dry_run:
        print("--dry-run: TradingView untouched.")
        for target in ready:
            print(f"  would import ImportToTV/{target}.txt")
        for target in to_clear:
            print(f"  would clear  '{target}' (no survivors)")
    else:
        if ready:
            import_targets(ready)
        if to_clear:
            cleared, clear_failed = clear_targets(to_clear)
        if not ready and not to_clear:
            print("Nothing to import.")

    print(f"\n{'=' * 70}\nSUMMARY\n{'=' * 70}")
    print(f"Duration: {time.time() - started:.1f}s")
    print(f"Imported: {len(ready)}" + (f" - {', '.join(ready)}" if ready else ""))
    if cleared:
        print(f"Cleared : {len(cleared)} - {', '.join(cleared)}  (no survivors)")
    if clear_failed:
        print(f"Clear failed: {', '.join(clear_failed)}")
    if skipped:
        print(f"Skipped : {len(skipped)}  (left untouched - no valid result to apply)")
        for target, reason in skipped:
            print(f"  {target}: {reason}")
    print(f"\nDiagnostics CSVs: LiquidityFilter/output/")


if __name__ == "__main__":
    main()
