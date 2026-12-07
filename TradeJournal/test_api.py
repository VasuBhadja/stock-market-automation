import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "config"))

from fyers_auth import get_client  # noqa: E402

# Reuses the cached token; prompts for login only when it has expired.
fyers = get_client()

def test_fetch():
    print("Fetching data for NSE:GUJALKALI-EQ...")
    payload = {
        "symbol": "NSE:GUJALKALI-EQ",
        "resolution": "1",
        "date_format": "1",
        "range_from": "2026-04-09",
        "range_to": "2026-04-21",
        "cont_flag": "1"
    }
    
    response = fyers.history(data=payload)
    
    if response['s'] == 'ok':
        df = pd.DataFrame(response['candles'], columns=['epoch', 'open', 'high', 'low', 'close', 'volume'])
        df['datetime'] = pd.to_datetime(df['epoch'], unit='s').dt.tz_localize('UTC').dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
        print("SUCCESS! Found", len(df), "1-minute candles.")
        print("First 3 rows:")
        print(df.head(3))
        print("\nLowest price in this period:", df['low'].min())
    else:
        print("API FAILED. Error details:")
        print(response)

if __name__ == "__main__":
    test_fetch()