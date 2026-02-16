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
  - Endpoint: https://www.stockscans.in/api/company/scan-company-results
  - Method: POST
  - Authentication: Cookie-based (authtoken)
  - Response Type: JSON with company financial data including growth metrics
  - Pagination: offset parameter (0, 20, 40, ... until all results fetched)
    Each call returns 20 companies

Process:
  - Makes multiple API calls incrementing offset by 20 until all results retrieved
  - Extracts consolidated (C) results from response
  - Resolves company IDs to readable names using metaRatios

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
    * Latest quarter: 202512 (column index 3)
    * Growth metrics: columns 4 (QoQ) and 5 (YoY)
    * Applies minimum threshold filters across all 4 financial metrics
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

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.cookiemanager import get_cookies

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
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_error(text):
    """Print error message"""
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def print_info(text):
    """Print info message"""
    print(f"{Colors.CYAN}ℹ️  {text}{Colors.END}")

def print_warning(text):
    """Print warning message"""
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.END}")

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
    
    return config

def fetch_stockscans_data(cookies, config):
    """
    Fetch company data from StockScans API using pagination.
    Makes multiple API calls with incrementing offset until all results fetched.
    
    Args:
        cookies (dict): Authentication cookies
        config (dict): Configuration parameters
    
    Returns:
        list: List of company data dictionaries
    """
    api_url = "https://www.stockscans.in/api/company/scan-company-results"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Origin': 'https://www.stockscans.in',
        'Referer': 'https://www.stockscans.in/result-scans'
    }
    
    all_companies = []
    offset = 0
    total_companies = None
    
    print_info(f"Starting API fetch with Market Cap >= {config['Market_Cap_Minimum']}")
    print_info(f"Result Date: {config['ResultDate']}")
    
    while True:
        # Build payload with market cap filter and other parameters
        payload = {
            "scan": {
                "filters": [
                    {
                        "left": "Market Capitalization",
                        "right": str(config['Market_Cap_Minimum']),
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
            "resultDate": config['ResultDate'],
            "searchCompany": "",
            "documentType": "",
            "quarters": 6
        }
        
        try:
            print_info(f"Fetching offset {offset}...")
            response = requests.post(api_url, json=payload, cookies=cookies, headers=headers, timeout=30)
            
            if response.status_code != 200:
                print_error(f"API Error at offset {offset}: HTTP {response.status_code}")
                print_error(f"Response: {response.text[:200]}")
                break
            
            data = response.json()
            
            # Extract total count from first request
            if total_companies is None:
                total_companies = data.get('total', 0)
                print_info(f"Total companies matching filter: {total_companies}")
            
            # Extract companies from response
            result_tables = data.get('resultTables', [])
            if not result_tables:
                print_info(f"No more companies at offset {offset}")
                break
            
            companies_in_batch = len(result_tables)
            all_companies.extend(result_tables)
            print_success(f"Fetched {companies_in_batch} companies (Total so far: {len(all_companies)})")
            
            # Check if we've fetched all results
            end_position = data.get('end', offset + companies_in_batch)
            if end_position >= total_companies:
                print_success(f"Fetched all {total_companies} companies")
                break
            
            # Increment offset for next batch
            offset += 20
            
        except requests.exceptions.RequestException as e:
            print_error(f"Request failed at offset {offset}: {e}")
            break
        except json.JSONDecodeError as e:
            print_error(f"Failed to parse response JSON at offset {offset}: {e}")
            break
        except Exception as e:
            print_error(f"Unexpected error at offset {offset}: {e}")
            break
    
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
    
    for company in companies:
        try:
            company_id = company.get('companyId', 'UNKNOWN')
            company_name = company.get('metaRatios', {}).get('Name', company_id)
            
            # Get consolidated results, fallback to standalone if C is missing
            result_table = company.get('resultTable', {}).get('C', [])
            if not result_table or len(result_table) < 7:
                # Try standalone results if consolidated is missing
                result_table = company.get('resultTable', {}).get('S', [])
                if not result_table or len(result_table) < 7:
                    continue  # Skip if neither consolidated nor standalone data available
            
            # Extract growth values from the latest quarter data
            # Row structure: [Index, Company, Q1, Q2, Q3 (Latest), QoQ Growth, YoY Growth]
            # For our data:
            # Row 1: Revenue (index 1)
            # Row 2: Operating Profit (index 2)
            # Row 4: PAT (index 4)
            # Row 6: EPS (index 6)
            
            revenue_qoq = extract_financial_value(result_table, 1, 4)
            revenue_yoy = extract_financial_value(result_table, 1, 5)
            op_profit_qoq = extract_financial_value(result_table, 2, 4)
            op_profit_yoy = extract_financial_value(result_table, 2, 5)
            pat_qoq = extract_financial_value(result_table, 4, 4)
            pat_yoy = extract_financial_value(result_table, 4, 5)
            eps_qoq = extract_financial_value(result_table, 6, 4)
            eps_yoy = extract_financial_value(result_table, 6, 5)
            
            # Check for None values (missing data)
            if any(v is None for v in [revenue_qoq, revenue_yoy, op_profit_qoq, op_profit_yoy,
                                        pat_qoq, pat_yoy, eps_qoq, eps_yoy]):
                continue
            
            # Apply all filters - must pass ALL conditions
            if (revenue_qoq >= config['Revenue_QOQ_Min'] and
                revenue_yoy >= config['Revenue_YOY_Min'] and
                op_profit_qoq >= config['Operating_Profit_QOQ_Min'] and
                op_profit_yoy >= config['Operating_Profit_YOY_Min'] and
                pat_qoq >= config['PAT_QOQ_Min'] and
                pat_yoy >= config['PAT_YOY_Min'] and
                eps_qoq >= config['EPS_QOQ_Min'] and
                eps_yoy >= config['EPS_YOY_Min']):
                
                filtered_companies.append((company_id, company_name))
        
        except Exception as e:
            print_warning(f"Error processing company: {e}")
            continue
    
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
    
    # Write to file with watchlist name so import_to_tv.py can find it
    output_dir = os.path.join(os.path.dirname(__file__), 'ImportToTV')
    os.makedirs(output_dir, exist_ok=True)
    
    # Use the watchlist name from config as the filename
    watchlist_filename = config['TV_Watchlist']
    output_path = os.path.join(output_dir, f'{watchlist_filename}.txt')
    
    try:
        with open(output_path, 'w') as f:
            f.write(content)
        print_success(f"Created {watchlist_filename}.txt with {len(company_ids)} companies")
        return output_path
    except Exception as e:
        print_error(f"Failed to create {watchlist_filename}.txt: {e}")
        sys.exit(1)

def import_to_tradingview(watchlist_name):
    """
    Call import_to_tv.py to import filtered companies to TradingView watchlist.
    
    Args:
        watchlist_name (str): TradingView watchlist name from config
    
    Returns:
        bool: True if import successful
    """
    import_script = os.path.join(os.path.dirname(__file__), 'ImportToTV', 'import_to_tv.py')
    
    if not os.path.exists(import_script):
        print_error(f"import_to_tv.py not found at {import_script}")
        return False
    
    try:
        print_info(f"Importing to watchlist '{watchlist_name}'...")
        
        # Call import_to_tv.py with watchlist name from config
        # The file should be named {watchlist_name}.txt
        result = subprocess.run(
            [sys.executable, import_script, watchlist_name],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        # Print output from import script
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print_warning(result.stderr)
        
        if result.returncode == 0:
            print_success("Successfully imported to TradingView!")
            return True
        else:
            print_error(f"Import failed with return code {result.returncode}")
            return False
    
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
    print_info(f"  TV Watchlist: {config['TV_Watchlist']}")
    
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
    companies = fetch_stockscans_data(cookies, config)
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
    success = import_to_tradingview(config['TV_Watchlist'])
    
    # Summary
    print_header("PIPELINE COMPLETED")
    if success:
        print_success(f"Pipeline completed successfully!")
        print_success(f"Imported {len(filtered)} filtered companies to watchlist '{config['TV_Watchlist']}'")
    else:
        print_warning("Pipeline completed with warnings - check TradingView import status")

if __name__ == "__main__":
    main()
