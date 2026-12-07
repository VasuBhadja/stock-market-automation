"""
TradingView Watchlist Difference Pipeline

Per mapping from config/watchlist_difference_pipeline.txt:
1. Export both source watchlists from TradingView
2. Filter exported symbols into TV_Filter/
3. Compute set difference: watchlist_1 - watchlist_2 - ...
4. Import result into target watchlist in TradingView

Configuration format:
target_watchlist:[watchlist_1,watchlist_2,...]

Example:
Focus_Diff:[Focus List,Close Universe]
"""

import os
import re
import sys
import time


def parse_difference_mappings():
    """Load difference mappings from config/watchlist_difference_pipeline.txt."""
    config_file = "config/watchlist_difference_pipeline.txt"

    if not os.path.exists(config_file):
        print(f"❌ Error: {config_file} not found")
        print("Please create config/watchlist_difference_pipeline.txt with format:")
        print("  target:[watchlist_1,watchlist_2,...]")
        return {}

    try:
        with open(config_file, "r", encoding="utf-8") as f:
            content = f.read().strip()

        if not content:
            print(f"❌ Error: {config_file} is empty")
            return {}

        mappings = {}
        print(f"📋 Parsing difference mappings from {config_file}:")

        for line_num, line in enumerate(content.split("\n"), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            match = re.match(r"^([^:\[\]]+):\s*\[([^\[\]]+)\]$", line)
            if not match:
                print(f"⚠️  Warning: Invalid format on line {line_num}: {line}")
                print("   Expected format: target:[watchlist_1,watchlist_2,...]")
                continue

            target_name = match.group(1).strip()
            sources = [item.strip() for item in match.group(2).split(",") if item.strip()]

            if len(sources) < 2:
                print(
                    f"⚠️  Warning: '{target_name}' requires at least 2 source watchlists, "
                    f"found {len(sources)}"
                )
                continue

            mappings[target_name] = sources
            print(f"  ➖ {target_name} = {' - '.join(sources)}")

        if not mappings:
            print(f"❌ Error: No valid mappings found in {config_file}")
            print("💡 Example:")
            print("   Focus_Diff:[Focus List,Close Universe,...]")
            return {}

        print(f"✅ Parsed {len(mappings)} difference mapping(s)")
        return mappings

    except Exception as e:
        print(f"❌ Error reading {config_file}: {e}")
        return {}


def get_all_source_watchlists(mappings):
    """Return unique source watchlists needed for export/filter steps."""
    all_sources = set()
    for sources in mappings.values():
        for watchlist in sources:
            all_sources.add(watchlist)
    return sorted(all_sources)


def get_all_target_watchlists(mappings):
    """Return list of target watchlists to import at the end."""
    return list(mappings.keys())


def run_script(script_path, argv, step_name):
    """Execute a Python script via exec with isolated argv and namespace."""
    print(f"📦 Running {step_name}: {script_path}")
    original_argv = sys.argv.copy()
    try:
        sys.argv = argv
        namespace = {"__name__": "__main__", "__file__": script_path}
        with open(script_path, encoding="utf-8") as f:
            exec(f.read(), namespace)
        return True
    except SystemExit as e:
        # Respect scripts that intentionally exit with non-zero code.
        code = int(e.code) if isinstance(e.code, int) else 1
        if code != 0:
            print(f"❌ {step_name} failed with exit code {code}")
            return False
        return True
    except Exception as e:
        print(f"❌ {step_name} failed: {e}")
        return False
    finally:
        sys.argv = original_argv


def main():
    print(f"{'=' * 100}")
    print("➖ TRADINGVIEW WATCHLIST DIFFERENCE PIPELINE STARTED")
    print(f"{'=' * 100}")
    print(f"⏰ Started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    start_time = time.time()

    # Step 1: Parse configuration
    print(f"\n{'=' * 80}")
    print("🚀 STEP 1: Loading Difference Configuration")
    print(f"{'=' * 80}")
    mappings = parse_difference_mappings()
    if not mappings:
        return

    source_watchlists = get_all_source_watchlists(mappings)
    target_watchlists = get_all_target_watchlists(mappings)

    print(f"📋 Source watchlists to export: {len(source_watchlists)}")
    for name in source_watchlists:
        print(f"  - {name}")

    print(f"📋 Target watchlists to import: {len(target_watchlists)}")
    for name in target_watchlists:
        print(f"  - {name}")

    # Step 2: Export + Filter source watchlists from TradingView
    print(f"\n{'=' * 80}")
    print("🚀 STEP 2: Exporting and Filtering Source Watchlists")
    print(f"{'=' * 80}")
    export_ok = run_script(
        "ExportFromTradingview/exportfromtradingview.py",
        ["exportfromtradingview.py"] + source_watchlists,
        "TradingView export + filter",
    )
    if not export_ok:
        print("💡 Please check TradingView cookies/connectivity and watchlist names")
        return

    # Step 3: Compute differences from TV_Filter files
    print(f"\n{'=' * 80}")
    print("🚀 STEP 3: Computing Set Differences")
    print(f"{'=' * 80}")
    diff_ok = run_script(
        "CombineFiles/differencewatchlist.py",
        ["differencewatchlist.py", "--config", "config/watchlist_difference_pipeline.txt"],
        "watchlist difference",
    )
    if not diff_ok:
        print("💡 Please check TV_Filter source files and difference config")
        return

    # Step 4: Import results to target watchlists in TradingView
    print(f"\n{'=' * 80}")
    print("🚀 STEP 4: Importing Difference Output to TradingView")
    print(f"{'=' * 80}")
    import_ok = run_script(
        "ImportToTV/import_to_tv.py",
        ["import_to_tv.py", "--clear-watchlist"] + target_watchlists,
        "TradingView import",
    )
    if not import_ok:
        print("💡 Ensure target watchlists exist in TradingView and cookies are valid")
        return

    end_time = time.time()
    duration = end_time - start_time

    print(f"\n{'=' * 100}")
    print("🎉 WATCHLIST DIFFERENCE PIPELINE COMPLETED SUCCESSFULLY")
    print(f"{'=' * 100}")
    print(f"⏰ Completed at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"⏱️  Total Duration: {duration:.1f} seconds")

    print("\n📊 OPERATIONS:")
    for target, sources in mappings.items():
        print(f"   ✅ {target} = {' - '.join(sources)}")

    print("\n📂 OUTPUT FILES:")
    for target in target_watchlists:
        print(f"   - CombineFiles/{target}.txt")
        print(f"   - ImportToTV/{target}.txt")


if __name__ == "__main__":
    main()
