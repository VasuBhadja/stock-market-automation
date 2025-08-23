"""
Minimal TradingView API Script
Just add your cookies and run
"""

import requests
import json
import argparse
import sys
import os

# Add the parent directory to the path so we can import from TV_Filter
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from TV_Filter.tradingviewfilter import function_to_filter
    from config.cookiemanager import get_cookies
except ImportError:
    # Fallback: add TV_Filter to path and try again
    tv_filter_path = os.path.join(os.path.dirname(__file__), '..', 'TV_Filter')
    sys.path.append(tv_filter_path)
    try:
        from tradingviewfilter import function_to_filter
        from config.cookiemanager import get_cookies
    except ImportError:
        from tradingviewfilter import function_to_filter
        def get_cookies(site_name):
            print(f"❌ Error: Could not import cookie manager for {site_name}!")
            print(f"Please ensure config/cookiemanager.py exists and config/cookies/{site_name}_cookie.json has valid cookies.")
            print(f"Export cookies from {site_name} and paste them into config/cookies/{site_name}_cookie.json")
            exit(1)

# Load cookies from config
cookies = get_cookies('tradingview')

# API endpoint
url = "https://www.tradingview.com/api/v1/symbols_list/custom/"

# Headers to mimic browser
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/json',
    'Referer': 'https://www.tradingview.com/',
}

def scrape_watchlist(watchlist_names):
    """
    Scrape watchlists from TradingView API
    
    Args:
        watchlist_names: List of watchlist names to scrape
    
    Returns:
        List of successfully processed watchlist names
    """
    successfully_processed = []
    
    # Make the request
    print("Making API request...")
    response = requests.get(url, cookies=cookies, headers=headers)

    print(f"Status Code: {response.status_code}")

    if response.status_code == 200:
        try:
            data = response.json()
            print(f"\nFound {len(data)} lists from API")
            
            # Process each requested watchlist
            for watchlist_name in watchlist_names:
                print(f"\nLooking for watchlist: {watchlist_name}")
                
                # Find objects where name matches the requested watchlist
                matching_objects = [obj for obj in data if obj.get('name') == watchlist_name]
                
                if matching_objects:
                    print(f"Found {len(matching_objects)} list(s) with name '{watchlist_name}'")
                    
                    for obj in matching_objects:
                        name = obj.get('name', 'Unknown')
                        symbols = obj.get('symbols', [])
                        
                        print(f"\nProcessing list: {name}")
                        print(f"Number of symbols: {len(symbols)}")
                        
                        # Create filename
                        filename = f"ExportFromTradingView/{name}.txt"
                        
                        # Convert symbols to comma-separated string
                        symbols_text = ",".join(symbols)
                        
                        # Save to file
                        with open(filename, 'w', encoding='utf-8') as f:
                            f.write(symbols_text)
                        
                        print(f"Saved {len(symbols)} symbols to {filename}")
                        print(f"First 5 symbols: {symbols[:5]}")
                        
                        # Add to successfully processed list
                        successfully_processed.append(watchlist_name)
                else:
                    print(f"No objects found with name '{watchlist_name}'")
            
            # Show all available watchlists if any requested ones weren't found
            missing_watchlists = [name for name in watchlist_names 
                                if not any(obj.get('name') == name for obj in data)]
            
            if missing_watchlists:
                print(f"\nMissing watchlists: {missing_watchlists}")
                print("Available watchlist names:")
                available_names = sorted(set(obj.get('name', 'Unknown') for obj in data))
                for name in available_names:
                    print(f"  - {name}")
            
        except Exception as e:
            print(f"Error processing response: {e}")
            print("Response Text:")
            print(response.text[:500])
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
    
    return successfully_processed

def call_filter_script(watchlist_names):
    """
    Call the filter function for each watchlist
    
    Args:
        watchlist_names: List of watchlist names to filter
    """
    if not watchlist_names:
        print("No watchlists to filter.")
        return
    
    print(f"\n{'='*60}")
    print(f"STARTING FILTER PROCESS")
    print(f"{'='*60}")
    
    for watchlist_name in watchlist_names:
        print(f"\nFiltering watchlist: {watchlist_name}")
        
        try:
            # Read the exported file
            input_file_path = f"ExportFromTradingView/{watchlist_name}.txt"
            
            if os.path.exists(input_file_path):
                with open(input_file_path, 'r', encoding='utf-8') as f:
                    text = f.read().strip()
                
                # Call the filter function directly
                function_to_filter(text, watchlist_name)
                print(f"✓ Successfully filtered {watchlist_name}")
            else:
                print(f"✗ File not found: {input_file_path}")
                
        except Exception as e:
            print(f"✗ Error filtering {watchlist_name}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Export TradingView watchlists and filter them")
    parser.add_argument("watchlists", nargs="+", 
                      help="Watchlist names to export and filter (e.g., A B C or just B)")
    
    args = parser.parse_args()
    
    print(f"Requested watchlists: {args.watchlists}")
    
    # Step 1: Scrape watchlists from TradingView
    successfully_processed = scrape_watchlist(args.watchlists)
    
    # Step 2: Filter the successfully processed watchlists
    if successfully_processed:
        call_filter_script(successfully_processed)
    else:
        print("\n⚠️  No watchlists were successfully exported, skipping filter step.")
    
    print(f"\n{'='*60}")
    print(f"PIPELINE COMPLETED")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
