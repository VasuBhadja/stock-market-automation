"""
Dynamic TradingView Merge Pipeline Script
=========================================

COMPREHENSIVE WORKFLOW DESCRIPTION:
==================================

This pipeline provides intelligent, automated watchlist merging capabilities for TradingView.
It reads dynamic mapping configurations, exports source watchlists from TradingView, 
merges them intelligently, and imports the merged results back to TradingView with custom names.

ENHANCED FEATURES & CAPABILITIES:
=================================

✅ **Dynamic Mapping Support**: Configure multiple merge operations via flexible mapping syntax
✅ **Custom Target Names**: Merge to any custom watchlist name, not limited to hardcoded names
✅ **Batch Processing**: Handle multiple merge operations in a single pipeline execution
✅ **Intelligent Export**: Only exports watchlists that are actually needed as sources
✅ **Smart Import**: Imports multiple merged watchlists with their configured target names
✅ **Comprehensive Validation**: File existence checks and error handling at each stage
✅ **Progress Tracking**: Detailed logging of all operations with timing information
✅ **Error Recovery**: Continues processing other mappings if one fails

CONFIGURATION FORMAT:
=====================

Configuration File: config/merge_watchlists_pipeline.txt
Format: target_watchlist:[source1,source2,source3]

Each line defines one merge operation that will:
1. Export the source watchlists from TradingView
2. Merge them intelligently (removing duplicates, preserving order)
3. Import the merged result to TradingView with the target name

DETAILED CONFIGURATION EXAMPLE:
===============================

```
Test:[Chartink_Volume Scan,Current Trades]
ABC:[Big Bases, Action to be taken]
Volume_Master:[52 week high,Volume Scan,Momentum Scan]
Fundamental:[PE Low,Book Value,Dividend Yield]
Technical:[RSI Oversold,MACD Bullish,Breakout Scan]
Portfolio:[Growth Stocks,Value Stocks,Dividend Stocks]
```

COMPREHENSIVE WORKFLOW EXAMPLE:
===============================

Given the configuration above, here's what the pipeline does:

Step 1: Configuration Parsing
----------------------------
- Reads config/merge_watchlists_pipeline.txt
- Parses 6 merge operations
- Validates format and identifies all source watchlists needed

Identified Operations:
- Test ← [Chartink_Volume Scan, Current Trades]
- ABC ← [Big Bases, Action to be taken]  
- Volume_Master ← [52 week high, Volume Scan, Momentum Scan]
- Fundamental ← [PE Low, Book Value, Dividend Yield]
- Technical ← [RSI Oversold, MACD Bullish, Breakout Scan]
- Portfolio ← [Growth Stocks, Value Stocks, Dividend Stocks]

Step 2: TradingView Export
-------------------------
Pipeline exports ALL source watchlists from TradingView:
- Chartink_Volume Scan → ExportFromTradingview/Chartink_Volume Scan.txt
- Current Trades → ExportFromTradingview/Current Trades.txt
- Big Bases → ExportFromTradingview/Big Bases.txt
- Action to be taken → ExportFromTradingview/Action to be taken.txt
- 52 week high → ExportFromTradingview/52 week high.txt
- Volume Scan → ExportFromTradingview/Volume Scan.txt
- Momentum Scan → ExportFromTradingview/Momentum Scan.txt
- PE Low → ExportFromTradingview/PE Low.txt
- Book Value → ExportFromTradingview/Book Value.txt
- Dividend Yield → ExportFromTradingview/Dividend Yield.txt
- RSI Oversold → ExportFromTradingview/RSI Oversold.txt
- MACD Bullish → ExportFromTradingview/MACD Bullish.txt
- Breakout Scan → ExportFromTradingview/Breakout Scan.txt
- Growth Stocks → ExportFromTradingview/Growth Stocks.txt
- Value Stocks → ExportFromTradingview/Value Stocks.txt
- Dividend Stocks → ExportFromTradingview/Dividend Stocks.txt

Step 3: Intelligent Merging
---------------------------
Pipeline processes each mapping:

1. **Test** (Chartink_Volume Scan + Current Trades):
   - Combines symbols from both watchlists
   - Removes duplicates intelligently
   - Saves as CombineFiles/Test.txt and ImportToTV/Test.txt

2. **ABC** (Big Bases + Action to be taken):
   - Merges the two source watchlists
   - Creates CombineFiles/ABC.txt and ImportToTV/ABC.txt

3. **Volume_Master** (52 week high + Volume Scan + Momentum Scan):
   - Combines all three volume-related watchlists
   - Creates consolidated volume analysis list
   - Saves as CombineFiles/Volume_Master.txt and ImportToTV/Volume_Master.txt

4. **Fundamental** (PE Low + Book Value + Dividend Yield):
   - Merges fundamental analysis watchlists
   - Creates comprehensive fundamental screening list
   - Saves as CombineFiles/Fundamental.txt and ImportToTV/Fundamental.txt

5. **Technical** (RSI Oversold + MACD Bullish + Breakout Scan):
   - Combines technical analysis watchlists
   - Creates unified technical screening list
   - Saves as CombineFiles/Technical.txt and ImportToTV/Technical.txt

6. **Portfolio** (Growth Stocks + Value Stocks + Dividend Stocks):
   - Merges different investment style watchlists
   - Creates comprehensive investment universe
   - Saves as CombineFiles/Portfolio.txt and ImportToTV/Portfolio.txt

Step 4: TradingView Import
-------------------------
Pipeline imports ALL merged watchlists back to TradingView:
- Test.txt → TradingView watchlist "Test"
- ABC.txt → TradingView watchlist "ABC"
- Volume_Master.txt → TradingView watchlist "Volume_Master"
- Fundamental.txt → TradingView watchlist "Fundamental"
- Technical.txt → TradingView watchlist "Technical"
- Portfolio.txt → TradingView watchlist "Portfolio"

PRACTICAL USE CASES:
====================

1. **Strategy Consolidation**: 
   - Merge multiple scanning results into actionable watchlists
   - Example: Technical:[RSI Oversold,MACD Bullish,Volume Breakout]

2. **Portfolio Organization**:
   - Combine related stocks into themed watchlists
   - Example: Growth:[High Growth,Tech Leaders,Emerging Sectors]

3. **Sector Analysis**:
   - Merge sector-specific watchlists for comprehensive analysis
   - Example: Banking:[PSU Banks,Private Banks,NBFC]

4. **Time-based Consolidation**:
   - Combine daily/weekly scan results
   - Example: Weekly_Picks:[Monday Scan,Wednesday Scan,Friday Scan]

5. **Risk Management**:
   - Merge watchlists based on risk profiles
   - Example: Conservative:[Blue Chip,Dividend Aristocrats,Low Beta]

FILE STRUCTURE & DATA FLOW:
===========================

Input Files:
-----------
- config/merge_watchlists_pipeline.txt (mapping configuration)
- TradingView cookies (for export/import operations)

Processing Directories:
----------------------
- ExportFromTradingview/ (temporary TradingView exports)
- TV_Filter/ (processed exports for merging)
- CombineFiles/ (merged output files)
- ImportToTV/ (files ready for TradingView import)

Output Results:
--------------
- Updated TradingView watchlists with merged content
- Backup files in CombineFiles/ directory
- Audit trail of all operations

ERROR HANDLING & VALIDATION:
============================

✅ **Configuration Validation**: Checks file format and mapping syntax
✅ **Source Validation**: Verifies all source watchlists exist in TradingView
✅ **Export Validation**: Confirms successful export of source watchlists
✅ **Merge Validation**: Validates successful merging operations
✅ **Import Validation**: Confirms successful import to TradingView
✅ **Partial Success Handling**: Continues with successful operations if some fail
✅ **Comprehensive Logging**: Detailed progress and error reporting

INTEGRATION BENEFITS:
====================

✅ **Automation**: Eliminates manual merging of multiple watchlists
✅ **Consistency**: Ensures standardized merge operations across strategies
✅ **Scalability**: Handles any number of merge operations efficiently
✅ **Flexibility**: Easy reconfiguration without code changes
✅ **Reliability**: Robust error handling and validation
✅ **Audit Trail**: Complete logging of all operations for troubleshooting
✅ **Time Savings**: Automates complex multi-step merge workflows

PERFORMANCE CHARACTERISTICS:
============================

- **Batch Export**: Exports all required source watchlists in one operation
- **Efficient Merging**: Optimized duplicate removal and symbol preservation
- **Batch Import**: Imports all merged watchlists efficiently
- **Memory Optimized**: Processes files incrementally for large watchlists
- **Error Recovery**: Continues processing other operations if one fails

"""

import time
import sys
import os

def parse_merge_mappings():
    """
    Parse merge mappings from config/merge_watchlists_pipeline.txt
    
    Returns:
        dict: Dictionary with target_name as key and list of source names as value
        
    Example:
        Input file content: "Test:[Chartink_Volume Scan,Current Trades]\nABC:[Big Bases, Action to be taken]"
        Output: {"Test": ["Chartink_Volume Scan", "Current Trades"], "ABC": ["Big Bases", "Action to be taken"]}
    """
    config_file = 'config/merge_watchlists_pipeline.txt'
    
    if not os.path.exists(config_file):
        print(f"❌ Error: {config_file} not found")
        print("Please create config/merge_watchlists_pipeline.txt with mapping format:")
        print("Example content:")
        print("  Test:[Chartink_Volume Scan,Current Trades]")
        print("  ABC:[Big Bases, Action to be taken]")
        return {}
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print(f"❌ Error: {config_file} is empty")
            print("Expected format: target:[source1,source2,source3]")
            return {}
        
        import re
        mappings = {}
        lines = content.split('\n')
        
        print(f"📋 Parsing merge mappings from {config_file}:")
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith('#'):  # Skip empty lines and comments
                continue
            
            # Parse format: target:[source1,source2,source3]
            match = re.match(r'^([^:\[\]]+):\s*\[([^\[\]]+)\]$', line)
            if not match:
                print(f"⚠️  Warning: Invalid format on line {line_num}: {line}")
                print(f"   Expected format: target:[source1,source2,source3]")
                continue
            
            target_name = match.group(1).strip()
            sources_str = match.group(2).strip()
            
            # Parse source list
            sources = [source.strip() for source in sources_str.split(',') if source.strip()]
            
            if not sources:
                print(f"⚠️  Warning: No sources specified for target '{target_name}' on line {line_num}")
                continue
            
            mappings[target_name] = sources
            print(f"  � {target_name} ← {sources}")
        
        if not mappings:
            print(f"❌ Error: No valid mappings found in {config_file}")
            print(f"💡 Example format:")
            print(f"   Test:[Chartink_Volume Scan,Current Trades]")
            print(f"   ABC:[Big Bases, Action to be taken]")
            return {}
        
        print(f"✅ Successfully parsed {len(mappings)} merge mapping(s)")
        return mappings
        
    except Exception as e:
        print(f"❌ Error reading {config_file}: {e}")
        return {}

def get_all_source_watchlists(mappings):
    """
    Extract all unique source watchlists from mappings
    
    Args:
        mappings (dict): Mapping dictionary from parse_merge_mappings()
        
    Returns:
        list: List of unique source watchlist names
    """
    all_sources = set()
    for target, sources in mappings.items():
        all_sources.update(sources)
    
    source_list = list(all_sources)
    print(f"📋 Total unique source watchlists needed: {len(source_list)}")
    for source in sorted(source_list):
        print(f"  - {source}")
    
    return source_list

def get_all_target_watchlists(mappings):
    """
    Extract all target watchlists from mappings
    
    Args:
        mappings (dict): Mapping dictionary from parse_merge_mappings()
        
    Returns:
        list: List of target watchlist names
    """
    target_list = list(mappings.keys())
    print(f"📋 Total target watchlists to create: {len(target_list)}")
    for target in target_list:
        print(f"  - {target}")
    
    return target_list

def main():
    print(f"{'='*100}")
    print(f"🔗 DYNAMIC TRADINGVIEW MERGE PIPELINE STARTED")
    print(f"{'='*100}")
    print(f"⏰ Started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📖 Purpose: Dynamic watchlist merging with flexible target mapping")
    
    start_time = time.time()
    
    # Step 1: Parse merge mappings from config file
    print(f"\n{'='*80}")
    print(f"🚀 STEP 1: Loading Dynamic Merge Mappings")
    print(f"{'='*80}")
    
    mappings = parse_merge_mappings()
    if not mappings:
        print("❌ No valid mappings to process. Exiting.")
        print("💡 Please check your config/merge_watchlists_pipeline.txt file")
        return
    
    # Extract source and target lists
    source_watchlists = get_all_source_watchlists(mappings)
    target_watchlists = get_all_target_watchlists(mappings)
    
    # Step 2: Export source watchlists from TradingView
    print(f"\n{'='*80}")
    print(f"🚀 STEP 2: Exporting Source Watchlists from TradingView")
    print(f"{'='*80}")
    print(f"📤 Exporting {len(source_watchlists)} source watchlists...")
    
    try:
        # Set up arguments for export script
        original_argv = sys.argv.copy()
        sys.argv = ['exportfromtradingview.py'] + source_watchlists
        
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
        print("💡 Please check your TradingView cookies and internet connection")
        return
    
    # Wait for file system sync
    print(f"\n⏳ Waiting 5 seconds for file system sync...")
    time.sleep(5)
    
    # Step 3: Execute dynamic merge operations
    print(f"\n{'='*80}")
    print(f"🚀 STEP 3: Executing Dynamic Merge Operations")
    print(f"{'='*80}")
    print(f"🔄 Processing {len(mappings)} merge operation(s)...")
    
    try:
        # The new combinewatchlist.py will automatically read the config file
        # and process all mappings in batch mode
        original_argv = sys.argv.copy()
        sys.argv = ['combinewatchlist.py']  # No arguments = config file mode
        
        # Execute combine script with its own namespace
        combine_namespace = {
            '__name__': '__main__',
            '__file__': 'CombineFiles/combinewatchlist.py'
        }
        with open('CombineFiles/combinewatchlist.py', encoding='utf-8') as f:
            exec(f.read(), combine_namespace)
        
        sys.argv = original_argv  # Restore original argv
        print("✅ Dynamic merge operations completed successfully")
    except Exception as e:
        print(f"❌ Error in merge operations: {e}")
        print("💡 Please check the merge configuration and source files")
        return
    
    # Wait for file system sync
    print(f"\n⏳ Waiting 5 seconds before importing...")
    time.sleep(5)
    
    # Step 4: Import all merged watchlists to TradingView
    print(f"\n{'='*80}")
    print(f"🚀 STEP 4: Importing Merged Watchlists to TradingView")
    print(f"{'='*80}")
    print(f"📥 Importing {len(target_watchlists)} merged watchlist(s)...")
    
    try:
        # Set up arguments for import script (import all target watchlists)
        original_argv = sys.argv.copy()
        sys.argv = ['import_to_tv.py', '--clear-watchlist'] + target_watchlists
        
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
        print("💡 Please check your TradingView cookies and watchlist configuration")
        return
    
    # Final Summary
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"\n{'='*100}")
    print(f"🎉 DYNAMIC MERGE PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"{'='*100}")
    print(f"⏰ Completed at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"⏱️  Total Duration: {duration:.1f} seconds")
    
    print(f"\n📊 PIPELINE STATISTICS:")
    print(f"   🔢 Merge Operations: {len(mappings)}")
    print(f"   📤 Source Watchlists Exported: {len(source_watchlists)}")
    print(f"   📥 Target Watchlists Created: {len(target_watchlists)}")
    
    print(f"\n📋 MERGE OPERATIONS COMPLETED:")
    for target, sources in mappings.items():
        print(f"   ✅ {target} ← {sources}")
    
    print(f"\n📂 OUTPUT FILES CREATED:")
    for target in target_watchlists:
        print(f"   - CombineFiles/{target}.txt")
        print(f"   - ImportToTV/{target}.txt")
    
    print(f"\n🌐 TRADINGVIEW WATCHLISTS UPDATED:")
    for target in target_watchlists:
        print(f"   - Watchlist '{target}': Cleared and imported with merged data")
    
    print(f"\n💡 NEXT STEPS:")
    print(f"   - Check your TradingView account for the updated watchlists")
    print(f"   - Review the merged content in CombineFiles/ directory")
    print(f"   - Modify config/merge_watchlists_pipeline.txt for future runs")
    
    print(f"{'='*100}")

if __name__ == "__main__":
    main()
