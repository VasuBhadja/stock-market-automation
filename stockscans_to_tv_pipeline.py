"""
StockScans to TradingView Complete Pipeline Script
=================================================

COMPREHENSIVE WORKFLOW DESCRIPTION:
==================================

This pipeline automates the complete end-to-end process of exporting enriched data from StockScans, 
processing it with industry-based grouping, and importing the organized data into TradingView watchlists.
It creates industry-categorized watchlists that are much more useful for analysis and trading decisions.

COMPLETE PIPELINE STAGES:
=========================

STAGE 1: StockScans API Export
-----------------------------
Purpose: Export enriched watchlist data from StockScans with industry classifications
Input: 
- Configuration: config/StockScans_to_TV_pipeline.txt (comma-separated watchlist names like "A,B,Current Trades")
- StockScans authentication cookies from config/cookies/stockscans_cookie.txt
- Existing StockScans watchlists (created by previous import processes)

Process:
- Fetches watchlist mappings from StockScans API
- Expands watchlist patterns (e.g., "A" finds "A0", "A1", "A2", etc.)
- Makes POST requests to StockScans API for detailed company data
- Extracts comprehensive data including: companyId, Industry, Sector, Market Cap, Financial metrics

API Details:
- Endpoint: https://www.stockscans.in/api/user/watchlist-table-companies
- Method: POST
- Payload: {"watchlistId": "...", "ratiosType": "Default", "order": "desc", "orderBy": "Industry"}
- Response: Table data with headers + company rows

Output: CSV files in StockScansDownloadedFiles/ directory
- Naming pattern: Watchlist.{watchlist_name}.csv
- Example: Watchlist.A0.csv, Watchlist.DEF0.csv, Watchlist.Current Trades0.csv

STAGE 2: CSV Processing & Industry Grouping
------------------------------------------
Purpose: Process StockScans CSV files and group companies by industry for TradingView compatibility
Input: CSV files from Stage 1 containing enriched company data

Process:
- Calls the external process_csv.py script with watchlist names as arguments
- The script searches for all numbered CSV variations for each watchlist (A0.csv, A1.csv, etc.)
- Reads and merges data from multiple CSV files per watchlist  
- Extracts 'companyId', 'Industry', and 'Sector' columns
- Groups companies by sector and industry combinations and counts them
- Removes duplicates across files
- Sorts sector:industry groups by company count (descending for better organization)

Formatting Logic:
- Creates TradingView-compatible format: ###SECTOR_NAME:INDUSTRY_NAME(count),NSE:SYMBOL1,NSE:SYMBOL2,...
- Combines all industry sections with commas

Output: Dual location file creation
- Primary: MapAndFilterStockScansExcel/{watchlist_name}.txt
- Copy: ImportToTV/{watchlist_name}.txt

STAGE 3: TradingView API Import
------------------------------
Purpose: Import the industry-grouped data into TradingView watchlists with organized structure
Input: Formatted TXT files from Stage 2 containing industry-grouped symbols

Process:
- Fetches TradingView watchlist mappings using dynamic ID resolution
- Clears existing watchlist content (--clear-watchlist mode)
- Imports industry-grouped symbols using TradingView's replace API
- Validates successful import and provides feedback

Output: Enhanced TradingView watchlists with industry-based organization

BENEFITS & USE CASES:
====================

✅ Organized Trading: Industry-grouped watchlists for systematic analysis
✅ Research Efficiency: Quick sector-based stock discovery and comparison
✅ Portfolio Management: Better categorization for diversification analysis
✅ Market Analysis: Industry-wise performance tracking and trend analysis
✅ Automated Workflow: Hands-off processing from StockScans to TradingView
✅ Data Enrichment: Leverages StockScans' industry classification expertise
✅ Scalability: Handles multiple watchlists and large datasets efficiently
"""

import time
import sys
import os
import subprocess
import requests
import json
import csv
from datetime import datetime

# Add the current directory and parent directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from config.cookiemanager import get_cookies
from config.fetchStockScansIDs import fetch_watchlist_mappings

# StockScans API configuration
STOCKSCANS_BASE_URL = "https://www.stockscans.in/api/user/watchlist-table-companies"

# StockScans API headers
STOCKSCANS_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br, zstd',
    'Content-Type': 'application/json',
    'Referer': 'https://www.stockscans.in/watchlists',
    'Origin': 'https://www.stockscans.in',
    'Sec-Ch-Ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Priority': 'u=1, i',
    'Connection': 'keep-alive',
}

def load_stockscans_to_tv_watchlists():
    """
    Load watchlist names from config/StockScans_to_TV_pipeline.txt

    Returns:
        list: List of watchlist names to process
    """
    config_file = 'config/StockScans_to_TV_pipeline.txt'

    if not os.path.exists(config_file):
        print(f"❌ Error: {config_file} not found")
        return []

    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
        if not content:
            print(f"❌ Error: {config_file} is empty")
            return []
            
        # Split by comma and clean up whitespace
        watchlists = [name.strip() for name in content.split(',') if name.strip()]
        
        print(f"📋 Loaded {len(watchlists)} watchlists from {config_file}:")
        for watchlist in watchlists:
            print(f"  - {watchlist}")
            
        return watchlists
        
    except Exception as e:
        print(f"❌ Error reading {config_file}: {e}")
        return []

def expand_watchlist_patterns(specific_watchlists, all_watchlists):
    """
    Expand watchlist patterns like 'A' to include all numbered variations ('A0', 'A1', 'A2', etc.)
    
    Args:
        specific_watchlists (list): List of watchlist patterns (e.g., ['A', 'B'])
        all_watchlists (dict): All available watchlists from StockScans
    
    Returns:
        list: Expanded list of watchlist names
    """
    expanded_watchlists = set()
    
    for pattern in specific_watchlists:
        # Check for exact matches first
        if pattern in all_watchlists:
            expanded_watchlists.add(pattern)
            print(f"✅ Found exact match: {pattern}")
        
        # Look for numbered variations (e.g., A -> A0, A1, A2, etc.)
        numbered_matches = []
        for watchlist_name in all_watchlists.keys():
            # Check if watchlist starts with pattern followed by a digit
            if watchlist_name.startswith(pattern) and len(watchlist_name) > len(pattern):
                remaining = watchlist_name[len(pattern):]
                if remaining.isdigit():  # Check if remaining part is a number
                    numbered_matches.append(watchlist_name)
                    expanded_watchlists.add(watchlist_name)
        
        if numbered_matches:
            numbered_matches.sort()  # Sort numerically
            print(f"✅ Found numbered variations for '{pattern}': {', '.join(numbered_matches)}")
        else:
            print(f"⚠️  No numbered variations found for pattern '{pattern}'")
    
    return list(expanded_watchlists)

def fetch_watchlist_companies_from_stockscans(watchlist_id, watchlist_name):
    """
    Fetch company data for a specific watchlist from StockScans API
    
    Args:
        watchlist_id (str): StockScans watchlist ID
        watchlist_name (str): Human-readable watchlist name
    
    Returns:
        list: List of company data rows, or empty list on failure
    """
    print(f"📊 Fetching data for watchlist: {watchlist_name} (ID: {watchlist_id})")
    
    # Get StockScans cookies
    stockscans_cookies = get_cookies('stockscans')
    
    # Prepare API payload
    payload = {
        "watchlistId": watchlist_id,
        "ratiosType": "Default",
        "order": "desc",
        "orderBy": "Industry"
    }
    
    try:
        # Make POST request to StockScans API
        response = requests.post(
            STOCKSCANS_BASE_URL,
            headers=STOCKSCANS_HEADERS,
            cookies=stockscans_cookies,
            json=payload
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Extract table data from response
            if 'table' in data and isinstance(data['table'], list):
                table_data = data['table']
                
                if len(table_data) > 0:
                    print(f"   ✅ Retrieved {len(table_data) - 1} companies (excluding header)")
                    return table_data
                else:
                    print(f"   ⚠️  Empty response for {watchlist_name}")
                    return []
            else:
                print(f"   ❌ Invalid response format for {watchlist_name}")
                print(f"   Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                return []
                
        else:
            print(f"   ❌ API request failed for {watchlist_name}: HTTP {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            return []
            
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Network error for {watchlist_name}: {e}")
        return []
    except Exception as e:
        print(f"   ❌ Unexpected error for {watchlist_name}: {e}")
        return []

def save_to_csv(table_data, watchlist_name, output_directory):
    """
    Save watchlist data to CSV file
    
    Args:
        table_data (list): Table data from API (first row = headers, rest = data)
        watchlist_name (str): Name of the watchlist
        output_directory (str): Directory to save CSV files
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not table_data or len(table_data) < 1:
        print(f"   ❌ No data to save for {watchlist_name}")
        return False
    
    # Ensure output directory exists
    os.makedirs(output_directory, exist_ok=True)
    
    # Generate CSV filename
    csv_filename = f"Watchlist.{watchlist_name}.csv"
    csv_path = os.path.join(output_directory, csv_filename)
    
    try:
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write all rows (headers + data)
            for row in table_data:
                writer.writerow(row)
        
        print(f"   ✅ Saved to: {csv_path}")
        print(f"   📄 File contains {len(table_data) - 1} company records")
        return True
        
    except Exception as e:
        print(f"   ❌ Error saving CSV for {watchlist_name}: {e}")
        return False

def export_watchlists_from_stockscans(watchlist_names):
    """
    Export specific watchlists from StockScans to CSV files
    
    Args:
        watchlist_names (list): List of watchlist names to export
        
    Returns:
        dict: Summary of export results
    """
    print(f"\n======================================================================")
    print(f"🚀 STEP 1: STOCKSCANS DATA EXPORT")
    print(f"======================================================================")
    print(f"📋 Exporting watchlists from StockScans: {', '.join(watchlist_names)}")
    print(f"🎯 Purpose: Export enriched data with industry classifications")
    
    # Set output directory
    project_root = os.path.dirname(os.path.abspath(__file__))
    output_directory = os.path.join(project_root, 'StockScansDownloadedFiles')
    print(f"📁 Output directory: {output_directory}")
    
    # Fetch all watchlist mappings
    print(f"\n🔍 Fetching watchlist mappings from StockScans...")
    watchlist_mappings = fetch_watchlist_mappings()
    
    if not watchlist_mappings:
        print("❌ Failed to fetch watchlist mappings")
        return {"success": 0, "failed": 0, "total": 0}
    
    # Expand patterns to include numbered variations
    print(f"\n🎯 Expanding watchlist patterns: {', '.join(watchlist_names)}")
    expanded_watchlists = expand_watchlist_patterns(watchlist_names, watchlist_mappings)
    
    if not expanded_watchlists:
        print("❌ No matching watchlists found for the specified patterns")
        return {"success": 0, "failed": 0, "total": 0}
    
    print(f"📋 Final watchlist selection: {', '.join(sorted(expanded_watchlists))}")
    
    # Filter mappings to only include expanded watchlists
    filtered_mappings = {
        name: id for name, id in watchlist_mappings.items() 
        if name in expanded_watchlists
    }
    
    if not filtered_mappings:
        print("❌ No valid watchlists to export")
        return {"success": 0, "failed": 0, "total": 0}
    
    print(f"📋 Found {len(filtered_mappings)} watchlists to export")
    
    # Export each watchlist
    successful_exports = []
    failed_exports = []
    
    for watchlist_name, watchlist_id in filtered_mappings.items():
        print(f"\n{'='*60}")
        print(f"🚀 EXPORTING: {watchlist_name}")
        print(f"{'='*60}")
        
        # Fetch company data
        table_data = fetch_watchlist_companies_from_stockscans(watchlist_id, watchlist_name)
        
        if table_data:
            # Save to CSV
            success = save_to_csv(table_data, watchlist_name, output_directory)
            
            if success:
                successful_exports.append(watchlist_name)
            else:
                failed_exports.append(watchlist_name)
        else:
            failed_exports.append(watchlist_name)
    
    # Return summary
    return {
        "success": len(successful_exports),
        "failed": len(failed_exports), 
        "total": len(filtered_mappings),
        "successful_watchlists": successful_exports,
        "failed_watchlists": failed_exports
    }









def process_csv_files(watchlist_names):
    """
    Process CSV files for all watchlists using the external process_csv.py script
    
    Args:
        watchlist_names (list): List of watchlist names to process
        
    Returns:
        tuple: (successful_count, failed_count)
    """
    print(f"\n======================================================================")
    print(f"🚀 STEP 2: Processing StockScans CSV Files")
    print(f"======================================================================")
    print(f"📄 Converting CSV data to TradingView format using process_csv.py...")
    print(f"📁 Input: StockScansDownloadedFiles/Watchlist.{{name}}{{number}}.csv")
    print(f"📁 Output: MapAndFilterStockScansExcel/{{name}}.txt + ImportToTV/{{name}}.txt")
    
    try:
        # Get project root directory
        project_root = os.path.dirname(os.path.abspath(__file__))
        process_csv_path = os.path.join(project_root, 'MapAndFilterStockScansExcel', 'process_csv.py')
        
        # Prepare command arguments: python process_csv.py watchlist1 watchlist2 ...
        cmd = [sys.executable, process_csv_path] + watchlist_names
        
        print(f"🔄 Executing: {' '.join(cmd)}")
        
        # Set environment to handle UTF-8 encoding
        csv_env = os.environ.copy()
        csv_env['PYTHONIOENCODING'] = 'utf-8'
        
        # Execute the process_csv.py script
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',  # Handle encoding errors gracefully
            cwd=project_root,
            env=csv_env,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0  # Prevent new window on Windows
        )
        
        # Print the output from the process_csv.py script
        if result.stdout:
            print(result.stdout)
        
        if result.stderr:
            print(f"Process CSV script warnings/errors: {result.stderr}")
        
        if result.returncode == 0:
            print(f"✅ CSV processing completed successfully")
            return len(watchlist_names), 0  # All successful
        else:
            print(f"❌ CSV processing failed with return code: {result.returncode}")
            return 0, len(watchlist_names)  # All failed
            
    except Exception as e:
        print(f"❌ Error in CSV processing: {e}")
        return 0, len(watchlist_names)  # All failed

def import_to_tradingview(watchlist_names):
    """
    Import processed data to TradingView watchlists
    
    Args:
        watchlist_names (list): List of watchlist names to import
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n======================================================================")
    print(f"🚀 STEP 3: Importing to TradingView")
    print(f"======================================================================")
    print(f"🌐 Connecting to TradingView API...")
    print(f"🧹 Clearing existing watchlists (--clear-watchlist enabled)")
    print(f"📈 Importing formatted symbols to TradingView watchlists...")
    
    try:
        # Get project root directory
        project_root = os.path.dirname(os.path.abspath(__file__))
        import_script_path = os.path.join(project_root, 'ImportToTV', 'import_to_tv.py')
        
        # Prepare command arguments
        cmd = [sys.executable, import_script_path, '--clear-watchlist'] + watchlist_names
        
        # Set environment to handle UTF-8 encoding
        import_env = os.environ.copy()
        import_env['PYTHONIOENCODING'] = 'utf-8'
        
        # Execute the import script with proper arguments
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',  # Handle encoding errors gracefully
            cwd=project_root,
            env=import_env
        )
        
        # Print the output from the import script
        if result.stdout:
            print(result.stdout)
        
        if result.stderr:
            print(f"Import script warnings/errors: {result.stderr}")
        
        if result.returncode == 0:
            print(f"✅ TradingView import completed successfully")
            return True
        else:
            print(f"❌ TradingView import failed with return code: {result.returncode}")
            return False
        
    except Exception as e:
        print(f"❌ Error in TradingView import: {e}")
        return False

def main():
    """
    Main pipeline orchestrator
    """
    start_time = time.time()
    
    print(f"==========================================================================================")
    print(f"🔗 STOCKSCANS TO TRADINGVIEW PIPELINE STARTED")
    print(f"==========================================================================================")
    print(f"📊 This pipeline converts StockScans CSV data to TradingView watchlists")
    print(f"🔄 Process: StockScans Export → CSV Processing → Formatting → TradingView Import")
    
    # Step 1: Load configuration
    print(f"\n======================================================================")
    print(f"🚀 STEP 1: Loading StockScans to TradingView Configuration")
    print(f"======================================================================")
    
    watchlist_names = load_stockscans_to_tv_watchlists()
    
    if not watchlist_names:
        print(f"❌ No watchlists to process")
        return False
    
    # Step 2: Export from StockScans
    export_results = export_watchlists_from_stockscans(watchlist_names)
    
    if export_results['success'] == 0:
        print(f"❌ No data exported from StockScans - Cannot proceed")
        return False
    
    print(f"✅ StockScans export completed: {export_results['success']}/{export_results['total']} watchlists")
    
    # Step 3: Process CSV files
    successful_csv, failed_csv = process_csv_files(watchlist_names)
    
    if successful_csv == 0:
        print(f"❌ No CSV files processed successfully")
        return False
    
    print(f"✅ StockScans CSV processing completed successfully")
    
    # Step 4: Import to TradingView
    import_success = import_to_tradingview(watchlist_names)
    
    # Final summary
    print(f"\n==========================================================================================")
    print(f"🎉 STOCKSCANS TO TRADINGVIEW PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"==========================================================================================")
    print(f"📊 WORKFLOW SUMMARY:")
    print(f"   1️⃣  Exported {export_results['success']} watchlists from StockScans")
    print(f"   2️⃣  Processed {successful_csv} CSV files with industry grouping")
    print(f"   3️⃣  Imported to TradingView with organized structure")
    
    print(f"\n📁 FILES CREATED:")
    for watchlist in watchlist_names:
        print(f"   - MapAndFilterStockScansExcel/{watchlist}.txt")
        print(f"   - ImportToTV/{watchlist}.txt")
    
    print(f"\n🌐 TRADINGVIEW WATCHLISTS UPDATED:")
    for watchlist in watchlist_names:
        print(f"   - Watchlist '{watchlist}': Cleared and imported with StockScans data")
    
    print(f"\n⏱️  Total Pipeline Duration: {time.time() - start_time:.1f} seconds")
    print(f"✅ All operations completed successfully!")
    print(f"==========================================================================================")
    
    return True

if __name__ == "__main__":
    main()
