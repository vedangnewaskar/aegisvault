
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


NONCE_SIZE = 12
KEY_SIZE = 32
MAGIC = b"AEGISDOC1"


def encrypt_document(data: bytes, document_key: bytes) -> bytes:
    """Encrypt document bytes using AES-256-GCM."""

    if len(document_key) != KEY_SIZE:
        raise ValueError("Document key must be 32 bytes.")

    nonce = secrets.token_bytes(NONCE_SIZE)

    encrypted_data = AESGCM(document_key).encrypt(
        nonce,
        data,
        MAGIC,
    )

    return MAGIC + nonce + encrypted_data


def decrypt_document(
    encrypted_data: bytes,
    document_key: bytes,
) -> bytes:
    """Decrypt and authenticate an encrypted document."""

    if len(document_key) != KEY_SIZE:
        raise ValueError("Document key must be 32 bytes.")

    minimum_size = len(MAGIC) + NONCE_SIZE + 16

    if len(encrypted_data) < minimum_size:
        raise ValueError("Invalid encrypted document.")

    if not encrypted_data.startswith(MAGIC):
        raise ValueError("Invalid document format.")

    offset = len(MAGIC)

    nonce = encrypted_data[offset:offset + NONCE_SIZE]
    ciphertext = encrypted_data[offset + NONCE_SIZE:]

    return AESGCM(document_key).decrypt(
        nonce,
        ciphertext,
        MAGIC,
    )
