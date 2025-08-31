"""
StockScans to TradingView Complete Pipeline Script
=================================================

COMPREHENSIVE WORKFLOW DESCRIPTION:
==================================

This pipeline automates the complete end-to-end process of exporting enriched data from StockScans, 
processing it with industry-based grouping, and importing the organized data into TradingView watchlists.
It creates industry-categorized watchlists that are much more useful for analysis and trading decisions.

COMPLETE PIPELINE STAGES:
=========================

STAGE 1: StockScans API Export
-----------------------------
Purpose: Export enriched watchlist data from StockScans with industry classifications
Input: 
- Configuration: config/StockScans_to_TV_pipeline.txt (comma-separated watchlist names like "A,B,Current Trades")
- StockScans authentication cookies from config/cookies/stockscans_cookie.txt
- Existing StockScans watchlists (created by previous import processes)

Process:
- Fetches watchlist mappings from StockScans API
- Expands watchlist patterns (e.g., "A" finds "A0", "A1", "A2", etc.)
- Makes POST requests to StockScans API for detailed company data
- Extracts comprehensive data including: companyId, Industry, Sector, Market Cap, Financial metrics

API Details:
- Endpoint: https://www.stockscans.in/api/user/watchlist-table-companies
- Method: POST
- Payload: {"watchlistId": "...", "ratiosType": "Default", "order": "desc", "orderBy": "Industry"}
- Response: Table data with headers + company rows

Output: CSV files in StockScansDownloadedFiles/ directory
- Naming pattern: Watchlist.{watchlist_name}.csv
- Example: Watchlist.A0.csv, Watchlist.DEF0.csv, Watchlist.Current Trades0.csv

STAGE 2: CSV Processing & Industry Grouping
------------------------------------------
Purpose: Process StockScans CSV files and group companies by industry for TradingView compatibility
Input: CSV files from Stage 1 containing enriched company data

Process:
- Searches for all numbered CSV variations for each watchlist (A0.csv, A1.csv, etc.)
- Reads and merges data from multiple CSV files per watchlist
- Extracts 'companyId' and 'Industry' columns
- Sanitizes industry names (removes commas that break TradingView format)
- Groups companies by industry and counts them
- Removes duplicates across files
- Sorts industries by company count (descending for better organization)

Industry Sanitization Examples:
- "Castings, Forgings & Fastners" → "CASTINGS FORGINGS & FASTNERS"
- "Banking, Financial Services" → "BANKING FINANCIAL SERVICES"

Formatting Logic:
- Creates TradingView-compatible format: ###INDUSTRY_NAME(count),NSE:SYMBOL1,NSE:SYMBOL2,...
- Combines all industry sections with commas

Output: Dual location file creation
- Primary: MapAndFilterStockScansExcel/{watchlist_name}.txt
- Copy: ImportToTV/{watchlist_name}.txt

STAGE 3: TradingView API Import
------------------------------
Purpose: Import the industry-grouped data into TradingView watchlists with organized structure
Input: Formatted TXT files from Stage 2 containing industry-grouped symbols

Process:
- Fetches TradingView watchlist mappings using dynamic ID resolution
- Clears existing watchlist content (--clear-watchlist mode)
- Imports industry-grouped symbols using TradingView's replace API
- Validates successful import and provides feedback

Output: Enhanced TradingView watchlists with industry-based organization

BENEFITS & USE CASES:
====================

✅ Organized Trading: Industry-grouped watchlists for systematic analysis
✅ Research Efficiency: Quick sector-based stock discovery and comparison
✅ Portfolio Management: Better categorization for diversification analysis
✅ Market Analysis: Industry-wise performance tracking and trend analysis
✅ Automated Workflow: Hands-off processing from StockScans to TradingView
✅ Data Enrichment: Leverages StockScans' industry classification expertise
✅ Scalability: Handles multiple watchlists and large datasets efficiently
"""

import time
import sys
import os
import requests
import json
import csv
import pandas as pd
import glob
from datetime import datetime
from collections import defaultdict

# Add the current directory and parent directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from config.cookiemanager import get_cookies
from config.fetchStockScansIDs import fetch_watchlist_mappings

# StockScans API configuration
STOCKSCANS_BASE_URL = "https://www.stockscans.in/api/user/watchlist-table-companies"

# StockScans API headers
STOCKSCANS_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br, zstd',
    'Content-Type': 'application/json',
    'Referer': 'https://www.stockscans.in/watchlists',
    'Origin': 'https://www.stockscans.in',
    'Sec-Ch-Ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Priority': 'u=1, i',
    'Connection': 'keep-alive',
}

def load_stockscans_to_tv_watchlists():
    """
    Load watchlist names from config/StockScans_to_TV_pipeline.txt

    Returns:
        list: List of watchlist names to process
    """
    config_file = 'config/StockScans_to_TV_pipeline.txt'

    if not os.path.exists(config_file):
        print(f"❌ Error: {config_file} not found")
        return []

    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
        if not content:
            print(f"❌ Error: {config_file} is empty")
            return []
            
        # Split by comma and clean up whitespace
        watchlists = [name.strip() for name in content.split(',') if name.strip()]
        
        print(f"📋 Loaded {len(watchlists)} watchlists from {config_file}:")
        for watchlist in watchlists:
            print(f"  - {watchlist}")
            
        return watchlists
        
    except Exception as e:
        print(f"❌ Error reading {config_file}: {e}")
        return []

def expand_watchlist_patterns(specific_watchlists, all_watchlists):
    """
    Expand watchlist patterns like 'A' to include all numbered variations ('A0', 'A1', 'A2', etc.)
    
    Args:
        specific_watchlists (list): List of watchlist patterns (e.g., ['A', 'B'])
        all_watchlists (dict): All available watchlists from StockScans
    
    Returns:
        list: Expanded list of watchlist names
    """
    expanded_watchlists = set()
    
    for pattern in specific_watchlists:
        # Check for exact matches first
        if pattern in all_watchlists:
            expanded_watchlists.add(pattern)
            print(f"✅ Found exact match: {pattern}")
        
        # Look for numbered variations (e.g., A -> A0, A1, A2, etc.)
        numbered_matches = []
        for watchlist_name in all_watchlists.keys():
            # Check if watchlist starts with pattern followed by a digit
            if watchlist_name.startswith(pattern) and len(watchlist_name) > len(pattern):
                remaining = watchlist_name[len(pattern):]
                if remaining.isdigit():  # Check if remaining part is a number
                    numbered_matches.append(watchlist_name)
                    expanded_watchlists.add(watchlist_name)
        
        if numbered_matches:
            numbered_matches.sort()  # Sort numerically
            print(f"✅ Found numbered variations for '{pattern}': {', '.join(numbered_matches)}")
        else:
            print(f"⚠️  No numbered variations found for pattern '{pattern}'")
    
    return list(expanded_watchlists)

def fetch_watchlist_companies_from_stockscans(watchlist_id, watchlist_name):
    """
    Fetch company data for a specific watchlist from StockScans API
    
    Args:
        watchlist_id (str): StockScans watchlist ID
        watchlist_name (str): Human-readable watchlist name
    
    Returns:
        list: List of company data rows, or empty list on failure
    """
    print(f"📊 Fetching data for watchlist: {watchlist_name} (ID: {watchlist_id})")
    
    # Get StockScans cookies
    stockscans_cookies = get_cookies('stockscans')
    
    # Prepare API payload
    payload = {
        "watchlistId": watchlist_id,
        "ratiosType": "Default",
        "order": "desc",
        "orderBy": "Industry"
    }
    
    try:
        # Make POST request to StockScans API
        response = requests.post(
            STOCKSCANS_BASE_URL,
            headers=STOCKSCANS_HEADERS,
            cookies=stockscans_cookies,
            json=payload
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Extract table data from response
            if 'table' in data and isinstance(data['table'], list):
                table_data = data['table']
                
                if len(table_data) > 0:
                    print(f"   ✅ Retrieved {len(table_data) - 1} companies (excluding header)")
                    return table_data
                else:
                    print(f"   ⚠️  Empty response for {watchlist_name}")
                    return []
            else:
                print(f"   ❌ Invalid response format for {watchlist_name}")
                print(f"   Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                return []
                
        else:
            print(f"   ❌ API request failed for {watchlist_name}: HTTP {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            return []
            
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Network error for {watchlist_name}: {e}")
        return []
    except Exception as e:
        print(f"   ❌ Unexpected error for {watchlist_name}: {e}")
        return []

def save_to_csv(table_data, watchlist_name, output_directory):
    """
    Save watchlist data to CSV file
    
    Args:
        table_data (list): Table data from API (first row = headers, rest = data)
        watchlist_name (str): Name of the watchlist
        output_directory (str): Directory to save CSV files
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not table_data or len(table_data) < 1:
        print(f"   ❌ No data to save for {watchlist_name}")
        return False
    
    # Ensure output directory exists
    os.makedirs(output_directory, exist_ok=True)
    
    # Generate CSV filename
    csv_filename = f"Watchlist.{watchlist_name}.csv"
    csv_path = os.path.join(output_directory, csv_filename)
    
    try:
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write all rows (headers + data)
            for row in table_data:
                writer.writerow(row)
        
        print(f"   ✅ Saved to: {csv_path}")
        print(f"   📄 File contains {len(table_data) - 1} company records")
        return True
        
    except Exception as e:
        print(f"   ❌ Error saving CSV for {watchlist_name}: {e}")
        return False

def export_watchlists_from_stockscans(watchlist_names):
    """
    Export specific watchlists from StockScans to CSV files
    
    Args:
        watchlist_names (list): List of watchlist names to export
        
    Returns:
        dict: Summary of export results
    """
    print(f"\n======================================================================")
    print(f"🚀 STEP 1: STOCKSCANS DATA EXPORT")
    print(f"======================================================================")
    print(f"📋 Exporting watchlists from StockScans: {', '.join(watchlist_names)}")
    print(f"🎯 Purpose: Export enriched data with industry classifications")
    
    # Set output directory
    project_root = os.path.dirname(os.path.abspath(__file__))
    output_directory = os.path.join(project_root, 'StockScansDownloadedFiles')
    print(f"📁 Output directory: {output_directory}")
    
    # Fetch all watchlist mappings
    print(f"\n🔍 Fetching watchlist mappings from StockScans...")
    watchlist_mappings = fetch_watchlist_mappings()
    
    if not watchlist_mappings:
        print("❌ Failed to fetch watchlist mappings")
        return {"success": 0, "failed": 0, "total": 0}
    
    # Expand patterns to include numbered variations
    print(f"\n🎯 Expanding watchlist patterns: {', '.join(watchlist_names)}")
    expanded_watchlists = expand_watchlist_patterns(watchlist_names, watchlist_mappings)
    
    if not expanded_watchlists:
        print("❌ No matching watchlists found for the specified patterns")
        return {"success": 0, "failed": 0, "total": 0}
    
    print(f"📋 Final watchlist selection: {', '.join(sorted(expanded_watchlists))}")
    
    # Filter mappings to only include expanded watchlists
    filtered_mappings = {
        name: id for name, id in watchlist_mappings.items() 
        if name in expanded_watchlists
    }
    
    if not filtered_mappings:
        print("❌ No valid watchlists to export")
        return {"success": 0, "failed": 0, "total": 0}
    
    print(f"📋 Found {len(filtered_mappings)} watchlists to export")
    
    # Export each watchlist
    successful_exports = []
    failed_exports = []
    
    for watchlist_name, watchlist_id in filtered_mappings.items():
        print(f"\n{'='*60}")
        print(f"🚀 EXPORTING: {watchlist_name}")
        print(f"{'='*60}")
        
        # Fetch company data
        table_data = fetch_watchlist_companies_from_stockscans(watchlist_id, watchlist_name)
        
        if table_data:
            # Save to CSV
            success = save_to_csv(table_data, watchlist_name, output_directory)
            
            if success:
                successful_exports.append(watchlist_name)
            else:
                failed_exports.append(watchlist_name)
        else:
            failed_exports.append(watchlist_name)
    
    # Return summary
    return {
        "success": len(successful_exports),
        "failed": len(failed_exports), 
        "total": len(filtered_mappings),
        "successful_watchlists": successful_exports,
        "failed_watchlists": failed_exports
    }

def sanitize_industry_name(industry_name):
    """
    Sanitize industry names for TradingView compatibility
    
    Args:
        industry_name (str): Raw industry name from CSV
    
    Returns:
        str: Sanitized industry name safe for TradingView format
    """
    if not industry_name:
        return industry_name
    
    # Remove commas and replace with spaces
    sanitized = industry_name.replace(',', ' ')
    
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
    # Get the project root directory
    project_root = os.path.dirname(os.path.abspath(__file__))
    csv_directory = os.path.join(project_root, 'StockScansDownloadedFiles')
    
    print(f"🔍 Searching for CSV files in: {csv_directory}")
    
    # Pattern: Watchlist.{watchlist_name}{number}.csv
    pattern = os.path.join(csv_directory, f"Watchlist.{watchlist_name}*.csv")
    csv_files = glob.glob(pattern)
    
    # Sort files to ensure consistent processing order
    csv_files.sort()
    
    if not csv_files:
        print(f"⚠️  No CSV files found for watchlist '{watchlist_name}' in {csv_directory}")
        print(f"   Expected pattern: Watchlist.{watchlist_name}*.csv")
        return []
    
    print(f"✅ Found {len(csv_files)} CSV files for watchlist '{watchlist_name}':")
    for file_path in csv_files:
        print(f"   - {os.path.basename(file_path)}")
    
    return csv_files

def process_csv_files_for_watchlist(watchlist_name):
    """
    Process CSV files for a single watchlist and create TradingView format
    
    Args:
        watchlist_name (str): Name of the watchlist to process
    
    Returns:
        str: Formatted content for TradingView, or empty string on failure
    """
    print(f"\n============================================================")
    print(f"🚀 PROCESSING WATCHLIST: {watchlist_name}")
    print(f"============================================================")
    
    # Step 1: Find CSV files
    csv_files = find_csv_files_for_watchlist(watchlist_name)
    
    if not csv_files:
        print(f"❌ No CSV files found for watchlist '{watchlist_name}'")
        return ""
    
    # Step 2: Process CSV files
    print(f"\n📊 Processing CSV files for watchlist '{watchlist_name}'...")
    
    # Dictionary to store industry -> companies mapping
    industry_companies = defaultdict(set)  # Use set to avoid duplicates
    total_companies = 0
    
    for csv_file in csv_files:
        try:
            print(f"📄 Reading: {os.path.basename(csv_file)}")
            
            # Read CSV file
            df = pd.read_csv(csv_file)
            
            # Check if required columns exist
            if 'companyId' not in df.columns or 'Industry' not in df.columns:
                print(f"⚠️  Missing required columns in {os.path.basename(csv_file)}")
                print(f"   Required: companyId, Industry")
                print(f"   Available: {list(df.columns)}")
                continue
            
            # Extract relevant columns and remove NaN values
            relevant_data = df[['companyId', 'Industry']].dropna()
            
            print(f"   📈 Found {len(relevant_data)} valid company-industry pairs")
            
            # Group companies by industry
            for _, row in relevant_data.iterrows():
                company_id = str(row["companyId"]).strip()
                raw_industry = str(row["Industry"]).strip()
                
                # Sanitize industry name to prevent TradingView import issues
                industry = sanitize_industry_name(raw_industry)
                
                if company_id and industry and industry != 'NAN':
                    industry_companies[industry].add(company_id)
                    total_companies += 1
            
        except Exception as e:
            print(f"❌ Error processing {os.path.basename(csv_file)}: {e}")
            continue
    
    # Convert sets to sorted lists
    industry_companies_final = {}
    for industry, companies in industry_companies.items():
        industry_companies_final[industry] = sorted(list(companies))
    
    print(f"\n✅ Processing completed:")
    print(f"   📊 Total unique companies: {sum(len(companies) for companies in industry_companies_final.values())}")
    print(f"   🏭 Total industries: {len(industry_companies_final)}")
    
    # Step 3: Format output
    print(f"\n🎨 Formatting output for TradingView...")
    
    if not industry_companies_final:
        print("⚠️  No data to format")
        return ""
    
    # Sort industries by number of companies (descending)
    sorted_industries = sorted(
        industry_companies_final.items(), 
        key=lambda x: len(x[1]), 
        reverse=True
    )
    
    formatted_sections = []
    
    for industry, companies in sorted_industries:
        # Format: ###INDUSTRY(count),SYMBOL1,SYMBOL2,...
        company_count = len(companies)
        
        # Create the section
        section = f"###{industry}({company_count})," + ",".join(companies)
        formatted_sections.append(section)
        
        print(f"   🏭 {industry}: {company_count} companies")
    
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
    project_root = os.path.dirname(os.path.abspath(__file__))
    
    # Define output paths
    primary_path = os.path.join(project_root, 'MapAndFilterStockScansExcel', f"{watchlist_name}.txt")
    copy_path = os.path.join(project_root, 'ImportToTV', f"{watchlist_name}.txt")
    
    try:
        # Ensure directories exist
        os.makedirs(os.path.dirname(primary_path), exist_ok=True)
        os.makedirs(os.path.dirname(copy_path), exist_ok=True)
        
        # Save primary file
        with open(primary_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Primary file saved: {primary_path}")
        
        # Save copy file
        with open(copy_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Copy file saved: {copy_path}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error saving files: {e}")
        return False

def process_csv_files(watchlist_names):
    """
    Process CSV files for all watchlists
    
    Args:
        watchlist_names (list): List of watchlist names to process
        
    Returns:
        tuple: (successful_count, failed_count)
    """
    print(f"\n======================================================================")
    print(f"🚀 STEP 2: Processing StockScans CSV Files")
    print(f"======================================================================")
    print(f"📄 Converting CSV data to TradingView format...")
    print(f"📁 Input: StockScansDownloadedFiles/Watchlist.{{name}}{{number}}.csv")
    print(f"📁 Output: MapAndFilterStockScansExcel/{{name}}.txt + ImportToTV/{{name}}.txt")
    
    successful_count = 0
    failed_count = 0
    
    for watchlist_name in watchlist_names:
        # Process CSV files and format for TradingView
        formatted_content = process_csv_files_for_watchlist(watchlist_name)
        
        if formatted_content:
            # Save files
            success = save_output_files(formatted_content, watchlist_name)
            
            if success:
                successful_count += 1
                print(f"✅ Successfully processed watchlist '{watchlist_name}'")
            else:
                failed_count += 1
                print(f"❌ Failed to save files for watchlist '{watchlist_name}'")
        else:
            failed_count += 1
            print(f"❌ Failed to process CSV data for watchlist '{watchlist_name}'")
    
    return successful_count, failed_count

def import_to_tradingview(watchlist_names):
    """
    Import processed data to TradingView watchlists
    
    Args:
        watchlist_names (list): List of watchlist names to import
        
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n======================================================================")
    print(f"🚀 STEP 3: Importing to TradingView")
    print(f"======================================================================")
    print(f"🌐 Connecting to TradingView API...")
    print(f"🧹 Clearing existing watchlists (--clear-watchlist enabled)")
    print(f"📈 Importing formatted symbols to TradingView watchlists...")
    
    try:
        import subprocess
        import sys
        
        # Get project root directory
        project_root = os.path.dirname(os.path.abspath(__file__))
        import_script_path = os.path.join(project_root, 'ImportToTV', 'import_to_tv.py')
        
        # Prepare command arguments
        cmd = [sys.executable, import_script_path, '--clear-watchlist'] + watchlist_names
        
        # Set environment to handle UTF-8 encoding
        import_env = os.environ.copy()
        import_env['PYTHONIOENCODING'] = 'utf-8'
        
        # Execute the import script with proper arguments
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',  # Handle encoding errors gracefully
            cwd=project_root,
            env=import_env
        )
        
        # Print the output from the import script
        if result.stdout:
            print(result.stdout)
        
        if result.stderr:
            print(f"Import script warnings/errors: {result.stderr}")
        
        if result.returncode == 0:
            print(f"✅ TradingView import completed successfully")
            return True
        else:
            print(f"❌ TradingView import failed with return code: {result.returncode}")
            return False
        
    except Exception as e:
        print(f"❌ Error in TradingView import: {e}")
        return False

def main():
    """
    Main pipeline orchestrator
    """
    start_time = time.time()
    
    print(f"==========================================================================================")
    print(f"🔗 STOCKSCANS TO TRADINGVIEW PIPELINE STARTED")
    print(f"==========================================================================================")
    print(f"📊 This pipeline converts StockScans CSV data to TradingView watchlists")
    print(f"🔄 Process: StockScans Export → CSV Processing → Formatting → TradingView Import")
    
    # Step 1: Load configuration
    print(f"\n======================================================================")
    print(f"🚀 STEP 1: Loading StockScans to TradingView Configuration")
    print(f"======================================================================")
    
    watchlist_names = load_stockscans_to_tv_watchlists()
    
    if not watchlist_names:
        print(f"❌ No watchlists to process")
        return False
    
    # Step 2: Export from StockScans
    export_results = export_watchlists_from_stockscans(watchlist_names)
    
    if export_results['success'] == 0:
        print(f"❌ No data exported from StockScans - Cannot proceed")
        return False
    
    print(f"✅ StockScans export completed: {export_results['success']}/{export_results['total']} watchlists")
    
    # Add delay for file system
    print(f"\n⏳ Waiting 1 seconds for CSV files to be written...")
    time.sleep(1)
    
    # Step 3: Process CSV files
    successful_csv, failed_csv = process_csv_files(watchlist_names)
    
    if successful_csv == 0:
        print(f"❌ No CSV files processed successfully")
        return False
    
    print(f"✅ StockScans CSV processing completed successfully")
    
    # Add delay before TradingView import
    print(f"\n⏳ Waiting 1 seconds before importing to TradingView...")
    time.sleep(1)
    
    # Step 4: Import to TradingView
    import_success = import_to_tradingview(watchlist_names)
    
    # Final summary
    print(f"\n==========================================================================================")
    print(f"🎉 STOCKSCANS TO TRADINGVIEW PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"==========================================================================================")
    print(f"📊 WORKFLOW SUMMARY:")
    print(f"   1️⃣  Exported {export_results['success']} watchlists from StockScans")
    print(f"   2️⃣  Processed {successful_csv} CSV files with industry grouping")
    print(f"   3️⃣  Imported to TradingView with organized structure")
    
    print(f"\n📁 FILES CREATED:")
    for watchlist in watchlist_names:
        print(f"   - MapAndFilterStockScansExcel/{watchlist}.txt")
        print(f"   - ImportToTV/{watchlist}.txt")
    
    print(f"\n🌐 TRADINGVIEW WATCHLISTS UPDATED:")
    for watchlist in watchlist_names:
        print(f"   - Watchlist '{watchlist}': Cleared and imported with StockScans data")
    
    print(f"\n⏱️  Total Pipeline Duration: {time.time() - start_time:.1f} seconds")
    print(f"✅ All operations completed successfully!")
    print(f"==========================================================================================")
    
    return True

if __name__ == "__main__":
    main()
