"""
TradingView Import Script
Sends POST requests to add symbols to a TradingView custom watchlist
"""

import requests
import json
import argparse
import sys
import os

# Add the parent directory to the path so we can import from config
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from config.fetchTVwatchlistIDs import fetch_watchlist_mappings, list_available_watchlists
    from config.cookiemanager import get_cookies
except ImportError:
    print("❌ Error: Could not import config modules!")
    print("Please ensure the following files exist:")
    print("  - config/fetchTVwatchlistIDs.py")
    print("  - config/cookiemanager.py") 
    print("  - config/cookies/tradingview_cookie.json (with valid cookies)")
    print("\nExport cookies from your browser and paste them into the appropriate cookie file")
    exit(1)

# Load cookies from config
cookies = get_cookies('tradingview')

# API endpoint - will be dynamically set based on watchlist name/ID
url = "https://www.tradingview.com/api/v1/symbols_list/custom/{}/append/"

# Headers to mimic browser request based on your provided details
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Content-Type': 'application/json',
    'Referer': 'https://www.tradingview.com/',
    'sec-ch-ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'x-language': 'en',
    'x-requested-with': 'XMLHttpRequest',
}

def clear_watchlist(watchlist_id):
    """
    Clear all symbols from a TradingView watchlist using POST request
    
    Args:
        watchlist_id: TradingView watchlist ID (required)
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not watchlist_id:
        print("✗ Error: No watchlist ID provided")
        return False
    
    clear_url = f"https://www.tradingview.com/api/v1/symbols_list/custom/{watchlist_id}/replace/?unsafe=true"
    
    print(f"Clearing watchlist...")
    print(f"POST URL: {clear_url}")
    
    try:
        # Make the POST request with empty list to clear the watchlist
        response = requests.post(
            clear_url, 
            cookies=cookies, 
            headers=headers,
            json=[]  # Empty list clears the watchlist
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("✓ Successfully cleared watchlist!")
            return True
        else:
            print(f"✗ Error: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ Request failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False

def import_symbols_to_tradingview(symbols_list, watchlist_id):
    """
    Import a list of symbols to TradingView watchlist using POST request
    
    Args:
        symbols_list: List of symbol strings to import
        watchlist_id: TradingView watchlist ID (required)
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not watchlist_id:
        print("✗ Error: No watchlist ID provided")
        return False
    
    post_url = f"https://www.tradingview.com/api/v1/symbols_list/custom/{watchlist_id}/append/"
    
    print(f"Importing {len(symbols_list)} symbols to TradingView...")
    print(f"POST URL: {post_url}")
    print(f"Symbols to import: {symbols_list[:5]}{'...' if len(symbols_list) > 5 else ''}")
    
    try:
        # Make the POST request with symbols list as JSON payload
        response = requests.post(
            post_url, 
            cookies=cookies, 
            headers=headers,
            json=symbols_list  # The payload is a list of strings
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("✓ Successfully imported symbols to TradingView!")
            try:
                response_data = response.json()
                print(f"Response: {response_data}")
            except:
                print("Response received but couldn't parse as JSON")
            return True
        else:
            print(f"✗ Error: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ Request failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False

def load_symbols_from_file(file_path):
    """
    Load symbols from a CSV file containing comma-separated symbols
    Each symbol will be wrapped in quotes and returned as a list
    
    Args:
        file_path: Path to the CSV file containing symbols
    
    Returns:
        list: List of quoted symbols ready for TradingView API
    """
    if not os.path.exists(file_path):
        print(f"✗ File not found: {file_path}")
        return []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        # Split by commas and clean up each symbol
        raw_symbols = [symbol.strip() for symbol in content.split(',') if symbol.strip()]
        
        # Wrap each symbol in quotes as required by TradingView API
        # quoted_symbols = [f'"{symbol}"' for symbol in raw_symbols]
        
        print(f"Loaded {len(raw_symbols)} symbols from {file_path}")
        print(f"First 5 symbols: {raw_symbols[:5]}")
        return raw_symbols

    except Exception as e:
        print(f"✗ Error reading file {file_path}: {e}")
        return []

def process_single_watchlist(watchlist_name, watchlist_mappings, clear_watchlist_flag):
    """
    Process a single watchlist: load symbols and import them
    
    Args:
        watchlist_name: Name of the watchlist
        watchlist_mappings: Dictionary of all watchlist mappings
        clear_watchlist_flag: Whether to clear the watchlist before importing
    
    Returns:
        bool: True if successful, False otherwise
    """
    # Get watchlist ID from mappings
    watchlist_id = watchlist_mappings.get(watchlist_name)
    
    if not watchlist_id:
        print(f"✗ Error: No watchlist found for '{watchlist_name}'")
        available_watchlists = list(watchlist_mappings.keys())
        print(f"Available watchlists: {', '.join(available_watchlists)}")
        return False
    
    # Construct CSV filename from watchlist name
    csv_file = f"ImportToTV/{watchlist_name}.csv"
    
    print(f"\n{'='*60}")
    print(f"PROCESSING WATCHLIST: {watchlist_name}")
    print(f"{'='*60}")
    print(f"CSV File: {csv_file}")
    print(f"Watchlist ID: {watchlist_id}")
    
    # Load symbols from CSV file
    symbols_to_import = load_symbols_from_file(csv_file)
    
    if not symbols_to_import:
        print(f"✗ No symbols found in {csv_file}")
        return False
    
    print(f"Total symbols to import: {len(symbols_to_import)}")
    print(f"Clear watchlist first: {'Yes' if clear_watchlist_flag else 'No'}")
    
    # Step 1: Clear watchlist if requested
    if clear_watchlist_flag:
        print(f"\n🧹 CLEARING WATCHLIST")
        clear_success = clear_watchlist(watchlist_id)
        if not clear_success:
            print("❌ Failed to clear watchlist. Skipping import.")
            return False
        print("✅ Watchlist cleared successfully!")
    
    # Step 2: Import symbols
    print(f"\n📈 IMPORTING SYMBOLS")
    success = import_symbols_to_tradingview(symbols_to_import, watchlist_id)
    
    if success:
        print(f"✅ Successfully imported {len(symbols_to_import)} symbols to '{watchlist_name}'!")
        return True
    else:
        print(f"❌ Failed to import symbols to '{watchlist_name}'")
        return False

def main():
    parser = argparse.ArgumentParser(description="Import symbols from CSV files to TradingView watchlists")
    parser.add_argument("watchlist_names", nargs="+", type=str, 
                      help="Watchlist name(s) (will look for {watchlist_name}.csv files). Can specify multiple watchlists separated by spaces.")
    parser.add_argument("--clear-watchlist", action="store_true",
                      help="Clear the watchlist(s) before importing symbols")
    
    args = parser.parse_args()
    
    print(f"🔍 Fetching watchlist mappings from TradingView...")
    
    # Fetch all watchlist mappings once
    watchlist_mappings = fetch_watchlist_mappings()
    
    if not watchlist_mappings:
        print("❌ Failed to fetch watchlist mappings from TradingView")
        print("Please check your internet connection and TradingView cookies")
        return
    
    print(f"✅ Fetched {len(watchlist_mappings)} watchlist mappings")
    
    # Process each requested watchlist
    successful_imports = []
    failed_imports = []
    
    print(f"\n{'='*60}")
    print(f"STARTING BATCH IMPORT")
    print(f"{'='*60}")
    print(f"Requested watchlists: {', '.join(args.watchlist_names)}")
    print(f"Clear watchlists first: {'Yes' if args.clear_watchlist else 'No'}")
    
    for watchlist_name in args.watchlist_names:
        success = process_single_watchlist(watchlist_name, watchlist_mappings, args.clear_watchlist)
        
        if success:
            successful_imports.append(watchlist_name)
        else:
            failed_imports.append(watchlist_name)
    
    # Final summary
    print(f"\n{'='*60}")
    print(f"BATCH IMPORT SUMMARY")
    print(f"{'='*60}")
    print(f"Total watchlists processed: {len(args.watchlist_names)}")
    print(f"Successful imports: {len(successful_imports)}")
    print(f"Failed imports: {len(failed_imports)}")
    
    if successful_imports:
        print(f"\n✅ Successfully imported to: {', '.join(successful_imports)}")
    
    if failed_imports:
        print(f"\n❌ Failed to import to: {', '.join(failed_imports)}")
    
    print(f"\n{'='*60}")
    print(f"IMPORT COMPLETED")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
