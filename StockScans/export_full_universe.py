"""
StockScans Full Universe Export Script
=====================================

DESCRIPTION:
This script exports the complete stock universe data from StockScans API to CSV files.
It fetches all NSE companies with their fundamental data using the scan-companies endpoint.

FUNCTIONALITY:
1. Makes a POST request to StockScans scan-companies API with full universe parameters
2. Retrieves all NSE companies with default ratios and latest time period
3. Extracts company table data including Market Cap, Industry, Sector, and other fundamentals
4. Saves data to CSV file in StockScansDownloadedFiles/ directory

API ENDPOINT:
- URL: https://www.stockscans.in/api/company/scan-companies
- Method: POST
- Payload: Full universe scan with NSE companies, no filters, sorted by Market Capitalization

INPUT SOURCE:
- StockScans cookies from config/cookies/stockscans_cookie.txt
- No additional parameters required (fetches all companies)

OUTPUT:
- CSV file: StockScansDownloadedFiles/full_universe.csv
- Columns: companyId, Name, Industry, Sector, Market Capitalization, Price, Returns, etc.
- Format: First row = headers, subsequent rows = company data

EXAMPLE WORKFLOW:
1. Load StockScans authentication cookies
2. Prepare API payload for full universe scan (NSE companies, no filters)
3. Make POST request to scan-companies endpoint
4. Extract response table data (first row = headers, subsequent rows = company data)
5. Save to: StockScansDownloadedFiles/full_universe.csv

ERROR HANDLING:
- Network connection issues
- Invalid API responses (non-200 status codes)
- Permission errors during file writing
- Missing or invalid cookies
- Empty response data

DEPENDENCIES:
- requests: For API calls
- csv: For file writing
- json: For payload handling
- config.cookiemanager: For authentication
- os: For file path management
"""

import requests
import json
import csv
import os
import sys
import argparse
from datetime import datetime

# Add the parent directory to the path so we can import from config
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from config.cookiemanager import get_cookies

# API configuration
BASE_URL = "https://www.stockscans.in/api/company/scan-companies"

# Load cookies at module level
cookies = get_cookies('stockscans')

# API headers based on the provided request
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
    'Accept': 'application/json',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br, zstd',
    'Content-Type': 'application/json',
    'Referer': 'https://www.stockscans.in/scans/new?industry=Miscellaneous&filters=',
    'Origin': 'https://www.stockscans.in',
    'Sec-Ch-Ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Priority': 'u=1, i',
    'Connection': 'keep-alive',
}

def fetch_full_universe_companies():
    """
    Fetch full universe of NSE companies from StockScans API with pagination
    
    Returns:
        list: List of company data rows (including header), or empty list on failure
    """
    print("📊 Fetching full universe of NSE companies from StockScans...")
    
    all_companies = []
    headers_saved = False
    offset = 0
    page_size = 50  # API returns 50 records per page
    total_records = None
    
    while True:
        print(f"   📄 Fetching page {offset // page_size + 1} (offset: {offset})...")
        
        # Prepare API payload for this page
        payload = {
            "ratiosType": "Default",
            "timePeriod": "Latest",
            "scan": {
                "filters": [],
                "index": [],
                "industry": [],
                "sector": [],
                "tags": [["NSE"], ["Company"]],
                "scanName": "",
                "scanDescription": "",
                "watchlistIds": []
            },
            "watchlistIds": [],
            "order": "desc",
            "orderBy": "Market Capitalization",
            "offset": offset
        }
        
        try:
            # Make POST request to StockScans API
            response = requests.post(
                BASE_URL,
                headers=headers,
                cookies=cookies,
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Get total records count from first response
                if total_records is None and 'total' in data:
                    total_records = data['total']
                    print(f"   📊 Total records available: {total_records}")
                
                # Extract table data from response
                if 'table' in data and isinstance(data['table'], list):
                    table_data = data['table']
                    
                    if len(table_data) > 0:
                        # Save headers from first page
                        if not headers_saved:
                            all_companies.append(table_data[0])  # Headers
                            headers_saved = True
                            print(f"   📋 Headers: {', '.join(table_data[0][:5])}...")
                        
                        # Add data rows (skip header row from subsequent pages)
                        data_rows = table_data[1:] if offset == 0 else table_data[1:]
                        all_companies.extend(data_rows)
                        
                        print(f"   ✅ Retrieved {len(data_rows)} companies from this page")
                        
                        # Check if we've got all records
                        current_total = len(all_companies) - 1  # Subtract header row
                        if current_total >= total_records or len(data_rows) == 0:
                            print(f"   🏁 All records fetched: {current_total} companies")
                            break
                        
                        # Move to next page
                        offset += page_size
                        
                    else:
                        print("   ⚠️  Empty response from API")
                        break
                else:
                    print("   ❌ Invalid response format - 'table' key not found")
                    print(f"   Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                    break
                    
            else:
                print(f"   ❌ API request failed: HTTP {response.status_code}")
                print(f"   Response: {response.text[:300]}...")
                break
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Network error: {e}")
            break
        except Exception as e:
            print(f"   ❌ Unexpected error: {e}")
            break
    
    if all_companies:
        total_companies = len(all_companies) - 1  # Subtract header row
        print(f"   🎉 Total companies fetched: {total_companies}")
        return all_companies
    else:
        print("   ❌ No data fetched")
        return []

def save_full_universe_to_csv(table_data, output_directory):
    """
    Save full universe data to CSV file
    
    Args:
        table_data (list): Table data from API (first row = headers, rest = data)
        output_directory (str): Directory to save CSV files
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not table_data or len(table_data) < 1:
        print("   ❌ No data to save")
        return False
    
    # Ensure output directory exists
    os.makedirs(output_directory, exist_ok=True)
    
    # Generate CSV filename
    csv_filename = "full_universe.csv"
    csv_path = os.path.join(output_directory, csv_filename)
    
    try:
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write all rows (headers + data)
            for row in table_data:
                writer.writerow(row)
        
        print(f"   ✅ Saved to: {csv_path}")
        print(f"   📄 File contains {len(table_data) - 1} company records")
        
        # Show header information for verification
        if len(table_data) > 0:
            print(f"   📊 Headers: {', '.join(table_data[0][:5])}..." if len(table_data[0]) > 5 else f"   📊 Headers: {', '.join(table_data[0])}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error saving CSV: {e}")
        return False

def export_full_universe(output_directory=None):
    """
    Export full universe of NSE companies to CSV file
    
    Args:
        output_directory (str): Directory to save CSV files (default: StockScansDownloadedFiles)
    
    Returns:
        dict: Summary of export results
    """
    if output_directory is None:
        # Default output directory
        project_root = os.path.dirname(os.path.dirname(__file__))
        output_directory = os.path.join(project_root, 'StockScansDownloadedFiles')
    
    print(f"📁 Output directory: {output_directory}")
    
    # Fetch full universe data
    print(f"\n{'='*60}")
    print(f"🚀 FETCHING FULL UNIVERSE DATA")
    print(f"{'='*60}")
    
    table_data = fetch_full_universe_companies()
    
    if table_data:
        # Save to CSV
        success = save_full_universe_to_csv(table_data, output_directory)
        
        if success:
            return {
                "success": True,
                "total_companies": len(table_data) - 1,
                "output_file": os.path.join(output_directory, "full_universe.csv")
            }
        else:
            return {
                "success": False,
                "error": "Failed to save CSV file"
            }
    else:
        return {
            "success": False,
            "error": "Failed to fetch data from API"
        }

def print_export_summary(results):
    """
    Print a detailed summary of export results
    
    Args:
        results (dict): Results from export_full_universe()
    """
    print(f"\n{'='*80}")
    print(f"📊 FULL UNIVERSE EXPORT SUMMARY")
    print(f"{'='*80}")
    
    if results['success']:
        print(f"✅ Export successful!")
        print(f"📈 Total companies exported: {results['total_companies']}")
        print(f"📁 Output file: {results['output_file']}")
        print(f"📊 Data includes: Market Cap, Industry, Sector, Price, Returns, etc.")
        print(f"🏢 Exchange: NSE")
        print(f"📅 Data period: Latest")
        print(f"📋 Ratios type: Default")
    else:
        print(f"❌ Export failed!")
        print(f"Error: {results.get('error', 'Unknown error')}")
        print(f"\n🔧 Troubleshooting tips:")
        print(f"   - Check internet connection")
        print(f"   - Verify StockScans cookies are valid")
        print(f"   - Ensure cookies file exists: config/cookies/stockscans_cookie.txt")
        print(f"   - Try refreshing cookies from browser")
    
    print(f"{'='*80}")

def main():
    """
    Main function with command-line interface
    """
    parser = argparse.ArgumentParser(
        description="Export full universe of NSE companies from StockScans to CSV",
        epilog="""
Examples:
  python export_full_universe.py                    # Export to default directory
  python export_full_universe.py --output ./data    # Export to custom directory
        """
    )
    parser.add_argument(
        '--output', 
        help='Output directory for CSV file (default: StockScansDownloadedFiles)'
    )
    
    args = parser.parse_args()
    
    print(f"{'='*80}")
    print(f"🚀 STOCKSCANS FULL UNIVERSE EXPORT STARTED")
    print(f"{'='*80}")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🎯 Target: All NSE companies")
    print(f"📊 Max limit: 50000 companies")
    
    if args.output:
        print(f"📁 Output directory: {args.output}")
    
    # Perform export
    results = export_full_universe(output_directory=args.output)
    
    # Print summary
    print_export_summary(results)
    
    # Exit with appropriate code
    if results['success']:
        print("🎉 Full universe export completed successfully!")
    else:
        print("⚠️  Export failed")

if __name__ == "__main__":
    main()
