"""
TradingView Screener -> TradingView Watchlist Pipeline
======================================================

Runs saved TradingView stock screens and writes the matches into one
TradingView watchlist, one section per screen - clearing the watchlist first,
so it always mirrors the latest scans.

    python tv_screener_to_tv_pipeline.py
    python tv_screener_to_tv_pipeline.py --dry-run

CONFIGURATION
-------------
config/tv_screener_to_tv_pipeline.txt, one target per line:

    TV_Scan:[Parabolic Short Scan, Parabolic Long Scan, Pre Market Gap Scan]

Screens are named by their TradingView title (or ID). Their filters come from
the saved screens themselves, read fresh on every run.

WORKFLOW
--------
1. Parse the config.
2. Run each screen (TVScreener/tv_screener_export.py).
3. Build the watchlist: a section per screen, in config order. A stock matched
   by several screens is kept only in the first section it appears in. A screen
   that matched nothing still gets its (empty) section, so you can see it ran.
4. Write ImportToTV/{target}.txt and push it to TradingView with
   --clear-watchlist (ImportToTV/import_to_tv.py).

If any screen of a target cannot be fetched (expired cookie, network, changed
endpoint, unknown title) that is a failure rather than a result, so the whole
target is left untouched instead of being rebuilt with a section missing.
"""

import argparse
import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent

# The import script addresses everything by relative path, so the pipeline has
# to run from the repo root regardless of where it was invoked.
os.chdir(REPO_ROOT)

sys.path.insert(0, str(REPO_ROOT / "TVScreener"))
sys.path.insert(0, str(REPO_ROOT))

import tv_screener_export as screener  # noqa: E402
from config.cookiemanager import get_cookies  # noqa: E402

CONFIG_PATH = REPO_ROOT / "config" / "tv_screener_to_tv_pipeline.txt"
IMPORT_DIR = REPO_ROOT / "ImportToTV"

# TradingView stores a watchlist section as a pseudo-symbol with this prefix.
SECTION_PREFIX = "###"


def parse_config(path):
    """Returns [(target, [screen_ref, ...]), ...]."""
    example = "  TV_Scan:[Parabolic Short Scan, Parabolic Long Scan, Pre Market Gap Scan]"
    if not path.exists():
        raise SystemExit(f"Config not found: {path}\nCreate it with one target per line:\n{example}")

    mappings = []
    seen_targets = set()

    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        target, _, rest = line.partition(":")
        target, rest = target.strip(), rest.strip()
        if not target or not (rest.startswith("[") and rest.endswith("]")):
            print(f"  line {line_number}: expected 'Target:[Screen 1, Screen 2]', got {line!r} - skipped")
            continue

        screens = list(dict.fromkeys(s.strip() for s in rest[1:-1].split(",") if s.strip()))
        if not screens:
            print(f"  line {line_number}: no screens listed for {target!r} - skipped")
            continue

        if target in seen_targets:
            print(f"  line {line_number}: target {target!r} already configured above - skipped")
            continue
        seen_targets.add(target)

        mappings.append((target, screens))
        print(f"  {target} <- {' | '.join(screens)}")

    return mappings


def build_sections(results):
    """results: [(section_name, [symbols]), ...] in section order.

    Returns the flat list TradingView expects: '###Section', then its symbols.
    A symbol already placed in an earlier section is dropped from later ones.
    """
    entries = []
    placed = set()
    for name, symbols in results:
        fresh = [s for s in symbols if s not in placed]
        placed.update(fresh)
        repeated = len(symbols) - len(fresh)
        note = f"  ({repeated} already in an earlier section)" if repeated else ""
        print(f"  {name}: {len(fresh)} symbols{note}")
        # The import file is comma-separated, so a comma cannot stay in a name.
        entries.append(SECTION_PREFIX + name.replace(",", " "))
        entries.extend(fresh)
    return entries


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


def import_targets(targets):
    print(f"Importing {len(targets)} target watchlist(s) to TradingView...")
    run_script(
        REPO_ROOT / "ImportToTV" / "import_to_tv.py",
        ["import_to_tv.py", "--clear-watchlist"] + targets,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--dry-run", action="store_true",
                        help="Run the screens and write files, but do not touch TradingView watchlists")
    args = parser.parse_args()

    started = time.time()
    print("=" * 70)
    print("TRADINGVIEW SCREENER -> WATCHLIST PIPELINE")
    print("=" * 70)

    print(f"\nConfig: {CONFIG_PATH}")
    mappings = parse_config(CONFIG_PATH)
    if not mappings:
        raise SystemExit("No valid targets. Nothing to do.")

    print(f"\n{'=' * 70}\nSTEP 1: Run screens\n{'=' * 70}")
    cookies = get_cookies("tradingview")
    try:
        saved_screens = screener.list_screens(cookies)
    except screener.ScreenerError as exc:
        raise SystemExit(f"[ERROR] {exc}")

    scan_cache = {}  # screen id -> symbols, so a screen used by two targets runs once
    ready, skipped = [], []
    for target, screen_refs in mappings:
        print(f"\n--- {target} ---")
        results = []
        try:
            for screen_ref in screen_refs:
                screen = screener.resolve_screen(screen_ref, cookies, saved_screens)
                if screen["id"] not in scan_cache:
                    _, scan_cache[screen["id"]] = screener.export_screen(screen["id"], cookies, [screen])
                results.append((screen_ref, scan_cache[screen["id"]]))
        except screener.ScreenerError as exc:
            print(f"  [ERROR] {exc}")
            skipped.append((target, f"could not run {screen_ref!r}"))
            continue

        print(f"\nSections for '{target}':")
        entries = build_sections(results)
        IMPORT_DIR.mkdir(parents=True, exist_ok=True)
        (IMPORT_DIR / f"{target}.txt").write_text(",".join(entries), encoding="utf-8")
        ready.append(target)

    print(f"\n{'=' * 70}\nSTEP 2: Import to TradingView\n{'=' * 70}")
    if args.dry_run:
        print("--dry-run: TradingView untouched.")
        for target in ready:
            print(f"  would import ImportToTV/{target}.txt")
    elif ready:
        import_targets(ready)
    else:
        print("Nothing to import.")

    print(f"\n{'=' * 70}\nSUMMARY\n{'=' * 70}")
    print(f"Duration: {time.time() - started:.1f}s")
    print(f"Built   : {len(ready)}" + (f" - {', '.join(ready)}" if ready else ""))
    if skipped:
        print(f"Skipped : {len(skipped)}  (left untouched - no valid result to apply)")
        for target, reason in skipped:
            print(f"  {target}: {reason}")
        sys.exit(1)


if __name__ == "__main__":
    main()
