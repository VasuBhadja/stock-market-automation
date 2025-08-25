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
        print(f"❌ Error: {config_file} not found")
        print("Please create config/import_watchlists_to_stock_scans_pipeline.txt with comma-separated watchlist names")
        return []
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print(f"❌ Error: {config_file} is empty")
            return []
        
        # Split by commas and clean up watchlist names
        watchlists = [name.strip() for name in content.split(',') if name.strip()]
        
        print(f"📋 Loaded {len(watchlists)} watchlists from {config_file}:")
        for watchlist in watchlists:
            print(f"  - {watchlist}")
        
        return watchlists
        
    except Exception as e:
        print(f"❌ Error reading {config_file}: {e}")
        return []

def main():
    print(f"{'='*80}")
    print(f"🔗 STOCKSCANS IMPORT PIPELINE STARTED")
    print(f"{'='*80}")
    
    start_time = time.time()
    
    # Step 1: Load watchlist names from config file
    print(f"\n{'='*60}")
    print(f"🚀 STEP 1: Loading StockScans Import Watchlists")
    print(f"{'='*60}")
    
    watchlists = load_stockscans_watchlists()
    if not watchlists:
        print("❌ No watchlists to process. Exiting.")
        return
    
    # Step 2: Export watchlists from TradingView
    print(f"\n{'='*60}")
    print(f"🚀 STEP 2: Exporting from TradingView")
    print(f"{'='*60}")
    
    try:
        # Set up arguments for export script
        original_argv = sys.argv.copy()
        sys.argv = ['exportfromtradingview.py'] + watchlists
        
        # Execute export script with its own namespace
        export_namespace = {
            '__name__': '__main__',
            '__file__': 'ExportFromTradingview/exportfromtradingview.py'
        }
        with open('ExportFromTradingview/exportfromtradingview.py', encoding='utf-8') as f:
            exec(f.read(), export_namespace)
        
        sys.argv = original_argv  # Restore original argv
        print("✅ TradingView export completed successfully")
    except Exception as e:
        print(f"❌ Error in TradingView export: {e}")
        return
    
    # Sleep 5 seconds
    print(f"\n⏳ Waiting 5 seconds before importing to StockScans...")
    time.sleep(5)
    
    # Step 3: Import to StockScans
    print(f"\n{'='*60}")
    print(f"🚀 STEP 3: Importing to StockScans")
    print(f"{'='*60}")
    
    try:
        # Set up arguments for StockScans import script (with --delete-watchlist flag)
        sys.argv = ['import_to_stock_scans.py'] + watchlists + ['--delete-watchlist']
        
        # Execute StockScans import script with its own namespace
        stockscans_namespace = {
            '__name__': '__main__',
            '__file__': 'StockScans/import_to_stock_scans.py'
        }
        with open('StockScans/import_to_stock_scans.py', encoding='utf-8') as f:
            exec(f.read(), stockscans_namespace)
        
        sys.argv = original_argv  # Restore original argv
        print("✅ StockScans import completed successfully")
    except Exception as e:
        print(f"❌ Error in StockScans import: {e}")
        return
    
    # Final Summary
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"\n{'='*80}")
    print(f"🎉 STOCKSCANS IMPORT PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"{'='*80}")
    print(f"✅ Exported watchlists from TradingView:")
    for watchlist in watchlists:
        print(f"   - {watchlist}")
    print(f"✅ Imported watchlists to StockScans (with delete-watchlist enabled)")
    print(f"⏱️  Total Duration: {duration:.1f} seconds")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
