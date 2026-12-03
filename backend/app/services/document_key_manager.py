
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.key_manager import KeyManager


KEY_SIZE = 32
NONCE_SIZE = 12

DOCUMENT_KEY_PURPOSE = "document-key-wrapping"
DOCUMENT_KEY_MAGIC = b"AEGISKEY1"


class DocumentKeyManager:
    """Generate and securely wrap independent document encryption keys."""

    def __init__(self, key_manager: KeyManager):
        self.key_manager = key_manager

    def generate_document_key(self) -> bytes:
        """Generate a random AES-256 key for one document."""

        if not self.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        return secrets.token_bytes(KEY_SIZE)

    def wrap_document_key(self, document_key: bytes) -> bytes:
        """Encrypt a document key using a vault-derived wrapping key."""

        if not isinstance(document_key, bytes) or len(document_key) != KEY_SIZE:
            raise ValueError("Document key must be exactly 32 bytes.")

        wrapping_key = self.key_manager.derive_subkey(
            DOCUMENT_KEY_PURPOSE
        )

        nonce = secrets.token_bytes(NONCE_SIZE)

        encrypted_key = AESGCM(wrapping_key).encrypt(
            nonce,
            document_key,
            DOCUMENT_KEY_MAGIC,
        )

        return DOCUMENT_KEY_MAGIC + nonce + encrypted_key

    def unwrap_document_key(self, wrapped_key: bytes) -> bytes:
        """Authenticate and decrypt a wrapped document key."""

        if not self.key_manager.is_unlocked:
            raise RuntimeError("Vault is locked.")

        minimum_size = len(DOCUMENT_KEY_MAGIC) + NONCE_SIZE + 16

        if not isinstance(wrapped_key, bytes) or len(wrapped_key) < minimum_size:
            raise ValueError("Invalid wrapped document key.")

        if not wrapped_key.startswith(DOCUMENT_KEY_MAGIC):
            raise ValueError("Invalid wrapped document key format.")

        wrapping_key = self.key_manager.derive_subkey(
            DOCUMENT_KEY_PURPOSE
        )

        offset = len(DOCUMENT_KEY_MAGIC)

        nonce = wrapped_key[offset:offset + NONCE_SIZE]
        ciphertext = wrapped_key[offset + NONCE_SIZE:]

        document_key = AESGCM(wrapping_key).decrypt(
            nonce,
            ciphertext,
            DOCUMENT_KEY_MAGIC,
        )

        if len(document_key) != KEY_SIZE:
            raise ValueError("Invalid document encryption key.")

        return document_key
