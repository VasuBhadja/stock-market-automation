"""
TradingView Screener Export
===========================

Runs one of your saved TradingView stock screens and returns the matching
symbols in the NSE:SYMBOL form the rest of this repo uses.

    python TVScreener/tv_screener_export.py --list
    python TVScreener/tv_screener_export.py "Parabolic Long Scan"
    python TVScreener/tv_screener_export.py cLNTXlXg

A screen is named by its title on TradingView or by its ID (the last part of
the screener's URL). Use the ID when two screens share a title.

HOW IT WORKS
------------
1. GET the saved screens from TradingView's screener-storage API with the
   TradingView cookie. Each one carries its filters, sort and market.
2. POST those filters to the screener-facade scan endpoint.

The filters are read from TradingView on every run, so editing the screen on
TradingView changes what this returns - there is nothing to keep in sync here.

Both endpoints are the ones TradingView's own page uses. They are undocumented
and can change without notice.

Run standalone, the symbols are written to TVScreener/<screen title>.txt.
"""

import argparse
import os
import re
import sys
import time

import requests

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from config.cookiemanager import get_cookies  # noqa: E402

SCREENS_URL = "https://screener-storage.tradingview.com/screener-storage/api/v2/screens/"
SCAN_URL = "https://screener-facade.tradingview.com/screener-facade/api/v1/standalone-screener/scan"
SCREENER_KEY = "stock"
# Schema version of the saved-screen format. The storage API requires one and
# returns screens converted to it; the scan endpoint is sent the same number.
SCREEN_VERSION = 66

# One big page on purpose. Rows that tie on the sort column (e.g. many stocks
# with a 0% gap) come back in a different order on each request, so small pages
# drop and duplicate symbols: 100-row pages returned 433 of 471 matches.
PAGE_SIZE = 1000
PAGE_DELAY_SECONDS = 0.5
MAX_SYMBOLS = 5000  # runaway guard; no saved screen should come near this

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://www.tradingview.com",
    "Referer": "https://www.tradingview.com/",
}

COOKIE_HINT = (
    "The TradingView cookie has probably expired. Export a fresh one from your "
    "browser into config/cookies/tradingview_cookie.json."
)


class ScreenerError(Exception):
    """The screen could not be loaded or scanned. Never means 'zero matches'."""


def _get_json(url, params, cookies):
    try:
        response = requests.get(url, params=params, cookies=cookies, headers=HEADERS, timeout=30)
    except requests.exceptions.RequestException as exc:
        raise ScreenerError(f"Could not reach TradingView: {exc}") from exc
    if response.status_code in (401, 403):
        raise ScreenerError(f"TradingView refused the request (HTTP {response.status_code}). {COOKIE_HINT}")
    if response.status_code != 200:
        raise ScreenerError(f"HTTP {response.status_code} from {url}: {response.text[:200]}")
    try:
        return response.json()
    except ValueError as exc:
        raise ScreenerError(f"Unexpected response from {url}: {response.text[:200]}") from exc


def list_screens(cookies):
    """All of your saved stock screens, most recently updated first."""
    params = {"screener_key": SCREENER_KEY, "version": SCREEN_VERSION, "sort_by": "updated", "sort_order": "desc"}
    screens = _get_json(SCREENS_URL, params, cookies)
    if not isinstance(screens, list):
        raise ScreenerError(f"Unexpected screen list from TradingView: {str(screens)[:200]}")
    if not screens:
        raise ScreenerError(f"TradingView returned no saved screens. {COOKIE_HINT}")
    return screens


def resolve_screen(screen_ref, cookies, screens=None):
    """Find a saved screen by ID, screener URL or title (case-insensitive)."""
    ref = screen_ref.strip()
    url_match = re.search(r"/screener/([A-Za-z0-9]+)", ref)
    if url_match:
        ref = url_match.group(1)
    if screens is None:
        screens = list_screens(cookies)

    for screen in screens:
        if screen.get("id") == ref:
            return screen

    wanted = ref.casefold()
    matches = [s for s in screens if (s.get("title") or "").strip().casefold() == wanted]
    if matches:
        if len(matches) > 1:
            others = ", ".join(f"{s['id']} (updated {s.get('date_updated', '')[:10]})" for s in matches[1:])
            print(
                f"  [WARN] {len(matches)} screens are titled {matches[0]['title']!r}. Using the most recently "
                f"updated, {matches[0]['id']}. Ignored: {others}. Put the ID in the config to pick one."
            )
        return matches[0]

    # Not one of your own screens - it may be a shared one addressed by ID.
    if url_match or re.fullmatch(r"[A-Za-z0-9]{6,12}", ref):
        try:
            return _get_json(f"{SCREENS_URL}{ref}/", {"screener_key": SCREENER_KEY, "version": SCREEN_VERSION}, cookies)
        except ScreenerError:
            pass

    titles = ", ".join(repr(s.get("title")) for s in screens)
    raise ScreenerError(f"No saved screen called {screen_ref!r}. Your screens: {titles}")


def _has_value(node):
    """True if any leaf under node is set (not None, not an empty list)."""
    if isinstance(node, dict):
        return any(_has_value(v) for v in node.values())
    if isinstance(node, list):
        return any(_has_value(v) for v in node)
    return node is not None


def active_filters(screen):
    """A saved screen lists every filter shown in its toolbar, most of them
    blank. Only the ones with a value actually narrow the scan."""
    return [f for f in screen.get("filters", []) if _has_value(f.get("right"))]


def describe_filter(flt):
    column = flt.get("left", {}).get("column", {})
    name = column.get("id", "?")
    params = column.get("params") or {}
    if params:
        name += "(" + ",".join(str(v) for v in params.values()) + ")"
    right = flt.get("right", {})
    operation = (flt.get("operation") or {}).get("type")
    if "values" in right:
        return f"{name} in {right['values']}"
    if "column" in right:
        # Column-vs-column, e.g. EMA(10) abovePercent Price [offset_range_10]
        # means the EMA is at least 10% above the price.
        op_params = (flt.get("operation") or {}).get("params") or {}
        extra = f" [{','.join(str(v) for v in op_params.values())}]" if op_params else ""
        return f"{name} {operation} {right['column'].get('id')}{extra}"
    if "left" in right or "right" in right:
        return f"{name} {operation or 'between'} {right.get('left')} and {right.get('right')}"
    return f"{name} {operation or '='} {right.get('value')}"


def run_screen(screen, cookies):
    """Scan with the screen's own filters and sort. Returns symbols in screen order."""
    params = {"screener_key": screen.get("screener_key", SCREENER_KEY), "version": screen.get("version", SCREEN_VERSION)}
    body = {
        "columns": [{"id": "TickerUniversal", "params": {}}],
        "market_settings": screen["market_settings"],
        "filters": active_filters(screen),
        "sort": {"sortBy": screen["sort_column"], "sortOrder": screen.get("sort_direction", "desc")},
        "scanner_product_label": "screener-stock",
    }

    symbols = []
    total = None
    offset = 0
    while True:
        body["range"] = [offset, offset + PAGE_SIZE]
        try:
            response = requests.post(SCAN_URL, params=params, json=body, cookies=cookies, headers=HEADERS, timeout=30)
        except requests.exceptions.RequestException as exc:
            raise ScreenerError(f"Scan request failed: {exc}") from exc
        if response.status_code != 200:
            raise ScreenerError(f"Scan returned HTTP {response.status_code}: {response.text[:300]}")

        data = response.json()
        if "symbols" not in data or "totalCount" not in data:
            raise ScreenerError(f"Unexpected scan response: {str(data)[:300]}")
        total = data["totalCount"]
        page = data["symbols"]
        symbols.extend(page)

        offset += PAGE_SIZE
        if not page or offset >= total or len(symbols) >= MAX_SYMBOLS:
            break
        time.sleep(PAGE_DELAY_SECONDS)

    symbols = list(dict.fromkeys(symbols))
    # The result set can shift between pages while the market is open, so a
    # small mismatch is normal; a large one means paging broke.
    if total and len(symbols) < total * 0.9 and len(symbols) < MAX_SYMBOLS:
        raise ScreenerError(f"Scan reported {total} matches but only {len(symbols)} were fetched")
    if total and len(symbols) < total:
        print(f"  [WARN] scan reported {total} matches, fetched {len(symbols)} (more than {PAGE_SIZE} matches, ties can be lost across pages)")
    return symbols


def export_screen(screen_ref, cookies=None, screens=None):
    """Returns (screen, symbols). Raises ScreenerError on any fetch problem.

    Pass screens (from list_screens) when exporting several, to list them once.
    """
    if cookies is None:
        cookies = get_cookies("tradingview")
    screen = resolve_screen(screen_ref, cookies, screens)

    print(f"Screen: {screen.get('title')} ({screen.get('id')}), markets {screen['market_settings'].get('markets')}")
    filters = active_filters(screen)
    for flt in filters:
        print(f"  filter: {describe_filter(flt)}")
    if not filters:
        print("  (no filters set - this returns the whole market)")
    print(f"  sort  : {screen['sort_column'].get('id')} {screen.get('sort_direction')}")

    symbols = run_screen(screen, cookies)
    print(f"[OK] {len(symbols)} symbols match")
    return screen, symbols


def main():
    parser = argparse.ArgumentParser(description="Run a saved TradingView stock screen and save the matching symbols")
    parser.add_argument("screen", nargs="?", help="Screen title, ID or screener URL")
    parser.add_argument("--list", action="store_true", help="List your saved screens and their filters")
    args = parser.parse_args()
    if not args.screen and not args.list:
        parser.error("give a screen, or --list")

    try:
        cookies = get_cookies("tradingview")
        if args.list:
            for screen in list_screens(cookies):
                print(f"\n{screen['id']}  {screen.get('title')}  (updated {screen.get('date_updated', '')[:10]})")
                for flt in active_filters(screen):
                    print(f"    {describe_filter(flt)}")
            return
        screen, symbols = export_screen(args.screen, cookies)
    except ScreenerError as exc:
        print(f"[ERROR] {exc}")
        sys.exit(1)

    safe_title = re.sub(r'[\\/:*?"<>|]', "_", screen.get("title") or args.screen)
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{safe_title}.txt")
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(",".join(symbols))
    print(f"[OK] Saved to {out_path}")
    print(",".join(symbols[:20]) + (" ..." if len(symbols) > 20 else ""))


if __name__ == "__main__":
    main()
