import sys
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
from pathlib import Path
from datetime import datetime, timedelta

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "config"))

from fyers_auth import get_client  # noqa: E402

# ==========================================
# 1. CREDENTIALS & SETUP
# ==========================================
# Credentials live in config/fyers_credentials.json (or the FYERS_* env vars).
# Reuses the cached token; prompts for login only when it has expired.
fyers = get_client()

# Initialize Google Sheets connection
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
credentials_path = Path(__file__).resolve().parent / 'credentials.json'
creds = ServiceAccountCredentials.from_json_keyfile_name(str(credentials_path), scope)
client = gspread.authorize(creds)

# Open the Google Sheet by its URL or name
sheet_url = "https://docs.google.com/spreadsheets/d/1OpgqYzLWFZbDPWDjyd9862vvH6JVbzY3nAvKC7q26Rk/edit#gid=0"
sheet = client.open_by_url(sheet_url).sheet1 # Assumes data is on the first tab

# ==========================================
# 2. HELPER FUNCTIONS
# ==========================================
def get_fyers_data(symbol, start_date_str, end_date_str):
    """
    Fetches 1-minute data for a given symbol and returns a DataFrame.
    Fyers requires dates in yyyy-mm-dd format.
    """
    payload = {
        "symbol": symbol,
        "resolution": "1",
        "date_format": "1",
        "range_from": start_date_str,
        "range_to": end_date_str,
        "cont_flag": "1"
    }
    
    response = fyers.history(data=payload)
    if response['s'] == 'ok':
        df = pd.DataFrame(response['candles'], columns=['epoch', 'open', 'high', 'low', 'close', 'volume'])
        df['datetime'] = pd.to_datetime(df['epoch'], unit='s').dt.tz_localize('UTC').dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
        return df
    else:
        print(f"Error fetching data for {symbol}:", response)
        return pd.DataFrame() # Return empty if failed

# ==========================================
# 3. MAIN LOGIC
# ==========================================
def process_journal():
    # Fetch all records from the sheet
    records = sheet.get_all_records()
    
    row_index = 2 # Starts at 2 because row 1 is the header
    
    for row in records:
        stock = row.get('Stock')
        entry_time_str = row.get('Entry Date Time')
        exit_time_str = row.get('Exit Date Time')
        entry_price = float(row.get('Entry Price'))
        
        if not stock or not entry_time_str or not exit_time_str:
            row_index += 1
            continue
            
        print(f"\nProcessing {stock}...")

        # # Parse the datetime format "DD-MM-YYYY HH:MM"
        # raw_entry_dt = datetime.strptime(entry_time_str, "%d-%m-%Y %H:%M")
        
        # # Add exactly 1 minute to the entry time
        # entry_dt = raw_entry_dt + timedelta(minutes=1)
        entry_dt = datetime.strptime(entry_time_str, "%d-%m-%Y %H:%M")
        exit_dt = datetime.strptime(exit_time_str, "%d-%m-%Y %H:%M")
        
        # Convert to YYYY-MM-DD for the Fyers API payload
        fyers_start = entry_dt.strftime("%Y-%m-%d")
        fyers_end = exit_dt.strftime("%Y-%m-%d")

        # --- TASK 1: STOCK MAE CALCULATION (USING LOWS) ---
        stock_symbol = f"NSE:{stock}-EQ"
        stock_df = get_fyers_data(stock_symbol, fyers_start, fyers_end)
        
        if not stock_df.empty:
            # Filter rows specifically between exact Entry and Exit minutes
            trade_duration_df = stock_df[(stock_df['datetime'] >= entry_dt) & (stock_df['datetime'] <= exit_dt)]
            
            if not trade_duration_df.empty:
                # Find the absolute minimum 'low' price during the trade
                min_price = trade_duration_df['low'].min()
                
                # Calculate MAE % Drawdown
                mae_percent = ((entry_price - min_price) / entry_price) * 100
                
                # Write back to Sheet (Assuming MAE is in Column F. Update the column letter if different)
                # sheet.update_acell(f'F{row_index}', round(mae_percent, 2))
                sheet.update_cell(row_index, 6, f"{round(mae_percent, 2)}%") # 6th column = F
                print(f"[{stock}] Lowest Price: {min_price} | MAE: {round(mae_percent, 2)}%")

        # --- TASK 2: INDEX P/L CALCULATION (USING CLOSE) ---
        index_symbol = "NSE:NIFTYSMLCAP250-INDEX"
        index_df = get_fyers_data(index_symbol, fyers_start, fyers_end)
        
        if not index_df.empty:
            # Find the exact close price at the Entry minute
            entry_row = index_df[index_df['datetime'] == entry_dt]
            # Find the exact close price at the Exit minute
            exit_row = index_df[index_df['datetime'] == exit_dt]
            
            if not entry_row.empty and not exit_row.empty:
                index_entry_price = entry_row.iloc[0]['close']
                index_exit_price = exit_row.iloc[0]['close']
                
                # Calculate Index P/L %
                index_pl = ((index_exit_price - index_entry_price) / index_entry_price) * 100
                
                # Write back to Sheet (Assuming SmallCap P/L is in Column G. Update column number if different)
                sheet.update_cell(row_index, 7, f"{round(index_pl, 2)}%") # 7th column = G
                print(f"[SmallCap 250] P/L: +{round(index_pl, 2)}%" if index_pl > 0 else f"[SmallCap 250] P/L: {round(index_pl, 2)}%")
            else:
                print(f"[Warning] Exact minute candle not found for index on {entry_dt} or {exit_dt}. Market might be closed.")

        row_index += 1

if __name__ == "__main__":
    process_journal()
    print("\nJournal successfully updated!")