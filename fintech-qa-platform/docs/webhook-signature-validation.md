# Generic HMAC-SHA256 Webhook Signature Validation

This module demonstrates a generic timestamped HMAC-SHA256 check for a raw webhook body. It is a reusable test helper, **not an implementation for Stripe, Adyen, a bank or any other provider**. Each provider can define its own signature header, canonical message, algorithm version, timestamp rules and secret-rotation process.

## What is checked

The demonstration signs this exact byte sequence:

```text
<unix_timestamp>.<raw_request_body_bytes>
```

The helper then:

1. Recomputes the HMAC-SHA256 digest using the configured secret.
2. Compares the digest with `hmac.compare_digest`.
3. Rejects timestamps outside a configurable tolerance window (five minutes by default).
4. Rejects malformed signatures and incorrect payloads.

**Verify the exact raw request body before parsing or re-serialising JSON.** Whitespace, key order or encoding changes alter the signed bytes.

## Example

The secret must be supplied by the calling application through its approved secret-management mechanism. Do not hard-code it, commit it, put it in a fixture, or write it to logs.

```python
import os
import time

from scripts.webhook_signature import verify_signature

raw_body = request_body_bytes
signature = signature_header_value
timestamp = int(timestamp_header_value)
secret = os.environ["FINTECH_WEBHOOK_SIGNING_SECRET"].encode("utf-8")

valid = verify_signature(
    payload=raw_body,
    signature=signature,
    secret=secret,
    timestamp=timestamp,
    now=int(time.time()),
    tolerance_seconds=300,
)

if not valid:
    raise ValueError("Webhook signature is invalid or outside the timestamp window.")
```

The example expects a bare 64-character hexadecimal SHA-256 digest. Adapt header parsing and the signed-message construction to the provider's official specification before using the helper with any real integration.

## Replay protection is separate

Timestamp tolerance limits how old or far in the future a signed request may be. It does **not** prevent the same valid request from being sent twice inside the allowed window. A real integration also needs a durable event-ID/idempotency mechanism and an explicit retention policy for processed event identifiers.

The helper does not implement secret rotation, multiple active signing keys, provider-specific signature versions, durable replay storage, event routing or downstream payment processing.

## Reproduce the tests

From the `fintech-qa-platform` directory:

```bash
pytest tests/test_webhook_signature.py -q
ruff check services tests e2e scripts
```

All test keys and payloads are synthetic. They are public test values and must never be reused as production credentials. Passing these tests validates this helper's behavior only; it is not evidence that a provider-specific webhook integration has been configured or verified.
