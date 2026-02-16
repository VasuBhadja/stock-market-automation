"""
Fetch Watchlist IDs from TradingView API
Dynamically retrieves all watchlist names and their corresponding IDs
"""

import requests
import json
import sys
import os

# Add the parent directory to the path to import cookiemanager
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.cookiemanager import get_cookies

def fetch_watchlist_mappings():
    """
    Fetch all watchlist mappings from TradingView API
    
    Returns:
        dict: Dictionary mapping watchlist names to their IDs
        Example: {"A": "200035300", "B": "200035301", ...}
    """
    try:
        # Get cookies for TradingView
        cookies = get_cookies('tradingview')
        
        # TradingView API endpoint for getting all watchlists
        url = "https://www.tradingview.com/api/v1/symbols_list/custom/"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.tradingview.com/',
            'Connection': 'keep-alive',
        }
        
        # Make the API request
        response = requests.get(url, headers=headers, cookies=cookies)
        
        if response.status_code == 200:
            data = response.json()
            
            # Extract watchlist mappings
            watchlist_mappings = {}
            
            if isinstance(data, list):
                for watchlist in data:
                    if isinstance(watchlist, dict) and 'name' in watchlist and 'id' in watchlist:
                        name = watchlist['name']
                        watchlist_id = str(watchlist['id'])
                        watchlist_mappings[name] = watchlist_id
            
            print(f"[OK] Fetched {len(watchlist_mappings)} watchlist mappings from TradingView")
            return watchlist_mappings
            
        else:
            print(f"[ERROR] Error fetching watchlists: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return {}
            
    except Exception as e:
        print(f"[ERROR] Error fetching watchlist mappings: {e}")
        return {}

def get_watchlist_id(watchlist_name):
    """
    Get the watchlist ID for a specific watchlist name
    
    Args:
        watchlist_name: Name of the watchlist to find
    
    Returns:
        str: Watchlist ID or None if not found
    """
    mappings = fetch_watchlist_mappings()
    return mappings.get(watchlist_name)

def list_available_watchlists():
    """
    List all available watchlist names from TradingView
    
    Returns:
        list: List of watchlist names
    """
    mappings = fetch_watchlist_mappings()
    return list(mappings.keys())

def print_all_watchlists():
    """
    Print all watchlists with their IDs for debugging
    """
    mappings = fetch_watchlist_mappings()
    
    if mappings:
        print("\n📋 Available Watchlists:")
        print("-" * 40)
        for name, watchlist_id in mappings.items():
            print(f"{name:20} -> {watchlist_id}")
    else:
        print("[ERROR] No watchlists found or failed to fetch")

if __name__ == "__main__":
    # When run directly, show all available watchlists
    print("🔍 Fetching all watchlist mappings from TradingView...")
    print_all_watchlists()
