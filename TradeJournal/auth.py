"""
Mint a fresh Fyers access token and cache it.

Credentials live in config/fyers_credentials.json (or the FYERS_* env vars),
not in this file. The token is cached to config/cookies/fyers_token.json, so
other scripts pick it up automatically and you only log in once a day.

    python TradeJournal/auth.py
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "config"))

from fyers_auth import TOKEN_PATH, get_client  # noqa: E402

if __name__ == "__main__":
    # force_login skips the cache, which is the point of running this directly.
    get_client(force_login=True)
    print(f"\nToken cached to {TOKEN_PATH}")
    print("Other scripts will reuse it until it expires.")
