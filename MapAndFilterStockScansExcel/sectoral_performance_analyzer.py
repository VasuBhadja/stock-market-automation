"""
Sectoral Performance Analyzer
============================

DESCRIPTION:
This script analyzes the performance of sector:industry groups by calculating average returns
for companies within each group. It processes watchlist files and generates performance reports
comparing how different sectors are performing over various time periods.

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
   - Groups companies by sector:industry combinations and counts them
   - Calculates average returns (1D, 1W, 1M, 3M) for each sector:industry group
   - Sorts sector:industry groups by performance metrics

OUTPUT FORMATS:
- CSV: Simple comma-separated values for Excel/spreadsheet analysis
- HTML: Interactive tables with color-coded performance indicators
- JSON: Machine-readable format for further processing
- TXT: Human-readable formatted report

EXAMPLE:
Input: python sectoral_performance_analyzer.py A B
Will process: TV_Filter/A.txt, TV_Filter/B.txt using StockScansDownloadedFiles/full_universe.csv
Output: A_sectoral_performance.csv, B_sectoral_performance.html, etc.
"""

import pandas as pd
import numpy as np
import os
import sys
import argparse
import json
from collections import defaultdict
from datetime import datetime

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

def load_full_universe_csv():
    """
    Load the full universe CSV file containing all companies with sector/industry data
    
    Returns:
        pd.DataFrame: DataFrame with company data, or None if failed
    """
    # Get the project root directory (parent of current directory)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_path = os.path.join(project_root, 'StockScansDownloadedFiles', 'full_universe.csv')
    
    print(f"🔍 Loading full universe data from: {csv_path}")
    
    if not os.path.exists(csv_path):
        print_error(f"Full universe CSV file not found: {csv_path}")
        return None
    
    try:
        df = pd.read_csv(csv_path)
        print_success(f"Loaded {len(df)} companies from full universe CSV")
        
        # Check required columns
        required_columns = ['companyId', 'Industry', 'Sector', 'Market Capitalization', 'Returns 1D', 'Returns 1W', 'Returns 1M', 'Returns 3M']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            print_error(f"Missing required columns in full_universe.csv")
            print_info(f"   Required: {', '.join(required_columns)}")
            print_info(f"   Missing: {', '.join(missing_columns)}")
            return None
        
        # Clean data - convert returns and market cap to numeric, handle NaN
        returns_columns = ['Returns 1D', 'Returns 1W', 'Returns 1M', 'Returns 3M']
        for col in returns_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Convert Market Capitalization to numeric
        df['Market Capitalization'] = pd.to_numeric(df['Market Capitalization'], errors='coerce')
        
        # Remove rows with missing essential data
        df_clean = df.dropna(subset=['companyId', 'Industry', 'Sector'])
        dropped_rows = len(df) - len(df_clean)
        
        if dropped_rows > 0:
            print_warning(f"Dropped {dropped_rows} rows with missing essential data")
        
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
        list: List of company symbols, or empty list if failed
    """
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    watchlist_path = os.path.join(project_root, 'TV_Filter', f"{watchlist_name}.txt")
    
    print(f"📄 Loading watchlist symbols from: {watchlist_path}")
    
    if not os.path.exists(watchlist_path):
        print_error(f"Watchlist file not found: {watchlist_path}")
        return []
    
    try:
        with open(watchlist_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        if not content:
            print_warning(f"Watchlist file {watchlist_name}.txt is empty")
            return []
        
        symbols = [symbol.strip() for symbol in content.split(',') if symbol.strip()]
        print_success(f"Loaded {len(symbols)} symbols from watchlist '{watchlist_name}'")
        print_info(f"   First few symbols: {', '.join(symbols[:5])}")
        
        return symbols
        
    except Exception as e:
        print_error(f"Error loading watchlist {watchlist_name}.txt: {e}")
        return []

def analyze_sectoral_performance(watchlist_name, full_universe_df):
    """
    Analyze sectoral performance for a given watchlist
    
    Args:
        watchlist_name (str): Name of the watchlist to analyze
        full_universe_df (pd.DataFrame): Full universe data
    
    Returns:
        dict: Performance analysis results
    """
    print(f"\n{'='*70}")
    print(f"🚀 ANALYZING SECTORAL PERFORMANCE: {watchlist_name}")
    print(f"{'='*70}")
    
    # Load watchlist symbols
    symbols = load_watchlist_symbols(watchlist_name)
    if not symbols:
        return None
    
    # Find watchlist companies in full universe
    watchlist_companies = full_universe_df[full_universe_df['companyId'].isin(symbols)].copy()
    
    if watchlist_companies.empty:
        print_error(f"No symbols from watchlist '{watchlist_name}' found in full universe data")
        return None
    
    print_info(f"   📊 Found {len(watchlist_companies)}/{len(symbols)} watchlist symbols in universe data")
    
    # Show market cap filtering info
    total_companies_in_universe = len(full_universe_df)
    companies_above_1000cr = len(full_universe_df[full_universe_df['Market Capitalization'] > 1000])
    print_info(f"   💰 Market Cap Filter: {companies_above_1000cr}/{total_companies_in_universe} companies have market cap > 1000Cr")
    
    # Group by sector:industry and calculate performance metrics
    sector_industry_performance = defaultdict(lambda: {
        'companies': [],
        'company_count': 0,
        'returns_1d': [],
        'returns_1w': [],
        'returns_1m': [],
        'returns_3m': [],
        'avg_returns_1d': 0,
        'avg_returns_1w': 0,
        'avg_returns_1m': 0,
        'avg_returns_3m': 0,
        'watchlist_companies': [],
        'watchlist_company_count': 0
    })
    
    # Group by sector only and calculate performance metrics
    sector_performance = defaultdict(lambda: {
        'companies': [],
        'company_count': 0,
        'returns_1d': [],
        'returns_1w': [],
        'returns_1m': [],
        'returns_3m': [],
        'avg_returns_1d': 0,
        'avg_returns_1w': 0,
        'avg_returns_1m': 0,
        'avg_returns_3m': 0,
        'watchlist_companies': [],
        'watchlist_company_count': 0
    })
    
    # Process each watchlist company to find its sector:industry peers
    for _, company in watchlist_companies.iterrows():
        sector = str(company['Sector']).strip().upper()
        industry = str(company['Industry']).strip().upper()
        sector_industry_key = f"{sector}:{industry}"
        sector_key = sector
        
        if sector == 'NAN':
            continue
        
        # Find all companies in the same sector:industry with market cap > 1000Cr
        peer_companies_si = full_universe_df[
            (full_universe_df['Sector'].str.strip().str.upper() == sector) &
            (full_universe_df['Industry'].str.strip().str.upper() == industry) &
            (full_universe_df['Market Capitalization'] > 1000)
        ].copy()
        
        # Find all companies in the same sector only with market cap > 1000Cr
        peer_companies_s = full_universe_df[
            (full_universe_df['Sector'].str.strip().str.upper() == sector) &
            (full_universe_df['Market Capitalization'] > 1000)
        ].copy()
        
        # Process sector:industry data
        if industry != 'NAN':
            for _, peer in peer_companies_si.iterrows():
                if peer['companyId'] not in [c['symbol'] for c in sector_industry_performance[sector_industry_key]['companies']]:
                    company_data = {
                        'symbol': peer['companyId'],
                        'name': peer.get('Name', ''),
                        'market_cap': peer['Market Capitalization'] if pd.notna(peer['Market Capitalization']) else 0,
                        'returns_1d': peer['Returns 1D'] if pd.notna(peer['Returns 1D']) else 0,
                        'returns_1w': peer['Returns 1W'] if pd.notna(peer['Returns 1W']) else 0,
                        'returns_1m': peer['Returns 1M'] if pd.notna(peer['Returns 1M']) else 0,
                        'returns_3m': peer['Returns 3M'] if pd.notna(peer['Returns 3M']) else 0,
                    }
                    
                    sector_industry_performance[sector_industry_key]['companies'].append(company_data)
                    
                    # Add to returns lists for averaging
                    if pd.notna(peer['Returns 1D']):
                        sector_industry_performance[sector_industry_key]['returns_1d'].append(peer['Returns 1D'])
                    if pd.notna(peer['Returns 1W']):
                        sector_industry_performance[sector_industry_key]['returns_1w'].append(peer['Returns 1W'])
                    if pd.notna(peer['Returns 1M']):
                        sector_industry_performance[sector_industry_key]['returns_1m'].append(peer['Returns 1M'])
                    if pd.notna(peer['Returns 3M']):
                        sector_industry_performance[sector_industry_key]['returns_3m'].append(peer['Returns 3M'])
            
            # Mark watchlist companies for sector:industry
            if company['companyId'] in [c['symbol'] for c in sector_industry_performance[sector_industry_key]['companies']]:
                sector_industry_performance[sector_industry_key]['watchlist_companies'].append(company['companyId'])
        
        # Process sector-only data
        for _, peer in peer_companies_s.iterrows():
            if peer['companyId'] not in [c['symbol'] for c in sector_performance[sector_key]['companies']]:
                company_data = {
                    'symbol': peer['companyId'],
                    'name': peer.get('Name', ''),
                    'market_cap': peer['Market Capitalization'] if pd.notna(peer['Market Capitalization']) else 0,
                    'returns_1d': peer['Returns 1D'] if pd.notna(peer['Returns 1D']) else 0,
                    'returns_1w': peer['Returns 1W'] if pd.notna(peer['Returns 1W']) else 0,
                    'returns_1m': peer['Returns 1M'] if pd.notna(peer['Returns 1M']) else 0,
                    'returns_3m': peer['Returns 3M'] if pd.notna(peer['Returns 3M']) else 0,
                }
                
                sector_performance[sector_key]['companies'].append(company_data)
                
                # Add to returns lists for averaging
                if pd.notna(peer['Returns 1D']):
                    sector_performance[sector_key]['returns_1d'].append(peer['Returns 1D'])
                if pd.notna(peer['Returns 1W']):
                    sector_performance[sector_key]['returns_1w'].append(peer['Returns 1W'])
                if pd.notna(peer['Returns 1M']):
                    sector_performance[sector_key]['returns_1m'].append(peer['Returns 1M'])
                if pd.notna(peer['Returns 3M']):
                    sector_performance[sector_key]['returns_3m'].append(peer['Returns 3M'])
        
        # Mark watchlist companies for sector only
        if company['companyId'] in [c['symbol'] for c in sector_performance[sector_key]['companies']]:
            sector_performance[sector_key]['watchlist_companies'].append(company['companyId'])
    
    # Calculate averages for each sector:industry group
    for sector_industry_key, data in sector_industry_performance.items():
        data['company_count'] = len(data['companies'])
        data['watchlist_company_count'] = len(data['watchlist_companies'])
        
        # Calculate average returns
        data['avg_returns_1d'] = np.mean(data['returns_1d']) if data['returns_1d'] else 0
        data['avg_returns_1w'] = np.mean(data['returns_1w']) if data['returns_1w'] else 0
        data['avg_returns_1m'] = np.mean(data['returns_1m']) if data['returns_1m'] else 0
        data['avg_returns_3m'] = np.mean(data['returns_3m']) if data['returns_3m'] else 0
    
    # Calculate averages for each sector group
    for sector_key, data in sector_performance.items():
        data['company_count'] = len(data['companies'])
        data['watchlist_company_count'] = len(data['watchlist_companies'])
        
        # Calculate average returns
        data['avg_returns_1d'] = np.mean(data['returns_1d']) if data['returns_1d'] else 0
        data['avg_returns_1w'] = np.mean(data['returns_1w']) if data['returns_1w'] else 0
        data['avg_returns_1m'] = np.mean(data['returns_1m']) if data['returns_1m'] else 0
        data['avg_returns_3m'] = np.mean(data['returns_3m']) if data['returns_3m'] else 0
    
    print_success(f"Analyzed {len(sector_industry_performance)} sector:industry groups and {len(sector_performance)} sector groups")
    
    return {
        'watchlist_name': watchlist_name,
        'sectors': dict(sector_industry_performance),
        'sectors_only': dict(sector_performance),
        'analysis_date': datetime.now().isoformat(),
        'total_watchlist_companies': len(watchlist_companies),
        'total_symbols_requested': len(symbols)
    }

def save_csv_report(performance_data, output_dir):
    """Save performance analysis as CSV file"""
    watchlist_name = performance_data['watchlist_name']
    csv_path = os.path.join(output_dir, f"{watchlist_name}_sectoral_performance.csv")
    
    # Prepare data for CSV
    csv_data = []
    for sector_industry, data in performance_data['sectors'].items():
        csv_data.append({
            'Sector_Industry': sector_industry,
            'Total_Companies': data['company_count'],
            'Watchlist_Companies': data['watchlist_company_count'],
            'Avg_Returns_1D_%': round(data['avg_returns_1d'], 2),
            'Avg_Returns_1W_%': round(data['avg_returns_1w'], 2),
            'Avg_Returns_1M_%': round(data['avg_returns_1m'], 2),
            'Avg_Returns_3M_%': round(data['avg_returns_3m'], 2),
            'Watchlist_Symbols': ', '.join(data['watchlist_companies'])
        })
    
    # Sort by 1M performance (descending)
    csv_data.sort(key=lambda x: x['Avg_Returns_1M_%'], reverse=True)
    
    # Save to CSV
    df = pd.DataFrame(csv_data)
    df.to_csv(csv_path, index=False)
    
    print_success(f"CSV report saved: {csv_path}")
    return csv_path

def save_html_report(performance_data, output_dir):
    """Save performance analysis as interactive HTML file"""
    watchlist_name = performance_data['watchlist_name']
    html_path = os.path.join(output_dir, f"{watchlist_name}_sectoral_performance.html")
    
    # Prepare data for HTML - Sector:Industry view
    sectors_industry_data = []
    for sector_industry, data in performance_data['sectors'].items():
        sectors_industry_data.append({
            'sector_industry': sector_industry,
            'company_count': data['company_count'],
            'watchlist_count': data['watchlist_company_count'],
            'returns_1d': data['avg_returns_1d'],
            'returns_1w': data['avg_returns_1w'],
            'returns_1m': data['avg_returns_1m'],
            'returns_3m': data['avg_returns_3m'],
            'watchlist_symbols': data['watchlist_companies']
        })
    
    # Prepare data for HTML - Sector only view
    sectors_only_data = []
    for sector, data in performance_data['sectors_only'].items():
        sectors_only_data.append({
            'sector_industry': sector,
            'company_count': data['company_count'],
            'watchlist_count': data['watchlist_company_count'],
            'returns_1d': data['avg_returns_1d'],
            'returns_1w': data['avg_returns_1w'],
            'returns_1m': data['avg_returns_1m'],
            'returns_3m': data['avg_returns_3m'],
            'watchlist_symbols': data['watchlist_companies']
        })
    
    # Sort both by 1M performance
    sectors_industry_data.sort(key=lambda x: x['returns_1m'], reverse=True)
    sectors_only_data.sort(key=lambda x: x['returns_1m'], reverse=True)
    
    # Generate HTML
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sectoral Performance Analysis - {watchlist_name}</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 20px; background-color: #f5f5f5; }}
            .container {{ max-width: 1400px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 20px rgba(0,0,0,0.1); }}
            h1 {{ color: #2c3e50; text-align: center; margin-bottom: 30px; }}
            .summary {{ background: #ecf0f1; padding: 20px; border-radius: 8px; margin-bottom: 30px; }}
            .summary h3 {{ margin-top: 0; color: #34495e; }}
            table {{ width: 100%; border-collapse: collapse; margin-bottom: 30px; }}
            th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #bdc3c7; }}
            th {{ background-color: #3498db; color: white; font-weight: bold; cursor: pointer; position: relative; user-select: none; }}
            th:hover {{ background-color: #2980b9; }}
            th.sortable::after {{ content: ' ↕️'; font-size: 0.8em; }}
            th.asc::after {{ content: ' ↑'; color: #27ae60; font-weight: bold; }}
            th.desc::after {{ content: ' ↓'; color: #e74c3c; font-weight: bold; }}
            tr:nth-child(even) {{ background-color: #f8f9fa; }}
            tr:hover {{ background-color: #e8f4fd; }}
            .positive {{ color: #27ae60; font-weight: bold; }}
            .negative {{ color: #e74c3c; font-weight: bold; }}
            .neutral {{ color: #7f8c8d; }}
            .sector-name {{ font-weight: bold; color: #2c3e50; }}
            .watchlist-symbols {{ font-size: 0.9em; color: #7f8c8d; }}
            .performance-bar {{ height: 20px; background: #ecf0f1; border-radius: 10px; position: relative; margin: 5px 0; }}
            .performance-fill {{ height: 100%; border-radius: 10px; transition: width 0.3s ease; }}
            .perf-excellent {{ background: #27ae60; }}
            .perf-good {{ background: #2ecc71; }}
            .perf-average {{ background: #f39c12; }}
            .perf-poor {{ background: #e74c3c; }}
            .sort-info {{ background: #d5dbdb; padding: 15px; border-radius: 8px; margin-bottom: 20px; }}
            .sort-info h4 {{ margin-top: 0; color: #2c3e50; }}
            .view-toggle {{ background: #3498db; color: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; text-align: center; }}
            .toggle-btn {{ background: #2c3e50; color: white; border: none; padding: 10px 20px; margin: 0 10px; border-radius: 5px; cursor: pointer; font-size: 14px; }}
            .toggle-btn.active {{ background: #27ae60; }}
            .toggle-btn:hover {{ background: #34495e; }}
            .toggle-btn.active:hover {{ background: #2ecc71; }}
            .view-content {{ display: none; }}
            .view-content.active {{ display: block; }}
        </style>
        <script>
            let currentSort = {{ column: 5, direction: 'desc' }}; // Default sort by 1M returns descending
            let currentView = 'sector-industry'; // Default view
            
            function sortTable(columnIndex) {{
                const activeView = document.querySelector('.view-content.active');
                const table = activeView.querySelector('table');
                const tbody = table.querySelector('tbody');
                const rows = Array.from(tbody.querySelectorAll('tr'));
                
                // Determine sort direction
                let direction = 'asc';
                if (currentSort.column === columnIndex && currentSort.direction === 'asc') {{
                    direction = 'desc';
                }}
                
                // Update current sort
                currentSort = {{ column: columnIndex, direction: direction }};
                
                // Clear all header sort indicators
                const headers = table.querySelectorAll('th');
                headers.forEach(header => {{
                    header.classList.remove('asc', 'desc');
                    if (header.classList.contains('sortable')) {{
                        header.classList.add('sortable');
                    }}
                }});
                
                // Add sort indicator to current column
                const currentHeader = headers[columnIndex];
                currentHeader.classList.add(direction);
                
                // Sort rows
                rows.sort((a, b) => {{
                    let aValue, bValue;
                    
                    if (columnIndex === 0) {{ // Sector:Industry (text)
                        aValue = a.cells[columnIndex].textContent.trim();
                        bValue = b.cells[columnIndex].textContent.trim();
                        return direction === 'asc' 
                            ? aValue.localeCompare(bValue)
                            : bValue.localeCompare(aValue);
                    }} else if (columnIndex === 1 || columnIndex === 2) {{ // Companies, WL (numbers)
                        aValue = parseInt(a.cells[columnIndex].textContent.trim());
                        bValue = parseInt(b.cells[columnIndex].textContent.trim());
                    }} else if (columnIndex >= 3 && columnIndex <= 6) {{ // Return percentages
                        aValue = parseFloat(a.cells[columnIndex].textContent.replace('%', ''));
                        bValue = parseFloat(b.cells[columnIndex].textContent.replace('%', ''));
                    }} else {{ // Watchlist symbols (text)
                        aValue = a.cells[columnIndex].textContent.trim();
                        bValue = b.cells[columnIndex].textContent.trim();
                        return direction === 'asc' 
                            ? aValue.localeCompare(bValue)
                            : bValue.localeCompare(aValue);
                    }}
                    
                    if (direction === 'asc') {{
                        return aValue - bValue;
                    }} else {{
                        return bValue - aValue;
                    }}
                }});
                
                // Clear tbody and re-append sorted rows
                tbody.innerHTML = '';
                rows.forEach(row => tbody.appendChild(row));
                
                // Update sort info
                updateSortInfo(columnIndex, direction);
            }}
            
            function updateSortInfo(columnIndex, direction) {{
                const columnNames = [
                    'Sector:Industry', 'Companies', 'Watchlist Companies', 
                    '1D Returns', '1W Returns', '1M Returns', '3M Returns', 'Watchlist Symbols'
                ];
                const directionText = direction === 'asc' ? 'Ascending' : 'Descending';
                const sortInfo = document.getElementById('sortInfo');
                sortInfo.innerHTML = `<strong>Current Sort:</strong> ${{columnNames[columnIndex]}} - ${{directionText}}`;
            }}
            
            function switchView(viewName) {{
                // Hide all view contents
                document.querySelectorAll('.view-content').forEach(content => {{
                    content.classList.remove('active');
                }});
                
                // Show selected view
                document.getElementById(viewName + '-view').classList.add('active');
                
                // Update toggle buttons
                document.querySelectorAll('.toggle-btn').forEach(btn => {{
                    btn.classList.remove('active');
                }});
                document.getElementById(viewName + '-btn').classList.add('active');
                
                // Initialize sorting for the new active table
                initializeSorting();
                
                // Update sort info
                updateSortInfo(5, 'desc');
            }}
            
            function initializeSorting() {{
                // Get the currently active table
                const activeView = document.querySelector('.view-content.active');
                const table = activeView.querySelector('table');
                const headers = table.querySelectorAll('th');
                
                // Reset all headers
                headers.forEach(header => {{
                    header.classList.remove('asc', 'desc', 'sortable');
                }});
                
                // Add sortable class and click handlers to appropriate headers
                headers.forEach((header, index) => {{
                    if (index <= 6) {{ // All columns except the last one (watchlist symbols)
                        header.classList.add('sortable');
                        header.onclick = () => sortTable(index);
                    }}
                }});
                
                // Set initial sort indicator (1M Returns column)
                headers[5].classList.add('desc');
            }}
            
            // Initialize default sort on page load
            window.onload = function() {{
                updateSortInfo(5, 'desc');
                initializeSorting();
            }};
        </script>
    </head>
    <body>
        <div class="container">
            <h1>📊 Sectoral Performance Analysis</h1>
            <div class="summary">
                <h3>Watchlist: {watchlist_name}</h3>
                <p><strong>Analysis Date:</strong> {performance_data['analysis_date'][:19]}</p>
                <p><strong>Sector:Industry Groups:</strong> {len(performance_data['sectors'])} | <strong>Sector Groups:</strong> {len(performance_data['sectors_only'])}</p>
                <p><strong>Watchlist Companies Found:</strong> {performance_data['total_watchlist_companies']}/{performance_data['total_symbols_requested']}</p>
            </div>
            
            <div class="view-toggle">
                <h4>📈 Analysis Views</h4>
                <button id="sector-industry-btn" class="toggle-btn active" onclick="switchView('sector-industry')">
                    Sector:Industry View ({len(performance_data['sectors'])} groups)
                </button>
                <button id="sector-btn" class="toggle-btn" onclick="switchView('sector')">
                    Sector Only View ({len(performance_data['sectors_only'])} groups)
                </button>
            </div>
            
            <div class="sort-info">
                <h4>📊 Interactive Sorting</h4>
                <p>Click on any column header to sort the table. Click again to reverse the order.</p>
                <p id="sortInfo"><strong>Current Sort:</strong> 1M Returns - Descending</p>
            </div>
            
            <!-- Sector:Industry View -->
            <div id="sector-industry-view" class="view-content active">
                <table id="performanceTable">
                    <thead>
                        <tr>
                            <th>Sector : Industry</th>
                            <th>Companies</th>
                            <th>WL</th>
                            <th>1D Return %</th>
                            <th>1W Return %</th>
                            <th>1M Return %</th>
                            <th>3M Return %</th>
                            <th>Watchlist Symbols</th>
                        </tr>
                    </thead>
                    <tbody>"""
    
    # Color coding function
    def get_return_class(return_val):
        if return_val > 0:
            return 'positive'
        else:
            return 'negative'
    
    # Generate sector:industry table rows
    for sector_data in sectors_industry_data:
        html_content += f"""
                        <tr>
                            <td class="sector-name">{sector_data['sector_industry']}</td>
                            <td>{sector_data['company_count']}</td>
                            <td><strong>{sector_data['watchlist_count']}</strong></td>
                            <td class="{get_return_class(sector_data['returns_1d'])}">{sector_data['returns_1d']:.2f}%</td>
                            <td class="{get_return_class(sector_data['returns_1w'])}">{sector_data['returns_1w']:.2f}%</td>
                            <td class="{get_return_class(sector_data['returns_1m'])}">{sector_data['returns_1m']:.2f}%</td>
                            <td class="{get_return_class(sector_data['returns_3m'])}">{sector_data['returns_3m']:.2f}%</td>
                            <td class="watchlist-symbols">{', '.join(sector_data['watchlist_symbols'])}</td>
                        </tr>"""
    
    html_content += """
                    </tbody>
                </table>
            </div>
            
            <!-- Sector Only View -->
            <div id="sector-view" class="view-content">
                <table id="performanceTableSector">
                    <thead>
                        <tr>
                            <th>Sector</th>
                            <th>Companies</th>
                            <th>WL</th>
                            <th>1D Return %</th>
                            <th>1W Return %</th>
                            <th>1M Return %</th>
                            <th>3M Return %</th>
                            <th>Watchlist Symbols</th>
                        </tr>
                    </thead>
                    <tbody>"""
    
    # Generate sector-only table rows
    for sector_data in sectors_only_data:
        html_content += f"""
                        <tr>
                            <td class="sector-name">{sector_data['sector_industry']}</td>
                            <td>{sector_data['company_count']}</td>
                            <td><strong>{sector_data['watchlist_count']}</strong></td>
                            <td class="{get_return_class(sector_data['returns_1d'])}">{sector_data['returns_1d']:.2f}%</td>
                            <td class="{get_return_class(sector_data['returns_1w'])}">{sector_data['returns_1w']:.2f}%</td>
                            <td class="{get_return_class(sector_data['returns_1m'])}">{sector_data['returns_1m']:.2f}%</td>
                            <td class="{get_return_class(sector_data['returns_3m'])}">{sector_data['returns_3m']:.2f}%</td>
                            <td class="watchlist-symbols">{', '.join(sector_data['watchlist_symbols'])}</td>
                        </tr>"""
    
    html_content += """
                    </tbody>
                </table>
            </div>
            
            <div class="summary">
                <h3>📈 Performance Legend</h3>
                <p><span class="positive">Green:</span> Positive returns | <span class="negative">Red:</span> Negative returns</p>
                <p><strong>WL:</strong> Number of companies from your watchlist in this sector/industry</p>
                <p><strong>Views:</strong> Toggle between detailed Sector:Industry analysis and broader Sector-only analysis</p>
                <p><strong>Sorting:</strong> Click column headers to sort. ↑ = Ascending, ↓ = Descending, ↕️ = Sortable</p>
                <p><strong>Default:</strong> Sorted by 1M Returns (best performing groups first)</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    # Save HTML file
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print_success(f"HTML report saved: {html_path}")
    return html_path

def save_json_report(performance_data, output_dir):
    """Save performance analysis as JSON file"""
    watchlist_name = performance_data['watchlist_name']
    json_path = os.path.join(output_dir, f"{watchlist_name}_sectoral_performance.json")
    
    # Save to JSON
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(performance_data, f, indent=2, ensure_ascii=False)
    
    print_success(f"JSON report saved: {json_path}")
    return json_path

def save_txt_report(performance_data, output_dir):
    """Save performance analysis as formatted text file"""
    watchlist_name = performance_data['watchlist_name']
    txt_path = os.path.join(output_dir, f"{watchlist_name}_sectoral_performance.txt")
    
    # Prepare sectors sorted by 1M performance
    sectors_sorted = sorted(
        performance_data['sectors'].items(),
        key=lambda x: x[1]['avg_returns_1m'],
        reverse=True
    )
    
    # Generate text report
    report_lines = [
        "=" * 100,
        f"📊 SECTORAL PERFORMANCE ANALYSIS - {watchlist_name}",
        "=" * 100,
        f"Analysis Date: {performance_data['analysis_date'][:19]}",
        f"Total Sectors: {len(performance_data['sectors'])}",
        f"Watchlist Companies Found: {performance_data['total_watchlist_companies']}/{performance_data['total_symbols_requested']}",
        "",
        "PERFORMANCE SUMMARY (Sorted by 1M Returns)",
        "-" * 100,
        f"{'Sector:Industry':<50} {'Companies':<10} {'WL':<5} {'1D%':<8} {'1W%':<8} {'1M%':<8} {'3M%':<8}",
        "-" * 100,
    ]
    
    for sector_industry, data in sectors_sorted:
        report_lines.append(
            f"{sector_industry[:48]:<50} "
            f"{data['company_count']:<10} "
            f"{data['watchlist_company_count']:<5} "
            f"{data['avg_returns_1d']:>7.2f} "
            f"{data['avg_returns_1w']:>7.2f} "
            f"{data['avg_returns_1m']:>7.2f} "
            f"{data['avg_returns_3m']:>7.2f}"
        )
    
    report_lines.extend([
        "-" * 100,
        "",
        "DETAILED BREAKDOWN:",
        "=" * 100,
    ])
    
    for sector_industry, data in sectors_sorted:
        report_lines.extend([
            f"\n📈 {sector_industry}",
            f"   Total Companies: {data['company_count']}",
            f"   Watchlist Companies: {data['watchlist_company_count']}",
            f"   Average Returns: 1D={data['avg_returns_1d']:.2f}%, 1W={data['avg_returns_1w']:.2f}%, 1M={data['avg_returns_1m']:.2f}%, 3M={data['avg_returns_3m']:.2f}%",
            f"   Watchlist Symbols: {', '.join(data['watchlist_companies'])}",
        ])
    
    # Save text file
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report_lines))
    
    print_success(f"Text report saved: {txt_path}")
    return txt_path

def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Analyze sectoral performance for watchlist companies",
        epilog="""
Example usage:
  python sectoral_performance_analyzer.py A B
  
Output files:
  - CSV: {watchlist}_sectoral_performance.csv (for Excel analysis)
  - HTML: {watchlist}_sectoral_performance.html (interactive web view)
  - JSON: {watchlist}_sectoral_performance.json (machine readable)
  - TXT: {watchlist}_sectoral_performance.txt (formatted text report)
        """
    )
    parser.add_argument(
        'watchlists', 
        nargs='+', 
        help='Watchlist names to analyze (e.g., A B Current_Trades)'
    )
    parser.add_argument(
        '--format', 
        choices=['csv', 'html', 'json', 'txt', 'all'], 
        default='all',
        help='Output format (default: all)'
    )
    
    args = parser.parse_args()
    
    print(f"{'='*80}")
    print(f"🚀 SECTORAL PERFORMANCE ANALYZER")
    print(f"{'='*80}")
    print(f"📋 Watchlists to analyze: {', '.join(args.watchlists)}")
    print(f"📄 Output format: {args.format}")
    
    # Load full universe data
    print(f"\n🌍 Loading full universe data...")
    full_universe_df = load_full_universe_csv()
    
    if full_universe_df is None:
        print_error("Failed to load full universe data. Cannot proceed.")
        sys.exit(1)
    
    # Set up output directory
    output_dir = os.path.join(os.path.dirname(__file__), 'SectoralPerformance')
    os.makedirs(output_dir, exist_ok=True)
    
    successful_analyses = 0
    failed_analyses = 0
    
    # Process each watchlist
    for watchlist_name in args.watchlists:
        print(f"\n🔍 Processing watchlist: {watchlist_name}")
        
        # Analyze sectoral performance
        performance_data = analyze_sectoral_performance(watchlist_name, full_universe_df)
        
        if performance_data is None:
            print_error(f"Failed to analyze watchlist: {watchlist_name}")
            failed_analyses += 1
            continue
        
        # Generate output files based on format selection
        try:
            if args.format in ['csv', 'all']:
                save_csv_report(performance_data, output_dir)
            
            if args.format in ['html', 'all']:
                save_html_report(performance_data, output_dir)
            
            if args.format in ['json', 'all']:
                save_json_report(performance_data, output_dir)
            
            if args.format in ['txt', 'all']:
                save_txt_report(performance_data, output_dir)
            
            successful_analyses += 1
            
        except Exception as e:
            print_error(f"Error generating reports for {watchlist_name}: {e}")
            failed_analyses += 1
    
    # Final summary
    print(f"\n{'='*80}")
    print(f"📊 ANALYSIS SUMMARY")
    print(f"{'='*80}")
    print(f"✅ Successfully analyzed: {successful_analyses} watchlists")
    print(f"❌ Failed: {failed_analyses} watchlists")
    
    if successful_analyses > 0:
        print(f"\n📁 Output directory: {output_dir}")
        print(f"💡 Open the HTML files in your browser for interactive analysis!")
    
    print(f"{'='*80}")

if __name__ == "__main__":
    main()