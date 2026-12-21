# FinTech QA Platform — Automated Scenario Catalogue

**Catalogue version:** 0.5  
**Last reviewed:** 2026-12-21  
**Scope:** fictional payment platform and local-only integration demonstration. All test identities, transactions and payloads are synthetic.  
**Source of truth:** executable tests and the CI workflow linked in each row.

This catalogue maps the current automated suite to business and operational risks. It is a coverage map, not a claim that every payment-provider behavior or every production failure mode is supported.

## Status and evidence rules

- **Automated — pytest:** scenario is represented by a named test in `tests/`.
- **Automated — browser E2E:** scenario is represented by a named Playwright test in `e2e/`.
- **Automated — CI smoke:** scenario is executed by a named workflow step in `.github/workflows/fintech-qa-platform.yml`.
- A green workflow proves only that the mapped synthetic scenario passed in that CI run. It does not certify another system or a client integration.
- For a new client integration, replace the synthetic preconditions and expected results only after documenting the provider contract, business rules, permissions and approved test environment.

## 1. Payment API

| ID | Risk / scenario | Preconditions and action | Expected result | Automated evidence |
|---|---|---|---|---|
| PAY-001 | Successful payment | Payment API is available; submit a valid payment with a new idempotency key. | HTTP 201; payment is posted; a ledger transfer reference is returned; Ledger is called once. | `tests/test_payment_api.py::test_payment_calls_ledger_and_returns_posted` |
| PAY-002 | Identical request replay | Submit the same body twice with the same idempotency key. | Second response is marked duplicate; no second Ledger call is made. | `tests/test_payment_api.py::test_payment_idempotency_does_not_repeat_ledger_call` |
| PAY-003 | Idempotency-key payload conflict | Reuse an existing key with a changed amount. | HTTP 409; no second Ledger transfer is requested. | `tests/test_payment_api.py::test_payment_rejects_idempotency_key_payload_conflict` |
| PAY-004 | Ledger dependency failure | Ledger fake returns HTTP 503. | Payment API returns HTTP 502 and does not report the payment as posted. | `tests/test_payment_api.py::test_payment_marks_failed_when_ledger_returns_error` |
| PAY-005 | Retry after temporary failure | First Ledger attempt returns 503; retry the same payment after Ledger recovers. | Retry completes; the response is posted and reflects the idempotent Ledger result. | `tests/test_payment_api.py::test_failed_payment_can_be_retried_safely` |
| PAY-006 | Invalid amount | Submit zero minor units. | HTTP 422; Ledger is not called. | `tests/test_payment_api.py::test_payment_rejects_invalid_amount_before_ledger_call` |
| PAY-007 | Ambiguous acknowledgement after commit | Ledger commits the transfer, but the first acknowledgement is simulated as lost; retry with the exact same key and payload. | One transfer and two balanced entries exist; Payment is posted once and references the committed transfer. | `tests/test_payment_api.py::test_payment_recovers_from_ambiguous_ledger_ack_without_duplicate_transfer` |

## 2. Ledger invariants

| ID | Risk / scenario | Preconditions and action | Expected result | Automated evidence |
|---|---|---|---|---|
| LED-001 | Balanced transfer | Create a valid transfer between two synthetic accounts. | Exactly one debit and one credit entry are created; their sum is zero. | `tests/test_ledger_api.py::test_transfer_creates_balanced_ledger_entries` |
| LED-002 | Duplicate transfer replay | Repeat a transfer with the same key and payload. | Duplicate response; account balance is unchanged by the replay. | `tests/test_ledger_api.py::test_transfer_is_idempotent_and_conflicting_reuse_is_rejected` |
| LED-003 | Conflicting transfer replay | Reuse the transfer key with a changed amount. | HTTP 409; no second posting is created. | `tests/test_ledger_api.py::test_transfer_is_idempotent_and_conflicting_reuse_is_rejected` |
| LED-004 | Same source and destination | Submit a transfer where both account IDs are identical. | HTTP 422; transfer is rejected. | `tests/test_ledger_api.py::test_transfer_rejects_same_account` |
| LED-005 | Partial database write failure | Force a database trigger to reject the credit entry during transfer creation. | Transfer header and debit/credit entries are rolled back; neither account balance changes. | `tests/test_ledger_api.py::test_transfer_rolls_back_header_and_both_entries_on_partial_database_failure` |

## 3. Webhook → Sync → Reconciliation demonstration

These cases run against the offline fixture in `scenarios/webhook-reconciliation/scenario.json`. The runner does not receive a live webhook and does not call an external provider.

| ID | Risk / scenario | Preconditions and action | Expected result | Automated evidence |
|---|---|---|---|---|
| WEB-001 | Identical webhook delivery | Deliver the same event ID and payload twice. | The replay is suppressed and causes no second sync attempt. | `tests/test_webhook_reconciliation_demo.py::test_demo_suppresses_duplicate_webhook_without_replaying_sync` |
| WEB-002 | Transient downstream failure | Simulated sync returns 503 followed by 201. | The report records both attempts and marks the sync recovered. | `tests/test_webhook_reconciliation_demo.py::test_demo_recovers_after_transient_sync_failure` |
| WEB-003 | Provider/Ledger amount mismatch | Provider and Ledger fixture rows differ by 100 RUB minor units. | Report has status `ATTENTION_REQUIRED` and identifies a reconciliation finding. | `tests/test_webhook_reconciliation_demo.py::test_demo_detects_provider_to_ledger_amount_difference` |
| WEB-004 | Conflicting event replay | Reuse an event ID but change its payment payload. | Scenario is rejected with a conflicting-duplicate error. | `tests/test_webhook_reconciliation_demo.py::test_demo_rejects_conflicting_replay_of_same_event_id` |
| WEB-005 | Mixed currency in single-currency fixture | Add another currency to the single-currency demonstration. | Runner rejects the fixture and directs multi-currency work to the CSV reconciliation utility. | `tests/test_webhook_reconciliation_demo.py::test_demo_rejects_mixed_currency_totals_instead_of_adding_them` |
| WEB-006 | Report scope and finding explanation | Render the synthetic report as Markdown. | Report explains the finding and explicitly states the synthetic/demo limitations. | `tests/test_webhook_reconciliation_demo.py::test_markdown_report_explains_finding_and_synthetic_scope` |
| WEB-007 | Bounded retry classification | Try a permanent HTTP 400, transient 429/503 responses, and a sequence exceeding the configured attempt limit. | Permanent 4xx stops immediately; retryable statuses may recover; no more than three attempts are made. | `tests/test_webhook_reconciliation_demo.py::test_demo_applies_bounded_retry_policy` (3 parameter cases) |
| WEB-008 | Out-of-order stale payment-state event | Apply sequence 1 `authorized`, then sequence 3 `captured`, then deliver sequence 2 `authorized`. | The delayed event is ignored, the final state remains `captured`, and the stale event does not trigger downstream sync. | `tests/test_webhook_reconciliation_demo.py::test_demo_ignores_out_of_order_state_event_without_syncing_it` |
| WEB-009 | Newer sequence with regressive state | After sequence 3 `captured`, deliver sequence 4 `authorized`. | The scenario is rejected rather than rolling the payment back to an earlier state. | `tests/test_webhook_reconciliation_demo.py::test_demo_rejects_newer_event_sequence_that_regresses_payment_state` |
| WEB-010 | Duplicate ID with changed state | Deliver the same event ID again but change its payment state. | Conflicting duplicate is rejected; state changes cannot bypass event fingerprinting. | `tests/test_webhook_reconciliation_demo.py::test_demo_rejects_duplicate_event_id_with_changed_state` |
| WEB-011 | Event ordering input validation | Try a non-positive/boolean sequence or a state outside the configured order. | Invalid event metadata is rejected. | `tests/test_webhook_reconciliation_demo.py::test_demo_validates_event_sequence_and_payment_state` (3 parameter cases) |
| WEB-012 | Generic timestamped HMAC-SHA256 signature helper | Sign raw payload bytes with a synthetic secret and timestamp; verify valid, altered, wrong-key, malformed and stale/future cases. | Valid signatures inside the tolerance window pass; altered payloads, wrong secrets, malformed digests and out-of-window timestamps fail. | `tests/test_webhook_signature.py` (unit tests; helper is not wired into the scenario runner) |

## 4. Provider-to-Ledger CSV reconciliation

The utility is read-only. Source payment IDs are replaced in reports by references such as `PAY-0001`; totals are grouped by currency. The tool assumes one row per payment ID and does not infer complex accounting relationships.

| ID | Risk / scenario | Preconditions and action | Expected result | Automated evidence |
|---|---|---|---|---|
| REC-001 | Matching records across currencies | Compare matching provider and Ledger rows in RUB and KZT. | Status is `PASS`; matched count and per-currency differences are correct. | `tests/test_reconcile_exports.py::test_matching_records_pass_and_totals_are_reported_per_currency` |
| REC-002 | Incorrect cross-currency aggregation | Compare separate RUB and KZT totals. | Each currency is reported separately; no misleading combined grand total is produced. | `tests/test_reconcile_exports.py::test_currency_totals_are_never_combined_into_a_misleading_grand_total` |
| REC-003 | Amount mismatch and ID minimisation | Compare rows whose source ID must not appear in the report. | Finding is created; ID becomes a report reference and source row references remain available. | `tests/test_reconcile_exports.py::test_amount_mismatch_is_a_finding_without_exposing_payment_identifier` |
| REC-004 | Missing source-side records | Provider-only and Ledger-only IDs are present. | Missing provider and missing Ledger records are separate findings. | `tests/test_reconcile_exports.py::test_missing_provider_and_missing_ledger_rows_are_separate_findings` |
| REC-005 | Duplicate identifiers | One export contains the same payment ID more than once. | Duplicate is surfaced; it is not silently overwritten. | `tests/test_reconcile_exports.py::test_duplicate_ids_are_not_silently_overwritten` |
| REC-006 | Currency mismatch | Same payment ID has different currencies across the exports. | Records are not treated as a valid amount match; currency mismatch is reported. | `tests/test_reconcile_exports.py::test_currency_mismatch_is_not_treated_as_an_amount_match` |
| REC-007 | Empty inputs | Both source record sets are empty. | Utility rejects the input because at least one source record is required. | `tests/test_reconcile_exports.py::test_rejects_empty_both_sources` |
| REC-008 | Unapproved data classification | Supply an unsupported classification value. | Utility rejects the input instead of silently accepting the classification. | `tests/test_reconcile_exports.py::test_rejects_unknown_data_classification` |
| REC-009 | CSV encoding and header normalisation | Read a UTF-8 BOM file with mixed-case and padded column names. | Required fields are recognised and currency is normalised. | `tests/test_reconcile_exports.py::test_csv_reader_accepts_utf8_bom_and_normalizes_headers` |
| REC-010 | Invalid CSV values and schema | Try negative/fractional amounts, malformed currency and missing required columns. | All four parameterised invalid-input examples are rejected with a validation error. | `tests/test_reconcile_exports.py::test_csv_reader_rejects_invalid_input` |
| REC-011 | Report generation and source-ID redaction | Generate output from a sanitised example. | JSON, Markdown and HTML files are created; the original payment ID is absent. | `tests/test_reconcile_exports.py::test_write_report_creates_json_and_markdown_without_raw_payment_ids` |
| REC-012 | HTML output escaping | Inject markup into dynamic finding text. | Dynamic content is escaped and is not interpreted as executable HTML. | `tests/test_reconcile_exports.py::test_html_report_escapes_dynamic_finding_content` |

## 5. Operational safety helpers

| ID | Risk / scenario | Preconditions and action | Expected result | Automated evidence |
|---|---|---|---|---|
| OPS-001 | Local fault-drill target validation | Validate localhost and IPv4/IPv6 loopback HTTP URLs. | Loopback targets are accepted. | `tests/test_incident_drill.py::test_fault_drill_accepts_loopback_http_urls` |
| OPS-002 | Remote or unsafe fault-drill target | Try HTTPS localhost, a public host, a LAN address and a file URL. | All four parameterised unsafe targets are rejected. | `tests/test_incident_drill.py::test_fault_drill_rejects_non_loopback_urls` |
| OPS-003 | Prometheus target state parsing | Parse target responses showing up and down states. | Parser returns the corresponding boolean state. | `tests/test_incident_drill.py::test_prometheus_target_parser_reads_up_and_down_values` |
| OPS-004 | Missing Prometheus target | Parse a response without a matching target. | Parser returns `None`; missing evidence is not treated as success. | `tests/test_incident_drill.py::test_prometheus_target_parser_returns_none_when_target_is_missing` |

## 6. Browser and container integration

| ID | Risk / scenario | Preconditions and action | Expected result | Automated evidence |
|---|---|---|---|---|
| UI-001 | User completes a payment | Start the local Compose stack, submit a payment through the browser UI, then inspect the customer balance. | Success state is visible and the customer balance reflects the debit. | `e2e/test_payment_ui.py::TestPaymentUI.test_customer_can_create_payment_and_check_balance` |
| UI-002 | Browser blocks zero amount | Open the local UI and submit a zero amount. | Native form validation blocks submission; no success result is shown. | `e2e/test_payment_ui.py::TestPaymentUI.test_payment_form_rejects_zero_amount` |
| INT-001 | Payment → Ledger Compose smoke | Start the isolated Docker Compose demo and submit a payment, then repeat the same key and inspect both balances. | Services become ready; the first payment posts, retry is marked duplicate, debit and credit balance to zero. | CI workflow step `Verify payment-to-ledger flow` |
| INT-002 | Observability and guarded recovery drill | Continue the isolated Compose smoke flow; inspect service metrics and Prometheus scrape targets, then run the guarded incident drill. | Both services are scraped; the drill targets only the local Compose environment, restores Ledger and verifies recovery evidence. | CI workflow step `Verify payment-to-ledger flow` and artifact `fintech-operational-drill-evidence` |

## 7. Known coverage gaps — not yet implemented

The following are deliberately **not marked as covered**. They require a documented provider contract and dedicated fixtures/tests before they can be advertised as supported capabilities.

- **Webhook authenticity:** a generic timestamped HMAC-SHA256 helper is implemented and unit-tested in `scripts/webhook_signature.py`, but it is not wired into the offline simulator. Provider-specific header parsing/canonicalisation, secret rotation, multi-key overlap and durable replay storage remain uncovered.
- **Provider-specific event ordering and payment state transitions:** the offline demo now covers one synthetic linear state order with monotonic sequence numbers and stale-event suppression. It does not cover provider-specific branching/terminal states, cancellation/refund paths, sequence gaps with resynchronisation, or event recovery after downstream failure.
- **Provider lifecycle:** authorize, capture, partial capture, void/cancel, refund and chargeback are not represented as a provider-specific lifecycle suite.
- **Retry policy boundaries:** the synthetic runner classifies 429 and selected 5xx statuses as retryable, stops on other non-2xx statuses and caps attempts at three. Actual `Retry-After` handling, backoff timing, transport exceptions, dead-letter handling and provider-specific overrides are not simulated.
- **Concurrency:** simultaneous requests with the same idempotency key and database race conditions are not covered by the current isolated tests.
- **Complex accounting models:** split journal entries, fees, partial refunds/captures and multiple rows per payment are outside the CSV matching model.
- **Provider-specific behavior:** no external PSP/bank integration is claimed or tested; a real provider pack must use its official sandbox and documented API version.

The demo must remain labelled synthetic until these capabilities are separately implemented and verified. Do not treat the gaps list as an implied test plan for production without a client-approved scope.

## 8. Reproduction commands

Run from the `fintech-qa-platform` directory:

```bash
pytest tests -q
pytest e2e -q
ruff check services tests e2e scripts
```

For the complete isolated integration, monitoring and recovery check:

```bash
docker compose up --build -d
# Run only against the local demo stack.
python scripts/incident_drill.py --execute-local-drill --timeout-seconds 90
docker compose down -v
```

The CI workflow runs the quality tests, webhook and CSV synthetic report generation, Docker Compose smoke/recovery checks, and browser E2E checks. The latest verified run after the catalogue, bounded-retry, out-of-order state-event and HMAC helper updates was [FinTech QA workflow #50807573634](https://github.com/blvxx/qa-engineering-labs/actions/runs/50807573634), which completed successfully: all 65 pytest tests passed, and the Compose smoke/recovery and two browser E2E jobs succeeded. Check the linked run and its individual jobs before using this as current evidence; a past green run does not validate later changes or a client environment.
