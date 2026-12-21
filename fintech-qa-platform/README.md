# FinTech QA Engineering Platform

[![FinTech QA Platform](https://github.com/blvxx/qa-engineering-labs/actions/workflows/fintech-qa-platform.yml/badge.svg)](https://github.com/blvxx/qa-engineering-labs/actions/workflows/fintech-qa-platform.yml)

An end-to-end QA engineering portfolio project for a fictional payment product. It demonstrates manual test design, REST API testing, service integration, database validation, Python automation, browser E2E testing and CI reporting.

Demo environment only. No real money, banks, customer records or production systems are involved.

**Project overview:** [Open the technical overview](overview.html) · [Source code](https://github.com/blvxx/qa-engineering-labs/tree/main/fintech-qa-platform) · [blvxx Payment Integration Assurance service offer](https://blvxx.github.io/portfolio/integration-qa.html) · [Data handling boundaries](https://blvxx.github.io/portfolio/security-data-handling.html) · [CSV reconciliation format and safety](docs/export-reconciliation.md) · [Automated scenario catalogue](docs/test-cases.md) · [Generic webhook signature helper](docs/webhook-signature-validation.md)

## Paid-pilot service demonstration

The [Webhook → Sync → Reconciliation scenario](scenarios/webhook-reconciliation/README.md) connects three common integration risks in one reproducible example:

- The same webhook event is delivered twice; the replay is suppressed without a second sync attempt.
- An older `authorized` event arrives after a newer `captured` event; the stale event is ignored without a second sync or state rollback.
- A downstream Ledger sync returns HTTP 503; the next attempt succeeds with HTTP 201.
- The synthetic retry policy retries only HTTP 408, 425, 429, 500, 502, 503 and 504, stops on other non-2xx statuses and caps attempts at three.
- Provider settlement and ledger data differ for one payment; the report identifies the exact payment and amount difference.

Run it locally with:

```bash
python scripts/webhook_reconciliation_demo.py
pytest tests/test_webhook_reconciliation_demo.py -q
```

The runner writes JSON and Markdown evidence to `reports/webhook-reconciliation-demo/`. GitHub Actions also uploads these files as the `fintech-webhook-reconciliation-demo` artifact.

Generated report folders are ignored by Git. This is a public demonstration repository: do not place client payloads, credentials or customer-specific evidence here. For a real engagement, use an approved private workspace and pass a private output directory with `--output-dir`.

**Service boundary:** this scenario is an offline simulation with synthetic data. It does not call Stripe, Adyen, a bank, a real webhook endpoint or a customer system. The proposed paid pilot is limited to one client-authorised sandbox integration and a written, agreed test scope. See the [service terms and limitations](https://blvxx.github.io/portfolio/integration-qa.html#pilot).

## Generic webhook signature validation

The isolated [HMAC-SHA256 helper](docs/webhook-signature-validation.md) verifies a timestamped signature over the exact raw request body bytes. It rejects modified payloads, wrong secrets, malformed digests and timestamps outside the allowed window, using constant-time digest comparison.

This helper is **not wired into the offline webhook scenario runner** and is not a provider-specific implementation. The provider's official signature header, canonical message, key rotation and durable replay handling must be implemented and verified separately.

Run its focused tests:

```bash
pytest tests/test_webhook_signature.py -q
```

## Provider-to-ledger CSV reconciliation

The lab also includes a read-only utility for comparing a provider settlement export with an internal ledger export. It is designed for local analysis of synthetic or already pseudonymised CSV files.

Run it from the fintech-qa-platform directory:

    python scripts/reconcile_exports.py --provider-csv samples/provider-settlement.csv --ledger-csv samples/ledger-postings.csv --output-dir reports/export-reconciliation
    pytest tests/test_reconcile_exports.py -q

Required CSV columns: payment_id, amount_minor, currency. The report detects missing provider/ledger records, duplicate identifiers, amount mismatches and currency mismatches. Totals are grouped by currency; different currencies are never added into one misleading grand total. Raw payment identifiers are replaced with report references such as PAY-0001; findings point to source row numbers.

The tool writes JSON, Markdown and self-contained HTML reports. The HTML file opens locally in a browser, has no external assets or network calls, and can be printed or saved as PDF by the recipient. See the [static sample HTML preview](samples/export-reconciliation-example.html) based on the synthetic sample inputs. The tool reads source files only: it does not connect to a provider, bank, database or API, and it does not modify the exports. The sample files are synthetic and intentionally contain a discrepancy. For a real client, use a private local workspace, export only the agreed fields, pseudonymise identifiers first, and confirm whether one row per payment is a valid matching rule for that client's accounting model. Do not commit client files or generated reports to this public repository.


The separate [provider-to-ledger CSV reconciliation tool](docs/export-reconciliation.md) supports local, read-only comparisons of synthetic or pseudonymised exports. A [synthetic sample Markdown report](samples/export-reconciliation-example.md) and [browser-ready HTML preview](samples/export-reconciliation-example.html) show missing rows, amount differences and independent currency totals. It is not a live payment connection or a substitute for accounting review.

## Architecture

- Payment Service accepts payment requests, validates business rules and coordinates ledger posting.
- Ledger Service records balanced debit/credit entries and exposes account balances.
- PostgreSQL persists payments, transfers and ledger entries. The services own separate tables in the demo database.
- Nginx serves a small payment operations UI and routes browser requests to the backend services.
- pytest covers isolated API behavior and cross-service contracts.
- Playwright covers browser-level payment submission, UI validation and balance verification.
- Postman provides an executable manual API collection.
- GitHub Actions runs linting, API tests, a Docker Compose integration smoke test and browser E2E tests.
- Allure generates an HTML report and preserves raw result files as CI artifacts.
- Prometheus scrapes service-level HTTP metrics; Grafana is provisioned with an operational dashboard.
- A guarded local fault-injection script stops Ledger, captures a controlled 502, restores the dependency and verifies an idempotent retry.

## Architecture diagram

```text
Playwright E2E
     |
     v
Nginx :8080  ---- static payment UI
     |                    |
     | /api/payments      | /api/accounts
     v                    v
Payment Service :8000   Ledger Service :8001
     |                    ^
     +---- HTTP transfer-+
              |
              v
         PostgreSQL
```

## Quick start

```bash
cd fintech-qa-platform
docker compose up --build
```

Open the demo UI at http://localhost:8080.

For safety, the published host ports bind to `127.0.0.1` by default. The UI, APIs, Prometheus and Grafana are intended for local evaluation; do not expose this demo stack directly to the public internet.

Services:
- Payment UI: http://localhost:8080
- Payment API docs: http://localhost:8000/docs
- Ledger API docs: http://localhost:8001/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (demo credentials: admin / admin_demo_password)
- Payment metrics: http://localhost:8000/metrics
- Ledger metrics: http://localhost:8001/metrics

Monitoring setup, dashboard queries, incident runbooks and the [automated local fault-injection drill](observability/README.md#automated-local-fault-injection-drill) are documented in the Observability Lab.

## Run tests locally

Install dependencies and Chromium:

```bash
python -m venv .venv
pip install -r requirements.txt
python -m playwright install chromium
```

Run API tests:

```bash
pytest tests
ruff check services tests e2e scripts
```

Run browser tests while the Docker Compose stack is running:

```bash
docker compose up --build -d
pytest e2e --alluredir=allure-results
```

Generate an HTML report (requires Java and Allure Commandline):

```bash
allure generate allure-results --clean --output allure-report
allure open allure-report
```

GitHub Actions uploads both the HTML report and raw Allure results for each E2E run, together with generated screenshots. To retain trend history between reports, copy the previous report's `history` directory into the next `allure-results/history` before generation.

## Screenshots

The screenshots below are generated by the real Playwright E2E run in GitHub Actions and attached to the run as downloadable artifacts. They are not committed automatically, which keeps CI runs isolated from concurrent repository updates.

### Payment UI — successful payment and balance check

![Payment UI with successful payment and verified account balance](docs/screenshots/payment-ui.png)

### Allure test report

![Allure report generated from the browser E2E run](docs/screenshots/allure-report.png)

## Test coverage

### API and integration
- Payment creation and status retrieval.
- Ledger debit/credit conservation.
- Idempotent retries and conflicting key reuse.
- Ambiguous Ledger acknowledgement after commit: retry reuses the same idempotency key and cannot create a second transfer.
- Partial database failure during the debit/credit pair: the transfer header and both entries must roll back together.
- Invalid amounts and identical account validation.
- Payment-to-ledger dependency failure.
- API response and HTTP status assertions.
- Docker Compose smoke test against PostgreSQL.

### Browser E2E
- Successful payment submission through the UI.
- Cross-service result: customer balance reflects the payment.
- Client-side validation blocks a zero-amount payment.
- Accessible headings, labels, buttons and live status output are used as stable UI locators.

## CI artifacts

The GitHub Actions workflow publishes:
- JUnit XML for API and UI test runs.
- Allure HTML report.
- Raw Allure results, including data needed to preserve history/trends across runs.

## Latest CI evidence

[Latest verified FinTech QA run #50807573634](https://github.com/blvxx/qa-engineering-labs/actions/runs/50807573634) completed successfully after the scenario-catalogue, bounded-retry, out-of-order state-event and HMAC helper updates:

- **Quality:** Ruff lint passed; **65 pytest tests passed**; synthetic webhook and provider-to-ledger CSV reports generated in JSON, Markdown and self-contained HTML; JUnit and reconciliation artifacts uploaded.
- **Compose smoke/recovery:** payment-to-ledger transaction, idempotent replay, balance invariants, Prometheus/Grafana readiness and guarded local Ledger outage/recovery drill passed.
- **UI E2E:** Playwright tests passed; Allure report, raw results and screenshots uploaded.
- **QA inventory:** [run #50794314058](https://github.com/blvxx/qa-engineering-labs/actions/runs/50794314058) also passed the public project inventory integrity check.

This evidence applies to the tested repository revision and those explicit CI checks. The demo remains synthetic; the CSV sample is not a real provider export or client engagement.

[Workflow history](https://github.com/blvxx/qa-engineering-labs/actions/workflows/fintech-qa-platform.yml).

## Known limitations

- Both services use one PostgreSQL instance in this demonstration, but own separate tables.
- The payment-to-ledger call is synchronous. This is not a distributed transaction and does not implement an outbox/saga pattern.
- Authentication, authorization, rate limiting, load testing and production security controls are out of scope.
- The UI is a deliberately small test harness, not a production banking interface.
- The bug report file contains templates and illustrative examples, not claims of observed defects.
- The webhook reconciliation runner is a deterministic synthetic scenario; it is not a live payment-provider or production webhook integration. Its linear payment-state ordering is illustrative and does not model provider-specific terminal or branching states.
- The retry classification is an illustrative generic default; provider-specific backoff, `Retry-After`, network exceptions and dead-letter behavior are not simulated.

## Maintainer

Artem Kalinin — https://github.com/blvxx
