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
    print("[ERROR] Error: Could not import config modules!")
    print("Please ensure the following files exist:")
    print("  - config/fetchTVwatchlistIDs.py")
    print("  - config/cookiemanager.py") 
    print("  - config/cookies/tradingview_cookie.json (with valid cookies)")
    print("\nExport cookies from your browser and paste them into the appropriate cookie file")
    exit(1)

# Load cookies from config
cookies = get_cookies('tradingview')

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

def fetch_watchlist_details():
    """Fetch all watchlists (custom and colored) and return name->metadata mapping."""
    url = "https://www.tradingview.com/api/v1/symbols_list/all/"

    try:
        response = requests.get(url, cookies=cookies, headers=headers)
        if response.status_code != 200:
            print(f"[ERROR] Error fetching watchlist details: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return {}

        data = response.json()
        details = {}

        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                name = item.get("name")
                if not name:
                    continue
                details[name] = {
                    "id": str(item.get("id")) if item.get("id") is not None else None,
                    "type": item.get("type"),
                    "color": item.get("color"),
                }

        print(f"[OK] Fetched details for {len(details)} watchlists (colored + custom)")
        return details

    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Request failed while fetching watchlist details: {e}")
        return {}
    except Exception as e:
        print(f"[ERROR] Unexpected error while fetching watchlist details: {e}")
        return {}


def clear_watchlist(watchlist_id, color=None, watchlist_name=None):
    """
    Clear all symbols from a TradingView watchlist using POST request
    
    Args:
        watchlist_id: TradingView watchlist ID (required)
        color: Color for colored watchlist (optional)
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not watchlist_id and not color:
        print("✗ Error: No watchlist identifier provided")
        return False

    print(f"Clearing watchlist...")
    
    try:
        # For colored watchlists, fetch the current symbols from the full list and then remove them
        if color:
            fetch_url = "https://www.tradingview.com/api/v1/symbols_list/all/"
            print(f"Fetching current symbols from: {fetch_url}")
            
            fetch_response = requests.get(
                fetch_url,
                cookies=cookies,
                headers=headers
            )
            
            if fetch_response.status_code != 200:
                print(f"[ERROR] Error fetching symbols: HTTP {fetch_response.status_code}")
                print(f"Response: {fetch_response.text}")
                return False
            
            data = fetch_response.json()
            symbols_to_remove = []
            if isinstance(data, list):
                candidates = [item for item in data if isinstance(item, dict) and item.get("color") == color]
                match = None
                if watchlist_id:
                    match = next((item for item in candidates if str(item.get("id")) == str(watchlist_id)), None)
                if not match and watchlist_name:
                    match = next((item for item in candidates if item.get("name") == watchlist_name), None)
                if not match and candidates:
                    match = candidates[0]
                if match:
                    symbols_to_remove = match.get("symbols", [])
                    print(f"Found {len(symbols_to_remove)} symbols to remove from '{match.get('name', '?')}': {symbols_to_remove}")
                else:
                    print("[ERROR] Error: Could not find matching colored watchlist in response")
                    return False
            else:
                print("[ERROR] Error: Unexpected response format while fetching symbols")
                return False
            
            clear_url = f"https://www.tradingview.com/api/v1/symbols_list/colored/{color}/remove/"
            payload = symbols_to_remove
        else:
            clear_url = f"https://www.tradingview.com/api/v1/symbols_list/custom/{watchlist_id}/replace/?unsafe=true"
            payload = []  # Empty list clears the watchlist
        
        print(f"POST URL: {clear_url}")
        
        # Make the POST request
        response = requests.post(
            clear_url, 
            cookies=cookies, 
            headers=headers,
            json=payload
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("[OK] Successfully cleared watchlist!")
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

def import_symbols_to_tradingview(symbols_list, watchlist_id, color=None):
    """
    Import a list of symbols to TradingView watchlist using POST request
    
    Args:
        symbols_list: List of symbol strings to import
        watchlist_id: TradingView watchlist ID (required)
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not watchlist_id and not color:
        print("✗ Error: No watchlist identifier provided")
        return False

    if color:
        post_url = f"https://www.tradingview.com/api/v1/symbols_list/colored/{color}/append/"
    else:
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
            print("[OK] Successfully imported symbols to TradingView!")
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
        print(f"[ERROR] Request failed: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        return False

def load_symbols_from_file(file_path):
    """
    Load symbols from a TXT file containing comma-separated symbols
    Each symbol will be wrapped in quotes and returned as a list
    
    Args:
        file_path: Path to the TXT file containing symbols
    
    Returns:
        list: List of quoted symbols ready for TradingView API
    """
    if not os.path.exists(file_path):
        print(f"[ERROR] File not found: {file_path}")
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
        print(f"[ERROR] Error reading file {file_path}: {e}")
        return []

def process_single_watchlist(watchlist_name, watchlist_mappings, watchlist_details, clear_watchlist_flag):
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
    
    # Construct TXT filename from watchlist name
    txt_file = f"ImportToTV/{watchlist_name}.txt"
    
    print(f"\n{'='*60}")
    print(f"PROCESSING WATCHLIST: {watchlist_name}")
    print(f"{'='*60}")
    print(f"TXT File: {txt_file}")
    print(f"Watchlist ID: {watchlist_id}")
    
    details = watchlist_details.get(watchlist_name, {}) if watchlist_details else {}
    color = details.get("color") if isinstance(details, dict) else None
    is_colored = bool(color)
    details_text = f"type={details.get('type')}, color={color}" if details else "type=unknown, color=None"

    if not watchlist_id and not is_colored:
        print(f"[ERROR] Error: No watchlist found for '{watchlist_name}'")
        available_watchlists = list(watchlist_mappings.keys())
        try:
            # Try to safely encode watchlist names for console output
            safe_names = [name.encode('utf-8', errors='replace').decode('utf-8', errors='replace') for name in available_watchlists]
            print(f"Available watchlists: {', '.join(safe_names[:10])}")
            if len(safe_names) > 10:
                print(f"  ... and {len(safe_names) - 10} more watchlists")
        except:
            print(f"Available watchlists: {len(available_watchlists)} watchlists")
        return False

    # Load symbols from TXT file
    symbols_to_import = load_symbols_from_file(txt_file)
    
    if not symbols_to_import:
        print(f"[ERROR] No symbols found in {txt_file}")
        return False
    
    print(f"Total symbols to import: {len(symbols_to_import)}")
    print(f"Clear watchlist first: {'Yes' if clear_watchlist_flag else 'No'}")
    print(f"Watchlist details: {details_text}")
    
    # Step 1: Clear watchlist if requested
    if clear_watchlist_flag:
        print(f"\n[ACTION] CLEARING WATCHLIST")
        clear_success = clear_watchlist(
            watchlist_id,
            color=color if is_colored else None,
            watchlist_name=watchlist_name
        )
        if not clear_success:
            print("[ERROR] Failed to clear watchlist. Skipping import.")
            return False
        print("[OK] Watchlist cleared successfully!")
    
    # Step 2: Import symbols
    print(f"\n[PROCESS] IMPORTING SYMBOLS")
    success = import_symbols_to_tradingview(symbols_to_import, watchlist_id, color=color if is_colored else None)
    
    if success:
        print(f"[OK] Successfully imported {len(symbols_to_import)} symbols to '{watchlist_name}'!")
        return True
    else:
        print(f"[ERROR] Failed to import symbols to '{watchlist_name}'")
        return False

def main():
    parser = argparse.ArgumentParser(description="Import symbols from TXT files to TradingView watchlists")
    parser.add_argument("watchlist_names", nargs="+", type=str, 
                      help="Watchlist name(s) (will look for {watchlist_name}.txt files). Can specify multiple watchlists separated by spaces.")
    parser.add_argument("--clear-watchlist", action="store_true",
                      help="Clear the watchlist(s) before importing symbols")
    
    args = parser.parse_args()
    
    print(f"[INFO] Fetching watchlist mappings from TradingView...")
    
    # Fetch all watchlist mappings once
    watchlist_mappings = fetch_watchlist_mappings()
    watchlist_details = fetch_watchlist_details()
    
    if not watchlist_mappings:
        print("[ERROR] Failed to fetch watchlist mappings from TradingView")
        print("Please check your internet connection and TradingView cookies")
        return [], list(args.watchlist_names)
    
    print(f"[OK] Fetched {len(watchlist_mappings)} watchlist mappings")
    
    # Process each requested watchlist
    successful_imports = []
    failed_imports = []
    
    print(f"\n{'='*60}")
    print(f"STARTING BATCH IMPORT")
    print(f"{'='*60}")
    print(f"Requested watchlists: {', '.join(args.watchlist_names)}")
    print(f"Clear watchlists first: {'Yes' if args.clear_watchlist else 'No'}")
    
    for watchlist_name in args.watchlist_names:
        success = process_single_watchlist(watchlist_name, watchlist_mappings, watchlist_details, args.clear_watchlist)
        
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
        print(f"\n[OK] Successfully imported to: {', '.join(successful_imports)}")
    
    if failed_imports:
        print(f"\n[ERROR] Failed to import to: {', '.join(failed_imports)}")
    
    print(f"\n{'='*60}")
    print(f"IMPORT COMPLETED")
    print(f"{'='*60}")

    return successful_imports, failed_imports

if __name__ == "__main__":
    main()
