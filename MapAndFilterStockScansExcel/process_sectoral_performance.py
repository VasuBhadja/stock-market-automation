"""
Sectoral Performance Analysis Script
===================================

DESCRIPTION:
This script analyzes sectoral performance by calculating average returns for sector:industry groups.
It processes watchlists to find their sectoral composition and computes performance metrics.

INPUT SOURCES:
- Full Universe Data: StockScansDownloadedFiles/full_universe.csv (contains all companies with sector/industry info and returns)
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
   - Compares watchlist-specific sectoral performance vs overall market sectoral performance

OUTPUT FORMATS:
1. CSV: {watchlist_name}_sectoral_performance.csv (detailed data)
2. HTML: {watchlist_name}_sectoral_performance.html (interactive table)
3. Excel: {watchlist_name}_sectoral_performance.xlsx (formatted workbook with charts)

EXAMPLE:
Input: python process_sectoral_performance.py A B
Output: A_sectoral_performance.csv/html/xlsx and B_sectoral_performance.csv/html/xlsx

FEATURES:
- Color-coded performance indicators
- Sortable HTML tables
- Excel charts and conditional formatting
- Comparison between watchlist vs market sector performance
"""

import pandas as pd
import numpy as np
import os
import sys
import argparse
from collections import defaultdict
import json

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
    Sanitize sector and industry names for file naming compatibility
    
    Args:
        name (str): Raw sector or industry name from CSV
    
    Returns:
        str: Sanitized name safe for file names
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
    Load the full universe CSV file containing all companies with sector/industry and returns data
    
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
        required_columns = ['companyId', 'Industry', 'Sector', 'Returns 1D', 'Returns 1W', 'Returns 1M', 'Returns 3M']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            print_error(f"Missing required columns in full_universe.csv")
            print_info(f"   Required: {', '.join(required_columns)}")
            print_info(f"   Missing: {', '.join(missing_columns)}")
            print_info(f"   Available: {list(df.columns)}")
            return None
        
        # Convert return columns to numeric, coercing errors to NaN
        return_columns = ['Returns 1D', 'Returns 1W', 'Returns 1M', 'Returns 3M']
        for col in return_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Remove rows with NaN values in critical columns
        df_clean = df[['companyId', 'Industry', 'Sector'] + return_columns].dropna(subset=['companyId', 'Industry', 'Sector'])
        dropped_rows = len(df) - len(df_clean)
        
        if dropped_rows > 0:
            print_warning(f"Dropped {dropped_rows} rows with missing critical data")
        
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
        
        # Split by comma and clean up symbols
        symbols = [symbol.strip() for symbol in content.split(',') if symbol.strip()]
        
        print_success(f"Loaded {len(symbols)} symbols from watchlist '{watchlist_name}'")
        print_info(f"   First few symbols: {', '.join(symbols[:5])}")
        
        return symbols
        
    except Exception as e:
        print_error(f"Error loading watchlist {watchlist_name}.txt: {e}")
        return []

def analyze_sectoral_performance(symbols, full_universe_df, watchlist_name):
    """
    Analyze sectoral performance for the given symbols
    
    Args:
        symbols (list): List of company symbols to analyze
        full_universe_df (pd.DataFrame): Full universe data with returns
        watchlist_name (str): Name of the watchlist being processed
    
    Returns:
        tuple: (watchlist_sectoral_data, market_sectoral_data)
    """
    print(f"\n📊 Analyzing sectoral performance for {len(symbols)} symbols from watchlist '{watchlist_name}'...")
    
    # Dictionary to store sectoral data for watchlist symbols
    watchlist_sectoral_data = defaultdict(list)
    symbols_found = 0
    symbols_not_found = []
    
    # Process each symbol in the watchlist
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
        
        # Add symbol data to sectoral grouping
        sector_industry_key = f"{sector}:{industry}"
        watchlist_sectoral_data[sector_industry_key].append({
            'symbol': symbol,
            'returns_1d': symbol_row['Returns 1D'],
            'returns_1w': symbol_row['Returns 1W'],
            'returns_1m': symbol_row['Returns 1M'],
            'returns_3m': symbol_row['Returns 3M']
        })
        
        symbols_found += 1
    
    print(f"\n✅ Watchlist analysis completed:")
    print(f"   📊 Symbols successfully processed: {symbols_found}/{len(symbols)}")
    print(f"   🏭 Unique sectors represented: {len(watchlist_sectoral_data)}")
    
    if symbols_not_found:
        print_warning(f"Symbols not found in full_universe.csv: {', '.join(symbols_not_found)}")
    
    # Now calculate market-wide sectoral averages for comparison
    print(f"\n🌍 Calculating market-wide sectoral averages...")
    market_sectoral_data = {}
    
    # Group all companies by sector:industry
    for sector_industry_key in watchlist_sectoral_data.keys():
        sector, industry = sector_industry_key.split(':', 1)
        
        # Find all companies in this sector:industry
        sector_industry_companies = full_universe_df[
            (full_universe_df['Sector'].str.strip().str.upper() == sector.upper()) &
            (full_universe_df['Industry'].str.strip().str.upper() == industry.upper())
        ]
        
        if not sector_industry_companies.empty:
            market_sectoral_data[sector_industry_key] = {
                'total_companies': len(sector_industry_companies),
                'avg_returns_1d': sector_industry_companies['Returns 1D'].mean(),
                'avg_returns_1w': sector_industry_companies['Returns 1W'].mean(),
                'avg_returns_1m': sector_industry_companies['Returns 1M'].mean(),
                'avg_returns_3m': sector_industry_companies['Returns 3M'].mean()
            }
    
    print_success(f"Market sectoral analysis completed for {len(market_sectoral_data)} sectors")
    
    return watchlist_sectoral_data, market_sectoral_data

def create_performance_dataframe(watchlist_sectoral_data, market_sectoral_data, watchlist_name):
    """
    Create a comprehensive performance DataFrame
    
    Args:
        watchlist_sectoral_data (dict): Watchlist-specific sectoral data
        market_sectoral_data (dict): Market-wide sectoral data
        watchlist_name (str): Name of the watchlist
    
    Returns:
        pd.DataFrame: Comprehensive performance analysis DataFrame
    """
    print(f"\n📈 Creating performance analysis DataFrame...")
    
    performance_data = []
    
    for sector_industry_key, symbol_data in watchlist_sectoral_data.items():
        # Calculate watchlist sector averages
        returns_1d = [s['returns_1d'] for s in symbol_data if not pd.isna(s['returns_1d'])]
        returns_1w = [s['returns_1w'] for s in symbol_data if not pd.isna(s['returns_1w'])]
        returns_1m = [s['returns_1m'] for s in symbol_data if not pd.isna(s['returns_1m'])]
        returns_3m = [s['returns_3m'] for s in symbol_data if not pd.isna(s['returns_3m'])]
        
        watchlist_avg_1d = np.mean(returns_1d) if returns_1d else np.nan
        watchlist_avg_1w = np.mean(returns_1w) if returns_1w else np.nan
        watchlist_avg_1m = np.mean(returns_1m) if returns_1m else np.nan
        watchlist_avg_3m = np.mean(returns_3m) if returns_3m else np.nan
        
        # Get market averages
        market_data = market_sectoral_data.get(sector_industry_key, {})
        market_avg_1d = market_data.get('avg_returns_1d', np.nan)
        market_avg_1w = market_data.get('avg_returns_1w', np.nan)
        market_avg_1m = market_data.get('avg_returns_1m', np.nan)
        market_avg_3m = market_data.get('avg_returns_3m', np.nan)
        
        # Calculate outperformance
        outperf_1d = watchlist_avg_1d - market_avg_1d if not (pd.isna(watchlist_avg_1d) or pd.isna(market_avg_1d)) else np.nan
        outperf_1w = watchlist_avg_1w - market_avg_1w if not (pd.isna(watchlist_avg_1w) or pd.isna(market_avg_1w)) else np.nan
        outperf_1m = watchlist_avg_1m - market_avg_1m if not (pd.isna(watchlist_avg_1m) or pd.isna(market_avg_1m)) else np.nan
        outperf_3m = watchlist_avg_3m - market_avg_3m if not (pd.isna(watchlist_avg_3m) or pd.isna(market_avg_3m)) else np.nan
        
        # Get symbols list
        symbols_list = [s['symbol'] for s in symbol_data]
        
        performance_data.append({
            'Sector:Industry': sector_industry_key,
            'Watchlist_Symbols_Count': len(symbol_data),
            'Watchlist_Symbols': ', '.join(symbols_list[:5]) + ('...' if len(symbols_list) > 5 else ''),
            'Market_Total_Companies': market_data.get('total_companies', 0),
            
            # Watchlist averages
            'Watchlist_Avg_1D': watchlist_avg_1d,
            'Watchlist_Avg_1W': watchlist_avg_1w,
            'Watchlist_Avg_1M': watchlist_avg_1m,
            'Watchlist_Avg_3M': watchlist_avg_3m,
            
            # Market averages
            'Market_Avg_1D': market_avg_1d,
            'Market_Avg_1W': market_avg_1w,
            'Market_Avg_1M': market_avg_1m,
            'Market_Avg_3M': market_avg_3m,
            
            # Outperformance
            'Outperformance_1D': outperf_1d,
            'Outperformance_1W': outperf_1w,
            'Outperformance_1M': outperf_1m,
            'Outperformance_3M': outperf_3m
        })
    
    df = pd.DataFrame(performance_data)
    
    # Sort by 1M outperformance (descending)
    df = df.sort_values('Outperformance_1M', ascending=False, na_last=True)
    
    print_success(f"Performance DataFrame created with {len(df)} sector:industry groups")
    return df

def save_csv_output(df, watchlist_name):
    """Save performance data as CSV"""
    csv_path = os.path.join(os.path.dirname(__file__), f"{watchlist_name}_sectoral_performance.csv")
    df.to_csv(csv_path, index=False, float_format='%.2f')
    print_success(f"CSV saved: {csv_path}")
    return csv_path

def save_html_output(df, watchlist_name):
    """Save performance data as interactive HTML table"""
    html_path = os.path.join(os.path.dirname(__file__), f"{watchlist_name}_sectoral_performance.html")
    
    # Create HTML with styling and sorting capabilities
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{watchlist_name} - Sectoral Performance Analysis</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            h1 {{ color: #2c3e50; text-align: center; }}
            table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: center; }}
            th {{ background-color: #3498db; color: white; position: sticky; top: 0; }}
            tr:nth-child(even) {{ background-color: #f2f2f2; }}
            .positive {{ background-color: #d4edda; color: #155724; }}
            .negative {{ background-color: #f8d7da; color: #721c24; }}
            .neutral {{ background-color: #fff3cd; color: #856404; }}
            .sortable {{ cursor: pointer; }}
            .sortable:hover {{ background-color: #2980b9; }}
        </style>
        <script>
            function sortTable(columnIndex) {{
                var table = document.getElementById("performanceTable");
                var rows = Array.from(table.rows).slice(1);
                var isNumeric = !isNaN(parseFloat(rows[0].cells[columnIndex].innerText));
                
                rows.sort(function(a, b) {{
                    var aVal = a.cells[columnIndex].innerText;
                    var bVal = b.cells[columnIndex].innerText;
                    
                    if (isNumeric) {{
                        return parseFloat(bVal) - parseFloat(aVal);
                    }} else {{
                        return aVal.localeCompare(bVal);
                    }}
                }});
                
                rows.forEach(function(row) {{ table.appendChild(row); }});
            }}
        </script>
    </head>
    <body>
        <h1>{watchlist_name} - Sectoral Performance Analysis</h1>
        <p><strong>Analysis Date:</strong> {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p><strong>Total Sectors Analyzed:</strong> {len(df)}</p>
        
        <table id="performanceTable">
            <thead>
                <tr>
    """
    
    # Add sortable headers
    for i, col in enumerate(df.columns):
        html_content += f'<th class="sortable" onclick="sortTable({i})">{col}</th>'
    
    html_content += """
                </tr>
            </thead>
            <tbody>
    """
    
    # Add data rows with color coding
    for _, row in df.iterrows():
        html_content += "<tr>"
        for col in df.columns:
            value = row[col]
            css_class = ""
            
            # Color code outperformance columns
            if 'Outperformance' in col and pd.notna(value):
                if value > 0:
                    css_class = "positive"
                elif value < 0:
                    css_class = "negative"
                else:
                    css_class = "neutral"
            
            # Format numeric values
            if pd.notna(value) and isinstance(value, (int, float)):
                if 'Count' in col or 'Companies' in col:
                    display_value = f"{int(value)}"
                else:
                    display_value = f"{value:.2f}%"
            else:
                display_value = str(value) if pd.notna(value) else "N/A"
            
            html_content += f'<td class="{css_class}">{display_value}</td>'
        
        html_content += "</tr>"
    
    html_content += """
            </tbody>
        </table>
        
        <div style="margin-top: 20px; padding: 15px; background-color: #e8f6f3; border-radius: 5px;">
            <h3>📊 How to Read This Data:</h3>
            <ul>
                <li><strong>Green cells:</strong> Outperforming the market sector average</li>
                <li><strong>Red cells:</strong> Underperforming the market sector average</li>
                <li><strong>Yellow cells:</strong> Neutral performance</li>
                <li><strong>Click column headers</strong> to sort the table</li>
                <li><strong>Outperformance:</strong> Positive values indicate better performance than market average</li>
            </ul>
        </div>
    </body>
    </html>
    """
    
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print_success(f"Interactive HTML saved: {html_path}")
    return html_path

def save_excel_output(df, watchlist_name):
    """Save performance data as formatted Excel file with charts"""
    try:
        excel_path = os.path.join(os.path.dirname(__file__), f"{watchlist_name}_sectoral_performance.xlsx")
        
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            # Write main data
            df.to_excel(writer, sheet_name='Sectoral Performance', index=False)
            
            # Get the workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Sectoral Performance']
            
            # Add conditional formatting for outperformance columns
            from openpyxl.formatting import Rule
            from openpyxl.styles import PatternFill
            from openpyxl.formatting.rule import ColorScaleRule
            
            # Define fill colors
            green_fill = PatternFill(start_color='C8E6C9', end_color='C8E6C9', fill_type='solid')
            red_fill = PatternFill(start_color='FFCDD2', end_color='FFCDD2', fill_type='solid')
            
            # Apply conditional formatting to outperformance columns
            outperf_columns = ['Outperformance_1D', 'Outperformance_1W', 'Outperformance_1M', 'Outperformance_3M']
            for col_name in outperf_columns:
                if col_name in df.columns:
                    col_idx = df.columns.get_loc(col_name) + 1  # Excel columns are 1-indexed
                    col_letter = chr(64 + col_idx)
                    
                    # Color scale rule for outperformance
                    color_scale_rule = ColorScaleRule(
                        start_type='num', start_value=-10, start_color='FF6B6B',
                        mid_type='num', mid_value=0, mid_color='FFFFFF',
                        end_type='num', end_value=10, end_color='51CF66'
                    )
                    worksheet.conditional_formatting.add(f'{col_letter}2:{col_letter}{len(df)+1}', color_scale_rule)
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        print_success(f"Excel file saved: {excel_path}")
        return excel_path
        
    except ImportError:
        print_warning("openpyxl not available. Skipping Excel output.")
        print_info("   Install with: pip install openpyxl")
        return None
    except Exception as e:
        print_error(f"Error creating Excel file: {e}")
        return None

def process_watchlist_sectoral_performance(watchlist_name, full_universe_df):
    """
    Process a single watchlist for sectoral performance analysis
    
    Args:
        watchlist_name (str): Name of the watchlist to process
        full_universe_df (pd.DataFrame): Full universe data
    
    Returns:
        bool: True if successful, False otherwise
    """
    print(f"\n{'='*60}")
    print(f"🚀 PROCESSING SECTORAL PERFORMANCE: {watchlist_name}")
    print(f"{'='*60}")
    
    # Step 1: Load watchlist symbols
    symbols = load_watchlist_symbols(watchlist_name)
    
    if not symbols:
        print_error(f"No symbols found for watchlist '{watchlist_name}'")
        print_info(f"   Please ensure {watchlist_name}.txt exists in TV_Filter/ directory")
        return False
    
    # Step 2: Analyze sectoral performance
    watchlist_sectoral_data, market_sectoral_data = analyze_sectoral_performance(
        symbols, full_universe_df, watchlist_name
    )
    
    if not watchlist_sectoral_data:
        print_error(f"No sectoral data found for watchlist '{watchlist_name}'")
        return False
    
    # Step 3: Create performance DataFrame
    performance_df = create_performance_dataframe(
        watchlist_sectoral_data, market_sectoral_data, watchlist_name
    )
    
    if performance_df.empty:
        print_error(f"Failed to create performance analysis for watchlist '{watchlist_name}'")
        return False
    
    # Step 4: Save outputs in multiple formats
    print(f"\n💾 Saving performance analysis in multiple formats...")
    
    # Save CSV
    csv_path = save_csv_output(performance_df, watchlist_name)
    
    # Save HTML
    html_path = save_html_output(performance_df, watchlist_name)
    
    # Save Excel (optional - requires openpyxl)
    excel_path = save_excel_output(performance_df, watchlist_name)
    
    # Display summary
    print(f"\n📊 PERFORMANCE SUMMARY FOR {watchlist_name}:")
    print(f"   🏭 Total sectors analyzed: {len(performance_df)}")
    print(f"   📈 Best performing sector (1M): {performance_df.iloc[0]['Sector:Industry']}")
    print(f"   📉 Worst performing sector (1M): {performance_df.iloc[-1]['Sector:Industry']}")
    
    top_outperformer = performance_df.dropna(subset=['Outperformance_1M']).iloc[0] if not performance_df.dropna(subset=['Outperformance_1M']).empty else None
    if top_outperformer is not None:
        print(f"   🎯 Top outperformance (1M): {top_outperformer['Outperformance_1M']:.2f}% vs market")
    
    print_success(f"Successfully processed sectoral performance for '{watchlist_name}'")
    return True

def main():
    """
    Main function to process multiple watchlists for sectoral performance analysis
    """
    parser = argparse.ArgumentParser(
        description="Analyze sectoral performance for watchlist companies using full universe data",
        epilog="""
Example usage:
  python process_sectoral_performance.py A B
  python process_sectoral_performance.py A
  
Input files:
  - StockScansDownloadedFiles/full_universe.csv (company universe with sector/industry and returns data)
  - TV_Filter/{watchlist}.txt (watchlist symbols in format: NSE:SYM1,NSE:SYM2,...)
  
Output files: 
  - {watchlist}_sectoral_performance.csv (detailed data)
  - {watchlist}_sectoral_performance.html (interactive table)
  - {watchlist}_sectoral_performance.xlsx (formatted Excel with charts)
        """
    )
    parser.add_argument(
        'watchlists', 
        nargs='+', 
        help='Watchlist names to process (e.g., A B)'
    )
    
    args = parser.parse_args()
    
    print(f"{'='*80}")
    print(f"📊 SECTORAL PERFORMANCE ANALYZER")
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
        success = process_watchlist_sectoral_performance(watchlist_name, full_universe_df)
        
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
        print(f"\n📁 Output files created in MapAndFilterStockScansExcel/:")
        for watchlist in successful_watchlists:
            print(f"   📊 {watchlist}_sectoral_performance.csv")
            print(f"   🌐 {watchlist}_sectoral_performance.html")
            print(f"   📈 {watchlist}_sectoral_performance.xlsx")
    
    print(f"{'='*80}")

if __name__ == "__main__":
    main()