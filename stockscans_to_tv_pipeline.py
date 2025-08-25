"""
StockScans to TradingView Pipeline Script
========================================

COMPREHENSIVE WORKFLOW DESCRIPTION:
==================================

This pipeline automates the complete process of converting StockScans CSV data into TradingView watchlists.
It bridges the gap between StockScans data exports and TradingView imports with proper formatting and industry grouping.

INPUT SOURCE:
============
- Configuration: config/StockScans_to_TV_pipeline.txt (comma-separated watchlist names like "A,B,Current")
- Data Source: StockScansDownloadedFiles/ directory containing CSV files
  * Expected CSV naming: Watchlist.{name}{number}.csv
  * Example: Watchlist.A0.csv, Watchlist.A1.csv, Watchlist.B0.csv, etc.

DETAILED WORKFLOW WITH EXAMPLE:
==============================

EXAMPLE SCENARIO: Config file contains "A,B"

STEP 1: CSV Processing (process_csv.py)
--------------------------------------
Input: Watchlist names from config file (A, B)

For Watchlist "A":
- Searches for: Watchlist.A0.csv, Watchlist.A1.csv, Watchlist.A2.csv, etc.
- Reads CSV columns: companyId, Industry (flexible column detection)
- Sample CSV data:
  companyId          | Industry
  NSE:DIXON         | Consumer Electronics- EMS
  NSE:ZYDUSLIFE     | Pharma- Formulators
  NSE:ALKEM         | Pharma- Formulators
  NSE:MOTILALOFS    | Finance- Capital Markets- Brokers

Processing Logic:
- Groups companies by industry
- Removes duplicates across multiple CSV files
- Sorts industries by company count (descending)
- Formats as: ###INDUSTRY(count),SYMBOL1,SYMBOL2,...

Output for "A":
- Creates: MapAndFilterStockScansExcel/A.txt
- Creates: ImportToTV/A.txt
- Content: ###PHARMA- FORMULATORS(2),NSE:ZYDUSLIFE,NSE:ALKEM,###CONSUMER ELECTRONICS- EMS(1),NSE:DIXON,...

Same process repeats for Watchlist "B".

STEP 2: TradingView Import (import_to_tv.py)
-------------------------------------------
Input: Same watchlist names (A, B) + --clear-watchlist flag

For each watchlist:
- Reads formatted file from ImportToTV/{watchlist}.txt
- Connects to TradingView API using cookies
- Fetches dynamic watchlist ID mapping
- Clears existing watchlist content (due to --clear-watchlist flag)
- Imports symbols to corresponding TradingView watchlist

API Flow:
1. GET watchlist mappings: {"A": "12345", "B": "67890"}
2. POST clear watchlist: https://tradingview.com/api/v1/symbols_list/custom/12345/replace/
3. POST import symbols: https://tradingview.com/api/v1/symbols_list/custom/12345/append/

COMPLETE DATA FLOW EXAMPLE:
===========================

Config: "A,B"
↓
CSV Files: Watchlist.A0.csv, Watchlist.A1.csv, Watchlist.B0.csv
↓
Processing: Group by industry, format, deduplicate
↓
Formatted Files: A.txt, B.txt (both locations)
↓
TradingView: Clear + Import to watchlists "A" and "B"

FINAL RESULT:
============
- TradingView watchlist "A": Contains symbols grouped by industry from StockScans data
- TradingView watchlist "B": Contains symbols grouped by industry from StockScans data
- Local files: Formatted TXT files for future reference

ERROR HANDLING:
==============
- Missing CSV files: Continues with available files, warns about missing ones
- Invalid data: Skips invalid rows, processes valid data
- API failures: Reports errors, continues with remaining watchlists
- Missing columns: Flexible detection of companyId/companyID variations

DEPENDENCIES:
============
- pandas: For CSV processing
- TradingView cookies: For API authentication
- MapAndFilterStockScansExcel/process_csv.py: CSV to TXT conversion
- ImportToTV/import_to_tv.py: TradingView API integration
"""

import time
import sys
import os

def load_stockscans_to_tv_watchlists():
    """
    Load watchlist names from config/StockScans_to_TV_pipeline.txt
    
    Returns:
        list: List of watchlist names to process through StockScans to TradingView pipeline
    """
    config_file = 'config/StockScans_to_TV_pipeline.txt'
    
    if not os.path.exists(config_file):
        print(f"❌ Error: {config_file} not found")
        print("Please create config/StockScans_to_TV_pipeline.txt with comma-separated watchlist names")
        print("Example content: A,B,Current-Trades")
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
    print(f"{'='*90}")
    print(f"🔗 STOCKSCANS TO TRADINGVIEW PIPELINE STARTED")
    print(f"{'='*90}")
    print(f"📊 This pipeline converts StockScans CSV data to TradingView watchlists")
    print(f"🔄 Process: CSV Processing → Formatting → TradingView Import")
    
    start_time = time.time()
    
    # Step 1: Load watchlist names from config file
    print(f"\n{'='*70}")
    print(f"🚀 STEP 1: Loading StockScans to TradingView Configuration")
    print(f"{'='*70}")
    
    watchlists = load_stockscans_to_tv_watchlists()
    if not watchlists:
        print("❌ No watchlists to process. Exiting.")
        return
    
    # Step 2: Process CSV files and create formatted TXT files
    print(f"\n{'='*70}")
    print(f"🚀 STEP 2: Processing StockScans CSV Files")
    print(f"{'='*70}")
    print(f"📄 Converting CSV data to TradingView format...")
    print(f"📁 Input: StockScansDownloadedFiles/Watchlist.{{name}}{{number}}.csv")
    print(f"📁 Output: MapAndFilterStockScansExcel/{{name}}.txt + ImportToTV/{{name}}.txt")
    
    try:
        # Set up arguments for process_csv script
        original_argv = sys.argv.copy()
        sys.argv = ['process_csv.py'] + watchlists
        
        # Execute CSV processing script with its own namespace
        csv_namespace = {
            '__name__': '__main__',
            '__file__': 'MapAndFilterStockScansExcel/process_csv.py'
        }
        with open('MapAndFilterStockScansExcel/process_csv.py', encoding='utf-8') as f:
            exec(f.read(), csv_namespace)
        
        sys.argv = original_argv  # Restore original argv
        print("✅ StockScans CSV processing completed successfully")
    except Exception as e:
        print(f"❌ Error in CSV processing: {e}")
        print("🔍 Common issues:")
        print("   - Missing CSV files in StockScansDownloadedFiles/ directory")
        print("   - Invalid CSV structure (missing companyId or Industry columns)")
        print("   - Permission issues with file access")
        return
    
    # Sleep 5 seconds
    print(f"\n⏳ Waiting 5 seconds before importing to TradingView...")
    time.sleep(5)
    
    # Step 3: Import formatted files to TradingView
    print(f"\n{'='*70}")
    print(f"🚀 STEP 3: Importing to TradingView")
    print(f"{'='*70}")
    print(f"🌐 Connecting to TradingView API...")
    print(f"🧹 Clearing existing watchlists (--clear-watchlist enabled)")
    print(f"📈 Importing formatted symbols to TradingView watchlists...")
    
    try:
        # Set up arguments for TradingView import script (with --clear-watchlist flag)
        sys.argv = ['import_to_tv.py'] + watchlists + ['--clear-watchlist']
        
        # Execute TradingView import script with its own namespace
        tv_namespace = {
            '__name__': '__main__',
            '__file__': 'ImportToTV/import_to_tv.py'
        }
        with open('ImportToTV/import_to_tv.py', encoding='utf-8') as f:
            exec(f.read(), tv_namespace)
        
        sys.argv = original_argv  # Restore original argv
        print("✅ TradingView import completed successfully")
    except Exception as e:
        print(f"❌ Error in TradingView import: {e}")
        print("🔍 Common issues:")
        print("   - Invalid TradingView cookies (check config/cookies/tradingview_cookie.json)")
        print("   - Network connection problems")
        print("   - TradingView API changes or rate limiting")
        print("   - Missing formatted TXT files from Step 2")
        return
    
    # Final Summary
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"\n{'='*90}")
    print(f"🎉 STOCKSCANS TO TRADINGVIEW PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"{'='*90}")
    print(f"📊 WORKFLOW SUMMARY:")
    print(f"   1️⃣  Processed CSV files for watchlists: {', '.join(watchlists)}")
    print(f"   2️⃣  Created formatted TXT files with industry grouping")
    print(f"   3️⃣  Imported to TradingView with cleared watchlists")
    print(f"")
    print(f"📁 FILES CREATED:")
    for watchlist in watchlists:
        print(f"   - MapAndFilterStockScansExcel/{watchlist}.txt")
        print(f"   - ImportToTV/{watchlist}.txt")
    print(f"")
    print(f"🌐 TRADINGVIEW WATCHLISTS UPDATED:")
    for watchlist in watchlists:
        print(f"   - Watchlist '{watchlist}': Cleared and imported with StockScans data")
    print(f"")
    print(f"⏱️  Total Pipeline Duration: {duration:.1f} seconds")
    print(f"✅ All operations completed successfully!")
    print(f"{'='*90}")

if __name__ == "__main__":
    main()
