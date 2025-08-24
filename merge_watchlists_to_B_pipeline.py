"""
TradingView Merge Pipeline Script
Pipeline that exports, combines, and imports watchlists based on merge_watchlists_to_B_pipeline.txt
"""

import time
import sys
import os

def load_merge_watchlists():
    """
    Load watchlist names from config/merge_watchlists_to_B_pipeline.txt

    Returns:
        list: List of watchlist names to merge
    """
    config_file = 'config/merge_watchlists_to_B_pipeline.txt'
    
    if not os.path.exists(config_file):
        print(f"❌ Error: {config_file} not found")
        print("Please create config/merge_watchlists_to_B_pipeline.txt with comma-separated watchlist names")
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
    print(f"🔗 TRADINGVIEW MERGE PIPELINE STARTED")
    print(f"{'='*80}")
    
    start_time = time.time()
    
    # Step 1: Load watchlist names from config file
    print(f"\n{'='*60}")
    print(f"🚀 STEP 1: Loading Merge Watchlists")
    print(f"{'='*60}")
    
    watchlists = load_merge_watchlists()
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
    print(f"\n⏳ Waiting 5 seconds before combining...")
    time.sleep(5)
    
    # Step 3: Combine watchlists
    print(f"\n{'='*60}")
    print(f"🚀 STEP 3: Combining Watchlists")
    print(f"{'='*60}")
    
    try:
        # Set up arguments for combine script
        sys.argv = ['combinewatchlist.py'] + watchlists
        
        # Execute combine script with its own namespace
        combine_namespace = {
            '__name__': '__main__',
            '__file__': 'CombineFiles/combinewatchlist.py'
        }
        with open('CombineFiles/combinewatchlist.py', encoding='utf-8') as f:
            exec(f.read(), combine_namespace)
        
        sys.argv = original_argv  # Restore original argv
        print("✅ Watchlist combination completed successfully")
    except Exception as e:
        print(f"❌ Error in watchlist combination: {e}")
        return
    
    # Sleep 5 seconds
    print(f"\n⏳ Waiting 5 seconds before importing...")
    time.sleep(5)
    
    # Step 4: Import combined watchlist to TradingView
    print(f"\n{'='*60}")
    print(f"🚀 STEP 4: Importing Combined Watchlist")
    print(f"{'='*60}")
    
    try:
        # Set up arguments for import script (only B, no --clear-watchlist)
        sys.argv = ['import_to_tv.py', 'B']
        
        # Execute import script with its own namespace
        import_namespace = {
            '__name__': '__main__',
            '__file__': 'ImportToTV/import_to_tv.py'
        }
        with open('ImportToTV/import_to_tv.py', encoding='utf-8') as f:
            exec(f.read(), import_namespace)
        
        sys.argv = original_argv  # Restore original argv
        print("✅ TradingView import completed successfully")
    except Exception as e:
        print(f"❌ Error in TradingView import: {e}")
        return
    
    # Final Summary
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"\n{'='*80}")
    print(f"🎉 MERGE PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"{'='*80}")
    print(f"✅ Exported watchlists from TradingView:")
    for watchlist in watchlists:
        print(f"   - {watchlist}")
    print(f"✅ Combined into B.txt file")
    print(f"✅ Imported combined watchlist 'B' to TradingView")
    print(f"⏱️  Total Duration: {duration:.1f} seconds")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
