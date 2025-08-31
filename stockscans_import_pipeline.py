"""
StockScans Import Pipeline Script
Pipeline that exports from TradingView and imports to StockScans based on import_watchlists_to_stock_scans_pipeline.txt
"""

import time
import sys
import os

def load_stockscans_watchlists():
    """
    Load watchlist names from config/import_watchlists_to_stock_scans_pipeline.txt

    Returns:
        list: List of watchlist names to import to StockScans
    """
    config_file = 'config/import_watchlists_to_stock_scans_pipeline.txt'

    if not os.path.exists(config_file):
        print(f"❌ Config file not found: {config_file}")
        return []
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print(f"❌ Config file is empty")
            return []
        
        # Split by commas and clean up watchlist names
        watchlists = [name.strip() for name in content.split(',') if name.strip()]
        
        print(f"📋 Found {len(watchlists)} watchlists: {', '.join(watchlists)}")
        return watchlists
        
    except Exception:
        print(f"❌ Error reading config file")
        return []

def process_single_watchlist(watchlist_name):
    """
    Process a single watchlist through the complete pipeline
    
    Args:
        watchlist_name (str): Name of watchlist to process
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"� Processing watchlist: {watchlist_name}")
    
    try:
        # Step 1: Export from TradingView
        original_argv = sys.argv.copy()
        sys.argv = ['exportfromtradingview.py', watchlist_name]
        
        export_namespace = {
            '__name__': '__main__',
            '__file__': 'ExportFromTradingview/exportfromtradingview.py'
        }
        with open('ExportFromTradingview/exportfromtradingview.py', encoding='utf-8') as f:
            exec(f.read(), export_namespace)
        
        sys.argv = original_argv
        
        # Brief pause
        time.sleep(1)
        
        # Step 2: Import to StockScans (single watchlist)
        sys.argv = ['import_to_stock_scans.py', watchlist_name]
        
        stockscans_namespace = {
            '__name__': '__main__',
            '__file__': 'StockScans/import_to_stock_scans.py'
        }
        with open('StockScans/import_to_stock_scans.py', encoding='utf-8') as f:
            exec(f.read(), stockscans_namespace)
        
        sys.argv = original_argv
        
        print(f"✅ {watchlist_name} completed")
        return True
        
    except Exception:
        # Suppress detailed error logging
        print(f"❌ {watchlist_name} failed")
        return False

def main():
    print(f"🔗 STOCKSCANS IMPORT PIPELINE")
    start_time = time.time()
    
    watchlists = load_stockscans_watchlists()
    if not watchlists:
        return
    
    print(f"📊 Processing {len(watchlists)} watchlists individually")
    
    successful = 0
    failed = 0
    
    for i, watchlist in enumerate(watchlists, 1):
        print(f"\n[{i}/{len(watchlists)}] {watchlist}")
        
        if process_single_watchlist(watchlist):
            successful += 1
        else:
            failed += 1
        
        # Brief pause between watchlists
        if i < len(watchlists):
            time.sleep(1)
    
    # Final Summary
    duration = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"🎉 PIPELINE COMPLETED")
    print(f"✅ Successful: {successful}/{len(watchlists)}")
    if failed > 0:
        print(f"❌ Failed: {failed}")
    print(f"⏱️  Duration: {duration:.1f}s")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
