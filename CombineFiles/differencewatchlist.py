"""
Watchlist Difference Script

Computes set difference across multiple watchlists:
result = watchlist_1 - watchlist_2 - watchlist_3 - ...

Input source files are expected in TV_Filter/ as comma-separated symbols.
Output is written to both:
- CombineFiles/{target}.txt
- ImportToTV/{target}.txt

Configuration format (default: config/watchlist_difference_pipeline.txt):
target_watchlist:[watchlist_1,watchlist_2,...]

Example:
Focus_Diff:[Focus List,Close Universe]
"""

import argparse
import os
import re
import sys


def parse_difference_mappings(config_file):
    """Parse target:[watchlist_1,watchlist_2,...] mappings from config file."""
    if not os.path.exists(config_file):
        print(f"❌ Error: Configuration file not found: {config_file}")
        return {}

    try:
        with open(config_file, "r", encoding="utf-8") as f:
            content = f.read().strip()

        if not content:
            print(f"❌ Error: Configuration file is empty: {config_file}")
            return {}

        mappings = {}
        lines = content.split("\n")

        for line_num, line in enumerate(lines, 1):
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
                    f"⚠️  Warning: Expected at least 2 source watchlists for '{target_name}', "
                    f"found {len(sources)}"
                )
                continue

            mappings[target_name] = sources
            print(f"📋 Parsed mapping: {target_name} = {' - '.join(sources)}")

        if not mappings:
            print(f"❌ Error: No valid mappings found in {config_file}")
            print("💡 Example format:")
            print("   Focus_Diff:[Focus List,Close Universe,...]")

        return mappings

    except Exception as e:
        print(f"❌ Error reading configuration file {config_file}: {e}")
        return {}


def get_tv_filter_dir():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    return os.path.join(parent_dir, "TV_Filter")


def get_output_directories():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    combine_files_dir = current_dir
    import_tv_dir = os.path.join(parent_dir, "ImportToTV")
    return combine_files_dir, import_tv_dir


def load_symbols_from_file(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read().strip()

        if not content:
            print(f"⚠️  Warning: {os.path.basename(file_path)} is empty")
            return []

        symbols = [symbol.strip() for symbol in content.split(",") if symbol.strip()]
        print(f"📄 Loaded {len(symbols)} symbols from {os.path.basename(file_path)}")
        return symbols

    except FileNotFoundError:
        print(f"❌ Error: File not found: {file_path}")
        return []
    except Exception as e:
        print(f"❌ Error loading symbols from {file_path}: {e}")
        return []


def unique_preserve_order(items):
    seen = set()
    output = []
    for item in items:
        if item not in seen:
            seen.add(item)
            output.append(item)
    return output


def save_symbols(symbols, target_name):
    """Save symbol list to CombineFiles and ImportToTV for pipeline compatibility."""
    try:
        combine_files_dir, import_tv_dir = get_output_directories()
        if not os.path.exists(import_tv_dir):
            os.makedirs(import_tv_dir)
            print(f"📁 Created ImportToTV directory: {import_tv_dir}")

        content = ",".join(symbols)

        combine_output_path = os.path.join(combine_files_dir, f"{target_name}.txt")
        with open(combine_output_path, "w", encoding="utf-8") as f:
            f.write(content)

        import_output_path = os.path.join(import_tv_dir, f"{target_name}.txt")
        with open(import_output_path, "w", encoding="utf-8") as f:
            f.write(content)

        print(f"✅ Saved {len(symbols)} symbols to {target_name}.txt")
        print(f"   📂 CombineFiles/{target_name}.txt")
        print(f"   📂 ImportToTV/{target_name}.txt")
        return True

    except Exception as e:
        print(f"❌ Error saving output for {target_name}: {e}")
        return False


def diff_watchlists(target_name, source_watchlists):
    """
    Compute set difference for multiple watchlists.

    Result logic:
    target = unique(watchlist_1) - unique(watchlist_2) - unique(watchlist_3) - ...
    """
    tv_filter_dir = get_tv_filter_dir()
    if not os.path.exists(tv_filter_dir):
        print(f"❌ Error: TV_Filter directory not found at {tv_filter_dir}")
        return False

    watchlist_1 = source_watchlists[0]
    subtract_watchlists = source_watchlists[1:]

    print(f"\n{'=' * 60}")
    print(f"🎯 DIFFERENCE: {' - '.join(source_watchlists)} → {target_name}")
    print(f"{'=' * 60}")

    file_1 = os.path.join(tv_filter_dir, f"{watchlist_1}.txt")

    symbols_1 = unique_preserve_order(load_symbols_from_file(file_1))

    if not symbols_1:
        print(f"❌ No symbols found in source watchlist: {watchlist_1}")
        return False

    excluded_symbols = set()
    loaded_subtract_count = 0
    for watchlist in subtract_watchlists:
        file_path = os.path.join(tv_filter_dir, f"{watchlist}.txt")
        symbols = unique_preserve_order(load_symbols_from_file(file_path))
        if symbols:
            loaded_subtract_count += len(symbols)
            excluded_symbols.update(symbols)

    diff_symbols = [symbol for symbol in symbols_1 if symbol not in excluded_symbols]

    print("\n📊 DIFFERENCE STATISTICS:")
    print(f"   📄 {watchlist_1} unique symbols: {len(symbols_1)}")
    for watchlist in subtract_watchlists:
        print(f"   📄 {watchlist} included in subtraction set")
    print(f"   ➖ Removed (present in subtraction list): {len(symbols_1) - len(diff_symbols)}")
    print(f"   ✨ Final symbols ({' - '.join(source_watchlists)}): {len(diff_symbols)}")

    return save_symbols(diff_symbols, target_name)


def process_all_mappings(mappings):
    if not mappings:
        print("❌ No mappings to process")
        return 0, 0, 0

    print(f"\n{'=' * 80}")
    print(f"🚀 PROCESSING {len(mappings)} DIFFERENCE OPERATIONS")
    print(f"{'=' * 80}")

    successful = 0
    failed = 0

    for idx, (target_name, source_watchlists) in enumerate(mappings.items(), 1):
        print(f"\n📋 Operation {idx}/{len(mappings)}")
        if diff_watchlists(target_name, source_watchlists):
            successful += 1
        else:
            failed += 1

    return successful, failed, len(mappings)


def main():
    parser = argparse.ArgumentParser(
        description="Watchlist Difference Tool - target = watchlist_1 - watchlist_2 - ..."
    )
    parser.add_argument("target", nargs="?", help="Target watchlist name")
    parser.add_argument("watchlist_1", nargs="?", help="First watchlist (minuend)")
    parser.add_argument("watchlist_2", nargs="?", help="Second watchlist (subtrahend)")
    parser.add_argument(
        "--config",
        default="config/watchlist_difference_pipeline.txt",
        help="Path to configuration file (default: config/watchlist_difference_pipeline.txt)",
    )

    args = parser.parse_args()

    print(f"{'=' * 80}")
    print("➖ WATCHLIST DIFFERENCE TOOL")
    print(f"{'=' * 80}")

    if args.target and args.watchlist_1 and args.watchlist_2:
        success = diff_watchlists(args.target, args.watchlist_1, args.watchlist_2)
        if not success:
            sys.exit(1)
        return

    mappings = parse_difference_mappings(args.config)
    if not mappings:
        sys.exit(1)

    successful, failed, total = process_all_mappings(mappings)

    print(f"\n{'=' * 80}")
    print("📊 DIFFERENCE SUMMARY")
    print(f"{'=' * 80}")
    print(f"📋 Total operations: {total}")
    print(f"✅ Successful operations: {successful}")
    print(f"❌ Failed operations: {failed}")

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
