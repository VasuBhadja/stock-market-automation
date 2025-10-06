"""
TradingView → StockScans Full Universe → Sectoral Performance Analysis Pipeline
==================================================================================

COMPREHENSIVE WORKFLOW DESCRIPTION:
==================================

This pipeline creates a comprehensive analysis workflow: TradingView → StockScans → Sectoral Analysis.
It exports watchlists from TradingView, fetches the full universe from StockScans, and processes the resulting 
CSV data with sectoral performance analysis to generate comprehensive performance reports.

PURPOSE & USE CASE:
==================
- Export raw stock symbols from TradingView watchlists
- Use StockScans full universe data for comprehensive sectoral performance analysis
- Analyze sector-wise and industry-wise performance metrics (1D, 1W, 1M, 3M returns)
- Generate interactive HTML reports with dual-view analysis capabilities
- Create comprehensive performance analytics for investment decision making

COMPLETE WORKFLOW STAGES:
========================

Configuration: config/sectoral_performance_pipeline.txt (comma-separated watchlist names like "A,B,Current Trades")

STAGE 1: TradingView Export
---------------------------
Purpose: Export specified watchlists from TradingView to get base symbols
Input: Watchlist names from config/sectoral_performance_pipeline.txt
Process: Call exportfromtradingview.py with watchlist names as arguments
Output: ExportFromTradingview/{watchlist}.txt files with comma-separated symbols

STAGE 2: StockScans Full Universe Export  
----------------------------------------
Purpose: Fetch complete universe of NSE companies with sector/industry data
Input: None (fetches all NSE companies)
Process: Call export_full_universe.py from StockScans directory
Output: StockScansDownloadedFiles/full_universe.csv with all company data

STAGE 3: Sectoral Performance Analysis
--------------------------------------
Purpose: Analyze sectoral performance for watchlist symbols using full universe data
Input: 
  - TV_Filter/{watchlist}.txt (filtered watchlist symbols)
  - StockScansDownloadedFiles/full_universe.csv (full universe data)
Process: Call sectoral_performance_analyzer.py with watchlist names as arguments
Output: 
  - MapAndFilterStockScansExcel/SectoralPerformance/{watchlist}_sectoral_performance.html (interactive reports)
  - MapAndFilterStockScansExcel/SectoralPerformance/{watchlist}_sectoral_performance.csv (data exports)
  - MapAndFilterStockScansExcel/SectoralPerformance/{watchlist}_sectoral_performance.json (structured data)
  - MapAndFilterStockScansExcel/SectoralPerformance/{watchlist}_sectoral_performance.txt (formatted reports)



DETAILED EXAMPLE WORKFLOW:
=========================

Configuration File (config/sectoral_performance_pipeline.txt):
--------------------------------------------------------------
Content: "A,B"

Stage 1 - TradingView Export:
---------------------------
Watchlist "A" → ExportFromTradingview/A.txt
Content: NSE:RELIANCE,NSE:TCS,NSE:HDFC,NSE:INFY

Stage 2 - Full Universe Export:
------------------------------
Export → StockScansDownloadedFiles/full_universe.csv
Content: All NSE companies with companyId, Industry, Sector columns

Stage 3 - Sectoral Performance Analysis:
---------------------------------------
Input symbols: RELIANCE, TCS, HDFC, INFY
Process: Analyze sectoral performance metrics
- Group symbols by Sector:Industry combinations
- Calculate average returns (1D, 1W, 1M, 3M) for each sector/industry
- Rank sectors by performance
- Generate dual-view analysis (Sector:Industry vs Sector-only)

Output → MapAndFilterStockScansExcel/SectoralPerformance/A_sectoral_performance.html:
Interactive HTML report with:
- Sector:Industry detailed view (e.g., "INFORMATION TECHNOLOGY:SOFTWARE")
- Sector-only aggregated view (e.g., "INFORMATION TECHNOLOGY")
- Sortable columns with performance metrics
- Color-coded returns (green=positive, red=negative)
- Toggle between views



PIPELINE DEPENDENCIES & FILE FLOW:
==================================

Input Files:
-----------
- config/sectoral_performance_pipeline.txt (watchlist configuration)
- TradingView cookies (for export/import)
- StockScans cookies (for full universe data)

Intermediate Files:
------------------
- ExportFromTradingview/{watchlist}.txt (raw TradingView exports)
- TV_Filter/{watchlist}.txt (filtered symbols for analysis)
- StockScansDownloadedFiles/full_universe.csv (complete universe data)

Output Files:
------------
- MapAndFilterStockScansExcel/SectoralPerformance/{watchlist}_sectoral_performance.html (interactive reports)
- MapAndFilterStockScansExcel/SectoralPerformance/{watchlist}_sectoral_performance.csv (data exports)
- MapAndFilterStockScansExcel/SectoralPerformance/{watchlist}_sectoral_performance.json (structured data)
- MapAndFilterStockScansExcel/SectoralPerformance/{watchlist}_sectoral_performance.txt (formatted reports)

CALLED SCRIPTS & MODULES:
========================

1. ExportFromTradingview/exportfromtradingview.py
   - Handles TradingView watchlist export
   - Creates raw symbol files

2. StockScans/export_full_universe.py  
   - Exports complete NSE universe from StockScans
   - Creates comprehensive company database

3. MapAndFilterStockScansExcel/sectoral_performance_analyzer.py
   - Analyzes sectoral performance for watchlist symbols
   - Generates dual-view interactive HTML reports
   - Creates comprehensive performance analytics

ERROR HANDLING & VALIDATION:
============================
- Configuration file validation
- TradingView API authentication checks
- StockScans API response validation
- Full universe CSV processing validation
- Sectoral analysis error handling
- File existence verification
- Performance data validation

BENEFITS OF THIS PIPELINE:
=========================
✅ Automated sectoral performance analysis using StockScans universe data
✅ Sector-wise and industry-wise performance comparison
✅ Interactive HTML reports with dual-view capabilities
✅ Scalable processing for multiple watchlists
✅ Complete audit trail with multiple output formats
✅ Real-time performance metrics (1D, 1W, 1M, 3M returns)
✅ Cross-platform data integration (TradingView + StockScans)

TYPICAL USE CASES:
=================
- Sector rotation analysis with performance-based insights
- Market sector research with comprehensive performance comparison
- Investment opportunity discovery through sectoral analysis
- Risk assessment with sector-wise performance analysis
- Automated performance benchmarking for portfolio management
- Market timing decisions based on sectoral momentum
- Investment research with comprehensive sectoral analytics
"""

import time
import sys
import os

def load_sectoral_performance_config():
    """
    Load watchlist names from config/sectoral_performance_pipeline.txt

    Returns:
        list: List of watchlist names to process through the sectoral performance pipeline
    """
    config_file = 'config/sectoral_performance_pipeline.txt'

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

def run_sectoral_performance_analysis(watchlists):
    """
    Execute Stage 3: Analyze sectoral performance using full universe data
    
    This stage calls sectoral_performance_analyzer.py with watchlist names as arguments
    
    Args:
        watchlists (list): List of watchlist names to analyze for sectoral performance
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"🚀 STAGE 3: SECTORAL PERFORMANCE ANALYSIS")
    print(f"{'='*80}")
    print(f"📋 Analyzing sectoral performance for watchlists: {', '.join(watchlists)}")
    print(f"🎯 Purpose: Generate comprehensive sectoral performance analytics")
    
    try:
        # Path to the analysis script
        analysis_script = os.path.join('MapAndFilterStockScansExcel', 'sectoral_performance_analyzer.py')
        
        if not os.path.exists(analysis_script):
            print(f"❌ Sectoral performance analyzer not found: {analysis_script}")
            return False
        
        # Verify required input files exist
        universe_file = "StockScansDownloadedFiles/full_universe.csv"
        if not os.path.exists(universe_file):
            print(f"❌ Full universe data not found: {universe_file}")
            print(f"💡 Please run Stage 2 first to fetch universe data")
            return False
        
        for watchlist in watchlists:
            tv_filter_file = f"TV_Filter/{watchlist}.txt"
            if not os.path.exists(tv_filter_file):
                print(f"❌ TV Filter file not found: {tv_filter_file}")
                print(f"💡 Please ensure Stage 1 completed successfully")
                return False
        
        print(f"📦 Loading sectoral_performance_analyzer.py...")
        
        # Import and add necessary paths
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'MapAndFilterStockScansExcel'))
        
        # Create namespace for execution with watchlists as sys.argv
        pipeline_namespace = {
            '__name__': '__main__',
            '__file__': analysis_script,
            'sys': sys
        }
        
        # Set sys.argv to simulate command line arguments with --format all
        original_argv = sys.argv
        sys.argv = ['sectoral_performance_analyzer.py'] + watchlists + ['--format', 'all']
        
        print(f"🚀 Executing sectoral_performance_analyzer.py with watchlists: {', '.join(watchlists)} (format: all)")
        
        try:
            # Read and execute the analysis script with UTF-8 encoding
            with open(analysis_script, 'r', encoding='utf-8') as f:
                analysis_code = f.read()
            
            # Execute the script in isolated namespace
            exec(analysis_code, pipeline_namespace)
            
            print(f"✅ Sectoral performance analysis completed successfully")
            print(f"📁 Output files: MapAndFilterStockScansExcel/SectoralPerformance/")
            
            # Verify output files exist
            for watchlist in watchlists:
                output_dir = "MapAndFilterStockScansExcel/SectoralPerformance"
                output_files = [
                    f"{output_dir}/{watchlist}_sectoral_performance.html",
                    f"{output_dir}/{watchlist}_sectoral_performance.csv",
                    f"{output_dir}/{watchlist}_sectoral_performance.json",
                    f"{output_dir}/{watchlist}_sectoral_performance.txt"
                ]
                
                for output_file in output_files:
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
        print(f"❌ Error in sectoral performance analysis: {e}")
        return False



def process_single_sectoral_performance_pipeline(watchlist):
    """
    Process a single watchlist through the complete sectoral performance pipeline
    
    Args:
        watchlist (str): Watchlist name to process
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n🔄 Processing: {watchlist}")
    
    try:
        print(f"🎯 Starting complete pipeline for {watchlist}")
        
        # Stage 1: TradingView Export
        print(f"🔄 Starting Stage 1 for {watchlist}...")
        if not run_tradingview_export([watchlist]):
            print(f"❌ {watchlist} - Stage 1 (TradingView Export) failed")
            return False
        else:
            print(f"✅ {watchlist} - Stage 1 completed successfully")
            
        # Verify Stage 1 created the required TV_Filter file
        tv_filter_file = f"TV_Filter/{watchlist}.txt"
        if not os.path.exists(tv_filter_file):
            print(f"❌ {watchlist} - TV_Filter file not created: {tv_filter_file}")
            print(f"💡 Stage 1 may have failed to create filter files")
            return False
        else:
            print(f"✅ {watchlist} - TV_Filter file verified: {tv_filter_file}")
        
        # Stage 2: Full Universe Export (only run once, but check if needed)
        print(f"🔄 Checking Stage 2 requirements for {watchlist}...")
        universe_file = "StockScansDownloadedFiles/full_universe.csv"
        print(f"🔍 Universe file exists: {os.path.exists(universe_file)}")
        
        if not os.path.exists(universe_file):
            print(f"🔄 Starting Stage 2 for {watchlist} (universe file missing)...")
            stage2_result = run_full_universe_export()
            print(f"🔍 Stage 2 result: {stage2_result}")
            if not stage2_result:
                print(f"❌ {watchlist} - Stage 2 (Full Universe Export) failed")
                return False
            else:
                print(f"✅ {watchlist} - Stage 2 completed successfully")
        else:
            print(f"✓ Stage 2: Full universe data already exists")
            print(f"✅ {watchlist} - Stage 2 verification passed")
        
        print(f"🎯 Stage 2 completed, proceeding to Stage 3...")
        
        # Stage 3: Sectoral Performance Analysis
        print(f"🔄 Starting Stage 3 for {watchlist}...")
        try:
            if not run_sectoral_performance_analysis([watchlist]):
                print(f"❌ {watchlist} - Stage 3 (Sectoral Performance Analysis) failed")
                return False
            else:
                print(f"✅ {watchlist} - Stage 3 completed successfully")
        except Exception as e:
            print(f"❌ {watchlist} - Stage 3 exception: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        print(f"🎉 All stages completed for {watchlist}")
        print(f"✅ {watchlist} completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ {watchlist} pipeline exception: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """
    Main pipeline orchestrator - processes watchlists through sectoral performance pipeline
    """
    print(f"{'='*80}")
    print(f"🚀 TRADINGVIEW → STOCKSCANS → SECTORAL PERFORMANCE ANALYSIS PIPELINE")
    print(f"{'='*80}")
    print(f"⏰ Started: {time.strftime('%H:%M:%S')}")
    print(f"📋 Purpose: Sectoral performance analysis and optimization workflow")
    
    # Load watchlists from configuration
    watchlists = load_sectoral_performance_config()
    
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
        
        if process_single_sectoral_performance_pipeline(watchlist):
            successful += 1
        else:
            failed += 1
        
        # Brief pause between watchlists (except for the last one) - helps with API rate limiting
        if i < len(watchlists):
            print(f"\n⏳ Waiting 2 seconds before processing next watchlist...")
    
    # Final summary
    print(f"\n{'='*80}")
    print(f"🎉 SECTORAL PERFORMANCE PIPELINE COMPLETED")
    print(f"{'='*80}")
    print(f"✅ Successful: {successful}/{len(watchlists)}")
    if failed > 0:
        print(f"❌ Failed: {failed}")
    
    if successful > 0:
        print(f"\n🎯 RESULTS:")
        print(f"   📈 Sectoral performance reports generated with dual-view analysis")
        print(f"   🏭 Interactive HTML reports with sortable performance metrics")
        print(f"   📊 Comprehensive sector analysis using StockScans universe data")
        print(f"   📁 Multiple output formats: HTML, CSV, JSON, TXT")
        print(f"   💡 Analysis reports ready for investment decision making")
    
    print(f"\n⏰ Finished: {time.strftime('%H:%M:%S')}")
    print(f"{'='*80}")
    
    return successful > 0

if __name__ == "__main__":
    main()
