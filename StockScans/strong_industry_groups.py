"""
Fetch strong (outperforming) industry groups from StockScans, filter the full
universe, and prepare outputs for TradingView import.

Steps:
1) Call market-scans table API, keep industries with status == "outperforming".
2) Ensure full_universe.csv exists (optionally refresh via export_full_universe).
3) Filter full_universe rows to only those industries.
4) Save a CSV (same headers as full_universe) and a TXT of symbols for TradingView.

Outputs:
- StockScansDownloadedFiles/Watchlist.Strong Sectors_StockScans.csv
- ImportToTV/Strong Sectors_StockScans.txt
"""

import argparse
import csv
import os
import sys
from datetime import datetime
from collections import defaultdict

import requests

# Add the parent directory to the path so we can import shared config/modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from config.cookiemanager import get_cookies
import export_full_universe
from ImportToTV import import_to_tv as tv


MARKET_SCANS_URL = "https://www.stockscans.in/api/company/market-scans/table"
WATCHLIST_NAME = "Strong Sectors_StockScans"

# API headers (keep aligned with other StockScans scripts)
HEADERS = {
	'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
	'Accept': 'application/json',
	'Accept-Language': 'en-US,en;q=0.9',
	'Accept-Encoding': 'gzip, deflate, br, zstd',
	'Content-Type': 'application/json',
	'Referer': 'https://www.stockscans.in/market-scans',
	'Origin': 'https://www.stockscans.in',
	'Sec-Ch-Ua': '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
	'Sec-Ch-Ua-Mobile': '?0',
	'Sec-Ch-Ua-Platform': '"Windows"',
	'Sec-Fetch-Dest': 'empty',
	'Sec-Fetch-Mode': 'cors',
	'Sec-Fetch-Site': 'same-origin',
	'Priority': 'u=1, i',
	'Connection': 'keep-alive',
}

# Load cookies once
COOKIES = get_cookies('stockscans')


def sanitize_name(name: str):
	"""Normalize sector/industry names for readability (remove commas, trim, upper)."""
	if not name:
		return name
	sanitized = name.replace(',', ' ')
	sanitized = ' '.join(sanitized.split())
	return sanitized.upper()


def fetch_market_scans(offset: int = 0):
	"""Fetch industry group scores table."""
	payload = {
		"marketScanType": "Industry", "timePeriod": "Latest"
	}

	print(f"📡 Fetching market scans (offset={offset}) ...")

	response = requests.post(
		MARKET_SCANS_URL,
		headers=HEADERS,
		cookies=COOKIES,
		json=payload,
		timeout=30,
	)

	if response.status_code != 200:
		print(f"❌ Market scans failed: HTTP {response.status_code}")
		print(response.text[:400])
		return []

	data = response.json()
	table = data.get("table", []) if isinstance(data, dict) else []
	print(f"✅ Received {len(table)} industry rows")
	return table


def get_outperforming_industries():
	"""Return a list of industry names with status 'outperforming'."""
	table = fetch_market_scans()
	outperforming = [row for row in table if isinstance(row, dict) and str(row.get("status", "")).lower() == "outperforming"]
	names = [row.get("name") for row in outperforming if row.get("name")]
	print(f"🎯 Outperforming industries: {len(names)}")
	if names:
		print(f"   First 5: {names[:5]}")
	return names


def ensure_full_universe_csv(refresh: bool, output_directory: str):
	"""Always refresh full_universe.csv via export_full_universe before use."""
	project_root = os.path.dirname(os.path.dirname(__file__))
	csv_path = os.path.join(project_root, 'StockScansDownloadedFiles', 'full_universe.csv') if output_directory is None else os.path.join(output_directory, 'full_universe.csv')

	print("🔄 Refreshing full_universe.csv via export_full_universe ...")
	result = export_full_universe.export_full_universe(output_directory=output_directory)
	if not result.get("success"):
		raise RuntimeError(f"Failed to export full universe: {result.get('error')}")
	csv_path = result.get("output_file", csv_path)
	print(f"📄 Using refreshed full_universe.csv at {csv_path}")

	return csv_path


def load_full_universe(csv_path: str):
	"""Load full_universe.csv -> (header, rows)."""
	with open(csv_path, newline='', encoding='utf-8') as f:
		reader = csv.reader(f)
		rows = list(reader)

	if not rows:
		raise RuntimeError("full_universe.csv is empty")

	header, data_rows = rows[0], rows[1:]
	return header, data_rows


def filter_rows_by_industry(header, rows, industries):
	"""Filter rows where Industry is in industries set."""
	if "Industry" not in header:
		raise RuntimeError("Industry column not found in full_universe.csv")

	idx = header.index("Industry")
	return [row for row in rows if len(row) > idx and row[idx] in industries]


def save_csv(header, rows, output_path):
	os.makedirs(os.path.dirname(output_path), exist_ok=True)
	with open(output_path, 'w', newline='', encoding='utf-8') as f:
		writer = csv.writer(f)
		writer.writerow(header)
		writer.writerows(rows)
	print(f"💾 Saved CSV: {output_path} ({len(rows)} rows)")


def save_symbols_txt(header, rows, output_path):
	if "companyId" not in header:
		raise RuntimeError("companyId column not found in full_universe.csv")

	idx = header.index("companyId")
	symbols = [row[idx] for row in rows if len(row) > idx and row[idx]]
	# Deduplicate, preserve order
	seen = set()
	unique_symbols = []
	for sym in symbols:
		if sym not in seen:
			seen.add(sym)
			unique_symbols.append(sym)

	os.makedirs(os.path.dirname(output_path), exist_ok=True)
	with open(output_path, 'w', encoding='utf-8') as f:
		f.write(",".join(unique_symbols))

	print(f"💾 Saved symbols TXT: {output_path} ({len(unique_symbols)} symbols)")


def save_grouped_txt(header, rows, output_path):
	"""Save a grouped view with Sector:Industry headings and symbols (TradingView-style)."""
	required = ["companyId", "Industry", "Sector"]
	for col in required:
		if col not in header:
			raise RuntimeError(f"{col} column not found in full_universe.csv")

	idx_id = header.index("companyId")
	idx_ind = header.index("Industry")
	idx_sec = header.index("Sector")

	groups = defaultdict(list)
	for row in rows:
		if len(row) <= max(idx_id, idx_ind, idx_sec):
			continue
		symbol = row[idx_id]
		sector = sanitize_name(row[idx_sec])
		industry = sanitize_name(row[idx_ind])
		if not symbol or not sector or not industry:
			continue
		key = f"{sector}:{industry}"
		groups[key].append(symbol)

	# Sort groups by size desc
	sorted_groups = sorted(groups.items(), key=lambda x: len(x[1]), reverse=True)

	sections = []
	for key, symbols in sorted_groups:
		unique_symbols = []
		seen = set()
		for s in symbols:
			if s not in seen:
				seen.add(s)
				unique_symbols.append(s)
		section = f"###{key}({len(unique_symbols)})," + ",".join(unique_symbols)
		sections.append(section)

	os.makedirs(os.path.dirname(output_path), exist_ok=True)
	with open(output_path, 'w', encoding='utf-8') as f:
		f.write(",".join(sections))

	print(f"💾 Saved grouped TXT with headings: {output_path} ({len(sorted_groups)} groups)")


def push_to_tradingview(symbols_txt_path: str, watchlist_name: str):
	"""Clear and import symbols into the specified TradingView watchlist."""
	print("\n🚀 Pushing symbols to TradingView...")

	watchlist_mappings = tv.fetch_watchlist_mappings()
	watchlist_details = tv.fetch_watchlist_details()

	watchlist_id = watchlist_mappings.get(watchlist_name) if watchlist_mappings else None
	details = watchlist_details.get(watchlist_name, {}) if watchlist_details else {}
	color = details.get("color") if isinstance(details, dict) else None

	if not watchlist_id and not color:
		print(f"❌ TradingView watchlist '{watchlist_name}' not found (no id/color)")
		return False

	symbols_list = tv.load_symbols_from_file(symbols_txt_path)
	if not symbols_list:
		print("❌ No symbols to import to TradingView")
		return False

	print(f"🧹 Clearing TradingView watchlist '{watchlist_name}'...")
	cleared = tv.clear_watchlist(watchlist_id, color=color, watchlist_name=watchlist_name)
	if not cleared:
		print("❌ Failed to clear TradingView watchlist")
		return False

	print(f"📥 Importing {len(symbols_list)} symbols into '{watchlist_name}'...")
	imported = tv.import_symbols_to_tradingview(symbols_list, watchlist_id, color=color)
	if imported:
		print("✅ TradingView watchlist updated")
	else:
		print("❌ Failed to import symbols to TradingView")
    
	return imported


def run(refresh_full_universe: bool, output_directory: str = None):
	project_root = os.path.dirname(os.path.dirname(__file__))
	default_output_dir = os.path.join(project_root, 'StockScansDownloadedFiles') if output_directory is None else output_directory

	industries = get_outperforming_industries()
	if not industries:
		print("⚠️  No outperforming industries found. Exiting.")
		return False

	csv_path = ensure_full_universe_csv(refresh_full_universe, default_output_dir)
	header, rows = load_full_universe(csv_path)

	strong_rows = filter_rows_by_industry(header, rows, set(industries))
	print(f"✅ Filtered {len(strong_rows)} rows for strong industries")

	output_csv = os.path.join(default_output_dir, f"Watchlist.{WATCHLIST_NAME}.csv")
	save_csv(header, strong_rows, output_csv)

	grouped_txt = os.path.join(project_root, 'ImportToTV', f"{WATCHLIST_NAME}.txt")
	save_grouped_txt(header, strong_rows, grouped_txt)

	push_to_tradingview(grouped_txt, WATCHLIST_NAME)

	print("\n🎯 Ready to import into TradingView using import_to_tv.py")
	print(f"   Watchlist name: {WATCHLIST_NAME}")
	print(f"   Symbols file: {grouped_txt}")
	return True


def main():
	parser = argparse.ArgumentParser(description="Build strong industry groups watchlist from StockScans")
	parser.add_argument("--refresh-full-universe", action="store_true", help="Re-fetch full_universe.csv before filtering")
	parser.add_argument("--output", help="Custom output directory for CSV (default: StockScansDownloadedFiles)")
	args = parser.parse_args()

	print(f"{'='*80}")
	print(f"🚀 Strong Industry Groups Builder")
	print(f"{'='*80}")
	print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

	try:
		success = run(args.refresh_full_universe, args.output)
		if success:
			print("🎉 Completed successfully")
		else:
			print("⚠️  Completed with no data")
	except Exception as exc:
		print(f"❌ Failed: {exc}")


if __name__ == "__main__":
	main()

