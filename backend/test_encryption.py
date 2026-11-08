
from cryptography.exceptions import InvalidTag

from app.core.encryption import (
    generate_master_key,
    wrap_master_key,
    unwrap_master_key,
    derive_subkey,
)


def test_master_key_encryption():
    password = "AegisVault-Test-Password-2026!"

    # Generate a random master key.
    original_key = generate_master_key()

    # Encrypt the master key using the password.
    wrapped_key = wrap_master_key(original_key, password)

    # Recover it using the correct password.
    recovered_key = unwrap_master_key(
        wrapped_key,
        password,
    )

    assert original_key == recovered_key
    print("PASS: Master key encryption and recovery")

    # Verify that an incorrect password is rejected.
    try:
        unwrap_master_key(wrapped_key, "Wrong-Password")
        raise AssertionError("Incorrect password was accepted.")
    except InvalidTag:
        print("PASS: Incorrect password rejected")

    # Verify that database and document keys are different.
    database_key = derive_subkey(original_key, "database")
    document_key = derive_subkey(original_key, "documents")

    assert len(database_key) == 32
    assert len(document_key) == 32
    assert database_key != document_key

    print("PASS: Independent encryption keys generated")


if __name__ == "__main__":
    test_master_key_encryption()
    print("\nAll encryption tests passed!")
