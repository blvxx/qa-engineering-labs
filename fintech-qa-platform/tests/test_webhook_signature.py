import pytest

from scripts.webhook_signature import create_signature, verify_signature


NOW = 1_800_000_000
SECRET = b"synthetic-webhook-test-secret"
PAYLOAD = b'{"event_id":"evt_demo_1","status":"captured"}'


@pytest.mark.parametrize("timestamp_offset", [0, -300, 300])
def test_verify_accepts_valid_signature_inside_inclusive_time_window(timestamp_offset):
    timestamp = NOW + timestamp_offset
    signature = create_signature(PAYLOAD, SECRET, timestamp)

    assert verify_signature(
        PAYLOAD,
        signature,
        SECRET,
        timestamp,
        now=NOW,
    )


def test_verify_rejects_modified_raw_payload():
    signature = create_signature(PAYLOAD, SECRET, NOW)

    assert not verify_signature(
        b'{"event_id":"evt_demo_1","status":"refunded"}',
        signature,
        SECRET,
        NOW,
        now=NOW,
    )


def test_verify_rejects_signature_from_another_secret():
    signature = create_signature(PAYLOAD, SECRET, NOW)

    assert not verify_signature(
        PAYLOAD,
        signature,
        b"different-synthetic-secret",
        NOW,
        now=NOW,
    )


@pytest.mark.parametrize(
    "signature",
    [
        "",
        "not-a-signature",
        "0" * 63,
        "sha256=" + ("0" * 64),
    ],
)
def test_verify_rejects_malformed_signature(signature):
    assert not verify_signature(PAYLOAD, signature, SECRET, NOW, now=NOW)


@pytest.mark.parametrize("timestamp_offset", [-301, 301])
def test_verify_rejects_timestamp_outside_tolerance(timestamp_offset):
    timestamp = NOW + timestamp_offset
    signature = create_signature(PAYLOAD, SECRET, timestamp)

    assert not verify_signature(
        PAYLOAD,
        signature,
        SECRET,
        timestamp,
        now=NOW,
        tolerance_seconds=300,
    )


@pytest.mark.parametrize(
    ("payload", "secret", "timestamp", "now", "tolerance", "error"),
    [
        ("not-bytes", SECRET, NOW, NOW, 300, TypeError),
        (PAYLOAD, "", NOW, NOW, 300, TypeError),
        (PAYLOAD, b"", NOW, NOW, 300, ValueError),
        (PAYLOAD, SECRET, True, NOW, 300, ValueError),
        (PAYLOAD, SECRET, NOW, True, 300, ValueError),
        (PAYLOAD, SECRET, NOW, NOW, -1, ValueError),
    ],
)
def test_verify_rejects_invalid_input_contract(
    payload,
    secret,
    timestamp,
    now,
    tolerance,
    error,
):
    with pytest.raises(error):
        verify_signature(
            payload,
            "0" * 64,
            secret,
            timestamp,
            now=now,
            tolerance_seconds=tolerance,
        )
