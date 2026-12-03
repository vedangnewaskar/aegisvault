
from app.services.google_drive import get_google_drive_service


if __name__ == "__main__":
    print("Connecting to Google Drive API...")

    service = get_google_drive_service()

    response = service.files().list(
        pageSize=10,
        fields="files(id, name, mimeType)",
    ).execute()

    files = response.get("files", [])

    print("\nGoogle Drive API connection successful!")
    print(f"Accessible files found: {len(files)}")

    for file in files:
        print(f"- {file['name']} ({file['mimeType']})")

    print("\nRead-only test completed. No files modified.")
