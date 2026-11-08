
from pathlib import Path
import json

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

import keyring
from google_auth_oauthlib.flow import InstalledAppFlow


BASE_DIR = Path(__file__).resolve().parents[2]

CLIENT_SECRETS_FILE = (
    BASE_DIR / "secrets" / "google-oauth-client.json"
)

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

KEYCHAIN_SERVICE = "AegisVault"
KEYCHAIN_USERNAME = "google_drive_refresh_token"


def authenticate_google_drive():
    """Sign in with Google and securely store the refresh token."""

    if not CLIENT_SECRETS_FILE.exists():
        raise FileNotFoundError(
            "Google OAuth configuration file was not found."
        )

    flow = InstalledAppFlow.from_client_secrets_file(
        str(CLIENT_SECRETS_FILE),
        SCOPES,
    )

    credentials = flow.run_local_server(
        host="127.0.0.1",
        port=0,
        access_type="offline",
        prompt="consent",
    )

    if not credentials.refresh_token:
        raise RuntimeError(
            "Google did not provide a refresh token. "
            "Please try signing in again."
        )

    # Store only the refresh token in macOS Keychain.
    keyring.set_password(
        KEYCHAIN_SERVICE,
        KEYCHAIN_USERNAME,
        credentials.refresh_token,
    )

    return credentials


def is_google_drive_connected():
    """Check whether a Google refresh token exists in Keychain."""

    return keyring.get_password(
        KEYCHAIN_SERVICE,
        KEYCHAIN_USERNAME,
    ) is not None


def get_google_drive_service():
    """Create an authenticated Google Drive API service."""

    refresh_token = keyring.get_password(
        KEYCHAIN_SERVICE,
        KEYCHAIN_USERNAME,
    )

    if not refresh_token:
        raise RuntimeError(
            "Google Drive is not connected. Please sign in first."
        )

    # Read OAuth client configuration.
    with open(CLIENT_SECRETS_FILE, "r", encoding="utf-8") as file:
        client_config = json.load(file)

    # Desktop OAuth clients use the 'installed' section.
    config = client_config.get("installed")

    if not config:
        raise RuntimeError(
            "Invalid OAuth configuration. "
            "Expected a Desktop application client."
        )

    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=config["token_uri"],
        client_id=config["client_id"],
        client_secret=config["client_secret"],
        scopes=SCOPES,
    )

    # Obtain a fresh access token using the stored refresh token.
    credentials.refresh(Request())

    return build(
        "drive",
        "v3",
        credentials=credentials,
        cache_discovery=False,
    )
