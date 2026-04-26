"""
Dynamic Watchlist Merger Script
===============================

COMPREHENSIVE FUNCTIONALITY DESCRIPTION:
========================================

This script provides intelligent, flexible watchlist merging capabilities for TradingView automation.
Instead of hardcoding merge operations, it supports dynamic configuration through mapping files,
allowing users to define multiple merge operations with custom target watchlists.

ENHANCED FEATURES:
=================

✅ **Dynamic Mapping Support**: Configure multiple merge operations via mapping syntax
✅ **Flexible Target Names**: Merge to any custom watchlist name, not just "B.txt"
✅ **Batch Processing**: Handle multiple merge operations in a single execution
✅ **Duplicate Removal**: Intelligent duplicate detection while preserving symbol order
✅ **Multi-Directory Output**: Saves to both CombineFiles/ and ImportToTV/ directories
✅ **Comprehensive Validation**: File existence checks and error handling
✅ **Progress Tracking**: Detailed logging of merge operations and statistics

CONFIGURATION FORMAT:
=====================

The script supports two input modes:

1. **MAPPING MODE** (Dynamic Configuration):
   Configuration File: config/merge_watchlists_pipeline.txt
   Format: target_watchlist:[source1,source2,source3]
   
   Example Configuration:
   ```
   B:[A,Current Trades]
   Funda:[C,D]
   Volume_Scan:[52 week high,Volume Scan,Momentum]
   Master_List:[Big Bases,Focused List,FNO]
   Analysis:[Technical Scan,Fundamental Scan]
   ```

2. **COMMAND LINE MODE** (Direct Specification):
   Format: python combinewatchlist.py target_name source1 source2 source3
   
   Example Usage:
   ```
   python combinewatchlist.py B "A" "Current Trades"
   python combinewatchlist.py Funda "C" "D" "E"
   ```

DETAILED WORKFLOW EXAMPLE:
==========================

Input Configuration (config/merge_watchlists_pipeline.txt):
----------------------------------------------------------
```
B:[A,Current Trades]
Funda:[C,D]
Volume_Scan:[52 week high,Volume Scan,Momentum]
```

Source Files (TV_Filter/ directory):
-----------------------------------
- A.txt: NSE:RELIANCE,NSE:TCS,NSE:HDFC
- Current Trades.txt: NSE:INFY,NSE:ICICIBANK,NSE:RELIANCE  
- C.txt: NSE:SBIN,NSE:AXISBANK
- D.txt: NSE:KOTAKBANK,NSE:HDFCBANK
- 52 week high.txt: NSE:TITAN,NSE:BHARTIARTL
- Volume Scan.txt: NSE:LT,NSE:ITC
- Momentum.txt: NSE:WIPRO,NSE:BHARTIARTL

Processing Results:
------------------
1. **B.txt** (A + Current Trades):
   - Combined: NSE:RELIANCE,NSE:TCS,NSE:HDFC,NSE:INFY,NSE:ICICIBANK
   - Duplicates Removed: NSE:RELIANCE (appeared in both files)
   - Final: NSE:RELIANCE,NSE:TCS,NSE:HDFC,NSE:INFY,NSE:ICICIBANK (5 unique symbols)

2. **Funda.txt** (C + D):
   - Combined: NSE:SBIN,NSE:AXISBANK,NSE:KOTAKBANK,NSE:HDFCBANK
   - Final: NSE:SBIN,NSE:AXISBANK,NSE:KOTAKBANK,NSE:HDFCBANK (4 unique symbols)

3. **Volume_Scan.txt** (52 week high + Volume Scan + Momentum):
   - Combined: NSE:TITAN,NSE:BHARTIARTL,NSE:LT,NSE:ITC,NSE:WIPRO,NSE:BHARTIARTL
   - Duplicates Removed: NSE:BHARTIARTL (appeared in multiple files)
   - Final: NSE:TITAN,NSE:BHARTIARTL,NSE:LT,NSE:ITC,NSE:WIPRO (5 unique symbols)

Output Locations:
----------------
- CombineFiles/B.txt, CombineFiles/Funda.txt, CombineFiles/Volume_Scan.txt
- ImportToTV/B.txt, ImportToTV/Funda.txt, ImportToTV/Volume_Scan.txt

FILE PROCESSING LOGIC:
=====================

Input Validation:
- Checks existence of TV_Filter/ directory
- Validates each source watchlist file
- Reports missing files with warnings
- Continues processing available files

Symbol Processing:
- Loads symbols from comma-separated format
- Strips whitespace and empty entries
- Preserves original symbol order from first occurrence
- Removes duplicates intelligently (keeps first occurrence)
- Maintains TradingView-compatible format

Output Generation:
- Creates comma-separated symbol lists
- Saves to both CombineFiles/ and ImportToTV/ directories
- Provides detailed statistics and progress feedback
- Handles encoding properly (UTF-8)

ERROR HANDLING & EDGE CASES:
============================

✅ Missing source files: Warns but continues with available files
✅ Empty source files: Reports warnings, excludes from merge
✅ Invalid configuration format: Provides clear error messages
✅ Directory creation: Auto-creates output directories if needed
✅ Duplicate symbols: Intelligent removal with statistics
✅ Large file handling: Efficient processing for large watchlists
✅ Encoding issues: UTF-8 support for international symbols

INTEGRATION WITH PIPELINE ECOSYSTEM:
====================================

This script integrates seamlessly with the broader trading automation pipeline:

- **Input Source**: TV_Filter/ directory (processed TradingView exports)
- **Output Target**: ImportToTV/ directory (ready for TradingView import)
- **Configuration**: Centralized config/ directory management
- **Pipeline Integration**: Called by merge_watchlists_pipeline.py
- **Logging**: Compatible with pipeline logging standards
- **Error Propagation**: Returns success/failure status for pipeline coordination

PERFORMANCE & SCALABILITY:
==========================

- **Memory Efficient**: Processes files incrementally
- **Fast Duplicate Removal**: Uses set-based detection
- **Large File Support**: Handles watchlists with thousands of symbols
- **Batch Processing**: Multiple merge operations in single execution
- **Minimal I/O**: Optimized file reading/writing operations

USAGE SCENARIOS:
===============

1. **Portfolio Categorization**: Merge related stocks into themed watchlists
2. **Strategy Consolidation**: Combine multiple scan results into actionable lists
3. **Risk Management**: Create diversified watchlists from sector-specific lists
4. **Research Workflow**: Aggregate fundamental and technical analysis results
5. **Trading Preparation**: Merge daily scans into focused trading lists
"""

import os
import sys
import argparse
import shutil
import re

def parse_merge_mappings(config_file):
    """
    Parse merge mappings from configuration file
    
    Args:
        config_file: Path to configuration file
    
    Returns:
        dict: Dictionary with target_name as key and list of source names as value
        
    Example:
        Input file content: "B:[A,Current Trades]\nFunda:[C,D]"
        Output: {"B": ["A", "Current Trades"], "Funda": ["C", "D"]}
    """
    if not os.path.exists(config_file):
        print(f"❌ Error: Configuration file not found: {config_file}")
        return {}
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print(f"❌ Error: Configuration file is empty: {config_file}")
            return {}
        
        mappings = {}
        lines = content.split('\n')
        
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
            print(f"📋 Parsed mapping: {target_name} ← {sources}")
        
        if not mappings:
            print(f"❌ Error: No valid mappings found in {config_file}")
            print(f"💡 Example format:")
            print(f"   B:[A,Current Trades]")
            print(f"   Funda:[C,D]")
        
        return mappings
        
    except Exception as e:
        print(f"❌ Error reading configuration file {config_file}: {e}")
        return {}

def get_tv_filter_dir():
    """Get the path to the TV_Filter directory"""
    # CombineFiles is at the same level as TV_Filter
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    return os.path.join(parent_dir, 'TV_Filter')

def get_output_directories():
    """Get paths to output directories"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    
    combine_files_dir = current_dir
    import_tv_dir = os.path.join(parent_dir, 'ImportToTV')
    
    return combine_files_dir, import_tv_dir

def load_symbols_from_file(file_path):
    """
    Load symbols from a watchlist file
    
    Args:
        file_path: Path to the watchlist file
    
    Returns:
        list: List of symbols from the file
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print(f"⚠️  Warning: {os.path.basename(file_path)} is empty")
            return []
        
        # Split by comma and clean up symbols
        symbols = [symbol.strip() for symbol in content.split(',') if symbol.strip()]
        
        print(f"📄 Loaded {len(symbols)} symbols from {os.path.basename(file_path)}")
        return symbols
        
    except FileNotFoundError:
        print(f"❌ Error: File not found: {file_path}")
        return []
    except Exception as e:
        print(f"❌ Error loading symbols from {file_path}: {e}")
        return []

def save_combined_symbols(sections, target_name):
    """
    Save sectioned symbols to target watchlist file
    
    Args:
        sections: List of tuples in format (watchlist_name, [symbols...])
        target_name: Name of the target watchlist (without .txt extension)
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Build output as: ###WatchlistName,SYMBOL1,SYMBOL2,###NextWatchlist,SYMBOL3...
        section_parts = []
        total_symbols = 0

        for watchlist_name, symbols in sections:
            if not symbols:
                continue
            section_parts.append(f"###{watchlist_name}")
            section_parts.extend(symbols)
            total_symbols += len(symbols)

        content = ','.join(section_parts)
        
        # Get output directories
        combine_files_dir, import_tv_dir = get_output_directories()
        
        # Ensure ImportToTV directory exists
        if not os.path.exists(import_tv_dir):
            os.makedirs(import_tv_dir)
            print(f"📁 Created ImportToTV directory: {import_tv_dir}")
        
        # Save to CombineFiles directory
        combine_output_path = os.path.join(combine_files_dir, f"{target_name}.txt")
        with open(combine_output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # Save to ImportToTV directory
        import_output_path = os.path.join(import_tv_dir, f"{target_name}.txt")
        with open(import_output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✅ Saved {total_symbols} symbols across {len(sections)} section(s) to {target_name}.txt")
        print(f"   📂 CombineFiles/{target_name}.txt")
        print(f"   📂 ImportToTV/{target_name}.txt")
        
        return True
        
    except Exception as e:
        print(f"❌ Error saving combined file for {target_name}: {e}")
        return False

def combine_watchlists(target_name, source_names):
    """
    Combine multiple watchlist files into a target watchlist
    
    Args:
        target_name: Name of the target watchlist (without .txt extension)
        source_names: List of source watchlist names to combine
    
    Returns:
        bool: True if successful, False otherwise
    """
    tv_filter_dir = get_tv_filter_dir()
    
    if not os.path.exists(tv_filter_dir):
        print(f"❌ Error: TV_Filter directory not found at {tv_filter_dir}")
        return False
    
    print(f"\n{'='*60}")
    print(f"🎯 MERGING: {' + '.join(source_names)} → {target_name}")
    print(f"{'='*60}")
    print(f"📁 Source directory: {tv_filter_dir}")
    
    all_symbols = []
    sections = []
    processed_files = []
    missing_files = []
    global_seen = set()
    
    # Process each source watchlist file
    for source_name in source_names:
        file_path = os.path.join(tv_filter_dir, f"{source_name}.txt")
        
        if not os.path.exists(file_path):
            print(f"⚠️  Warning: {source_name}.txt not found in TV_Filter directory")
            missing_files.append(source_name)
            continue
        
        symbols = load_symbols_from_file(file_path)
        
        if symbols:
            all_symbols.extend(symbols)
            # Keep symbols unique globally across sections.
            # If a symbol appears in multiple source watchlists, it is retained
            # only in the first section where it appears.
            unique_section_symbols = []
            section_seen = set()
            for symbol in symbols:
                if symbol not in section_seen and symbol not in global_seen:
                    unique_section_symbols.append(symbol)
                    section_seen.add(symbol)
                    global_seen.add(symbol)

            sections.append((source_name, unique_section_symbols))
            processed_files.append(source_name)
            print(f"   ✅ {source_name}.txt: {len(unique_section_symbols)} symbols")
        else:
            print(f"   ⚠️  {source_name}.txt: No symbols loaded")
            missing_files.append(source_name)
    
    if not all_symbols:
        print(f"❌ No symbols found in any of the specified source files for {target_name}")
        if missing_files:
            print(f"   Missing files: {', '.join(missing_files)}")
        return False
    
    # Compute unique total only for reporting.
    unique_symbols = []
    seen = set()
    for symbol in all_symbols:
        if symbol not in seen:
            unique_symbols.append(symbol)
            seen.add(symbol)

    duplicates_removed = len(all_symbols) - len(unique_symbols)
    
    print(f"\n📊 MERGE STATISTICS:")
    print(f"   � Processed files: {len(processed_files)}")
    print(f"   📄 Missing files: {len(missing_files)}")
    print(f"   � Total symbols collected: {len(all_symbols)}")
    print(f"   🔄 Duplicates removed: {duplicates_removed}")
    print(f"   ✨ Unique symbols (across all sources): {len(unique_symbols)}")
    print(f"   🧩 Output sections: {len(sections)}")
    
    # Save the combined watchlist
    success = save_combined_symbols(sections, target_name)
    
    if success:
        print(f"\n✅ Successfully merged {len(processed_files)} files into {target_name}.txt")
        if processed_files:
            print(f"   📝 Sources used: {', '.join(processed_files)}")
        if missing_files:
            print(f"   ⚠️  Sources skipped: {', '.join(missing_files)}")
    
    return success

def process_all_mappings(mappings):
    """
    Process all merge mappings from configuration
    
    Args:
        mappings: Dictionary of target -> source list mappings
    
    Returns:
        tuple: (successful_merges, failed_merges, total_targets)
    """
    if not mappings:
        print("❌ No mappings to process")
        return 0, 0, 0
    
    print(f"\n{'='*80}")
    print(f"🚀 PROCESSING {len(mappings)} MERGE OPERATIONS")
    print(f"{'='*80}")
    
    successful_merges = 0
    failed_merges = 0
    
    for target_name, source_names in mappings.items():
        print(f"\n📋 Operation {successful_merges + failed_merges + 1}/{len(mappings)}")
        
        success = combine_watchlists(target_name, source_names)
        
        if success:
            successful_merges += 1
        else:
            failed_merges += 1
            print(f"❌ Failed to merge {target_name}")
    
    return successful_merges, failed_merges, len(mappings)

def main():
    parser = argparse.ArgumentParser(
        description="Dynamic Watchlist Merger - Combine multiple watchlists intelligently",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
USAGE MODES:

1. MAPPING MODE (Configuration File):
   python combinewatchlist.py
   
   Uses config/merge_watchlists_pipeline.txt with format:
   B:[A,Current Trades]
   Funda:[C,D]

2. COMMAND LINE MODE (Direct):
   python combinewatchlist.py target_name source1 source2 source3
   
   Example:
   python combinewatchlist.py B "A" "Current Trades"
   python combinewatchlist.py Funda "C" "D"

CONFIGURATION FILE FORMAT:
target_watchlist:[source1,source2,source3]

Each line defines one merge operation.
"""
    )
    
    parser.add_argument("target", nargs="?", 
                      help="Target watchlist name (for command line mode)")
    parser.add_argument("sources", nargs="*", 
                      help="Source watchlist names to combine (for command line mode)")
    parser.add_argument("--config", default="config/merge_watchlists_pipeline.txt",
                      help="Path to configuration file (default: config/merge_watchlists_pipeline.txt)")
    
    args = parser.parse_args()
    
    print(f"{'='*80}")
    print(f"🔗 DYNAMIC WATCHLIST MERGER")
    print(f"{'='*80}")
    print(f"⏰ Started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Determine mode: Configuration file or command line
    if args.target and args.sources:
        # Command line mode
        print(f"📋 Mode: Command Line")
        print(f"🎯 Target: {args.target}")
        print(f"📄 Sources: {args.sources}")
        
        success = combine_watchlists(args.target, args.sources)
        
        if success:
            print(f"\n{'='*80}")
            print(f"✅ MERGE COMPLETED SUCCESSFULLY")
            print(f"{'='*80}")
        else:
            print(f"\n{'='*80}")
            print(f"❌ MERGE FAILED")
            print(f"{'='*80}")
            sys.exit(1)
            
    else:
        # Configuration file mode
        print(f"📋 Mode: Configuration File")
        print(f"📄 Config: {args.config}")
        
        # Parse configuration file
        mappings = parse_merge_mappings(args.config)
        
        if not mappings:
            print(f"\n❌ No valid mappings found in configuration file")
            print(f"💡 Example configuration format:")
            print(f"   B:[A,Current Trades]")
            print(f"   Funda:[C,D]")
            print(f"   Volume_Scan:[52 week high,Volume Scan,Momentum]")
            sys.exit(1)
        
        # Process all mappings
        successful, failed, total = process_all_mappings(mappings)
        
        # Final summary
        print(f"\n{'='*80}")
        print(f"📊 BATCH MERGE SUMMARY")
        print(f"{'='*80}")
        print(f"⏰ Completed at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📋 Total operations: {total}")
        print(f"✅ Successful merges: {successful}")
        print(f"❌ Failed merges: {failed}")
        print(f"📈 Success rate: {(successful/total)*100:.1f}%" if total > 0 else "N/A")
        
        if successful > 0:
            print(f"\n🎉 Successfully created {successful} merged watchlist(s)!")
            print(f"📂 Output locations:")
            print(f"   - CombineFiles/ directory")
            print(f"   - ImportToTV/ directory")
        
        if failed > 0:
            print(f"\n⚠️  {failed} merge operation(s) failed")
            print(f"💡 Check the error messages above for details")
        
        print(f"{'='*80}")
        
        if failed > 0:
            sys.exit(1)

if __name__ == "__main__":
    import time
    main()
