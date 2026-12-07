"""
Fyers token handling.

The access token is valid for one trading day, so the interactive login is
unavoidable - but it should happen once a day, not once a run. This module
caches the token and only prompts when the cached one has actually expired.

Credentials are read from (in order):
  1. env vars FYERS_CLIENT_ID / FYERS_SECRET_KEY / FYERS_REDIRECT_URI
  2. config/fyers_credentials.json
"""

import base64
import json
import os
import time
from pathlib import Path

from fyers_apiv3 import fyersModel

REPO_ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS_PATH = REPO_ROOT / "config" / "fyers_credentials.json"
TOKEN_PATH = REPO_ROOT / "config" / "cookies" / "fyers_token.json"

# Refresh a little before the real expiry so a long run cannot die halfway.
EXPIRY_MARGIN_SECONDS = 300


def _load_credentials():
    client_id = os.environ.get("FYERS_CLIENT_ID")
    secret_key = os.environ.get("FYERS_SECRET_KEY")
    redirect_uri = os.environ.get("FYERS_REDIRECT_URI", "https://127.0.0.1")

    if client_id and secret_key:
        return client_id, secret_key, redirect_uri

    if not CREDENTIALS_PATH.exists():
        raise SystemExit(
            f"No Fyers credentials found.\n"
            f"Create {CREDENTIALS_PATH} containing:\n"
            f'  {{"client_id": "XXXXXX-100", "secret_key": "YYYYYY", '
            f'"redirect_uri": "https://127.0.0.1"}}\n'
            f"or set FYERS_CLIENT_ID / FYERS_SECRET_KEY in the environment."
        )

    data = json.loads(CREDENTIALS_PATH.read_text(encoding="utf-8"))
    missing = [k for k in ("client_id", "secret_key") if not data.get(k)]
    if missing:
        raise SystemExit(f"{CREDENTIALS_PATH} is missing: {', '.join(missing)}")

    return (
        data["client_id"],
        data["secret_key"],
        data.get("redirect_uri", "https://127.0.0.1"),
    )


def _token_expiry(token):
    """Read `exp` out of the JWT payload. Not a validity check - we are reading
    our own token to decide whether to bother reusing it, not trusting it."""
    try:
        payload_b64 = token.split(".")[1]
        payload_b64 += "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
        return int(payload.get("exp", 0))
    except Exception:
        return 0


def _load_cached_token(client_id):
    if not TOKEN_PATH.exists():
        return None
    try:
        cached = json.loads(TOKEN_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None

    # A token minted for a different app is useless here.
    if cached.get("client_id") != client_id:
        return None

    token = cached.get("access_token", "")
    if _token_expiry(token) - EXPIRY_MARGIN_SECONDS <= time.time():
        return None
    return token


def _save_token(client_id, token):
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(
        json.dumps({"client_id": client_id, "access_token": token}, indent=2),
        encoding="utf-8",
    )


def _interactive_login(client_id, secret_key, redirect_uri):
    session = fyersModel.SessionModel(
        client_id=client_id,
        secret_key=secret_key,
        redirect_uri=redirect_uri,
        response_type="code",
        grant_type="authorization_code",
    )

    print("\nFyers token expired or missing. Log in to mint a new one.\n")
    print("1. Open this URL and log in:\n")
    print("   " + session.generate_authcode() + "\n")
    print("2. You will land on an error page - that is expected.")
    print("   Copy the auth_code value out of the address bar.\n")

    auth_code = input("auth_code: ").strip()
    if not auth_code:
        raise SystemExit("No auth code supplied.")

    session.set_token(auth_code)
    response = session.generate_token()

    if response.get("s") != "ok" or not response.get("access_token"):
        raise SystemExit(f"Token generation failed: {response}")

    return response["access_token"]


def get_client(force_login=False):
    """Return a ready FyersModel, reusing today's cached token where possible."""
    client_id, secret_key, redirect_uri = _load_credentials()

    token = None if force_login else _load_cached_token(client_id)
    if token:
        print(f"Using cached Fyers token for {client_id}.")
    else:
        token = _interactive_login(client_id, secret_key, redirect_uri)
        _save_token(client_id, token)
        print(f"Token cached to {TOKEN_PATH}")

    return fyersModel.FyersModel(
        client_id=client_id, is_async=False, token=token, log_path=""
    )
