
from app.services.google_drive import (
    authenticate_google_drive,
    is_google_drive_connected,
)


if __name__ == "__main__":
    print("Connecting AegisVault to Google Drive...")

    credentials = authenticate_google_drive()

    if credentials.valid and is_google_drive_connected():
        print("\nGoogle Drive connected successfully!")
        print("Refresh token securely stored in macOS Keychain.")
        print("No customer data uploaded.")
    else:
        print("\nGoogle authentication failed.")
