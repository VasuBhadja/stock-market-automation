"""
TradingView → StockScans Full Universe → Peer Analysis → TradingView Pipeline
=============================================================================

COMPREHENSIVE WORKFLOW DESCRIPTION:
==================================

This pipeline creates a complete roundtrip workflow: TradingView → StockScans → TradingView.
It exports watchlists from TradingView, fetches the full universe from StockScans, processes the resulting 
CSV data with industry grouping, and imports the processed data back to TradingView.

PURPOSE & USE CASE:
==================
- Export raw stock symbols from TradingView watchlists
- Use StockScans full universe data to find industry peers
- Process and group stocks by sector:industry combinations
- Import the enhanced, peer-grouped data back to TradingView
- Create organized watchlists with industry peer analysis

COMPLETE WORKFLOW STAGES:
========================

Configuration: config/industry_peers_pipeline.txt (comma-separated watchlist names like "A,B,Current Trades")

STAGE 1: TradingView Export
---------------------------
Purpose: Export specified watchlists from TradingView to get base symbols
Input: Watchlist names from config/industry_peers_pipeline.txt
Process: Call exportfromtradingview.py with watchlist names as arguments
Output: ExportFromTradingview/{watchlist}.txt files with comma-separated symbols

STAGE 2: StockScans Full Universe Export  
----------------------------------------
Purpose: Fetch complete universe of NSE companies with sector/industry data
Input: None (fetches all NSE companies)
Process: Call export_full_universe.py from StockScans directory
Output: StockScansDownloadedFiles/full_universe.csv with all company data

STAGE 3: Peer Analysis & Processing
-----------------------------------
Purpose: Find industry peers for watchlist symbols using full universe data
Input: 
  - TV_Filter/{watchlist}.txt (filtered watchlist symbols)
  - StockScansDownloadedFiles/full_universe.csv (full universe data)
Process: Call process_peers_csv.py with watchlist names as arguments
Output: 
  - MapAndFilterStockScansExcel/{watchlist}_Peers.txt (industry-grouped peers)
  - ImportToTV/{watchlist}_Peers.txt (copy for TradingView import)

STAGE 4: TradingView API Import
------------------------------
Purpose: Import the industry-grouped peer data into TradingView watchlists
Input: ImportToTV/{watchlist}_Peers.txt files with industry-grouped symbols
Process: Call import_to_tv.py with {watchlist}_Peers as arguments
Output: Enhanced TradingView watchlists with industry peer grouping

DETAILED EXAMPLE WORKFLOW:
=========================

Configuration File (config/industry_peers_pipeline.txt):
---------------------------------------------------------
Content: "A,B"

Stage 1 - TradingView Export:
---------------------------
Watchlist "A" → ExportFromTradingview/A.txt
Content: NSE:RELIANCE,NSE:TCS,NSE:HDFC,NSE:INFY

Stage 2 - Full Universe Export:
------------------------------
Export → StockScansDownloadedFiles/full_universe.csv
Content: All NSE companies with companyId, Industry, Sector columns

Stage 3 - Peer Analysis:
-----------------------
Input symbols: RELIANCE, TCS, HDFC, INFY
Process: Find all companies with same Sector:Industry combinations
- RELIANCE → Oil & Gas:Refineries → Find all refineries peers
- TCS, INFY → Information Technology:Software → Find all IT software peers  
- HDFC → Banking:Private Banks → Find all private banking peers

Formatted Output → ImportToTV/A_Peers.txt:
###INFORMATION TECHNOLOGY:SOFTWARE(25),NSE:TCS,NSE:INFY,NSE:WIPRO,NSE:TECHM,...,
###BANKING:PRIVATE BANKS(15),NSE:HDFC,NSE:ICICIBANK,NSE:AXISBANK,...,
###OIL & GAS:REFINERIES(8),NSE:RELIANCE,NSE:IOC,NSE:BPCL,...

Stage 4 - TradingView Import:
---------------------------
Import A_Peers.txt → TradingView watchlist "A_Peers"
Result: Organized watchlist with industry peer grouping

PIPELINE DEPENDENCIES & FILE FLOW:
==================================

Input Files:
-----------
- config/industry_peers_pipeline.txt (watchlist configuration)
- TradingView cookies (for export/import)
- StockScans cookies (for full universe data)

Intermediate Files:
------------------
- ExportFromTradingview/{watchlist}.txt (raw TradingView exports)
- TV_Filter/{watchlist}.txt (filtered symbols for peer analysis)
- StockScansDownloadedFiles/full_universe.csv (complete universe data)

Output Files:
------------
- ImportToTV/{watchlist}_Peers.txt (industry-grouped peers for TradingView)
- MapAndFilterStockScansExcel/{watchlist}_Peers.txt (backup copy)

CALLED SCRIPTS & MODULES:
========================

1. ExportFromTradingview/exportfromtradingview.py
   - Handles TradingView watchlist export
   - Creates raw symbol files

2. StockScans/export_full_universe.py  
   - Exports complete NSE universe from StockScans
   - Creates comprehensive company database

3. MapAndFilterStockScansExcel/process_peers_csv.py
   - Processes watchlist symbols against full universe
   - Finds industry peers and groups them
   - Creates TradingView-compatible format

4. ImportToTV/import_to_tv.py
   - Imports processed peer data back to TradingView
   - Creates organized watchlists with peer grouping

ERROR HANDLING & VALIDATION:
============================
- Configuration file validation
- TradingView API authentication checks
- StockScans API response validation
- Full universe CSV processing validation
- Peer analysis error handling
- File existence verification
- Industry name sanitization for TradingView compatibility

BENEFITS OF THIS PIPELINE:
=========================
✅ Automated industry peer discovery using StockScans universe data
✅ Enhanced TradingView watchlists with comprehensive peer analysis
✅ Sector-wise organization for better market analysis
✅ Scalable processing for multiple watchlists
✅ Complete audit trail with intermediate files
✅ Preservation of original watchlists with enhanced peer versions
✅ Cross-platform data integration (TradingView + StockScans)

TYPICAL USE CASES:
=================
- Portfolio diversification analysis with industry peers
- Market sector research with comprehensive peer comparison
- Investment opportunity discovery through peer analysis
- Risk assessment with sector-wise exposure analysis
- Automated peer benchmarking for stock selection
"""

import time
import sys
import os

def load_watchlist_peers_config():
    """
    Load watchlist names from config/industry_peers_pipeline.txt

    Returns:
        list: List of watchlist names to process through the peer analysis pipeline
    """
    config_file = 'config/industry_peers_pipeline.txt'

    if not os.path.exists(config_file):
        print(f"❌ Config file not found: {config_file}")
        print(f"💡 Please create the file with comma-separated watchlist names")
        print(f"   Example: A,B,Current Trades")
        return []

    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
        if not content:
            print(f"❌ Config file is empty: {config_file}")
            print(f"💡 Please add comma-separated watchlist names")
            return []
            
        # Split by comma and clean up whitespace
        watchlists = [name.strip() for name in content.split(',') if name.strip()]
        
        if not watchlists:
            print(f"❌ No valid watchlist names found in config")
            return []
            
        print(f"📋 Found {len(watchlists)} watchlists: {', '.join(watchlists)}")
        return watchlists
        
    except Exception as e:
        print(f"❌ Error reading config file: {e}")
        return []

def run_tradingview_export(watchlists):
    """
    Execute Stage 1: Export watchlists from TradingView
    
    This stage calls exportfromtradingview.py with watchlist names as arguments
    
    Args:
        watchlists (list): List of watchlist names to export
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"🚀 STAGE 1: TRADINGVIEW EXPORT")
    print(f"{'='*80}")
    print(f"📋 Exporting watchlists: {', '.join(watchlists)}")
    print(f"🎯 Purpose: Export raw symbols from TradingView watchlists")
    
    try:
        # Path to the export script
        export_script = os.path.join('ExportFromTradingview', 'exportfromtradingview.py')
        
        if not os.path.exists(export_script):
            print(f"❌ Export script not found: {export_script}")
            return False
        
        print(f"📦 Loading exportfromtradingview.py...")
        
        # Import and add necessary paths
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ExportFromTradingview'))
        
        # Create namespace for execution with watchlists as sys.argv
        pipeline_namespace = {
            '__name__': '__main__',
            '__file__': export_script,
            'sys': sys
        }
        
        # Set sys.argv to simulate command line arguments
        original_argv = sys.argv
        sys.argv = ['exportfromtradingview.py'] + watchlists
        
        print(f"🚀 Executing exportfromtradingview.py with watchlists: {', '.join(watchlists)}")
        
        try:
            # Read and execute the export script with UTF-8 encoding
            with open(export_script, 'r', encoding='utf-8') as f:
                export_code = f.read()
            
            # Execute the script in isolated namespace
            exec(export_code, pipeline_namespace)
            
            print(f"✅ TradingView export completed successfully")
            print(f"📁 Output files: ExportFromTradingview/{{watchlist}}.txt")
            
            # Verify output files exist
            for watchlist in watchlists:
                output_file = f"ExportFromTradingview/{watchlist}.txt"
                if os.path.exists(output_file):
                    print(f"   ✓ {output_file}")
                else:
                    print(f"   ❌ Missing: {output_file}")
            
            return True
            
        finally:
            # Restore original sys.argv
            sys.argv = original_argv
            
    except Exception as e:
        print(f"❌ Error in TradingView export: {e}")
        return False

def run_full_universe_export():
    """
    Execute Stage 2: Export full universe from StockScans
    
    This stage calls export_full_universe.py to get complete NSE company data
    
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"🚀 STAGE 2: STOCKSCANS FULL UNIVERSE EXPORT")
    print(f"{'='*80}")
    print(f"🌍 Fetching complete NSE universe data from StockScans")
    print(f"🎯 Purpose: Get all companies with sector/industry information")
    
    try:
        # Path to the export script
        export_script = os.path.join('StockScans', 'export_full_universe.py')
        
        if not os.path.exists(export_script):
            print(f"❌ Full universe export script not found: {export_script}")
            return False
        
        print(f"📦 Loading export_full_universe.py...")
        
        # Import and add necessary paths
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'StockScans'))
        
        # Create namespace for execution
        pipeline_namespace = {
            '__name__': '__main__',
            '__file__': export_script
        }
        
        print(f"🚀 Executing export_full_universe.py...")
        
        # Read and execute the export script with UTF-8 encoding
        with open(export_script, 'r', encoding='utf-8') as f:
            export_code = f.read()
        
        # Execute the script in isolated namespace
        exec(export_code, pipeline_namespace)
        
        print(f"✅ Full universe export completed successfully")
        
        # Verify output file exists
        output_file = "StockScansDownloadedFiles/full_universe.csv"
        if os.path.exists(output_file):
            print(f"📁 Output file: {output_file}")
            
            # Get file size for verification
            file_size = os.path.getsize(output_file)
            print(f"📊 File size: {file_size:,} bytes")
            
            return True
        else:
            print(f"❌ Output file not found: {output_file}")
            return False
            
    except Exception as e:
        print(f"❌ Error in full universe export: {e}")
        return False

def run_peer_analysis(watchlists):
    """
    Execute Stage 3: Process peers using full universe data
    
    This stage calls process_peers_csv.py with watchlist names as arguments
    
    Args:
        watchlists (list): List of watchlist names to process for peers
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"🚀 STAGE 3: PEER ANALYSIS & PROCESSING")
    print(f"{'='*80}")
    print(f"📋 Processing watchlists: {', '.join(watchlists)}")
    print(f"🎯 Purpose: Find industry peers using full universe data")
    
    try:
        # Path to the processing script
        process_script = os.path.join('MapAndFilterStockScansExcel', 'process_peers_csv.py')
        
        if not os.path.exists(process_script):
            print(f"❌ Peer processing script not found: {process_script}")
            return False
        
        # Verify full universe data exists
        universe_file = "StockScansDownloadedFiles/full_universe.csv"
        if not os.path.exists(universe_file):
            print(f"❌ Full universe data not found: {universe_file}")
            print(f"💡 Please run Stage 2 first to export full universe data")
            return False
        
        print(f"📦 Loading process_peers_csv.py...")
        
        # Import and add necessary paths
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'MapAndFilterStockScansExcel'))
        
        # Create namespace for execution with watchlists as sys.argv
        pipeline_namespace = {
            '__name__': '__main__',
            '__file__': process_script,
            'sys': sys
        }
        
        # Set sys.argv to simulate command line arguments
        original_argv = sys.argv
        sys.argv = ['process_peers_csv.py'] + watchlists
        
        print(f"🚀 Executing process_peers_csv.py with watchlists: {', '.join(watchlists)}")
        
        try:
            # Read and execute the processing script with UTF-8 encoding
            with open(process_script, 'r', encoding='utf-8') as f:
                process_code = f.read()
            
            # Execute the script in isolated namespace
            exec(process_code, pipeline_namespace)
            
            print(f"✅ Peer analysis completed successfully")
            print(f"📁 Output files: ImportToTV/{{watchlist}}_Peers.txt")
            
            # Verify output files exist
            for watchlist in watchlists:
                output_file = f"ImportToTV/{watchlist}_Peers.txt"
                if os.path.exists(output_file):
                    print(f"   ✓ {output_file}")
                    
                    # Get file size for verification
                    file_size = os.path.getsize(output_file)
                    print(f"     📊 Size: {file_size:,} bytes")
                else:
                    print(f"   ❌ Missing: {output_file}")
            
            return True
            
        finally:
            # Restore original sys.argv
            sys.argv = original_argv
            
    except Exception as e:
        print(f"❌ Error in peer analysis: {e}")
        return False

def run_tradingview_import(watchlists):
    """
    Execute Stage 4: Import peer data to TradingView
    
    This stage calls import_to_tv.py with {watchlist}_Peers as arguments
    
    Args:
        watchlists (list): List of base watchlist names (will import {watchlist}_Peers)
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"🚀 STAGE 4: TRADINGVIEW IMPORT")
    print(f"{'='*80}")
    
    # Convert base watchlist names to peer watchlist names
    peer_watchlists = [f"{watchlist}_Peers" for watchlist in watchlists]
    
    print(f"📋 Importing peer watchlists: {', '.join(peer_watchlists)}")
    print(f"🎯 Purpose: Import industry-grouped peer data to TradingView")
    
    try:
        # Path to the import script
        import_script = os.path.join('ImportToTV', 'import_to_tv.py')
        
        if not os.path.exists(import_script):
            print(f"❌ Import script not found: {import_script}")
            return False
        
        # Verify input files exist
        for watchlist in watchlists:
            input_file = f"ImportToTV/{watchlist}_Peers.txt"
            if not os.path.exists(input_file):
                print(f"❌ Input file not found: {input_file}")
                print(f"💡 Please run Stage 3 first to generate peer data")
                return False
        
        print(f"📦 Loading import_to_tv.py...")
        
        # Import and add necessary paths
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ImportToTV'))
        
        # Create namespace for execution with peer watchlists as sys.argv
        pipeline_namespace = {
            '__name__': '__main__',
            '__file__': import_script,
            'sys': sys
        }
        
        # Set sys.argv to simulate command line arguments with --clear-watchlist flag
        original_argv = sys.argv
        sys.argv = ['import_to_tv.py'] + peer_watchlists + ['--clear-watchlist']
        
        print(f"🚀 Executing import_to_tv.py with peer watchlists: {', '.join(peer_watchlists)} (with --clear-watchlist)")
        
        try:
            # Read and execute the import script with UTF-8 encoding
            with open(import_script, 'r', encoding='utf-8') as f:
                import_code = f.read()
            
            # Execute the script in isolated namespace
            exec(import_code, pipeline_namespace)
            
            print(f"✅ TradingView import completed successfully")
            print(f"🎉 Created enhanced watchlists in TradingView with peer analysis")
            
            # Show what was imported
            for peer_watchlist in peer_watchlists:
                print(f"   ✓ {peer_watchlist} → TradingView")
            
            return True
            
        finally:
            # Restore original sys.argv
            sys.argv = original_argv
            
    except Exception as e:
        print(f"❌ Error in TradingView import: {e}")
        return False

def process_single_industry_peers_pipeline(watchlist):
    """
    Process a single watchlist through the complete peers pipeline
    
    Args:
        watchlist (str): Watchlist name to process
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n🔄 Processing: {watchlist}")
    
    try:
        # Stage 1: TradingView Export
        if not run_tradingview_export([watchlist]):
            print(f"❌ {watchlist} - Stage 1 (TradingView Export) failed")
            return False
        
        # Stage 2: Full Universe Export (only run once, but check if needed)
        universe_file = "StockScansDownloadedFiles/full_universe.csv"
        if not os.path.exists(universe_file):
            if not run_full_universe_export():
                print(f"❌ {watchlist} - Stage 2 (Full Universe Export) failed")
                return False
        else:
            print(f"✓ Stage 2: Full universe data already exists")
        
        # Stage 3: Peer Analysis
        if not run_peer_analysis([watchlist]):
            print(f"❌ {watchlist} - Stage 3 (Peer Analysis) failed")
            return False
        
        # Stage 4: TradingView Import
        if not run_tradingview_import([watchlist]):
            print(f"❌ {watchlist} - Stage 4 (TradingView Import) failed")
            return False
        
        print(f"✅ {watchlist} completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ {watchlist} failed: {e}")
        return False

def main():
    """
    Main pipeline orchestrator - processes watchlists through peers analysis pipeline
    """
    print(f"{'='*80}")
    print(f"🚀 TRADINGVIEW → STOCKSCANS → PEER ANALYSIS → TRADINGVIEW PIPELINE")
    print(f"{'='*80}")
    print(f"⏰ Started: {time.strftime('%H:%M:%S')}")
    print(f"📋 Purpose: Industry peer discovery and analysis workflow")
    
    # Load watchlists from configuration
    watchlists = load_watchlist_peers_config()
    
    if not watchlists:
        print(f"❌ No watchlists to process - check config file")
        return False
    
    print(f"📊 Processing {len(watchlists)} watchlists individually")
    
    successful = 0
    failed = 0
    
    # Process each watchlist individually
    for i, watchlist in enumerate(watchlists, 1):
        print(f"\n{'='*60}")
        print(f"[{i}/{len(watchlists)}] WATCHLIST: {watchlist}")
        print(f"{'='*60}")
        
        if process_single_industry_peers_pipeline(watchlist):
            successful += 1
        else:
            failed += 1
        
        # Brief pause between watchlists (except for the last one) - helps with API rate limiting
        if i < len(watchlists):
            print(f"\n⏳ Waiting 2 seconds before processing next watchlist...")
            time.sleep(2)
    
    # Final summary
    print(f"\n{'='*80}")
    print(f"🎉 PEER ANALYSIS PIPELINE COMPLETED")
    print(f"{'='*80}")
    print(f"✅ Successful: {successful}/{len(watchlists)}")
    if failed > 0:
        print(f"❌ Failed: {failed}")
    
    if successful > 0:
        print(f"\n🎯 RESULTS:")
        print(f"   📈 Enhanced watchlists created in TradingView with peer analysis")
        print(f"   🏭 Industry-grouped symbols for better market analysis")
        print(f"   📊 Comprehensive peer discovery using StockScans universe data")
    
    print(f"\n⏰ Finished: {time.strftime('%H:%M:%S')}")
    print(f"{'='*80}")
    
    return successful > 0

if __name__ == "__main__":
    main()
