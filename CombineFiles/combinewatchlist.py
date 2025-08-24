"""
Combine Watchlist Script
Combines multiple watchlist files from TV_Filter directory into a single B.txt file
"""

import os
import sys
import argparse
import shutil

def get_tv_filter_dir():
    """Get the path to the TV_Filter directory"""
    # CombineFiles is at the same level as TV_Filter
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    return os.path.join(parent_dir, 'TV_Filter')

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

def save_combined_symbols(symbols, output_path):
    """
    Save combined symbols to B.txt file
    
    Args:
        symbols: List of symbols to save
        output_path: Path where to save the combined file
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Join symbols with commas
        content = ','.join(symbols)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✓ Saved {len(symbols)} combined symbols to {os.path.basename(output_path)}")
        return True
        
    except Exception as e:
        print(f"❌ Error saving combined file: {e}")
        return False

def combine_watchlists(watchlist_names):
    """
    Combine multiple watchlist files into B.txt
    
    Args:
        watchlist_names: List of watchlist names to combine
    
    Returns:
        bool: True if successful, False otherwise
    """
    tv_filter_dir = get_tv_filter_dir()
    
    if not os.path.exists(tv_filter_dir):
        print(f"❌ Error: TV_Filter directory not found at {tv_filter_dir}")
        return False
    
    print(f"📁 TV_Filter directory: {tv_filter_dir}")
    print(f"🎯 Combining watchlists: {watchlist_names}")
    
    all_symbols = []
    processed_files = []
    
    # Process each watchlist file
    for watchlist_name in watchlist_names:
        file_path = os.path.join(tv_filter_dir, f"{watchlist_name}.txt")
        
        if not os.path.exists(file_path):
            print(f"⚠️  Warning: {watchlist_name}.txt not found in TV_Filter directory")
            continue
        
        symbols = load_symbols_from_file(file_path)
        
        if symbols:
            all_symbols.extend(symbols)
            processed_files.append(watchlist_name)
        else:
            print(f"⚠️  No symbols loaded from {watchlist_name}.txt")
    
    if not all_symbols:
        print("❌ No symbols found in any of the specified files")
        return False
    
    # Remove duplicates while preserving order
    unique_symbols = []
    seen = set()
    
    for symbol in all_symbols:
        if symbol not in seen:
            unique_symbols.append(symbol)
            seen.add(symbol)
    
    duplicates_removed = len(all_symbols) - len(unique_symbols)
    
    if duplicates_removed > 0:
        print(f"🔄 Removed {duplicates_removed} duplicate symbols")
    
    print(f"📊 Total unique symbols: {len(unique_symbols)}")
    
    # Save to B.txt in CombineFiles directory (same directory as script)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(current_dir, 'B.txt')
    success = save_combined_symbols(unique_symbols, output_path)
    
    if success:
        # Also copy to ImportToTV directory
        parent_dir = os.path.dirname(current_dir)
        import_tv_dir = os.path.join(parent_dir, 'ImportToTV')
        
        if not os.path.exists(import_tv_dir):
            print(f"{import_tv_dir} Directory does not exist")

        import_tv_output_path = os.path.join(import_tv_dir, 'B.txt')
        shutil.copy2(output_path, import_tv_output_path)
        print(f"✓ B.txt also copied to ImportToTV directory")
        
        print(f"\n✅ Successfully combined {len(processed_files)} files:")
        for file_name in processed_files:
            print(f"  - {file_name}.txt")
        print(f"📝 Output: B.txt ({len(unique_symbols)} unique symbols)")
        print(f"📂 Saved in: CombineFiles/ and ImportToTV/")
    
    return success

def main():
    parser = argparse.ArgumentParser(description="Combine multiple watchlist files into B.txt")
    parser.add_argument("watchlists", nargs="+", 
                      help='Watchlist names to combine (e.g., "Volume Scan" "52 week high" "A")')
    
    args = parser.parse_args()
    
    print(f"{'='*60}")
    print(f"COMBINE WATCHLISTS")
    print(f"{'='*60}")
    
    # Combine the watchlists
    success = combine_watchlists(args.watchlists)
    
    if success:
        print(f"\n{'='*60}")
        print(f"✅ COMBINATION COMPLETED SUCCESSFULLY")
        print(f"{'='*60}")
    else:
        print(f"\n{'='*60}")
        print(f"❌ COMBINATION FAILED")
        print(f"{'='*60}")
        sys.exit(1)

if __name__ == "__main__":
    main()
