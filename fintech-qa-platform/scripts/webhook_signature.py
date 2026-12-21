"""Generic HMAC-SHA256 webhook signature verification helpers.

This module demonstrates timestamped raw-body signing. It is not a provider-specific
adapter; callers must follow their provider's exact header and canonicalisation rules.
"""

from __future__ import annotations

import hashlib
import hmac
import time


DEFAULT_TOLERANCE_SECONDS = 300
_SHA256_HEX_LENGTH = hashlib.sha256().digest_size * 2


def _validate_payload_and_secret(payload: bytes, secret: bytes) -> None:
    if not isinstance(payload, bytes):
        raise TypeError("payload must be raw bytes.")
    if not isinstance(secret, bytes):
        raise TypeError("secret must be bytes.")
    if not secret:
        raise ValueError("secret must not be empty.")


def _validate_timestamp(value: int, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer.")


def _signed_message(payload: bytes, timestamp: int) -> bytes:
    return str(timestamp).encode("ascii") + b"." + payload


def create_signature(payload: bytes, secret: bytes, timestamp: int) -> str:
    """Create a lowercase hexadecimal HMAC-SHA256 signature for synthetic fixtures."""
    _validate_payload_and_secret(payload, secret)
    _validate_timestamp(timestamp, "timestamp")
    digest = hmac.new(secret, _signed_message(payload, timestamp), hashlib.sha256).hexdigest()
    return digest


def verify_signature(
    payload: bytes,
    signature: str,
    secret: bytes,
    timestamp: int,
    *,
    now: int | None = None,
    tolerance_seconds: int = DEFAULT_TOLERANCE_SECONDS,
) -> bool:
    """Verify a timestamped raw-body signature and enforce an absolute time window.

    Invalid input contracts raise TypeError/ValueError. A missing, malformed, expired,
    future-dated or incorrect signature returns False. The timestamp window is not a
    replay store: applications must separately deduplicate event IDs.
    """
    _validate_payload_and_secret(payload, secret)
    _validate_timestamp(timestamp, "timestamp")

    if now is None:
        now = int(time.time())
    _validate_timestamp(now, "now")

    if (
        isinstance(tolerance_seconds, bool)
        or not isinstance(tolerance_seconds, int)
        or tolerance_seconds < 0
    ):
        raise ValueError("tolerance_seconds must be a non-negative integer.")

    if abs(now - timestamp) > tolerance_seconds:
        return False

    if not isinstance(signature, str) or len(signature) != _SHA256_HEX_LENGTH:
        return False
    try:
        supplied_digest = bytes.fromhex(signature)
    except ValueError:
        return False
    if len(supplied_digest) != hashlib.sha256().digest_size:
        return False

    expected_digest = hmac.new(
        secret,
        _signed_message(payload, timestamp),
        hashlib.sha256,
    ).digest()
    return hmac.compare_digest(expected_digest, supplied_digest)
