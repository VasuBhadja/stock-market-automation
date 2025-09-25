"""
StockScans Peers Generator from Full Universe CSV
================================================

DESCRIPTION:
This script finds industry peers for companies in existing watchlists by matching 
sector and industry combinations from a comprehensive full universe dataset.

INPUT SOURCES:
- Full Universe Data: StockScansDownloadedFiles/full_universe.csv (contains all companies with sector/industry info)
- Watchlist Files: TV_Filter/{watchlist_name}.txt (contains comma-separated NSE symbols)

PROCESSING WORKFLOW:
1. Takes watchlist names as command-line arguments (e.g., A, B)
2. For each watchlist:
   - Reads TV_Filter/{watchlist_name}.txt to get original company symbols
   - For each symbol in the watchlist:
     * Finds the symbol in full_universe.csv (companyId column)
     * Extracts Sector and Industry for that company
     * Finds ALL companies in full_universe.csv with the same Sector:Industry combination
   - Combines all peer companies (including originals) across all watchlist companies
   - Groups companies by sector:industry combinations and counts them
   - Sorts sector:industry groups by company count (descending)

OUTPUT FORMAT:
Creates a formatted text file with structure:
###SECTOR_NAME:INDUSTRY_NAME(count),NSE:SYMBOL1,NSE:SYMBOL2,NSE:SYMBOL3,...

OUTPUT LOCATIONS:
- Primary: MapAndFilterStockScansExcel/{watchlist_name}_Peers.txt
- Copy: ImportToTV/{watchlist_name}_Peers.txt

EXAMPLE:
Input: python process_peers_csv.py A B
Will process: TV_Filter/A.txt, TV_Filter/B.txt using StockScansDownloadedFiles/full_universe.csv
Output: A_Peers.txt and B_Peers.txt in both directories

WATCHLIST FILE FORMAT:
TV_Filter files should contain comma-separated symbols:
NSE:CHALET,NSE:HONASA,NSE:DEEPINDS,NSE:GUJTHEM,NSE:HNGSNGBEES,NSE:ABCAPITAL
"""

import pandas as pd
import os
import sys
import argparse
from collections import defaultdict

# ANSI color codes for terminal output
class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'  # End color

def print_error(message):
    """Print error message in red"""
    print(f"{Colors.RED}{Colors.BOLD}❌ {message}{Colors.END}")

def print_warning(message):
    """Print warning message in yellow"""
    print(f"{Colors.YELLOW}{Colors.BOLD}⚠️  {message}{Colors.END}")

def print_success(message):
    """Print success message in green"""
    print(f"{Colors.GREEN}{Colors.BOLD}✅ {message}{Colors.END}")

def print_info(message):
    """Print info message in cyan"""
    print(f"{Colors.CYAN}{message}{Colors.END}")

def sanitize_name(name):
    """
    Sanitize sector and industry names for TradingView compatibility
    
    PROBLEM:
    Sector/Industry names containing commas (e.g., "Castings, Forgings & Fastners") break the 
    TradingView import format because commas are used as symbol separators.
    
    SOLUTION:
    Remove commas and other problematic characters while preserving readability.
    
    Args:
        name (str): Raw sector or industry name from CSV
    
    Returns:
        str: Sanitized name safe for TradingView format
    
    Examples:
        "Castings, Forgings & Fastners" → "Castings Forgings & Fastners"
        "Steel, Iron & Alloys" → "Steel Iron & Alloys"
        "Banking, Financial Services" → "Banking Financial Services"
    """
    if not name:
        return name
    
    # Remove commas and replace with spaces
    sanitized = name.replace(',', ' ')
    
    # Remove multiple consecutive spaces and clean up
    sanitized = ' '.join(sanitized.split())
    
    # Convert to uppercase for consistency
    sanitized = sanitized.upper()
    
    return sanitized

def load_full_universe_csv():
    """
    Load the full universe CSV file containing all companies with sector/industry data
    
    Returns:
        pd.DataFrame: DataFrame with company data, or None if failed
    """
    # Get the parent directory (project root)
    project_root = os.path.dirname(os.path.dirname(__file__))
    csv_path = os.path.join(project_root, 'StockScansDownloadedFiles', 'full_universe.csv')
    
    print(f"🔍 Loading full universe data from: {csv_path}")
    
    if not os.path.exists(csv_path):
        print_error(f"Full universe CSV file not found: {csv_path}")
        print_info("   Please ensure full_universe.csv exists in StockScansDownloadedFiles/ directory")
        return None
    
    try:
        df = pd.read_csv(csv_path)
        print_success(f"Loaded {len(df)} companies from full universe CSV")
        
        # Check if required columns exist
        required_columns = ['companyId', 'Industry', 'Sector']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            print_error(f"Missing required columns in full_universe.csv")
            print_info(f"   Required: {', '.join(required_columns)}")
            print_info(f"   Missing: {', '.join(missing_columns)}")
            print_info(f"   Available: {list(df.columns)}")
            return None
        
        # Remove rows with NaN values in required columns
        df_clean = df[required_columns].dropna()
        dropped_rows = len(df) - len(df_clean)
        
        if dropped_rows > 0:
            print_warning(f"Dropped {dropped_rows} rows with missing data")
        
        print_info(f"   Valid companies with complete data: {len(df_clean)}")
        return df_clean
        
    except Exception as e:
        print_error(f"Error loading full_universe.csv: {e}")
        return None

def load_watchlist_symbols(watchlist_name):
    """
    Load symbols from a watchlist file in TV_Filter directory
    
    Args:
        watchlist_name (str): Name of the watchlist (e.g., 'A', 'B')
    
    Returns:
        list: List of company symbols (without NSE: prefix), or empty list if failed
    """
    # Get the parent directory (project root)
    project_root = os.path.dirname(os.path.dirname(__file__))
    watchlist_path = os.path.join(project_root, 'TV_Filter', f"{watchlist_name}.txt")
    
    print(f"📄 Loading watchlist symbols from: {watchlist_path}")
    
    if not os.path.exists(watchlist_path):
        print_error(f"Watchlist file not found: {watchlist_path}")
        print_info(f"   Please ensure {watchlist_name}.txt exists in TV_Filter/ directory")
        return []
    
    try:
        with open(watchlist_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print_warning(f"Watchlist file {watchlist_name}.txt is empty")
            return []
        
        # Split by comma
        symbols = [symbol.strip() for symbol in content.split(',') if symbol.strip()]
        
        print_success(f"Loaded {len(symbols)} symbols from watchlist '{watchlist_name}'")
        print_info(f"   First few symbols: {', '.join(symbols[:5])}")
        
        return symbols
        
    except Exception as e:
        print_error(f"Error loading watchlist {watchlist_name}.txt: {e}")
        return []

def find_peers_for_symbols(symbols, full_universe_df, watchlist_name):
    """
    Find industry peers for the given symbols using full universe data
    
    Args:
        symbols (list): List of company symbols to find peers for
        full_universe_df (pd.DataFrame): Full universe data with company info
        watchlist_name (str): Name of the watchlist being processed
    
    Returns:
        dict: Dictionary mapping sector:industry names to lists of company IDs
    """
    print(f"\n🔍 Finding peers for {len(symbols)} symbols from watchlist '{watchlist_name}'...")
    
    # Dictionary to store sector:industry -> companies mapping
    sector_industry_companies = defaultdict(set)  # Use set to avoid duplicates
    
    symbols_found = 0
    symbols_not_found = []
    
    for symbol in symbols:
        print(f"   🔎 Processing symbol: {symbol}")
        
        # Find the symbol in full universe data
        symbol_rows = full_universe_df[full_universe_df['companyId'].str.strip() == symbol.strip()]
        
        if symbol_rows.empty:
            print_warning(f"Symbol '{symbol}' not found in full_universe.csv")
            symbols_not_found.append(symbol)
            continue
        
        # Get the first matching row (should be unique)
        symbol_row = symbol_rows.iloc[0]
        raw_sector = str(symbol_row['Sector']).strip()
        raw_industry = str(symbol_row['Industry']).strip()
        
        # Sanitize sector and industry names
        sector = sanitize_name(raw_sector)
        industry = sanitize_name(raw_industry)
        
        if not sector or not industry or sector == 'NAN' or industry == 'NAN':
            print_warning(f"Invalid sector/industry data for symbol '{symbol}': {raw_sector}/{raw_industry}")
            continue
        
        print_info(f"     📊 {symbol} belongs to {sector}:{industry}")
        
        # Find all companies with the same sector:industry combination
        same_sector_industry = full_universe_df[
            (full_universe_df['Sector'].str.strip().str.upper() == raw_sector.upper()) &
            (full_universe_df['Industry'].str.strip().str.upper() == raw_industry.upper())
        ]
        
        peer_count = len(same_sector_industry)
        print_info(f"     👥 Found {peer_count} peers in {sector}:{industry}")
        
        # Add all peers to the sector:industry group
        sector_industry_key = f"{sector}:{industry}"
        for _, peer_row in same_sector_industry.iterrows():
            peer_symbol = str(peer_row['companyId']).strip()
            if peer_symbol and peer_symbol != 'nan':
                sector_industry_companies[sector_industry_key].add(peer_symbol)
        
        symbols_found += 1
    
    # Convert sets to sorted lists
    sector_industry_companies_final = {}
    for sector_industry, companies in sector_industry_companies.items():
        sector_industry_companies_final[sector_industry] = sorted(list(companies))
    
    print(f"\n✅ Peer finding completed:")
    print(f"   📊 Symbols successfully processed: {symbols_found}/{len(symbols)}")
    print(f"   📊 Total unique peer companies found: {sum(len(companies) for companies in sector_industry_companies_final.values())}")
    print(f"   🏭 Total sector:industry groups: {len(sector_industry_companies_final)}")
    
    if symbols_not_found:
        print_warning(f"Symbols not found in full_universe.csv: {', '.join(symbols_not_found)}")
    
    return sector_industry_companies_final

def format_tradingview_output(sector_industry_companies, watchlist_name):
    """
    Format the sector:industry-company data into TradingView compatible format
    
    Args:
        sector_industry_companies (dict): Dictionary mapping sector:industry to company lists
        watchlist_name (str): Name of the watchlist
    
    Returns:
        str: Formatted string for TradingView
    """
    print(f"\n🎨 Formatting output for TradingView...")
    
    if not sector_industry_companies:
        print("⚠️  No data to format")
        return ""
    
    # Sort sector:industry groups by number of companies (descending)
    sorted_sector_industries = sorted(
        sector_industry_companies.items(), 
        key=lambda x: len(x[1]), 
        reverse=True
    )
    
    formatted_sections = []
    
    for sector_industry, companies in sorted_sector_industries:
        # Format: ###SECTOR:INDUSTRY(count),NSE:SYMBOL1,NSE:SYMBOL2,...
        company_count = len(companies)
        
        # Add NSE: prefix to all symbols
        nse_symbols = [f"{company}" for company in companies]
        
        # Create the section
        section = f"###{sector_industry}({company_count})," + ",".join(nse_symbols)
        formatted_sections.append(section)
        
        print(f"   🏭 {sector_industry}: {company_count} companies")
    
    # Join all sections with commas
    final_output = ",".join(formatted_sections)
    
    print(f"\n✅ Formatting completed - Total characters: {len(final_output)}")
    return final_output

def save_output_files(content, watchlist_name):
    """
    Save the formatted content to both required locations
    
    Args:
        content (str): Formatted content to save
        watchlist_name (str): Name of the watchlist
    
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n💾 Saving output files for watchlist '{watchlist_name}'...")
    
    if not content:
        print("❌ No content to save")
        return False
    
    # Get project root directory
    project_root = os.path.dirname(os.path.dirname(__file__))
    
    # Define output paths (note the _Peers suffix)
    primary_path = os.path.join(os.path.dirname(__file__), f"{watchlist_name}_Peers.txt")
    copy_path = os.path.join(project_root, 'ImportToTV', f"{watchlist_name}_Peers.txt")
    
    try:
        # Save primary file
        with open(primary_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Primary file saved: {primary_path}")
        
        # Ensure ImportToTV directory exists
        os.makedirs(os.path.dirname(copy_path), exist_ok=True)
        
        # Save copy file
        with open(copy_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Copy file saved: {copy_path}")
        
        return True
        
    except Exception as e:
        print_error(f"Error saving files: {e}")
        return False

def process_watchlist_peers(watchlist_name, full_universe_df):
    """
    Process a single watchlist to find peers from full universe data
    
    Args:
        watchlist_name (str): Name of the watchlist to process
        full_universe_df (pd.DataFrame): Full universe data
    
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*60}")
    print(f"🚀 PROCESSING WATCHLIST PEERS: {watchlist_name}")
    print(f"{'='*60}")
    
    # Step 1: Load watchlist symbols
    symbols = load_watchlist_symbols(watchlist_name)
    
    if not symbols:
        print_error(f"No symbols found for watchlist '{watchlist_name}'")
        print_info(f"   Please ensure {watchlist_name}.txt exists in TV_Filter/ directory")
        print_info(f"   File should contain comma-separated symbols like: NSE:SYMBOL1,NSE:SYMBOL2,...")
        return False
    
    # Step 2: Find peers for all symbols
    sector_industry_companies = find_peers_for_symbols(symbols, full_universe_df, watchlist_name)
    
    if not sector_industry_companies:
        print_error(f"No peers found for watchlist '{watchlist_name}'")
        print_info("   This might happen if:")
        print_info("   - None of the watchlist symbols are found in full_universe.csv")
        print_info("   - All symbols have invalid/missing sector/industry data")
        return False
    
    # Step 3: Format output
    formatted_content = format_tradingview_output(sector_industry_companies, watchlist_name)
    
    if not formatted_content:
        print_error(f"Failed to format output for watchlist '{watchlist_name}'")
        return False
    
    # Step 4: Save files
    success = save_output_files(formatted_content, watchlist_name)
    
    if success:
        print_success(f"Successfully processed watchlist peers for '{watchlist_name}'")
    else:
        print_error(f"Failed to save files for watchlist '{watchlist_name}'")
    
    return success

def main():
    """
    Main function to process multiple watchlists for peer finding
    """
    parser = argparse.ArgumentParser(
        description="Find industry peers for watchlist companies using full universe data",
        epilog="""
Example usage:
  python process_peers_csv.py A B
  python process_peers_csv.py A
  
Input files:
  - StockScansDownloadedFiles/full_universe.csv (company universe with sector/industry data)
  - TV_Filter/{watchlist}.txt (watchlist symbols in format: NSE:SYM1,NSE:SYM2,...)
  
Output format: ###SECTOR_NAME:INDUSTRY_NAME(count),NSE:SYMBOL1,NSE:SYMBOL2,...
Output files: {watchlist}_Peers.txt in MapAndFilterStockScansExcel/ and ImportToTV/
        """
    )
    parser.add_argument(
        'watchlists', 
        nargs='+', 
        help='Watchlist names to process (e.g., A B)'
    )
    
    args = parser.parse_args()
    
    print(f"{'='*80}")
    print(f"🔄 STOCKSCANS PEERS GENERATOR")
    print(f"{'='*80}")
    print(f"📋 Watchlists to process: {', '.join(args.watchlists)}")
    
    # Load full universe data once (shared across all watchlists)
    print(f"\n🌍 Loading full universe data...")
    full_universe_df = load_full_universe_csv()
    
    if full_universe_df is None:
        print_error("Failed to load full universe data. Cannot proceed.")
        sys.exit(1)
    
    successful_watchlists = []
    failed_watchlists = []
    
    # Process each watchlist
    for watchlist_name in args.watchlists:
        success = process_watchlist_peers(watchlist_name, full_universe_df)
        
        if success:
            successful_watchlists.append(watchlist_name)
        else:
            failed_watchlists.append(watchlist_name)
    
    # Final summary
    print(f"\n{'='*80}")
    print(f"📊 PROCESSING SUMMARY")
    print(f"{'='*80}")
    print(f"✅ Successful: {len(successful_watchlists)} watchlists")
    if successful_watchlists:
        print(f"   - {', '.join(successful_watchlists)}")
    
    print(f"❌ Failed: {len(failed_watchlists)} watchlists")
    if failed_watchlists:
        print(f"   - {', '.join(failed_watchlists)}")
    
    if successful_watchlists:
        print(f"\n📁 Output files created in:")
        print(f"   - MapAndFilterStockScansExcel/ directory (*_Peers.txt)")
        print(f"   - ImportToTV/ directory (*_Peers.txt)")
    
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
