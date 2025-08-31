"""
TradingView → StockScans → TradingView Complete Pipeline
=======================================================

COMPREHENSIVE WORKFLOW DESCRIPTION:
==================================

This pipeline creates a complete roundtrip workflow: TradingView → StockScans → TradingView.
It exports watchlists from TradingView, feeds them to StockScans for analysis, processes the resulting 
CSV data with industry grouping, and imports the processed data back to TradingView.

PURPOSE & USE CASE:
==================
- Export raw stock symbols from TradingView watchlists
- Use StockScans API to enrich data with industry/sector information
- Process and group stocks by industry for better organization
- Import the enhanced, industry-grouped data back to TradingView
- Create organized watchlists with industry-based categorization

COMPLETE WORKFLOW STAGES:
========================

STAGE 1: TradingView Export (via stockscans_import_pipeline.py)
------------------------------------------------------------
Input: config/tv_stockscans_tv_pipeline.txt
- Reads watchlist names from configuration file
- Exports specified watchlists from TradingView to ExportFromTradingview/ directory
- Creates raw symbol files (A.txt, B.txt, Current Trades.txt, etc.)
- Uses TradingView API to extract symbol lists

STAGE 2: StockScans Import & Analysis (via stockscans_import_pipeline.py) 
-----------------------------------------------------------------------
- Takes exported TradingView files from Stage 1
- Filters and processes symbols through TV_Filter/
- Imports processed symbols to StockScans watchlists
- StockScans enriches data with:
  * Industry classifications
  * Sector information  
  * Market capitalization
  * Financial metrics
  * Technical indicators

STAGE 3: StockScans CSV Export
----------------------------
- Exports enriched watchlist data from StockScans to CSV files
- Uses StockScans API to download industry-classified data
- Creates CSV files in StockScansDownloadedFiles/ directory

STAGE 4: CSV Processing & TradingView Import  
------------------------------------------
- Processes CSV files to extract industry-grouped data
- Creates TradingView-compatible format with industry categorization
- Imports processed data back to TradingView with organized structure

DETAILED EXAMPLE WORKFLOW:
=========================

Configuration File (config/tv_stockscans_tv_pipeline.txt):
---------------------------------------------------------
Content: "A,B,Current Trades"

Stage 1 - TradingView Export:
---------------------------
Watchlist "A" → ExportFromTradingview/A.txt
Content: NSE:RELIANCE,NSE:TCS,NSE:HDFC,NSE:INFY,NSE:ICICIBANK

Watchlist "B" → ExportFromTradingview/B.txt  
Content: NSE:SBIN,NSE:AXISBANK,NSE:KOTAKBANK,NSE:HDFCBANK

Stage 2 - StockScans Import:
---------------------------
- Filters symbols through TV_Filter/
- Imports to StockScans watchlists "A" and "B"
- StockScans analyzes and enriches with industry data

Stage 3 - StockScans Export & Processing:
----------------------------------------
StockScans CSV Export → StockScansDownloadedFiles/
- Watchlist.A0.csv (contains: symbol, industry, sector, market cap, etc.)
- Watchlist.B0.csv

CSV Processing → Industry Grouping:
- RELIANCE: Oil & Gas
- TCS, INFY: Information Technology  
- HDFC, ICICIBANK: Banking
- etc.

Formatted Output → ImportToTV/A.txt:
###INFORMATION TECHNOLOGY(2),NSE:TCS,NSE:INFY,###BANKING(2),NSE:HDFC,NSE:ICICIBANK,###OIL & GAS(1),NSE:RELIANCE

Stage 4 - TradingView Re-Import:
-------------------------------
- Imports enhanced A.txt back to TradingView
- Creates organized watchlist with industry-based grouping
- Users see stocks categorized by industry instead of random order

PIPELINE DEPENDENCIES & FILE FLOW:
==================================

Input Files:
-----------
- config/tv_stockscans_tv_pipeline.txt (watchlist configuration)
- TradingView cookies (for export/import)
- StockScans cookies (for data enrichment)

Intermediate Files:
------------------
- ExportFromTradingview/{watchlist}.txt (raw TradingView exports)
- TV_Filter/{watchlist}.txt (filtered symbols)
- StockScansDownloadedFiles/Watchlist.{watchlist}*.csv (enriched CSV data)

Output Files:
------------
- ImportToTV/{watchlist}.txt (industry-grouped TradingView format)
- MapAndFilterStockScansExcel/{watchlist}.txt (backup copy)

CALLED PIPELINES & SCRIPTS:
==========================

1. stockscans_import_pipeline.py
   - Handles TradingView export
   - Manages StockScans import process
   - Coordinates symbol filtering

2. stockscans_to_tv_pipeline.py  
   - Exports data from StockScans
   - Processes CSV files with industry grouping
   - Imports enhanced data back to TradingView

ERROR HANDLING & VALIDATION:
============================
- Configuration file validation
- TradingView API authentication checks
- StockScans API response validation
- CSV processing error handling
- File existence verification
- Industry name sanitization for TradingView compatibility

BENEFITS OF THIS PIPELINE:
=========================
✅ Automated industry classification using StockScans data
✅ Enhanced TradingView watchlists with meaningful organization
✅ Consistent data formatting across platforms
✅ Scalable processing for multiple watchlists
✅ Error handling and validation at each stage
✅ Complete audit trail with intermediate files
✅ Preservation of original data with enhanced versions

TYPICAL USE CASES:
=================
- Portfolio organization by industry sectors
- Market analysis with industry-based grouping  
- Research workflows requiring categorized stock lists
- Automated watchlist enhancement and maintenance
- Cross-platform data synchronization with enrichment
"""

import time
import sys
import os

def load_tv_stockscans_tv_watchlists():
    """
    Load watchlist names from config/tv_stockscans_tv_pipeline.txt
    
    This configuration file determines which watchlists will go through the complete
    TradingView → StockScans → TradingView pipeline for industry-based enhancement.

    Returns:
        list: List of watchlist names to process through the complete pipeline
        
    Example:
        If config file contains: "A,B,Current Trades"
        Returns: ['A', 'B', 'Current Trades']
    """
    config_file = 'config/tv_stockscans_tv_pipeline.txt'

    if not os.path.exists(config_file):
        print(f"❌ Error: {config_file} not found")
        print("Please create this file with comma-separated watchlist names")
        print("Example content: A,B,Current Trades")
        return []

    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
        if not content:
            print(f"❌ Error: {config_file} is empty")
            print("Please add comma-separated watchlist names")
            print("Example: A,B,Current Trades")
            return []
            
        # Split by comma and clean up whitespace
        watchlists = [name.strip() for name in content.split(',') if name.strip()]
        
        if not watchlists:
            print(f"❌ Error: No valid watchlist names found in {config_file}")
            return []
            
        print(f"✅ Loaded {len(watchlists)} watchlists from {config_file}")
        for i, watchlist in enumerate(watchlists, 1):
            print(f"   {i}. {watchlist}")
            
        return watchlists
        
    except Exception as e:
        print(f"❌ Error reading {config_file}: {e}")
        return []

def run_stockscans_import_pipeline(watchlists):
    """
    Execute the StockScans import pipeline
    
    This stage:
    1. Exports watchlists from TradingView
    2. Filters symbols through TV_Filter
    3. Imports filtered symbols to StockScans for enrichment
    
    Args:
        watchlists (list): List of watchlist names to process
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"🚀 STAGE 1 & 2: TRADINGVIEW EXPORT → STOCKSCANS IMPORT")
    print(f"{'='*80}")
    print(f"📋 Processing watchlists: {', '.join(watchlists)}")
    print(f"🎯 Purpose: Export from TradingView and import to StockScans for enrichment")
    
    try:
        # First, update the import configuration file for stockscans_import_pipeline
        import_config_file = 'config/import_watchlists_to_stock_scans_pipeline.txt'
        
        # Write watchlists to import configuration with UTF-8 encoding
        with open(import_config_file, 'w', encoding='utf-8') as f:
            f.write(','.join(watchlists))
        
        print(f"✅ Updated import configuration: {import_config_file}")
        
        # Import and run the stockscans import pipeline
        print(f"📦 Loading stockscans_import_pipeline.py...")
        
        # Import the module
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import stockscans_import_pipeline
        
        # Execute the pipeline
        print(f"🚀 Executing TradingView → StockScans pipeline...")
        
        # Create a clean namespace for execution
        pipeline_namespace = {
            '__name__': '__main__',
            '__file__': 'stockscans_import_pipeline.py'
        }
        
        # Read and execute the pipeline script with UTF-8 encoding
        with open('stockscans_import_pipeline.py', 'r', encoding='utf-8') as f:
            pipeline_code = f.read()
        
        # Execute the pipeline in isolated namespace
        exec(pipeline_code, pipeline_namespace)
        
        print(f"✅ Stage 1 & 2 completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error in StockScans import pipeline: {e}")
        return False

def run_stockscans_export(watchlists):
    """
    Export watchlists from StockScans to CSV files
    
    This step exports the enriched data from StockScans after it has been imported
    and processed by StockScans with industry/sector information.
    
    Args:
        watchlists (list): List of watchlist names to export
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"🚀 STAGE 3A: STOCKSCANS CSV EXPORT")
    print(f"{'='*80}")
    print(f"📋 Exporting watchlists from StockScans: {', '.join(watchlists)}")
    print(f"🎯 Purpose: Export enriched data with industry information to CSV files")
    
    try:
        # Import and run the stockscans export script
        print(f"📦 Loading StockScans export functionality...")
        
        # Import the stockscans_export module
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'StockScans'))
        
        # Import the export function
        from stockscans_export import export_all_watchlists
        
        print(f"🚀 Executing StockScans export...")
        
        # Export the specific watchlists (this will find ABC0, DEF0, etc.)
        results = export_all_watchlists(specific_watchlists=watchlists)
        
        if results['success'] > 0:
            print(f"✅ Successfully exported {results['success']} watchlists to CSV")
            print(f"📁 CSV files saved in: StockScansDownloadedFiles/")
            return True
        else:
            print(f"❌ No watchlists were successfully exported")
            print(f"💡 This might happen if:")
            print(f"   - Watchlists don't exist in StockScans")
            print(f"   - Invalid StockScans cookies")
            print(f"   - Network connection issues")
            return False
        
    except Exception as e:
        print(f"❌ Error in StockScans export: {e}")
        return False

def run_stockscans_to_tv_pipeline(watchlists):
    """
    Execute the StockScans to TradingView pipeline
    
    This stage:
    1. Exports enriched data from StockScans to CSV (NEW STEP)
    2. Processes CSV files with industry grouping
    3. Imports processed data back to TradingView
    
    Args:
        watchlists (list): List of watchlist names to process
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"🚀 STAGE 3 & 4: STOCKSCANS EXPORT → CSV PROCESSING → TRADINGVIEW IMPORT")
    print(f"{'='*80}")
    print(f"📋 Processing watchlists: {', '.join(watchlists)}")
    print(f"🎯 Purpose: Export from StockScans, process with industry grouping, import to TradingView")
    
    # Step 3A: Export from StockScans to CSV
    export_success = run_stockscans_export(watchlists)
    if not export_success:
        print(f"❌ StockScans export failed - Cannot proceed with CSV processing")
        return False
    
    # Add delay for file system sync
    print(f"\n⏱️  Waiting 3 seconds for CSV files to be written...")
    time.sleep(3)
    
    try:
        # Step 3B & 4: Process CSV and import to TradingView
        # Update the StockScans to TV configuration file
        stockscans_to_tv_config_file = 'config/StockScans_to_TV_pipeline.txt'
        
        # Write watchlists to configuration with UTF-8 encoding
        with open(stockscans_to_tv_config_file, 'w', encoding='utf-8') as f:
            f.write(','.join(watchlists))
        
        print(f"✅ Updated StockScans to TV configuration: {stockscans_to_tv_config_file}")
        
        # Import and run the stockscans to TV pipeline
        print(f"📦 Loading stockscans_to_tv_pipeline.py...")
        
        # Create a clean namespace for execution
        pipeline_namespace = {
            '__name__': '__main__',
            '__file__': 'stockscans_to_tv_pipeline.py'
        }
        
        # Read and execute the pipeline script with UTF-8 encoding
        with open('stockscans_to_tv_pipeline.py', 'r', encoding='utf-8') as f:
            pipeline_code = f.read()
        
        # Execute the pipeline in isolated namespace
        exec(pipeline_code, pipeline_namespace)
        
        print(f"✅ Stage 3 & 4 completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error in StockScans to TradingView pipeline: {e}")
        return False

def main():
    """
    Main pipeline orchestrator
    
    Coordinates the complete TradingView → StockScans → TradingView workflow
    with comprehensive logging and error handling.
    """
    print(f"{'='*100}")
    print(f"🔄 TRADINGVIEW → STOCKSCANS → TRADINGVIEW COMPLETE PIPELINE")
    print(f"{'='*100}")
    print(f"⏰ Started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📖 Purpose: Complete roundtrip workflow with StockScans industry enrichment")
    
    # Stage 0: Load configuration
    print(f"\n{'='*80}")
    print(f"📋 STAGE 0: CONFIGURATION LOADING")
    print(f"{'='*80}")
    
    watchlists = load_tv_stockscans_tv_watchlists()
    
    if not watchlists:
        print(f"❌ Pipeline aborted: No valid watchlists found")
        print(f"💡 Please check config/tv_stockscans_tv_pipeline.txt")
        return False
    
    print(f"✅ Configuration loaded successfully")
    print(f"📊 Total watchlists to process: {len(watchlists)}")
    
    # Add delay for user to review
    print(f"\n⏱️  Starting pipeline in 3 seconds...")
    time.sleep(3)
    
    pipeline_success = True
    
    # Stage 1 & 2: TradingView → StockScans
    stage1_success = run_stockscans_import_pipeline(watchlists)
    if not stage1_success:
        print(f"❌ Stage 1 & 2 failed - Pipeline aborted")
        pipeline_success = False
    else:
        # Add delay between stages for data processing
        print(f"\n⏱️  Waiting 5 seconds for data processing...")
        time.sleep(5)
        
        # Stage 3 & 4: StockScans → TradingView  
        stage2_success = run_stockscans_to_tv_pipeline(watchlists)
        if not stage2_success:
            print(f"❌ Stage 3 & 4 failed")
            pipeline_success = False
    
    # Final summary
    print(f"\n{'='*100}")
    print(f"📊 PIPELINE EXECUTION SUMMARY")
    print(f"{'='*100}")
    print(f"⏰ Completed at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📋 Processed watchlists: {', '.join(watchlists)}")
    
    if pipeline_success:
        print(f"✅ PIPELINE COMPLETED SUCCESSFULLY!")
        print(f"🎯 Results:")
        print(f"   - TradingView watchlists exported and enhanced with industry data")
        print(f"   - StockScans enrichment applied (industry, sector, metrics)")
        print(f"   - Industry-grouped data imported back to TradingView")
        print(f"   - Enhanced watchlists available in TradingView with organized categories")
        
        print(f"\n📁 Output files created:")
        for watchlist in watchlists:
            print(f"   - ImportToTV/{watchlist}.txt (industry-grouped format)")
            print(f"   - MapAndFilterStockScansExcel/{watchlist}.txt (backup copy)")
        
        print(f"\n🎉 Your TradingView watchlists are now enhanced with industry-based organization!")
    else:
        print(f"❌ PIPELINE FAILED")
        print(f"💡 Please check the error messages above and retry")
        print(f"🔧 Common issues:")
        print(f"   - Invalid cookies (TradingView or StockScans)")
        print(f"   - Network connectivity problems")
        print(f"   - Missing or empty watchlists")
        print(f"   - API rate limiting")
    
    print(f"{'='*100}")
    return pipeline_success

if __name__ == "__main__":
    main()
