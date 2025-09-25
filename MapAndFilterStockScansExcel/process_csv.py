"""
StockScans CSV to TradingView Format Converter
==============================================

DESCRIPTION:
This script processes StockScans CSV files and converts them to TradingView-compatible format.

INPUT SOURCE:
- Reads CSV files from: StockScansDownloadedFiles/ directory
- CSV file naming pattern: Watchlist.{watchlist_name}{number}.csv
  Example: Watchlist.B0.csv, Watchlist.B1.csv, Watchlist.A0.csv, etc.

PROCESSING:
1. Takes watchlist names as command-line arguments (e.g., B, A)
2. Searches for all numbered CSV files for each watchlist
3. Extracts 'companyId', 'Industry', and 'Sector' columns from each CSV
4. Groups companies by sector and industry combinations and counts them
5. Removes duplicates across multiple CSV files
6. Sorts sector:industry groups by company count (descending)

OUTPUT FORMAT:
Creates a formatted text file with structure:
###SECTOR_NAME:INDUSTRY_NAME(count),NSE:SYMBOL1,NSE:SYMBOL2,NSE:SYMBOL3,...

OUTPUT LOCATIONS:
- Primary: MapAndFilterStockScansExcel/{watchlist_name}.txt
- Copy: ImportToTV/{watchlist_name}.txt

EXAMPLE:
Input: python process_csv.py B A
Will process: Watchlist.B0.csv, Watchlist.B1.csv, Watchlist.A0.csv, etc.
Output: B.txt and A.txt in both directories
"""

import pandas as pd
import os
import sys
import argparse
import glob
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

def find_csv_files_for_watchlist(watchlist_name):
    """
    Find all CSV files for a given watchlist name
    
    Args:
        watchlist_name (str): Base watchlist name (e.g., 'B', 'A')
    
    Returns:
        list: List of CSV file paths found
    """
    # Get the parent directory (project root)
    project_root = os.path.dirname(os.path.dirname(__file__))
    csv_directory = os.path.join(project_root, 'StockScansDownloadedFiles')
    
    print(f"🔍 Searching for CSV files in: {csv_directory}")
    
    # Pattern: Watchlist.{watchlist_name}{number}.csv
    pattern = os.path.join(csv_directory, f"Watchlist.{watchlist_name}*.csv")
    csv_files = glob.glob(pattern)
    
    # Sort files to ensure consistent processing order
    csv_files.sort()
    
    if not csv_files:
        print_warning(f"No CSV files found for watchlist '{watchlist_name}' in {csv_directory}")
        print_info(f"   Expected pattern: Watchlist.{watchlist_name}*.csv")
        return []
    
    print_success(f"Found {len(csv_files)} CSV files for watchlist '{watchlist_name}':")
    for file_path in csv_files:
        print(f"   - {os.path.basename(file_path)}")
    
    return csv_files

def process_csv_files(csv_files, watchlist_name):
    """
    Process multiple CSV files and extract company-sector-industry mappings
    
    Args:
        csv_files (list): List of CSV file paths to process
        watchlist_name (str): Name of the watchlist being processed
    
    Returns:
        dict: Dictionary mapping sector:industry names to lists of company IDs
    """
    print(f"\n📊 Processing CSV files for watchlist '{watchlist_name}'...")
    
    # Dictionary to store sector:industry -> companies mapping
    sector_industry_companies = defaultdict(set)  # Use set to avoid duplicates
    total_companies = 0
    
    for csv_file in csv_files:
        try:
            print(f"📄 Reading: {os.path.basename(csv_file)}")
            
            # Read CSV file
            df = pd.read_csv(csv_file)
            
            # Check if required columns exist
            required_columns = ['companyId', 'Industry', 'Sector']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                print_warning(f"Missing required columns in {os.path.basename(csv_file)}")
                print_info(f"   Required: {', '.join(required_columns)}")
                print_info(f"   Missing: {', '.join(missing_columns)}")
                print_info(f"   Available: {list(df.columns)}")
                continue
            
            # Extract relevant columns and remove NaN values
            relevant_data = df[['companyId', 'Industry', 'Sector']].dropna()
            
            print(f"   📈 Found {len(relevant_data)} valid company-sector-industry pairs")
            
            # Group companies by sector:industry combination
            for _, row in relevant_data.iterrows():
                company_id = str(row["companyId"]).strip()
                raw_industry = str(row["Industry"]).strip()
                raw_sector = str(row["Sector"]).strip()
                
                # Sanitize sector and industry names to prevent TradingView import issues
                sector = sanitize_name(raw_sector)
                industry = sanitize_name(raw_industry)
                
                if company_id and sector and industry and sector != 'NAN' and industry != 'NAN':
                    # Create sector:industry key
                    sector_industry_key = f"{sector}:{industry}"
                    sector_industry_companies[sector_industry_key].add(company_id)
                    total_companies += 1
            
        except Exception as e:
            print_error(f"Error processing {os.path.basename(csv_file)}: {e}")
            continue
    
    # Convert sets to sorted lists
    sector_industry_companies_final = {}
    for sector_industry, companies in sector_industry_companies.items():
        sector_industry_companies_final[sector_industry] = sorted(list(companies))
    
    print(f"\n✅ Processing completed:")
    print(f"   📊 Total unique companies: {sum(len(companies) for companies in sector_industry_companies_final.values())}")
    print(f"   🏭 Total sector:industry groups: {len(sector_industry_companies_final)}")
    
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
        # Format: ###SECTOR:INDUSTRY(count),SYMBOL1,SYMBOL2,...
        company_count = len(companies)
        
        # Create the section
        section = f"###{sector_industry}({company_count})," + ",".join(companies)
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
    
    # Define output paths
    primary_path = os.path.join(os.path.dirname(__file__), f"{watchlist_name}.txt")
    copy_path = os.path.join(project_root, 'ImportToTV', f"{watchlist_name}.txt")
    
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
        print(f"❌ Error saving files: {e}")
        return False

def process_watchlist(watchlist_name):
    """
    Process a single watchlist from CSV files to TradingView format
    
    Args:
        watchlist_name (str): Name of the watchlist to process
    
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*60}")
    print(f"🚀 PROCESSING WATCHLIST: {watchlist_name}")
    print(f"{'='*60}")
    
    # Step 1: Find CSV files
    csv_files = find_csv_files_for_watchlist(watchlist_name)
    
    if not csv_files:
        print_error(f"No CSV files found for watchlist '{watchlist_name}'")
        print_info(f"   Please ensure CSV files exist in StockScansDownloadedFiles/ directory")
        print_info(f"   Expected pattern: Watchlist.{watchlist_name}*.csv")
        return False
    
    # Step 2: Process CSV files
    sector_industry_companies = process_csv_files(csv_files, watchlist_name)
    
    if not sector_industry_companies:
        print_error(f"No valid data extracted for watchlist '{watchlist_name}'")
        print_info("   This might happen if:")
        print_info("   - CSV files are empty")
        print_info("   - Missing required columns (companyId, Industry, Sector)")
        print_info("   - All data rows contain invalid values")
        return False
    
    # Step 3: Format output
    formatted_content = format_tradingview_output(sector_industry_companies, watchlist_name)
    
    if not formatted_content:
        print(f"❌ Failed to format output for watchlist '{watchlist_name}'")
        return False
    
    # Step 4: Save files
    success = save_output_files(formatted_content, watchlist_name)
    
    if success:
        print(f"✅ Successfully processed watchlist '{watchlist_name}'")
    else:
        print(f"❌ Failed to save files for watchlist '{watchlist_name}'")
    
    return success

def main():
    """
    Main function to process multiple watchlists
    """
    parser = argparse.ArgumentParser(
        description="Convert StockScans CSV files to TradingView format with Sector:Industry grouping",
        epilog="""
Example usage:
  python process_csv.py B A
  python process_csv.py B
  
Output format: ###SECTOR_NAME:INDUSTRY_NAME(count),NSE:SYMBOL1,NSE:SYMBOL2,...
        """
    )
    parser.add_argument(
        'watchlists', 
        nargs='+', 
        help='Watchlist names to process (e.g., B A)'
    )
    
    args = parser.parse_args()
    
    print(f"{'='*80}")
    print(f"🔄 STOCKSCANS CSV TO TRADINGVIEW CONVERTER")
    print(f"{'='*80}")
    print(f"📋 Watchlists to process: {', '.join(args.watchlists)}")
    
    successful_watchlists = []
    failed_watchlists = []
    
    # Process each watchlist
    for watchlist_name in args.watchlists:
        success = process_watchlist(watchlist_name)
        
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
        print(f"   - MapAndFilterStockScansExcel/ directory")
        print(f"   - ImportToTV/ directory")
    
    print(f"{'='*80}")

if __name__ == "__main__":
    main()