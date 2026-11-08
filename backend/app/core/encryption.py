
import secrets

from argon2.low_level import (
    Type,
    hash_secret_raw,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes


# AES-256 uses a 32-byte key.
KEY_SIZE = 32

# Argon2id configuration.
ARGON2_TIME_COST = 3
ARGON2_MEMORY_COST = 65536
ARGON2_PARALLELISM = 4


def generate_master_key() -> bytes:
    """Generate a cryptographically secure 256-bit master key."""
    return secrets.token_bytes(KEY_SIZE)


def derive_password_key(password: str, salt: bytes) -> bytes:
    """Derive a secure encryption key from the user's password."""

    return hash_secret_raw(
        secret=password.encode("utf-8"),
        salt=salt,
        time_cost=ARGON2_TIME_COST,
        memory_cost=ARGON2_MEMORY_COST,
        parallelism=ARGON2_PARALLELISM,
        hash_len=KEY_SIZE,
        type=Type.ID,
    )


def wrap_master_key(master_key: bytes, password: str) -> dict:
    """Encrypt the master key using a password-derived key."""

    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(12)

    password_key = derive_password_key(password, salt)

    encrypted_master_key = AESGCM(password_key).encrypt(
        nonce,
        master_key,
        b"AegisVault-VMK-v1",
    )

    return {
        "salt": salt,
        "nonce": nonce,
        "encrypted_master_key": encrypted_master_key,
    }


def unwrap_master_key(
    wrapped_key: dict,
    password: str,
) -> bytes:
    """Decrypt the master key using the user's password."""

    password_key = derive_password_key(
        password,
        wrapped_key["salt"],
    )

    return AESGCM(password_key).decrypt(
        wrapped_key["nonce"],
        wrapped_key["encrypted_master_key"],
        b"AegisVault-VMK-v1",
    )


def derive_subkey(master_key: bytes, purpose: str) -> bytes:
    """Derive independent keys for different AegisVault components."""

    return HKDF(
        algorithm=hashes.SHA256(),
        length=KEY_SIZE,
        salt=None,
        info=f"AegisVault-v1-{purpose}".encode("utf-8"),
    ).derive(master_key)
