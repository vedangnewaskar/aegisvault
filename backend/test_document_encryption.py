from cryptography.exceptions import InvalidTag

from app.core.encryption import (
    generate_master_key,
    derive_subkey,
)
from app.services.document_encryption import (
    encrypt_document,
    decrypt_document,
)


def test_document_encryption():
    # Generate a master key and derive the document key.
    master_key = generate_master_key()
    document_key = derive_subkey(master_key, "documents")

    # Use synthetic test content only.
    original_data = b"This is a synthetic AegisVault test document."

    # Encrypt the document.
    encrypted_data = encrypt_document(
        original_data,
        document_key,
    )

    assert encrypted_data != original_data
    assert original_data not in encrypted_data
    print("PASS: Document encrypted successfully")

    # Decrypt and verify the original content.
    decrypted_data = decrypt_document(
        encrypted_data,
        document_key,
    )

    assert decrypted_data == original_data
    print("PASS: Document decrypted successfully")

    # Verify that tampering is detected.
    tampered_data = bytearray(encrypted_data)
    tampered_data[-1] ^= 1

    try:
        decrypt_document(bytes(tampered_data), document_key)
        raise AssertionError("Tampered document was accepted.")
    except InvalidTag:
        print("PASS: Tampered document rejected")

    # Verify that a different key cannot decrypt the document.
    wrong_key = derive_subkey(
        generate_master_key(),
        "documents",
    )

    try:
        decrypt_document(encrypted_data, wrong_key)
        raise AssertionError("Incorrect key was accepted.")
    except InvalidTag:
        print("PASS: Incorrect encryption key rejected")


if __name__ == "__main__":
    test_document_encryption()
    print("\nAll document encryption tests passed!")