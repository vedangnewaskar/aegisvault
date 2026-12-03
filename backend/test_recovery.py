
import base64
import re

import pytest
from cryptography.exceptions import InvalidTag

from app.core.encryption import generate_master_key
from app.core.recovery import (
    generate_recovery_key,
    wrap_master_key_with_recovery_key,
    unwrap_master_key_with_recovery_key,
    derive_recovery_encryption_key,
)


def test_recovery_key_generation():
    recovery_key = generate_recovery_key()

    # 32 bytes encoded as unpadded Base32 should be 52 characters.
    assert len(recovery_key) == 52
    assert re.fullmatch(r"[A-Z2-7]{52}", recovery_key)

    decoded = base64.b32decode(recovery_key + "====")
    assert len(decoded) == 32


def test_master_key_recovery_round_trip():
    master_key = generate_master_key()
    recovery_key = generate_recovery_key()

    wrapped = wrap_master_key_with_recovery_key(
        master_key,
        recovery_key,
    )

    recovered_key = unwrap_master_key_with_recovery_key(
        wrapped,
        recovery_key,
    )

    assert recovered_key == master_key


def test_wrong_recovery_key_is_rejected():
    master_key = generate_master_key()

    recovery_key = generate_recovery_key()
    wrong_recovery_key = generate_recovery_key()

    wrapped = wrap_master_key_with_recovery_key(
        master_key,
        recovery_key,
    )

    with pytest.raises(InvalidTag):
        unwrap_master_key_with_recovery_key(
            wrapped,
            wrong_recovery_key,
        )


def test_tampered_blob_is_rejected():
    master_key = generate_master_key()
    recovery_key = generate_recovery_key()

    wrapped = wrap_master_key_with_recovery_key(
        master_key,
        recovery_key,
    )

    tampered = dict(wrapped)
    ciphertext = bytearray(tampered["encrypted_master_key"])

    # Modify one ciphertext byte.
    ciphertext[0] ^= 1

    tampered["encrypted_master_key"] = bytes(ciphertext)

    with pytest.raises(InvalidTag):
        unwrap_master_key_with_recovery_key(
            tampered,
            recovery_key,
        )


def test_invalid_recovery_key_format_is_rejected():
    master_key = generate_master_key()

    invalid_keys = [
        "INVALID!",
        "123",
        "",
    ]

    for invalid_key in invalid_keys:
        with pytest.raises(ValueError):
            wrap_master_key_with_recovery_key(
                master_key,
                invalid_key,
            )
