import gspread
from oauth2client.service_account import ServiceAccountCredentials
from pathlib import Path


# Initialize Google Sheets connection
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
credentials_path = Path(__file__).resolve().parent / 'credentials.json'
creds = ServiceAccountCredentials.from_json_keyfile_name(str(credentials_path), scope)
client = gspread.authorize(creds)

sheet_url = "https://docs.google.com/spreadsheets/d/1OpgqYzLWFZbDPWDjyd9862vvH6JVbzY3nAvKC7q26Rk/edit#gid=0"
sheet = client.open_by_url(sheet_url).sheet1

def test_sheet():
    print("1. Fetching all headers from the sheet...")
    headers = sheet.row_values(1)
    print("Found headers:", headers)
    
    print("\n2. Fetching the first row of data...")
    records = sheet.get_all_records()
    if len(records) > 0:
        first_row = records[0]
        print("First row data:", first_row)
        
        # Test writing to the sheet
        print("\n3. Attempting to write 'TEST' to row 2, column 6 (MAE column)...")
        try:
            sheet.update_cell(2, 6, "TEST")
            print("SUCCESS! Check your Google Sheet right now. Row 2, Column F should say 'TEST'.")
        except Exception as e:
            print("FAILED TO WRITE. Error:", e)
    else:
        print("Sheet looks empty (no data below headers).")

if __name__ == "__main__":
    test_sheet()