import base64
import secrets

from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


KEY_SIZE = 32
SALT_SIZE = 16
NONCE_SIZE = 12

ARGON2_TIME_COST = 3
ARGON2_MEMORY_COST = 65536
ARGON2_PARALLELISM = 4

RECOVERY_AAD = b"AegisVault-Recovery-v1"


def generate_recovery_key() -> str:
    """Generate a random 256-bit recovery key."""

    raw_key = secrets.token_bytes(KEY_SIZE)

    return base64.b32encode(raw_key).decode("ascii").rstrip("=")


def derive_recovery_encryption_key(
    recovery_key: str,
    salt: bytes,
) -> bytes:
    """Derive an encryption key from the recovery key."""

    try:
        raw_key = base64.b32decode(
            recovery_key + "=" * ((8 - len(recovery_key) % 8) % 8),
            casefold=False,
        )
    except Exception as exc:
        raise ValueError("Invalid recovery key format.") from exc

    if len(raw_key) != KEY_SIZE:
        raise ValueError("Invalid recovery key length.")

    return hash_secret_raw(
        secret=raw_key,
        salt=salt,
        time_cost=ARGON2_TIME_COST,
        memory_cost=ARGON2_MEMORY_COST,
        parallelism=ARGON2_PARALLELISM,
        hash_len=KEY_SIZE,
        type=Type.ID,
    )


def wrap_master_key_with_recovery_key(
    master_key: bytes,
    recovery_key: str,
) -> dict:
    """Protect the master key using the recovery key."""

    if len(master_key) != KEY_SIZE:
        raise ValueError("Master key must be 32 bytes.")

    salt = secrets.token_bytes(SALT_SIZE)
    nonce = secrets.token_bytes(NONCE_SIZE)

    encryption_key = derive_recovery_encryption_key(
        recovery_key,
        salt,
    )

    encrypted_master_key = AESGCM(encryption_key).encrypt(
        nonce,
        master_key,
        RECOVERY_AAD,
    )

    return {
        "salt": salt,
        "nonce": nonce,
        "encrypted_master_key": encrypted_master_key,
    }


def unwrap_master_key_with_recovery_key(
    wrapped_key: dict,
    recovery_key: str,
) -> bytes:
    """Recover the master key using the recovery key."""

    encryption_key = derive_recovery_encryption_key(
        recovery_key,
        wrapped_key["salt"],
    )

    return AESGCM(encryption_key).decrypt(
        wrapped_key["nonce"],
        wrapped_key["encrypted_master_key"],
        RECOVERY_AAD,
    )