import requests
import csv
import urllib.parse
import shutil
import os

dashboard_url = "https://chartink.com/dashboard/357847"
api_url = "https://chartink.com/widget/process"

# Payload for Top Gainers scan
payload_top_gainers = {
    "query": """select latest Close - 1 day ago Close / 1 day ago Close * 100 as '% chg',
                 latest Close as 'ltp'
                 WHERE( {cash} ( latest close > 20 
                 and latest close - 1 day ago close / 1 day ago close * 100 >= 5.01 
                 and market cap >= 500 
                 and latest sma( latest volume * latest close , 50 ) >= 30000000 
                 and latest max( 252 , latest close ) - latest close < 20 ) ) 
                 GROUP BY symbol ORDER BY 1 desc""",
    "use_live": "1",
    "limit": "997",
    "size": "1",
    "widget_id": "3739297"
}

# Payload for Volume Scan
payload_volume_scan = {
    "query": """select latest Close - 1 day ago Close / 1 day ago Close * 100 as '% chg', 
                 latest Close as 'ltp' 
                 WHERE( {cash} ( latest volume > latest sma( latest volume , 50 ) * 3 
                 and latest close - 1 day ago close / 1 day ago close * 100 >= 5.01 
                 and market cap >= 500 
                 and latest sma( latest volume * latest close , 50 ) >= 30000000 
                 and latest close > 30 ) ) 
                 GROUP BY symbol ORDER BY 1 desc""",
    "use_live": "1",
    "limit": "997",
    "size": "1",
    "widget_id": "3762516"
}

# Payload for Stocks at 52 week high
payload_52_week_high = {
    "query": """select latest Close as 'close', 
                 latest Max( 252 , latest Close ) as 'yearhigh', 
                 Market Cap as 'Market Cap', 
                 Marketcapname as 'Market Cap Category', 
                 Industry as 'Industry', 
                 Sector as 'Sector', 
                 latest Close - 1 week ago Close / 1 week ago Close * 100 as 'Weekly Return', 
                 latest Volume / latest Sma( latest Volume , 252 ) as 'Current Vol Multiple of Yearly Avg' 
                 WHERE( {cash} ( latest max( 252 , latest close ) - latest close < 1 
                 and market cap > 500 
                 and latest sma( latest volume * latest close , 50 ) >= 30000000 ) ) 
                 GROUP BY symbol ORDER BY 8 desc""",
    "use_live": "1",
    "limit": "1000",
    "size": "1",
    "widget_id": "3737251"
}

def fetch_and_save_scan(session, headers, payload, filename, scan_name):
    """Fetch data for a scan and save to file"""
    resp = session.post(api_url, headers=headers, data=payload)
    
    print(f"{scan_name} - Status Code:", resp.status_code)
    
    if resp.status_code == 200:
        data = resp.json()
        if data.get("groups"):
            # Format symbols with NSE: prefix and join with commas
            formatted_symbols = ",".join([f"NSE:{symbol}" for symbol in data["groups"]])

            # Save to ChartinkScrapper directory
            chartink_file_path = f"ChartinkScrapper/{filename}"
            with open(chartink_file_path, "w", encoding="utf-8") as f:
                f.write(formatted_symbols)
            print(f"✅ {scan_name} data saved to {filename}")
            
            # Also copy to ImportToTV directory
            import_tv_dir = "ImportToTV"
            if not os.path.exists(import_tv_dir):
                print(f"{import_tv_dir} Directory does not exist")

            import_tv_file_path = f"{import_tv_dir}/{filename}"
            shutil.copy2(chartink_file_path, import_tv_file_path)
            print(f"✅ {scan_name} data copied to ImportToTV/{filename}")
            
            print(f"✅ {scan_name} symbols: {formatted_symbols}")
        else:
            print(f"⚠️ No data found in {scan_name} response")
    else:
        print(f"❌ {scan_name} failed with status code: {resp.status_code}")

# Step 1: Start session and visit dashboard
session = requests.Session()
session.get(dashboard_url)

# Step 2: Extract and decode CSRF token
raw_token = session.cookies.get("XSRF-TOKEN")
xsrf_token = urllib.parse.unquote(raw_token)   # decode %3D into '='

# Step 3: Prepare headers
headers = {
    "origin": "https://chartink.com",
    "referer": dashboard_url,
    "user-agent": "Mozilla/5.0",
    "x-requested-with": "XMLHttpRequest",
    "x-xsrf-token": xsrf_token
}

# Step 4: Fetch all three scans
fetch_and_save_scan(session, headers, payload_top_gainers, "Chartink_Top gainers %.txt", "Top Gainers")
fetch_and_save_scan(session, headers, payload_volume_scan, "Chartink_Volume Scan.txt", "Volume Scan")
fetch_and_save_scan(session, headers, payload_52_week_high, "Chartink_Stocks at 52 week high.txt", "Stocks at 52 week high")
