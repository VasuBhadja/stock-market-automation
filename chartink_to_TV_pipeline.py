"""
TradingView Pipeline Script
Simple pipeline that runs Chartink scrapper followed by TradingView import
"""

import time

def main():
    print(f"{'='*80}")
    print(f"🚀 TRADINGVIEW PIPELINE STARTED")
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
        return False
    
    # Step 2: Run TradingView Import
    print(f"\n{'='*60}")
    print(f"🚀 STEP 2: Running TradingView Import")
    print(f"{'='*60}")

    import sys
    watchlists = [
        'Chartink_Top gainers %',
        'Chartink_Volume Scan',
        'Chartink_Stocks at 52 week high',
    ]
    original_argv = sys.argv.copy()
    try:
        sys.argv = ['import_to_tv.py'] + watchlists + ['--clear-watchlist']

        # Load import_to_tv without auto-running it, then call main() so we
        # get back which watchlists actually imported.
        import_namespace = {
            '__name__': 'import_to_tv',
            '__file__': 'ImportToTV/import_to_tv.py'
        }
        with open('ImportToTV/import_to_tv.py', encoding='utf-8') as f:
            exec(f.read(), import_namespace)
        successful, failed = import_namespace['main']()
    except Exception as e:
        print(f"❌ Error in TradingView import: {e}")
        return False
    finally:
        sys.argv = original_argv  # Restore original argv

    # Final Summary
    duration = time.time() - start_time

    print(f"\n{'='*80}")
    if not failed:
        print(f"🎉 PIPELINE COMPLETED SUCCESSFULLY!")
    elif successful:
        print(f"⚠️  PIPELINE COMPLETED WITH FAILURES ({len(failed)} of {len(watchlists)} watchlists not updated)")
    else:
        print(f"❌ PIPELINE FAILED - no watchlists were updated")
    print(f"{'='*80}")
    for name in successful:
        print(f"✅ Imported: {name}")
    for name in failed:
        print(f"❌ Not updated: {name} (see errors above)")
    print(f"⏱️  Total Duration: {duration:.1f} seconds")
    print(f"{'='*80}")
    return not failed

if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
