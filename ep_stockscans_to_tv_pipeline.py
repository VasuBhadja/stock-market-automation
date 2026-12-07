"""
Earnings Power (EP) StockScans to TradingView Pipeline
=====================================================

PIPELINE OVERVIEW:
This script automates a complete workflow to identify and import high-growth companies
from StockScans to TradingView based on earnings power metrics.

WORKFLOW STAGES:
================

STAGE 1: StockScans API Data Collection
---------------------------------------
Purpose: Fetch comprehensive financial data from StockScans for all companies meeting
         a minimum market cap threshold
Input: 
  - StockScans authentication cookies (config/cookies/stockscans_cookie.txt)
  - Configuration parameters (config/ep_stockscans_to_TV_pipeline.csv):
    * ResultDate: Date for filtering results
    * Market_Cap_Minimum: Minimum market cap threshold

API Details:
  - Endpoint: https://www.stockscans.in/api/scans/result/run
  - Method: POST
  - Authentication: Cookie-based (authtoken)
    - Response Type: JSON with `resultTables` entries containing metaRatios and resultTable blocks
    - Pagination: offset parameter advances by the number of result entries returned

Process:
  - Makes multiple API calls incrementing offset by 20 until all results retrieved
    - Extracts consolidated (C) results from response when available, otherwise falls back to standalone (S)
    - Resolves company IDs and display names from metaRatios

Output: In-memory collection of company data with growth metrics

STAGE 2: Financial Filtering Based on Growth Metrics
----------------------------------------------------
Purpose: Filter companies based on minimum thresholds for earnings growth
Configuration parameters (all from ep_stockscans_to_TV_pipeline.csv):
  - Revenue_QOQ_Min: Minimum Quarter-over-Quarter revenue growth %
  - Revenue_YOY_Min: Minimum Year-over-Year revenue growth %
  - Operating_Profit_QOQ_Min: Min Q-o-Q operating profit growth %
  - Operating_Profit_YOY_Min: Min Y-o-Y operating profit growth %
  - PAT_QOQ_Min: Minimum Q-o-Q net profit (PAT) growth %
  - PAT_YOY_Min: Minimum Y-o-Y net profit growth %
  - EPS_QOQ_Min: Minimum Q-o-Q EPS growth %
  - EPS_YOY_Min: Minimum Y-o-Y EPS growth %

Filtering Logic:
  - For each company's consolidated (C) results:
    * Growth metrics: QoQ and YoY values from the result table
      * Applies minimum threshold filters across revenue, operating profit, PAT, and EPS
  - Company is INCLUDED only if ALL metrics meet their respective minimums
  - Null/missing values are treated as filtering-out the company

Output: List of company names that passed all filters

STAGE 3: Create Filtered Results File
------------------------------------
Purpose: Export filtered company names in TradingView-compatible format
Output File: ImportToTV/filtered_ep.txt
Format: ###YYYYMMDD,NSE:SYMBOL1,NSE:SYMBOL2,NSE:SYMBOL3,...
Example: ###06/02/2026,NSE:RELIANCE,NSE:INFY,NSE:TCS,...

STAGE 4: Import to TradingView
-----------------------------
Purpose: Add filtered companies to TradingView watchlist
Process: Calls import_to_tv.py script with:
  - Watchlist argument: From config (TV_Watchlist parameter, e.g., "EP")
  - No --clear-watchlist flag (append mode)
  
Output: Companies added to TradingView watchlist without clearing existing data

KEY FEATURES:
=============
✅ Automated multi-page API scraping with proper offset handling
✅ Cookie-based authentication for StockScans
✅ Flexible growth metric filtering with configurable thresholds
✅ Consolidated financial metrics focus (ignoring standalone results)
✅ Clean, readable code with comprehensive error handling
✅ Integration with existing TradingView import infrastructure
✅ Date-stamped output for tracking filtering date
✅ No watchlist clearing (safe append mode)

DEPENDENCIES:
=============
- requests: For API calls
- pandas: For data handling
- config/cookiemanager.py: Cookie management
- ImportToTV/import_to_tv.py: TradingView import

ERROR HANDLING:
===============
- API connection failures logged with details
- JSON parse errors caught and reported
- Missing config parameters validated at startup
- Growth metric validation with null-value handling
"""

import requests
import json
import sys
import os
import subprocess
import csv
from datetime import datetime
import time

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.cookiemanager import get_cookies


def get_ep_cache_path():
    """Return cache file path for EP growth scan data."""
    return os.path.join(
        os.path.dirname(__file__),
        'StockScansDownloadedFiles',
        'ep_growth_scan_cache.csv'
    )


def save_companies_cache(companies):
    """Persist latest successful growth scan rows for 429 fallback runs."""
    if not companies:
        return

    cache_path = get_ep_cache_path()
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)

    # Build stable field order: common keys first, then remaining keys alphabetically.
    preferred = [
        'companyId', 'Name', 'Market Capitalization',
        'Revenue Growth QoQ', 'Revenue Growth YoY',
        'Operating Profit Growth QoQ', 'Operating Profit Growth YoY',
        'PAT Growth QoQ', 'PAT Growth YoY',
        'EPS Growth QoQ', 'EPS Growth YoY', 'EPS Growth TTM'
    ]
    all_keys = set()
    for row in companies:
        if isinstance(row, dict):
            all_keys.update(row.keys())

    fieldnames = [k for k in preferred if k in all_keys]
    fieldnames.extend(sorted(k for k in all_keys if k not in fieldnames))

    try:
        with open(cache_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(companies)
        print_info(f"Saved EP cache with {len(companies)} rows: {cache_path}")
    except Exception as e:
        print_warning(f"Could not save EP cache: {e}")


def load_companies_cache():
    """Load cached growth scan rows when live API is rate-limited."""
    cache_path = get_ep_cache_path()
    if not os.path.exists(cache_path):
        return []

    try:
        with open(cache_path, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        print_warning(f"Using cached EP data ({len(rows)} rows) due to API rate limit: {cache_path}")
        return rows
    except Exception as e:
        print_warning(f"Could not load EP cache: {e}")
        return []


def load_companies_from_full_universe_csv():
    """Load local full_universe.csv as a last-resort offline fallback."""
    csv_path = os.path.join(
        os.path.dirname(__file__),
        'StockScansDownloadedFiles',
        'full_universe.csv'
    )

    if not os.path.exists(csv_path):
        return []

    try:
        with open(csv_path, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        if rows:
            print_warning(
                f"Using offline full_universe.csv ({len(rows)} rows) due to API rate limit: {csv_path}"
            )
        return rows
    except Exception as e:
        print_warning(f"Could not load full_universe.csv fallback: {e}")
        return []

# Color codes for terminal output
class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_header(text):
    """Print section header"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.CYAN}{text}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.CYAN}{'='*70}{Colors.END}\n")

def print_success(text):
    """Print success message"""
    print(f"{Colors.GREEN}[OK] {text}{Colors.END}")

def print_error(text):
    """Print error message"""
    print(f"{Colors.RED}[ERR] {text}{Colors.END}")

def print_info(text):
    """Print info message"""
    print(f"{Colors.CYAN}[INFO] {text}{Colors.END}")

def print_warning(text):
    """Print warning message"""
    print(f"{Colors.YELLOW}[WARN] {text}{Colors.END}")


def parse_float(value):
    """Safely convert a value to float, returning None for blanks or invalid values."""
    if value is None:
        return None

    try:
        if isinstance(value, str):
            value = value.replace(',', '').strip()
            if not value or value.lower() in {'none', 'null'}:
                return None
        return float(value)
    except (ValueError, TypeError):
        return None


def normalize_result_table_entry(entry):
    """Flatten a StockScans results/scan response item into the pipeline row shape."""
    if not isinstance(entry, dict):
        return None

    meta = entry.get('metaRatios') or {}
    result_tables = entry.get('resultTable') or {}

    chosen_source = None
    chosen_table = None

    fundamentals_source = meta.get('Fundamentals Source')
    if fundamentals_source in result_tables and isinstance(result_tables.get(fundamentals_source), list):
        chosen_source = fundamentals_source
        chosen_table = result_tables.get(fundamentals_source)
    else:
        for candidate in ('C', 'S'):
            if isinstance(result_tables.get(candidate), list):
                chosen_source = candidate
                chosen_table = result_tables.get(candidate)
                break

    normalized = {
        'companyId': entry.get('companyId', 'UNKNOWN'),
        'Name': meta.get('Name', entry.get('companyId', 'UNKNOWN')),
        'Market Capitalization': meta.get('Market Capitalization'),
        'Last Result Date': meta.get('Last Result Date'),
        'Fundamentals Source': chosen_source or fundamentals_source,
    }

    if entry.get('quarterDate') is not None:
        normalized['quarterDate'] = entry.get('quarterDate')

    if not chosen_table or len(chosen_table) < 2:
        return normalized

    metric_rows = {}
    for row in chosen_table[1:]:
        if not isinstance(row, list) or not row:
            continue
        metric_rows[str(row[0]).strip().lower()] = row

    for metric_name in ('Revenue', 'Operating Profit', 'PAT', 'EPS'):
        row = metric_rows.get(metric_name.lower())
        if not row:
            continue

        normalized[f'{metric_name} Growth YoY'] = parse_float(row[1]) if len(row) > 1 else None
        normalized[f'{metric_name} Growth QoQ'] = parse_float(row[2]) if len(row) > 2 else None

    return normalized

def load_config():
    """
    Load configuration from ep_stockscans_to_TV_pipeline.csv
    
    Returns:
        dict: Configuration parameters
    """
    config_path = os.path.join(os.path.dirname(__file__), 'config', 'ep_stockscans_to_TV_pipeline.csv')
    
    if not os.path.exists(config_path):
        print_error(f"Config file not found: {config_path}")
        sys.exit(1)
    
    config = {}
    try:
        with open(config_path, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    key, value = line.split('=', 1)
                    config[key.strip()] = value.strip()
    except Exception as e:
        print_error(f"Failed to read config file: {e}")
        sys.exit(1)
    
    # Validate required parameters
    required_params = [
        'ResultDate', 'Market_Cap_Minimum',
        'Revenue_QOQ_Min', 'Revenue_YOY_Min',
        'Operating_Profit_QOQ_Min', 'Operating_Profit_YOY_Min',
        'PAT_QOQ_Min', 'PAT_YOY_Min',
        'EPS_QOQ_Min', 'EPS_YOY_Min',
        'TV_Watchlist'
    ]
    
    missing = [p for p in required_params if p not in config]
    if missing:
        print_error(f"Missing config parameters: {', '.join(missing)}")
        sys.exit(1)
    
    # Convert numeric parameters
    try:
        config['Market_Cap_Minimum'] = float(config['Market_Cap_Minimum'])
        config['Revenue_QOQ_Min'] = float(config['Revenue_QOQ_Min'])
        config['Revenue_YOY_Min'] = float(config['Revenue_YOY_Min'])
        config['Operating_Profit_QOQ_Min'] = float(config['Operating_Profit_QOQ_Min'])
        config['Operating_Profit_YOY_Min'] = float(config['Operating_Profit_YOY_Min'])
        config['PAT_QOQ_Min'] = float(config['PAT_QOQ_Min'])
        config['PAT_YOY_Min'] = float(config['PAT_YOY_Min'])
        config['EPS_QOQ_Min'] = float(config['EPS_QOQ_Min'])
        config['EPS_YOY_Min'] = float(config['EPS_YOY_Min'])
    except ValueError as e:
        print_error(f"Invalid numeric parameter in config: {e}")
        sys.exit(1)

    watchlists = [item.strip() for item in config['TV_Watchlist'].split(',') if item.strip()]
    if not watchlists:
        print_error("TV_Watchlist must contain at least one watchlist name")
        sys.exit(1)

    config['TV_Watchlists'] = watchlists
    config['TV_Watchlist'] = watchlists[0]
    
    return config

def fetch_stockscans_data(cookies, config):
    """
    Fetch company data from StockScans API using pagination.
    Makes multiple API calls until the API returns an empty result page or its total is reached.
    
    Args:
        cookies (dict): Authentication cookies
        config (dict): Configuration parameters
    
    Returns:
        list: List of company data dictionaries
    """
    api_url = "https://www.stockscans.in/api/scans/result/run"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Origin': 'https://www.stockscans.in',
        'Referer': 'https://www.stockscans.in/scans/new?industry=Miscellaneous&filters='
    }
    
    all_companies = []
    offset = 0
    total_companies = None
    max_retries = 5
    
    print_info(f"Starting API fetch with Market Cap >= {config['Market_Cap_Minimum']}")
    print_info(f"Result Date: {config['ResultDate']}")
    
    while True:
        payload = {
            "scan": {
                "filters": [
                    {
                        "left": "Market Capitalization ",
                        "right": format(config['Market_Cap_Minimum'], 'g'),
                        "sign": ">="
                    }
                ],
                "index": [],
                "industry": [],
                "watchlistIds": []
            },
            "order": "desc",
            "orderBy": "Last Result Date",
            "offset": offset,
            "resultDate": "",
            "searchCompany": "",
            "documentType": "",
            "quarter": None
        }
        
        try:
            print_info(f"Fetching offset {offset}...")
            response = None
            for attempt in range(max_retries + 1):
                response = requests.post(api_url, json=payload, cookies=cookies, headers=headers, timeout=30)

                if response.status_code == 200:
                    break

                if response.status_code in (429, 500, 502, 503, 504) and attempt < max_retries:
                    wait_seconds = min(2 ** attempt, 20)
                    print_warning(
                        f"API returned HTTP {response.status_code} at offset {offset}. "
                        f"Retrying in {wait_seconds}s (attempt {attempt + 1}/{max_retries})..."
                    )
                    time.sleep(wait_seconds)
                    continue

                error_detail = (
                    f"API Error at offset {offset}: HTTP {response.status_code}. "
                    f"Fetched {len(all_companies)} of "
                    f"{total_companies if total_companies is not None else 'an unknown number of'} "
                    "companies so far."
                )
                if response.status_code == 401:
                    error_detail += (
                        " The StockScans authtoken is expired or unauthorized; "
                        "refresh config/cookies/stockscans_cookie.txt."
                    )
                print_error(error_detail)
                print_error(f"Response: {response.text[:200]}")

                if response.status_code == 429 and not all_companies:
                    cached = load_companies_cache()
                    if cached:
                        return cached

                    offline_rows = load_companies_from_full_universe_csv()
                    if offline_rows:
                        return offline_rows

                raise RuntimeError(
                    f"{error_detail} Refusing to continue with incomplete results."
                )
            
            data = response.json()
            
            result_tables = data.get('resultTables', [])

            if total_companies is None and data.get('total') is not None:
                try:
                    total_companies = int(data['total'])
                except (TypeError, ValueError):
                    print_warning(f"Ignoring invalid API total value: {data['total']!r}")
                if total_companies is not None:
                    print_info(f"Total companies matching filter: {total_companies}")

            if not isinstance(result_tables, list):
                print_error("Invalid API response: 'resultTables' is not a list")
                break

            if not result_tables:
                print_info(f"No more companies at offset {offset}")
                if total_companies is not None and len(all_companies) < total_companies:
                    raise RuntimeError(
                        f"StockScans returned no more results at offset {offset}, but "
                        f"only {len(all_companies)} of {total_companies} companies were fetched."
                    )
                break

            batch_companies = []
            for entry in result_tables:
                normalized = normalize_result_table_entry(entry)
                if normalized:
                    batch_companies.append(normalized)

            entries_in_batch = len(result_tables)
            companies_in_batch = len(batch_companies)
            all_companies.extend(batch_companies)
            print_success(f"Fetched {companies_in_batch} companies (Total so far: {len(all_companies)})")
            
            if total_companies is not None and offset + entries_in_batch >= total_companies:
                print_success(f"Fetched all {total_companies} companies")
                break
            
            # The endpoint accepts an offset but exposes no page-size parameter.
            # Advance using the raw page length and request another page until it is empty.
            offset += entries_in_batch
            
        except requests.exceptions.RequestException as e:
            raise RuntimeError(
                f"Request failed at offset {offset}; refusing to continue with "
                f"{len(all_companies)} potentially incomplete results: {e}"
            ) from e
        except json.JSONDecodeError as e:
            raise RuntimeError(
                f"Failed to parse response JSON at offset {offset}; refusing to "
                f"continue with {len(all_companies)} potentially incomplete results: {e}"
            ) from e
    
    if all_companies:
        save_companies_cache(all_companies)

    return all_companies

def extract_financial_value(result_table, row_index, col_index):
    """
    Safely extract a financial value from result table.
    
    Args:
        result_table (list): 2D array of financial data
        row_index (int): Row index
        col_index (int): Column index
    
    Returns:
        float or None: The value, or None if invalid/missing
    """
    try:
        if row_index < len(result_table) and col_index < len(result_table[row_index]):
            value = result_table[row_index][col_index]
            if value is None:
                return None
            return float(value)
    except (ValueError, TypeError, IndexError):
        return None
    return None

def filter_companies_by_growth(companies, config):
    """
    Filter companies based on minimum growth thresholds for key metrics.
    
    Only includes companies where ALL of the following conditions are met:
    - Revenue QoQ >= threshold
    - Revenue YoY >= threshold
    - Operating Profit QoQ >= threshold
    - Operating Profit YoY >= threshold
    - PAT QoQ >= threshold
    - PAT YoY >= threshold
    - EPS QoQ >= threshold
    - EPS YoY >= threshold
    
    Uses consolidated (C) results only, analyzing growth columns (QoQ at index 4, YoY at index 5).
    
    Args:
        companies (list): List of company data from API
        config (dict): Configuration with growth thresholds
    
    Returns:
        list: Tuples of (company_id, company_name) that pass all filters
    """
    filtered_companies = []
    
    print_info(f"Applying growth filters to {len(companies)} companies...")
    
    skipped_market_cap = 0
    skipped_missing_metrics = 0

    columns_available = set()
    for company in companies:
        if isinstance(company, dict):
            columns_available.update(company.keys())

    def has_any_column(candidates):
        return any(col in columns_available for col in candidates)

    def first_metric_value(company, candidates):
        for col in candidates:
            if col in company:
                value = parse_float(company.get(col))
                if value is not None:
                    return value
        return None

    criteria = [
        ("Revenue QoQ", ["Revenue Growth QoQ"], config['Revenue_QOQ_Min']),
        ("Revenue YoY", ["Revenue Growth YoY"], config['Revenue_YOY_Min']),
        ("Operating Profit QoQ", ["Operating Profit Growth QoQ"], config['Operating_Profit_QOQ_Min']),
        ("Operating Profit YoY", ["Operating Profit Growth YoY"], config['Operating_Profit_YOY_Min']),
        ("PAT QoQ", ["PAT Growth QoQ"], config['PAT_QOQ_Min']),
        ("PAT YoY", ["PAT Growth YoY"], config['PAT_YOY_Min']),
        ("EPS QoQ", ["EPS Growth QoQ", "EPS Growth TTM", "EPS Growth YoY"], config['EPS_QOQ_Min']),
        ("EPS YoY", ["EPS Growth YoY", "EPS Growth TTM", "EPS Growth QoQ"], config['EPS_YOY_Min']),
    ]

    active_criteria = [c for c in criteria if has_any_column(c[1])]
    skipped_criteria = [c[0] for c in criteria if not has_any_column(c[1])]

    if active_criteria:
        print_info("Active growth filters: " + ", ".join(name for name, _, _ in active_criteria))
    if skipped_criteria:
        print_warning(
            "Skipped unavailable growth filters: " + ", ".join(skipped_criteria)
        )

    for company in companies:
        try:
            company_id = company.get('companyId', 'UNKNOWN')
            company_name = company.get('Name', company_id)
            last_result_date = company.get('Last Result Date')

            if last_result_date != config['ResultDate']:
                continue

            market_cap = parse_float(company.get('Market Capitalization'))
            if market_cap is None or market_cap < config['Market_Cap_Minimum']:
                skipped_market_cap += 1
                continue

            metric_values = []
            for _, candidates, _ in active_criteria:
                metric_values.append(first_metric_value(company, candidates))

            if any(v is None for v in metric_values):
                skipped_missing_metrics += 1
                continue

            passes = True
            for idx, (_, _, threshold) in enumerate(active_criteria):
                if metric_values[idx] < threshold:
                    passes = False
                    break

            if passes:
                filtered_companies.append((company_id, company_name))
        
        except Exception as e:
            print_warning(f"Error processing company: {e}")
            continue
    
    print_info(f"Skipped {skipped_market_cap} companies due to market cap filter")
    print_info(f"Skipped {skipped_missing_metrics} companies due to missing growth metrics")

    return filtered_companies

def create_filtered_file(filtered_companies, config):
    """
    Create the filtered file with company names in TradingView format.
    Uses the watchlist name from config so import_to_tv.py can find the correct watchlist.
    
    Format: ###DD/MM/YYYY,NSE:SYMBOL1,NSE:SYMBOL2,...
    
    Args:
        filtered_companies (list): List of (company_id, company_name) tuples
        config (dict): Configuration with result date and watchlist name
    
    Returns:
        str: Path to created file
    """
    # Convert date format from YYYY-MM-DD to DD/MM/YYYY
    date_parts = config['ResultDate'].split('-')
    date_str = f"{date_parts[2]}/{date_parts[1]}/{date_parts[0]}"
    
    # Extract company IDs (NSE:SYMBOL format)
    company_ids = [cid for cid, _ in filtered_companies]
    
    # Create content with date header and comma-separated symbols
    content = f"###{date_str}," + ",".join(company_ids)
    
    output_dir = os.path.join(os.path.dirname(__file__), 'ImportToTV')
    os.makedirs(output_dir, exist_ok=True)

    created_files = []
    for watchlist_name in config['TV_Watchlists']:
        output_path = os.path.join(output_dir, f'{watchlist_name}.txt')

        try:
            with open(output_path, 'w') as f:
                f.write(content)
            print_success(f"Created {watchlist_name}.txt with {len(company_ids)} companies")
            created_files.append(output_path)
        except Exception as e:
            print_error(f"Failed to create {watchlist_name}.txt: {e}")
            sys.exit(1)

    return created_files

def import_to_tradingview(watchlist_names):
    """
    Call import_to_tv.py to import filtered companies to one or more TradingView watchlists.
    
    Args:
        watchlist_names (list[str]): TradingView watchlist names from config
    
    Returns:
        bool: True if all imports successful
    """
    import_script = os.path.join(os.path.dirname(__file__), 'ImportToTV', 'import_to_tv.py')
    
    if not os.path.exists(import_script):
        print_error(f"import_to_tv.py not found at {import_script}")
        return False

    if isinstance(watchlist_names, str):
        watchlist_names = [watchlist_names]
    
    try:
        all_success = True
        for watchlist_name in watchlist_names:
            print_info(f"Importing to watchlist '{watchlist_name}'...")

            result = subprocess.run(
                [sys.executable, import_script, watchlist_name],
                capture_output=True,
                text=True,
                timeout=120
            )

            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print_warning(result.stderr)

            if result.returncode == 0:
                print_success(f"Successfully imported to TradingView watchlist '{watchlist_name}'")
            else:
                print_error(f"Import failed for watchlist '{watchlist_name}' with return code {result.returncode}")
                all_success = False

        return all_success
    
    except subprocess.TimeoutExpired:
        print_error("Import script timed out")
        return False
    except Exception as e:
        print_error(f"Failed to run import script: {e}")
        return False

def main():
    """Main pipeline execution"""
    print_header("EARNINGS POWER (EP) STOCKSCANS TO TRADINGVIEW PIPELINE")
    
    # Stage 1: Load configuration
    print_header("STAGE 1: Loading Configuration")
    config = load_config()
    print_success("Configuration loaded successfully")
    print_info(f"  Result Date: {config['ResultDate']}")
    print_info(f"  Market Cap Minimum: {config['Market_Cap_Minimum']}")
    print_info(f"  TV Watchlists: {', '.join(config['TV_Watchlists'])}")
    
    # Stage 2: Load cookies
    print_header("STAGE 2: Loading StockScans Cookies")
    try:
        cookies = get_cookies('stockscans')
        print_success("StockScans cookies loaded")
    except SystemExit:
        print_error("Failed to load StockScans cookies")
        sys.exit(1)
    
    # Stage 3: Fetch data from StockScans API
    print_header("STAGE 3: Fetching Data from StockScans API")
    try:
        companies = fetch_stockscans_data(cookies, config)
    except RuntimeError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Fetched {len(companies)} companies from StockScans API")
    
    if not companies:
        print_warning("No companies fetched from API. Exiting.")
        sys.exit(1)
    
    # Stage 4: Filter by growth metrics
    print_header("STAGE 4: Filtering by Growth Metrics")
    filtered = filter_companies_by_growth(companies, config)
    print_success(f"Filtered to {len(filtered)} companies meeting all growth criteria")
    
    if not filtered:
        print_warning("No companies passed the growth filters.")
        sys.exit(0)
    
    # Display filtered companies
    print_info("Filtered companies:")
    for company_id, company_name in filtered[:10]:  # Show first 10
        print(f"    {company_id} - {company_name}")
    if len(filtered) > 10:
        print(f"    ... and {len(filtered) - 10} more")
    
    # Stage 5: Create filtered file
    print_header("STAGE 5: Creating Filtered Results File")
    create_filtered_file(filtered, config)
    
    # Stage 6: Import to TradingView
    print_header("STAGE 6: Importing to TradingView")
    success = import_to_tradingview(config['TV_Watchlists'])
    
    # Summary
    print_header("PIPELINE COMPLETED")
    if success:
        print_success(f"Pipeline completed successfully!")
        print_success(f"Imported {len(filtered)} filtered companies to watchlists '{', '.join(config['TV_Watchlists'])}'")
    else:
        print_warning("Pipeline completed with warnings - check TradingView import status")

if __name__ == "__main__":
    main()
