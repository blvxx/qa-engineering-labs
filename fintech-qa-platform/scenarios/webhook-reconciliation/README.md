# Webhook → Sync → Reconciliation: service demo

This is a deterministic, local-only demonstration of the type of integration QA evidence delivered in a fixed-scope pilot.

## Scenario

The fixture in [scenario.json](scenario.json) contains six webhook deliveries and five unique events:

1. Payment `pay_demo_1001` is delivered twice with the same event ID and payload. The second delivery must be suppressed; it must not trigger another sync.
2. Payment `pay_demo_1002` hits a simulated Ledger HTTP 503. The next attempt succeeds with HTTP 201.
3. Payment `pay_demo_1001` advances from `authorized` at sequence 1 to `captured` at sequence 3. A delayed `authorized` event at sequence 2 arrives afterwards; it must be ignored and must not trigger downstream sync or roll back the final state.
4. Payment `pay_demo_1002` hits a simulated Ledger HTTP 503. The next attempt succeeds with HTTP 201.
5. Payment `pay_demo_1003` receives a successful sync response, but the provider settlement says 6,900 RUB minor units while the ledger contains 6,800. The reconciliation step must raise a finding for the 100-minor-unit difference.

The simulator applies a synthetic linear payment-state order: `created → authorized → captured → settled`. Each payment event has a monotonic `event_sequence`; duplicate event IDs are fingerprinted including state and sequence, stale sequence numbers are ignored before sync, and a newer sequence attempting to move backwards is rejected. This model is for a simple happy-path lifecycle only; provider-specific branches, cancellations and refunds are not modelled.

The simulator also applies an explicit generic retry policy: it retries HTTP `408`, `425`, `429`, `500`, `502`, `503` and `504`, stops on other non-2xx responses, and makes at most three attempts. The policy demonstrates decision boundaries only; it does not simulate real delays, `Retry-After`, network exceptions or provider-specific rules.

## Run locally

From the `fintech-qa-platform` directory:

```bash
python scripts/webhook_reconciliation_demo.py
pytest tests/test_webhook_reconciliation_demo.py -q
```

The runner writes two files to `reports/webhook-reconciliation-demo/`:

- `webhook-reconciliation-report.md` — human-readable client-style summary.
- `webhook-reconciliation-report.json` — structured evidence for further processing.

The runner uses only Python's standard library. It does not start Docker, contact a payment provider, use external credentials or write to the FinTech demo database.

## Expected demonstration result

| Check | Expected result |
|---|---:|
| Webhook deliveries | 6 |
| Unique events | 5 |
| Duplicate deliveries suppressed | 1 |
| Payment state events applied | 4 |
| Out-of-order stale state events ignored | 1 |
| Payments with a final state | 3 |
| Transient sync errors | 1 |
| Recovery after retry | 1 |
| Reconciliation records | 3 |
| Reconciliation mismatches | 1 |
| Provider settlement total | 27,800 minor units (278.00 RUB) |
| Ledger total | 27,700 minor units (277.00 RUB) |
| Unreconciled difference | 100 minor units (1.00 RUB) |

The report status is `ATTENTION_REQUIRED` because one payment does not reconcile. That is an intentional finding in this test fixture, not an observed defect in a client or production system.

## What this proves — and what it does not

It proves that the demo workflow can:
- recognise an identical replay and avoid processing it twice;
- ignore an older payment-state event that arrives after a newer sequence, without triggering another sync;
- reject a newer event sequence that would move the configured payment state backwards;
- represent a transient downstream failure and successful retry;
- stop retries after a non-retryable response and enforce a maximum attempt count;
- compare source settlement data with ledger records;
- produce structured and human-readable evidence.

It does **not** prove an integration with Stripe, Adyen, a bank, a real webhook endpoint or a client's production system. The payment-state order and sequence handling are synthetic examples, not a universal payment-provider state machine. The retry classification is an illustrative default, not a promise of provider behavior or a substitute for provider-specific backoff rules. A paid pilot must use an agreed sandbox/test environment and client-approved test data.
