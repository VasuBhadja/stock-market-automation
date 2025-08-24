"""
StockScans Import Script
Imports symbols from filtered TV files to StockScans watchlists
Handles multiple watchlists with proper count management
"""

import requests
import json
import os
import sys
import argparse
import glob
import re

# Add the parent directory to the path so we can import from config
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from config.cookiemanager import get_cookies
from config.fetchStockScansIDs import fetch_watchlist_mappings

# Global configuration
MAX_WATCHLISTS = 5
BASE_URL = "https://www.stockscans.in/api/user"

# Load cookies at module level
cookies = get_cookies('stockscans')

# API headers
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Accept-Language': 'en-US,en;q=0.9',
    'Content-Type': 'application/json',
    'Referer': 'https://www.stockscans.in/watchlists',
    'Origin': 'https://www.stockscans.in',
    'Connection': 'keep-alive',
}

def print_requirements():
    """Print script requirements"""
    print("📋 REQUIREMENTS:")
    print("  - config/cookies/stockscans_cookie.txt (with valid cookies)")
    print("  - TV_Filter directory with numbered files (e.g., B0.txt, B1.txt)")
    print("  - Maximum 5 watchlists per account")

def get_filtered_files_for_watchlist(watchlist_base_name):
    """
    Get all numbered filtered files for a watchlist base name
    
    Args:
        watchlist_base_name: Base name like 'B' or 'A'
    
    Returns:
        list: List of file paths like ['TV_Filter/B0.txt', 'TV_Filter/B1.txt']
    """
    tv_filter_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'TV_Filter')
    
    # Look for files like B0.txt, B1.txt, B2.txt (but not B.txt)
    pattern = os.path.join(tv_filter_dir, f"{watchlist_base_name}[0-9]*.txt")
    files = glob.glob(pattern)
    
    # Sort files numerically (B0, B1, B2, etc.)
    def extract_number(filepath):
        filename = os.path.basename(filepath)
        match = re.search(rf"{watchlist_base_name}(\d+)", filename)
        return int(match.group(1)) if match else 0
    
    files.sort(key=extract_number)
    return files

def load_symbols_from_file(file_path):
    """
    Load symbols from a filtered file
    
    Args:
        file_path: Path to the file containing symbols
    
    Returns:
        list: List of symbols
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print(f"⚠️  Warning: {os.path.basename(file_path)} is empty")
            return []
        
        # Split by comma and clean up symbols
        symbols = [symbol.strip() for symbol in content.split(',') if symbol.strip()]
        
        print(f"📄 Loaded {len(symbols)} symbols from {os.path.basename(file_path)}")
        return symbols
        
    except FileNotFoundError:
        print(f"❌ Error: File not found: {file_path}")
        return []
    except Exception as e:
        print(f"❌ Error loading symbols from {file_path}: {e}")
        return []

def delete_watchlist(watchlist_id, watchlist_name):
    """
    Delete a watchlist from StockScans
    
    Args:
        watchlist_id: ID of the watchlist to delete
        watchlist_name: Name of the watchlist (for logging)
    
    Returns:
        bool: True if successful, False otherwise
    """
    delete_url = f"{BASE_URL}/delete-watchlist"
    
    payload = {
        "watchlistId": watchlist_id
    }
    
    try:
        response = requests.post(delete_url, headers=headers, cookies=cookies, json=payload)
        
        if response.status_code == 200:
            print(f"✓ Deleted watchlist: {watchlist_name}")
            return True
        else:
            print(f"❌ Failed to delete watchlist {watchlist_name}: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error deleting watchlist {watchlist_name}: {e}")
        return False

def create_watchlist(watchlist_name):
    """
    Create a new watchlist in StockScans
    
    Args:
        watchlist_name: Name of the watchlist to create
    
    Returns:
        str: Watchlist ID if successful, None otherwise
    """
    create_url = f"{BASE_URL}/create-new-watchlist"
    
    payload = {
        "watchlistName": watchlist_name,
        "companyIds": []
    }
    
    try:
        response = requests.post(create_url, headers=headers, cookies=cookies, json=payload)
        
        if response.status_code == 200:
            data = response.json()
            # Extract watchlist ID from response
            watchlist_id = data.get('watchlistId') or data.get('_id')
            print(f"✓ Created watchlist: {watchlist_name} (ID: {watchlist_id})")
            return watchlist_id
        else:
            print(f"❌ Failed to create watchlist {watchlist_name}: {response.status_code}")
            print(f"Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error creating watchlist {watchlist_name}: {e}")
        return None

def add_symbols_to_watchlist(watchlist_id, watchlist_name, symbols):
    """
    Add symbols to a StockScans watchlist
    
    Args:
        watchlist_id: ID of the watchlist
        watchlist_name: Name of the watchlist (for logging)
        symbols: List of symbols to add
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not symbols:
        print(f"⚠️  No symbols to add to {watchlist_name}")
        return True
    
    add_url = f"{BASE_URL}/add-bulk-watchlist-company-ids"
    
    payload = {
        "watchlistId": watchlist_id,
        "companyIds": symbols
    }
    
    try:
        response = requests.post(add_url, headers=headers, cookies=cookies, json=payload)
        
        if response.status_code == 200:
            print(f"✓ Added {len(symbols)} symbols to {watchlist_name}")
            return True
        else:
            print(f"❌ Failed to add symbols to {watchlist_name}: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error adding symbols to {watchlist_name}: {e}")
        return False

def process_watchlists(watchlist_names, delete_first=False):
    """
    Process multiple watchlists with proper count management
    
    Args:
        watchlist_names: List of base watchlist names (e.g., ['B', 'A'])
        delete_first: Whether to delete existing watchlists first
    
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*60}")
    print(f"STOCKSCANS IMPORT PROCESS")
    print(f"{'='*60}")
    
    # Step 1: Fetch current watchlist mappings
    print("🔍 Fetching current watchlist mappings...")
    current_mappings = fetch_watchlist_mappings()
    current_count = len(current_mappings)
    
    print(f"📊 Current watchlist count: {current_count}/{MAX_WATCHLISTS}")
    
    # Step 2: Collect all numbered files for each watchlist
    all_files_to_process = []
    
    for base_name in watchlist_names:
        files = get_filtered_files_for_watchlist(base_name)
        if not files:
            print(f"⚠️  No numbered files found for watchlist base '{base_name}'")
            continue
        
        for file_path in files:
            filename = os.path.basename(file_path)
            watchlist_name = filename.replace('.txt', '')
            all_files_to_process.append({
                'base_name': base_name,
                'watchlist_name': watchlist_name,
                'file_path': file_path
            })
    
    if not all_files_to_process:
        print("❌ No valid files found to process")
        return False
    
    print(f"📋 Found {len(all_files_to_process)} watchlists to process:")
    for item in all_files_to_process:
        print(f"  - {item['watchlist_name']}")
    
    # Step 3: Delete existing watchlists if requested
    if delete_first:
        print(f"\n🗑️  Deleting existing watchlists...")
        for item in all_files_to_process:
            watchlist_name = item['watchlist_name']
            if watchlist_name in current_mappings:
                watchlist_id = current_mappings[watchlist_name]
                if delete_watchlist(watchlist_id, watchlist_name):
                    current_count -= 1
                    del current_mappings[watchlist_name]
    
    # Step 4: Create and populate watchlists (respecting max count)
    print(f"\n📝 Creating and populating watchlists...")
    successful_count = 0
    
    for item in all_files_to_process:
        watchlist_name = item['watchlist_name']
        file_path = item['file_path']
        
        # Check if we've reached the maximum count
        if current_count >= MAX_WATCHLISTS:
            print(f"⚠️  Maximum watchlist limit ({MAX_WATCHLISTS}) reached. Skipping remaining watchlists.")
            break
        
        # Load symbols from file
        symbols = load_symbols_from_file(file_path)
        if not symbols:
            print(f"⚠️  Skipping {watchlist_name} (no symbols)")
            continue
        
        # Create watchlist
        watchlist_id = create_watchlist(watchlist_name)
        if not watchlist_id:
            print(f"❌ Failed to create {watchlist_name}")
            continue
        
        current_count += 1
        
        # Add symbols to watchlist
        if add_symbols_to_watchlist(watchlist_id, watchlist_name, symbols):
            successful_count += 1
        else:
            print(f"❌ Failed to add symbols to {watchlist_name}")
    
    print(f"\n✅ Successfully processed {successful_count}/{len(all_files_to_process)} watchlists")
    print(f"📊 Final watchlist count: {current_count}/{MAX_WATCHLISTS}")
    
    return successful_count > 0

def main():
    parser = argparse.ArgumentParser(description="Import symbols from filtered TV files to StockScans watchlists")
    parser.add_argument("watchlists", nargs="+", 
                      help="Base watchlist names to process (e.g., B A)")
    parser.add_argument("--delete-watchlist", action="store_true",
                      help="Delete existing watchlists before creating new ones")
    
    args = parser.parse_args()
    
    print(f"🎯 Target watchlist bases: {args.watchlists}")
    if args.delete_watchlist:
        print("🗑️  Delete mode: ON")
    
    print_requirements()
    
    # Process watchlists
    success = process_watchlists(args.watchlists, args.delete_watchlist)
    
    if success:
        print(f"\n{'='*60}")
        print(f"✅ STOCKSCANS IMPORT COMPLETED SUCCESSFULLY")
        print(f"{'='*60}")
    else:
        print(f"\n{'='*60}")
        print(f"❌ STOCKSCANS IMPORT FAILED")
        print(f"{'='*60}")
        sys.exit(1)

if __name__ == "__main__":
    main()
