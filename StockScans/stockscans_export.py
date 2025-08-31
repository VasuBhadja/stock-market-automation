"""
StockScans Watchlist Export Script
=================================

DESCRIPTION:
This script exports watchlist data from StockScans API to CSV files for further processing.
It fetches detailed company information for all watchlists and saves them in a structured format.

FUNCTIONALITY:
1. Fetches all available watchlist IDs using fetchStockScansIDs.py
2. For each watchlist, makes a POST request to get detailed company data
3. Extracts company symbols (e.g., NSE:APCOTEXIND) and industry information
4. Saves data to CSV files in StockScansDownloadedFiles/ directory

API ENDPOINT:
- URL: https://www.stockscans.in/api/user/watchlist-table-companies
- Method: POST
- Payload: {"watchlistId": "...", "ratiosType": "Default", "order": "desc", "orderBy": "Industry"}

INPUT SOURCE:
- StockScans cookies from config/cookies/stockscans_cookie.txt
- Watchlist IDs fetched dynamically from StockScans API

OUTPUT:
- CSV files in StockScansDownloadedFiles/ directory
- Naming pattern: Watchlist.{watchlist_name}.csv
- Columns: companyId, Fundamentals Source, Name, Industry, Sector, Market Capitalization, etc.

EXAMPLE WORKFLOW:
1. Fetch watchlists: {"Test": "3969e436c6da4960703ae4e8", "B-1": "c1f83a650fa5ae15b27f22a6"}
2. For each watchlist, get company data via API
3. Extract response table data (first row = headers, subsequent rows = company data)
4. Save to: StockScansDownloadedFiles/Watchlist.Test.csv, StockScansDownloadedFiles/Watchlist.B-1.csv

ERROR HANDLING:
- Network connection issues
- Invalid API responses
- Permission errors during file writing
- Missing or invalid cookies

DEPENDENCIES:
- requests: For API calls
- csv: For file writing
- config.cookiemanager: For authentication
- config.fetchStockScansIDs: For watchlist ID mapping
"""

import requests
import json
import csv
import os
import sys
import argparse
from datetime import datetime

# Add the parent directory to the path so we can import from config
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from config.cookiemanager import get_cookies
from config.fetchStockScansIDs import fetch_watchlist_mappings

# API configuration
BASE_URL = "https://www.stockscans.in/api/user/watchlist-table-companies"

# Load cookies at module level
cookies = get_cookies('stockscans')

# API headers
headers = {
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

def fetch_watchlist_companies(watchlist_id, watchlist_name):
    """
    Fetch company data for a specific watchlist from StockScans API
    
    Args:
        watchlist_id (str): StockScans watchlist ID
        watchlist_name (str): Human-readable watchlist name
    
    Returns:
        list: List of company data rows, or empty list on failure
    """
    print(f"📊 Fetching data for watchlist: {watchlist_name} (ID: {watchlist_id})")
    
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
            BASE_URL,
            headers=headers,
            cookies=cookies,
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

def export_all_watchlists(output_directory=None, specific_watchlists=None):
    """
    Export all watchlists or specific ones to CSV files
    
    Args:
        output_directory (str): Directory to save CSV files (default: StockScansDownloadedFiles)
        specific_watchlists (list): List of specific watchlist names/patterns to export (default: all)
                                   Patterns like 'A' will expand to 'A0', 'A1', 'A2', etc.
    
    Returns:
        dict: Summary of export results
    """
    if output_directory is None:
        # Default output directory
        project_root = os.path.dirname(os.path.dirname(__file__))
        output_directory = os.path.join(project_root, 'StockScansDownloadedFiles')
    
    print(f"📁 Output directory: {output_directory}")
    
    # Fetch all watchlist mappings
    print(f"\n🔍 Fetching watchlist mappings from StockScans...")
    watchlist_mappings = fetch_watchlist_mappings()
    
    if not watchlist_mappings:
        print("❌ Failed to fetch watchlist mappings")
        return {"success": 0, "failed": 0, "total": 0}
    
    # Filter watchlists if specific ones requested
    if specific_watchlists:
        print(f"\n🎯 Expanding watchlist patterns: {', '.join(specific_watchlists)}")
        
        # Expand patterns to include numbered variations
        expanded_watchlists = expand_watchlist_patterns(specific_watchlists, watchlist_mappings)
        
        if not expanded_watchlists:
            print("❌ No matching watchlists found for the specified patterns")
            return {"success": 0, "failed": 0, "total": 0}
        
        print(f"📋 Final watchlist selection: {', '.join(sorted(expanded_watchlists))}")
        
        # Filter mappings to only include expanded watchlists
        filtered_mappings = {
            name: id for name, id in watchlist_mappings.items() 
            if name in expanded_watchlists
        }
        
        watchlist_mappings = filtered_mappings
    
    if not watchlist_mappings:
        print("❌ No valid watchlists to export")
        return {"success": 0, "failed": 0, "total": 0}
    
    print(f"📋 Found {len(watchlist_mappings)} watchlists to export")
    
    # Export each watchlist
    successful_exports = []
    failed_exports = []
    
    for watchlist_name, watchlist_id in watchlist_mappings.items():
        print(f"\n{'='*60}")
        print(f"🚀 EXPORTING: {watchlist_name}")
        print(f"{'='*60}")
        
        # Fetch company data
        table_data = fetch_watchlist_companies(watchlist_id, watchlist_name)
        
        if table_data:
            # Save to CSV
            success = save_to_csv(table_data, watchlist_name, output_directory)
            
            if success:
                successful_exports.append(watchlist_name)
            else:
                failed_exports.append(watchlist_name)
        else:
            failed_exports.append(watchlist_name)
    
    # Summary
    return {
        "success": len(successful_exports),
        "failed": len(failed_exports),
        "total": len(watchlist_mappings),
        "successful_watchlists": successful_exports,
        "failed_watchlists": failed_exports
    }

def print_export_summary(results):
    """
    Print a detailed summary of export results
    
    Args:
        results (dict): Results from export_all_watchlists()
    """
    print(f"\n{'='*80}")
    print(f"📊 EXPORT SUMMARY")
    print(f"{'='*80}")
    print(f"✅ Successful exports: {results['success']}/{results['total']}")
    print(f"❌ Failed exports: {results['failed']}/{results['total']}")
    
    if results['successful_watchlists']:
        print(f"\n✅ Successfully exported:")
        for watchlist in results['successful_watchlists']:
            print(f"   - {watchlist}")
    
    if results['failed_watchlists']:
        print(f"\n❌ Failed to export:")
        for watchlist in results['failed_watchlists']:
            print(f"   - {watchlist}")
    
    if results['success'] > 0:
        print(f"\n📁 CSV files saved in: StockScansDownloadedFiles/")
        print(f"📝 File format: Watchlist.{{watchlist_name}}.csv")
        print(f"📊 Columns: companyId, Industry, Sector, Market Cap, Returns, etc.")
    
    print(f"{'='*80}")

def main():
    """
    Main function with command-line interface
    """
    parser = argparse.ArgumentParser(
        description="Export StockScans watchlist data to CSV files",
        epilog="""
Examples:
  python stockscans_export.py                    # Export all watchlists
  python stockscans_export.py A B                # Export A0,A1,A2... and B0,B1,B2... (if they exist)
  python stockscans_export.py Test B-1           # Export exact matches: Test and B-1
  python stockscans_export.py --output ./data    # Custom output directory
        """
    )
    parser.add_argument(
        'watchlists', 
        nargs='*', 
        help='Specific watchlist names/patterns to export (default: all watchlists). '
             'Patterns like "A" will expand to include A0, A1, A2, etc. if they exist.'
    )
    parser.add_argument(
        '--output', 
        help='Output directory for CSV files (default: StockScansDownloadedFiles)'
    )
    
    args = parser.parse_args()
    
    print(f"{'='*80}")
    print(f"🚀 STOCKSCANS WATCHLIST EXPORT STARTED")
    print(f"{'='*80}")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if args.watchlists:
        print(f"📋 Target watchlists: {', '.join(args.watchlists)}")
    else:
        print(f"📋 Target: All available watchlists")
    
    if args.output:
        print(f"📁 Output directory: {args.output}")
    
    # Perform export
    results = export_all_watchlists(
        output_directory=args.output,
        specific_watchlists=args.watchlists if args.watchlists else None
    )
    
    # Print summary
    print_export_summary(results)
    
    # Exit with appropriate code
    if results['success'] == results['total'] and results['total'] > 0:
        print("🎉 All exports completed successfully!")
        sys.exit(0)
    else:
        print("⚠️  Some exports failed or no data was exported")
        sys.exit(1)

if __name__ == "__main__":
    main()
