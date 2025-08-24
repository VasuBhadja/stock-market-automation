"""
TradingView Pipeline Script
Simple pipeline that runs Chartink scrapper followed by TradingView import
"""

import time

def main():
    print(f"{'='*80}")
    print(f"� TRADINGVIEW PIPELINE STARTED")
    print(f"{'='*80}")
    
    start_time = time.time()
    
    # Step 1: Run Chartink Scrapper
    print(f"\n{'='*60}")
    print(f"🚀 STEP 1: Running Chartink Scrapper")
    print(f"{'='*60}")
    
    try:
        # Execute chartinkscrapper with its own namespace
        with open('ChartinkScrapper/chartinkscrapper.py', encoding='utf-8') as f:
            exec(f.read(), {'__name__': '__main__'})
        print("✅ Chartink scrapping completed successfully")
    except Exception as e:
        print(f"❌ Error in Chartink scrapper: {e}")
        return

    # Wait 5 seconds between steps
    print(f"\n⏳ Waiting 5 seconds before TradingView import...")
    time.sleep(5)
    
    # Step 2: Run TradingView Import
    print(f"\n{'='*60}")
    print(f"🚀 STEP 2: Running TradingView Import")
    print(f"{'='*60}")
    
    try:
        # Set up arguments for import script
        import sys
        original_argv = sys.argv.copy()
        sys.argv = [
            'import_to_tv.py',
            'Chartink_Top gainers %',
            'Chartink_Volume Scan', 
            'Chartink_Stocks at 52 week high',
            '--clear-watchlist'
        ]
        
        # Execute import_to_tv with its own namespace and required variables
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
    print(f"🎉 PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"{'='*80}")
    print(f"✅ Data scraped from Chartink")
    print(f"✅ Watchlists cleared and imported to TradingView:")
    print(f"   - Top gainers %")
    print(f"   - Volume Scan") 
    print(f"   - Stocks at 52 week high")
    print(f"⏱️  Total Duration: {duration:.1f} seconds")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
