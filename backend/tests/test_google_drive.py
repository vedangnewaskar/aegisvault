
from unittest.mock import MagicMock

import pytest

from app.services import google_drive


VALID_ENCRYPTED_DATA = (
    b"AEGISDOC1"
    + b"\x00" * 12
    + b"\x00" * 16
)


def test_upload_encrypted_document():
    service = MagicMock()
    service.files.return_value.create.return_value.execute.return_value = {
        "id": "drive-file-123"
    }

    file_id = google_drive.upload_encrypted_document(
        VALID_ENCRYPTED_DATA,
        service=service,
    )

    assert file_id == "drive-file-123"

    body = service.files.return_value.create.call_args.kwargs["body"]
    assert body["name"].endswith(".aegis")
    assert body["name"] != "original-document.pdf"
    assert body["mimeType"] == "application/octet-stream"


def test_upload_rejects_non_bytes():
    with pytest.raises(ValueError, match="must be bytes"):
        google_drive.upload_encrypted_document("plaintext")


def test_upload_rejects_plaintext():
    service = MagicMock()

    with pytest.raises(ValueError, match="valid AegisVault encrypted format"):
        google_drive.upload_encrypted_document(
            b"This is plaintext.",
            service=service,
        )

    service.files.return_value.create.assert_not_called()


def test_upload_rejects_truncated_encrypted_data():
    service = MagicMock()

    with pytest.raises(ValueError, match="valid AegisVault encrypted format"):
        google_drive.upload_encrypted_document(
            b"AEGISDOC1" + b"\x00" * 10,
            service=service,
        )

    service.files.return_value.create.assert_not_called()


def test_upload_rejects_missing_file_id():
    service = MagicMock()
    service.files.return_value.create.return_value.execute.return_value = {}

    with pytest.raises(RuntimeError, match="without returning a file ID"):
        google_drive.upload_encrypted_document(
            VALID_ENCRYPTED_DATA,
            service=service,
        )


def test_upload_propagates_api_failure():
    service = MagicMock()
    service.files.return_value.create.return_value.execute.side_effect = (
        RuntimeError("Google Drive API failure")
    )

    with pytest.raises(RuntimeError, match="Google Drive API failure"):
        google_drive.upload_encrypted_document(
            VALID_ENCRYPTED_DATA,
            service=service,
        )


def test_download_encrypted_document(monkeypatch):
    service = MagicMock()
    service.files.return_value.get_media.return_value = "mock-request"

    class FakeDownloader:
        def __init__(self, output, request):
            assert request == "mock-request"
            self.output = output
            self.finished = False

        def next_chunk(self):
            if not self.finished:
                self.output.write(VALID_ENCRYPTED_DATA)
                self.finished = True

            return None, self.finished

    monkeypatch.setattr(
        google_drive,
        "MediaIoBaseDownload",
        FakeDownloader,
    )

    result = google_drive.download_encrypted_document(
        "drive-file-123",
        service=service,
    )

    assert result == VALID_ENCRYPTED_DATA
    service.files.return_value.get_media.assert_called_once_with(
        fileId="drive-file-123"
    )


def test_download_rejects_empty_file_id():
    with pytest.raises(ValueError, match="valid Google Drive file ID"):
        google_drive.download_encrypted_document("")


def test_download_rejects_whitespace_file_id():
    with pytest.raises(ValueError, match="valid Google Drive file ID"):
        google_drive.download_encrypted_document("   ")


def test_download_propagates_api_failure(monkeypatch):
    service = MagicMock()
    service.files.return_value.get_media.return_value = "mock-request"

    class FailingDownloader:
        def __init__(self, output, request):
            pass

        def next_chunk(self):
            raise RuntimeError("Download failed")

    monkeypatch.setattr(
        google_drive,
        "MediaIoBaseDownload",
        FailingDownloader,
    )

    with pytest.raises(RuntimeError, match="Download failed"):
        google_drive.download_encrypted_document(
            "drive-file-123",
            service=service,
        )
