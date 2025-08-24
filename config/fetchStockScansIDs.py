"""
Fetch Watchlist IDs from StockScans API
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
    Fetch all watchlist mappings from StockScans API
    
    Returns:
        dict: Dictionary mapping watchlist names to their IDs
        Example: {"B-1": "c1f83a650fa5ae15b27f22a6", "Test": "62fafcf50db36a9907b33a51", ...}
    """
    try:
        # Get cookies for StockScans
        cookies = get_cookies('stockscans')
        
        # StockScans API endpoint for getting all watchlists
        url = "https://www.stockscans.in/api/user/get-full-watchlists"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'Content-Type': 'application/json',
            'Referer': 'https://www.stockscans.in/watchlists',
            'Sec-Ch-Ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            'Priority': 'u=1, i',
            'Connection': 'keep-alive',
        }
        
        # Make the API request
        response = requests.get(url, headers=headers, cookies=cookies)
        
        if response.status_code == 200:
            data = response.json()
            
            # Extract watchlist mappings
            watchlist_mappings = {}
            
            if isinstance(data, dict) and 'watchlists' in data:
                watchlists = data['watchlists']
                
                if isinstance(watchlists, list):
                    for watchlist in watchlists:
                        if isinstance(watchlist, dict) and 'watchlistName' in watchlist and 'watchlistId' in watchlist:
                            name = watchlist['watchlistName']
                            watchlist_id = watchlist['watchlistId']
                            watchlist_mappings[name] = watchlist_id
            
            print(f"✓ Fetched {len(watchlist_mappings)} watchlist mappings from StockScans")
            return watchlist_mappings
            
        else:
            print(f"❌ Error fetching watchlists: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return {}
            
    except Exception as e:
        print(f"❌ Error fetching watchlist mappings: {e}")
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
    List all available watchlist names from StockScans
    
    Returns:
        list: List of watchlist names
    """
    mappings = fetch_watchlist_mappings()
    return list(mappings.keys())

def get_watchlist_details():
    """
    Get detailed information about all watchlists including companies
    
    Returns:
        list: List of watchlist dictionaries with full details
    """
    try:
        # Get cookies for StockScans
        cookies = get_cookies('stockscans')
        
        # StockScans API endpoint for getting all watchlists
        url = "https://www.stockscans.in/api/user/get-full-watchlists"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'Content-Type': 'application/json',
            'Referer': 'https://www.stockscans.in/watchlists',
            'Sec-Ch-Ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            'Priority': 'u=1, i',
            'Connection': 'keep-alive',
        }
        
        # Make the API request
        response = requests.get(url, headers=headers, cookies=cookies)
        
        if response.status_code == 200:
            data = response.json()
            
            if isinstance(data, dict) and 'watchlists' in data:
                return data['watchlists']
            else:
                print("❌ Unexpected response format")
                return []
            
        else:
            print(f"❌ Error fetching watchlist details: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return []
            
    except Exception as e:
        print(f"❌ Error fetching watchlist details: {e}")
        return []

def print_all_watchlists():
    """
    Print all watchlists with their IDs for debugging
    """
    mappings = fetch_watchlist_mappings()
    
    if mappings:
        print("\n📋 Available StockScans Watchlists:")
        print("-" * 50)
        for name, watchlist_id in mappings.items():
            print(f"{name:25} -> {watchlist_id}")
    else:
        print("❌ No watchlists found or failed to fetch")

def print_watchlist_details():
    """
    Print detailed information about all watchlists including company counts
    """
    watchlists = get_watchlist_details()
    
    if watchlists:
        print("\n📋 StockScans Watchlists Details:")
        print("-" * 60)
        for watchlist in watchlists:
            name = watchlist.get('watchlistName', 'Unknown')
            watchlist_id = watchlist.get('watchlistId', 'Unknown')
            companies = watchlist.get('companies', [])
            company_count = len(companies)
            
            print(f"{name:25} -> {watchlist_id} ({company_count} companies)")
    else:
        print("❌ No watchlist details found or failed to fetch")

if __name__ == "__main__":
    # When run directly, show all available watchlists
    print("🔍 Fetching all watchlist mappings from StockScans...")
    print_all_watchlists()
    
    print("\n" + "="*60)
    print_watchlist_details()
