
from pathlib import Path
import json

from io import BytesIO
from uuid import uuid4

ENCRYPTED_DOCUMENT_MAGIC = b"AEGISDOC1"
MIN_ENCRYPTED_DOCUMENT_SIZE = 9 + 12 + 16

from googleapiclient.http import(
    MediaIoBaseUpload,
    MediaIoBaseDownload,
)

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow

from app.core.secure_storage import (
    store_secret,
    retrieve_secret,
    delete_secret,
)


BASE_DIR = Path(__file__).resolve().parents[2]

CLIENT_SECRETS_FILE = (
    BASE_DIR / "secrets" / "google-oauth-client.json"
)

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

CREDENTIAL_SERVICE = "AegisVault"
CREDENTIAL_USERNAME = "google_drive_refresh_token"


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

    store_secret(
        CREDENTIAL_SERVICE,
        CREDENTIAL_USERNAME,
        credentials.refresh_token,
    )

    return credentials


def is_google_drive_connected():
    """Check whether a Google refresh token exists."""

    return retrieve_secret(
        CREDENTIAL_SERVICE,
        CREDENTIAL_USERNAME,
    ) is not None


def disconnect_google_drive():
    """Remove the stored Google Drive refresh token."""

    delete_secret(
        CREDENTIAL_SERVICE,
        CREDENTIAL_USERNAME,
    )


def get_google_drive_service():
    """Create an authenticated Google Drive API service."""

    refresh_token = retrieve_secret(
        CREDENTIAL_SERVICE,
        CREDENTIAL_USERNAME,
    )

    if not refresh_token:
        raise RuntimeError(
            "Google Drive is not connected. Please sign in first."
        )

    with open(CLIENT_SECRETS_FILE, "r", encoding="utf-8") as file:
        client_config = json.load(file)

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

    credentials.refresh(Request())

    return build(
        "drive",
        "v3",
        credentials=credentials,
        cache_discovery=False,
    )


def upload_encrypted_document(
    encrypted_data: bytes,
    service=None,
) -> str:
    """Upload an already-encrypted document to Google Drive.

    Only encrypted bytes and an opaque random filename are uploaded.
    No original filename, category, or document metadata is exposed.
    """

    if not isinstance(encrypted_data, bytes):
        raise ValueError("Encrypted document data must be bytes.")

    if(
        len(encrypted_data) < MIN_ENCRYPTED_DOCUMENT_SIZE
        or not encrypted_data.startswith(ENCRYPTED_DOCUMENT_MAGIC)
    ):
        raise ValueError("Document is not in the valid AegisVault encrypted format.")

    if service is None:
        service = get_google_drive_service()

    opaque_filename = f"{uuid4().hex}.aegis"

    media = MediaIoBaseUpload(
        BytesIO(encrypted_data),
        mimetype="application/octet-stream",
        resumable=True,
    )

    uploaded_file = (
        service.files()
        .create(
            body={
                "name": opaque_filename,
                "mimeType": "application/octet-stream",
            },
            media_body=media,
            fields="id",
        )
        .execute()
    )

    file_id = uploaded_file.get("id")

    if not file_id:
        raise RuntimeError(
            "Google Drive upload completed without returning a file ID."
        )

    return file_id


def download_encrypted_document(
    file_id: str,
    service=None,
) -> bytes:
    """Download encrypted document bytes from Google Drive."""

    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("A valid Google Drive file ID is required.")

    if service is None:
        service = get_google_drive_service()

    request = service.files().get_media(
        fileId=file_id,
    )

    output = BytesIO()

    downloader = MediaIoBaseDownload(
        output,
        request,
    )

    done = False

    while not done:
        _, done = downloader.next_chunk()

    return output.getvalue()
