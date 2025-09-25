"""
TradingView Industry Peer Analysis Script
=========================================

DESCRIPTION:
This script processes TradingView watchlist files to analyze industry peers using StockScans API.
It reads symbol lists from TV_Filter directory, fetches industry information for each symbol,
then retrieves all companies in the same industry and exports the data to CSV format.

FUNCTIONALITY:
1. Accepts multiple watchlist names as command-line arguments (e.g., A, B, C)
2. Reads corresponding .txt files from TV_Filter directory (A.txt, B.txt, C.txt - exact matches only)
3. For each symbol in the files, calls StockScans API to get industry information
4. Uses the industry info to fetch all peer companies in the same industry
5. Exports the peer company data to CSV files for further analysis

API ENDPOINTS:
- Industry Info: https://www.stockscans.in/api/company/scan-search-company/{symbol}
- Peer Companies: https://www.stockscans.in/api/company/scan-companies (POST)

INPUT SOURCE:
- Command-line arguments: Watchlist names (e.g., A, B, C)
- Files: TV_Filter/A.txt, TV_Filter/B.txt, TV_Filter/C.txt
- Cookies: config/cookies/stockscans_cookie.txt

OUTPUT:
- CSV files with industry peer analysis data
- Naming pattern: {watchlist_name}_{industry}_Industry_Peers.csv
- Columns: companyId, Fundamentals Source, Name, Industry, Sector, Market Capitalization, etc.

EXAMPLE WORKFLOW:
1. Command: python tv_industry_peer_analysis.py A B
2. Reads: TV_Filter/A.txt, TV_Filter/B.txt  
3. Extracts symbols: NSE:SARDAEN, NSE:MANAKCOAT, etc.
4. For NSE:SARDAEN: Gets industry "Ayurvedic"
5. Fetches all companies in "Ayurvedic" industry
6. Exports to: A_Industry_Peers.csv

ERROR HANDLING:
- Missing or invalid input files
- Network connection issues
- Invalid API responses  
- Authentication failures
- File writing permissions

DEPENDENCIES:
- requests: For API calls
- csv: For file writing
- argparse: For command-line interface
- config.cookiemanager: For authentication
"""

import requests
import json
import csv
import os
import sys
import argparse
from datetime import datetime
import urllib.parse

# Add the parent directory to the path so we can import from config
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from config.cookiemanager import get_cookies

# API configuration
INDUSTRY_API_URL = "https://www.stockscans.in/api/company/scan-search-company/{symbol}"
PEER_COMPANIES_API_URL = "https://www.stockscans.in/api/company/scan-companies"

# Load cookies at module level
cookies = get_cookies('stockscans')

# API headers for industry lookup
industry_headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br, zstd',
    'Content-Type': 'application/json',
    'Referer': 'https://www.stockscans.in/company/',
    'Origin': 'https://www.stockscans.in',
    'Sec-Ch-Ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Priority': 'u=1, i',
    'Connection': 'keep-alive',
}

# API headers for peer companies
peer_headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br, zstd',
    'Content-Type': 'application/json',
    'Origin': 'https://www.stockscans.in',
    'Referer': 'https://www.stockscans.in/scans/new',
    'Sec-Ch-Ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Priority': 'u=1, i',
    'Connection': 'keep-alive',
}

def read_watchlist_file(watchlist_name, tv_filter_dir):
    """
    Read symbols from a specific watchlist file in TV_Filter directory
    
    Args:
        watchlist_name (str): Name of the watchlist (e.g., 'A', 'B')
        tv_filter_dir (str): Path to TV_Filter directory
    
    Returns:
        list: List of symbols from the file, or empty list on failure
    """
    file_path = os.path.join(tv_filter_dir, f"{watchlist_name}.txt")
    
    if not os.path.exists(file_path):
        print(f"   ❌ File not found: {file_path}")
        return []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read().strip()
            
            if not content:
                print(f"   ⚠️  Empty file: {file_path}")
                return []
            
            # Split by comma and clean up symbols
            symbols = [symbol.strip() for symbol in content.split(',')]
            symbols = [symbol for symbol in symbols if symbol]  # Remove empty strings
            
            print(f"   ✅ Read {len(symbols)} symbols from {file_path}")
            return symbols
            
    except Exception as e:
        print(f"   ❌ Error reading file {file_path}: {e}")
        return []

def get_industry_for_symbol(symbol):
    """
    Fetch industry information for a specific symbol from StockScans API
    
    Args:
        symbol (str): Stock symbol (e.g., 'NSE:SARDAEN')
    
    Returns:
        str: Industry name, or None on failure
    """
    # URL encode the symbol to handle colons and special characters
    encoded_symbol = urllib.parse.quote(symbol, safe='')
    url = INDUSTRY_API_URL.format(symbol=encoded_symbol)
    
    try:
        response = requests.get(
            url,
            headers=industry_headers,
            cookies=cookies
        )
        
        if response.status_code == 200:
            data = response.json()
            
            if 'metaRatios' in data and 'Industry' in data['metaRatios']:
                industry = data['metaRatios']['Industry']
                print(f"      ✅ {symbol} → Industry: {industry}")
                return industry
            else:
                print(f"      ⚠️  No industry data found for {symbol}")
                return None
                
        else:
            print(f"      ❌ API request failed for {symbol}: HTTP {response.status_code}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"      ❌ Network error for {symbol}: {e}")
        return None
    except Exception as e:
        print(f"      ❌ Unexpected error for {symbol}: {e}")
        return None

def get_peer_companies_by_industry(industry):
    """
    Fetch all companies in a specific industry from StockScans API
    
    Args:
        industry (str): Industry name (e.g., 'Ayurvedic')
    
    Returns:
        list: Table data from API (first row = headers, rest = company data), or empty list on failure
    """
    payload = {
        "ratiosType": "Default",
        "timePeriod": "Latest",
        "scan": {
            "filters": [],
            "index": [],
            "industry": [industry],
            "sector": [],
            "tags": [["NSE"]],
            "scanName": industry,
            "scanDescription": f"Stocks in the {industry} industry",
            "watchlistIds": []
        },
        "watchlistIds": [],
        "order": "desc",
        "orderBy": "Market Capitalization",
        "offset": 0,
        "limit": 50
    }
    
    try:
        response = requests.post(
            PEER_COMPANIES_API_URL,
            headers=peer_headers,
            cookies=cookies,
            json=payload
        )
        
        if response.status_code == 200:
            data = response.json()
            
            if 'table' in data and isinstance(data['table'], list):
                table_data = data['table']
                
                if len(table_data) > 1:  # At least header + 1 data row
                    print(f"      ✅ Retrieved {len(table_data) - 1} companies in '{industry}' industry")
                    return table_data
                else:
                    print(f"      ⚠️  No companies found in '{industry}' industry")
                    return []
            else:
                print(f"      ❌ Invalid response format for industry '{industry}'")
                return []
                
        else:
            print(f"      ❌ API request failed for industry '{industry}': HTTP {response.status_code}")
            return []
            
    except requests.exceptions.RequestException as e:
        print(f"      ❌ Network error for industry '{industry}': {e}")
        return []
    except Exception as e:
        print(f"      ❌ Unexpected error for industry '{industry}': {e}")
        return []

def save_all_industry_peers_to_csv(all_industry_data, watchlist_name, output_directory):
    """
    Save all industry peer data to a single CSV file
    
    Args:
        all_industry_data (dict): Dictionary with industry names as keys and table_data as values
        watchlist_name (str): Name of the source watchlist
        output_directory (str): Directory to save CSV files
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not all_industry_data:
        print(f"      ❌ No data to save for {watchlist_name}")
        return False
    
    # Ensure output directory exists
    os.makedirs(output_directory, exist_ok=True)
    
    # Generate CSV filename
    csv_filename = f"{watchlist_name}_Industry_Peers.csv"
    csv_path = os.path.join(output_directory, csv_filename)
    
    try:
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            headers_written = False
            total_records = 0
            
            # Write data from all industries
            for industry, table_data in all_industry_data.items():
                if not table_data or len(table_data) < 1:
                    continue
                
                # Write headers only once (from first industry)
                if not headers_written:
                    writer.writerow(table_data[0])  # Header row
                    headers_written = True
                
                # Write data rows (skip header row)
                for row in table_data[1:]:
                    # Make a copy of the row to avoid modifying original data
                    updated_row = list(row)
                    
                    # Ensure Industry column (index 3) contains the correct industry name
                    if len(updated_row) > 3:
                        updated_row[3] = industry
                    
                    writer.writerow(updated_row)
                    total_records += 1
        
        print(f"      ✅ Saved to: {csv_path}")
        print(f"      📄 File contains {total_records} company records from {len(all_industry_data)} industries")
        print(f"      🏭 Industries: {', '.join(all_industry_data.keys())}")
        return True
        
    except Exception as e:
        print(f"      ❌ Error saving CSV for {watchlist_name}: {e}")
        return False

def process_watchlist_symbols(watchlist_name, symbols, output_directory):
    """
    Process all symbols in a watchlist to find industries and export peer companies
    
    Args:
        watchlist_name (str): Name of the watchlist
        symbols (list): List of symbols to process
        output_directory (str): Directory to save CSV files
    
    Returns:
        dict: Summary of processing results
    """
    industry_data = {}  # Track industries and their symbols
    successful_exports = []
    failed_exports = []
    
    print(f"   📊 Processing {len(symbols)} symbols from watchlist '{watchlist_name}'...")
    
    # Step 1: Get industry for each symbol
    for i, symbol in enumerate(symbols, 1):
        print(f"   [{i}/{len(symbols)}] Fetching industry for {symbol}...")
        
        industry = get_industry_for_symbol(symbol)
        
        if industry:
            if industry not in industry_data:
                industry_data[industry] = []
            industry_data[industry].append(symbol)
        else:
            print(f"      ⚠️  Skipping {symbol} - no industry data available")
    
    if not industry_data:
        print(f"   ❌ No industry data found for any symbols in '{watchlist_name}'")
        return {
            "watchlist": watchlist_name,
            "industries_found": 0,
            "successful_exports": 0,
            "failed_exports": 0,
            "industry_summary": {}
        }
    
    print(f"   📋 Found {len(industry_data)} unique industries: {', '.join(industry_data.keys())}")
    
    # Step 2: Get peer companies for each industry and collect all data
    all_industry_data = {}  # Store all table data by industry
    
    for industry, source_symbols in industry_data.items():
        print(f"   🔍 Fetching peer companies for industry: '{industry}'")
        print(f"      Source symbols: {', '.join(source_symbols)}")
        
        table_data = get_peer_companies_by_industry(industry)
        
        if table_data:
            all_industry_data[industry] = table_data
            print(f"      ✅ Retrieved {len(table_data) - 1} companies in '{industry}' industry")
        else:
            failed_exports.append(f"{industry}")
            print(f"      ❌ Failed to retrieve data for industry '{industry}'")
    
    # Step 3: Save all industry data to a single CSV file
    if all_industry_data:
        success = save_all_industry_peers_to_csv(all_industry_data, watchlist_name, output_directory)
        if success:
            successful_exports.append("Combined CSV")
        else:
            failed_exports.append("Combined CSV")
    else:
        print(f"   ❌ No industry data retrieved for watchlist '{watchlist_name}'")
        failed_exports.append("No data")
    
    return {
        "watchlist": watchlist_name,
        "industries_found": len(industry_data),
        "successful_exports": len(successful_exports),
        "failed_exports": len(failed_exports),
        "industry_summary": {industry: len(symbols) for industry, symbols in industry_data.items()}
    }

def analyze_watchlists(watchlist_names, output_directory=None):
    """
    Analyze multiple watchlists for industry peers
    
    Args:
        watchlist_names (list): List of watchlist names to process
        output_directory (str): Directory to save CSV files (default: StockScansDownloadedFiles)
    
    Returns:
        dict: Summary of analysis results
    """
    if output_directory is None:
        # Default to StockScansDownloadedFiles directory in project root
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_directory = os.path.join(project_root, 'StockScansDownloadedFiles')
    
    print(f"📁 Output directory: {output_directory}")
    
    # Get TV_Filter directory path (go up one level from StockScans to project root)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tv_filter_dir = os.path.join(project_root, 'TV_Filter')
    
    if not os.path.exists(tv_filter_dir):
        print(f"❌ TV_Filter directory not found: {tv_filter_dir}")
        return {"total_watchlists": 0, "successful_watchlists": 0, "failed_watchlists": 0}
    
    print(f"📂 Reading files from: {tv_filter_dir}")
    
    # Process each watchlist
    all_results = []
    successful_watchlists = []
    failed_watchlists = []
    
    for watchlist_name in watchlist_names:
        print(f"\n{'='*60}")
        print(f"🚀 PROCESSING WATCHLIST: {watchlist_name}")
        print(f"{'='*60}")
        
        # Read symbols from file
        symbols = read_watchlist_file(watchlist_name, tv_filter_dir)
        
        if not symbols:
            print(f"   ❌ No symbols found for watchlist '{watchlist_name}'")
            failed_watchlists.append(watchlist_name)
            continue
        
        # Process symbols and export peer data
        result = process_watchlist_symbols(watchlist_name, symbols, output_directory)
        all_results.append(result)
        
        if result["successful_exports"] > 0:
            successful_watchlists.append(watchlist_name)
        else:
            failed_watchlists.append(watchlist_name)
    
    return {
        "total_watchlists": len(watchlist_names),
        "successful_watchlists": len(successful_watchlists),
        "failed_watchlists": len(failed_watchlists),
        "successful_names": successful_watchlists,
        "failed_names": failed_watchlists,
        "detailed_results": all_results
    }

def print_analysis_summary(results):
    """
    Print a detailed summary of analysis results
    
    Args:
        results (dict): Results from analyze_watchlists()
    """
    print(f"\n{'='*80}")
    print(f"📊 INDUSTRY PEER ANALYSIS SUMMARY")
    print(f"{'='*80}")
    print(f"✅ Successful watchlists: {results['successful_watchlists']}/{results['total_watchlists']}")
    print(f"❌ Failed watchlists: {results['failed_watchlists']}/{results['total_watchlists']}")
    
    if results['successful_names']:
        print(f"\n✅ Successfully processed:")
        for watchlist in results['successful_names']:
            print(f"   - {watchlist}")
    
    if results['failed_names']:
        print(f"\n❌ Failed to process:")
        for watchlist in results['failed_names']:
            print(f"   - {watchlist}")
    
    # Detailed breakdown
    if results['detailed_results']:
        print(f"\n📈 DETAILED BREAKDOWN:")
        for result in results['detailed_results']:
            print(f"\n   📋 Watchlist: {result['watchlist']}")
            print(f"      Industries found: {result['industries_found']}")
            print(f"      Successful exports: {result['successful_exports']}")
            print(f"      Failed exports: {result['failed_exports']}")
            
            if result['industry_summary']:
                print(f"      Industry breakdown:")
                for industry, count in result['industry_summary'].items():
                    print(f"        - {industry}: {count} symbols")
    
    if results['successful_watchlists'] > 0:
        print(f"\n📁 CSV files saved with pattern: {{watchlist_name}}_Industry_Peers.csv")
        print(f"📊 Each file contains peer companies from ALL industries found in the watchlist")
        print(f"📊 Columns: companyId, Fundamentals Source, Name, Industry, Sector, Market Cap, Returns, etc.")
    
    print(f"{'='*80}")

def main():
    """
    Main function with command-line interface
    """
    parser = argparse.ArgumentParser(
        description="Analyze TradingView watchlists for industry peers using StockScans API",
        epilog="""
Examples:
  python tv_industry_peer_analysis.py A B           # Analyze watchlists A.txt and B.txt
  python tv_industry_peer_analysis.py A B C         # Analyze multiple watchlists
  python tv_industry_peer_analysis.py Pure          # Analyze Pure.txt (must be exact filename match)
  python tv_industry_peer_analysis.py --output ./data A B  # Custom output directory
  
Note: Only exact filename matches are processed (A.txt, B.txt), not variations like A0.txt
        """
    )
    parser.add_argument(
        'watchlists', 
        nargs='+', 
        help='Watchlist names to analyze (will look for corresponding .txt files in TV_Filter/)'
    )
    parser.add_argument(
        '--output', 
        help='Output directory for CSV files (default: current directory)'
    )
    
    args = parser.parse_args()
    
    print(f"{'='*80}")
    print(f"🚀 TRADINGVIEW INDUSTRY PEER ANALYSIS STARTED")
    print(f"{'='*80}")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📋 Target watchlists: {', '.join(args.watchlists)}")
    
    if args.output:
        print(f"📁 Output directory: {args.output}")
    
    # Perform analysis
    results = analyze_watchlists(
        watchlist_names=args.watchlists,
        output_directory=args.output
    )
    
    # Print summary
    print_analysis_summary(results)
    
    # Exit with appropriate code
    if results['successful_watchlists'] == results['total_watchlists'] and results['total_watchlists'] > 0:
        print("🎉 All analyses completed successfully!")
        sys.exit(0)
    else:
        print("⚠️  Some analyses failed or no data was processed")
        sys.exit(1)

if __name__ == "__main__":
    main()