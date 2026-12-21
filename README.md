# QA Engineering Labs — API, E2E & Data Quality Testing

> **Engineering context:** this repository is the QA and data-quality branch of the [blvxx Independent Engineering lab](https://blvxx.github.io/portfolio/). It contains runnable test projects, automation code, test strategies, reports and CI workflows. See the [QA Engineering case study](https://blvxx.github.io/portfolio/case-studies.html#qa) for the architecture and evidence map. The FinTech lab is also packaged as a [fixed-scope blvxx Payment Integration Assurance pilot](https://blvxx.github.io/portfolio/integration-qa.html). Client data remains outside this public repository; see the [security and data-handling boundaries](https://blvxx.github.io/portfolio/security-data-handling.html) and the [operational runbook](https://github.com/blvxx/portfolio/blob/main/docs/CLIENT_DATA_HANDLING_RUNBOOK.md).


**Web/API Testing · Python Automation · Integration & Data Quality**

This repository groups reproducible QA case studies across functional, regression, exploratory, API and integration testing. The labs combine test design with Python, pytest, Playwright, SQL and Docker-based environments. Its focus is risk-based coverage, reliable user journeys, data integrity, defect investigation and evidence-based release decisions.

<!-- PROFILE_CARD_START -->
<!-- Approved original 400x400 visual card. Add at assets/profile-card.webp without cropping or resizing. -->
<!-- PROFILE_CARD_END -->


**Mobile scope note:** the repository includes mobile/Android TV test-design checklists and scenario libraries. These documents demonstrate test-design knowledge; they are not presented as evidence of a completed physical-device compatibility matrix.

[GitHub profile](https://github.com/blvxx) · [Email](mailto:blvx8x@gmail.com) · [Telegram](https://t.me/blvlxx)

## Core QA capabilities

- **Web testing:** functional and regression testing, responsive behavior, Chrome DevTools (Elements, Console, Network, Application, Device Toolbar).
- **Mobile test design:** Android/iOS lifecycle, permissions, connectivity, sessions and error-handling scenarios documented as reusable checklists.
- **TV test design:** Android TV / Smart TV installation, D-pad navigation, visible focus, remote-control behavior, playback and recovery scenarios. Physical-device execution is only claimed when the exact device/build matrix is recorded.
- **API testing:** REST, HTTP, Postman, Swagger/OpenAPI, JSON Schema, request/response analysis and negative scenarios.
- **Automation:** Python, pytest, requests, JavaScript, Playwright and GitHub Actions.
- **Data and integration:** SQL, PostgreSQL, Docker Compose, service contracts, transactional invariants and controlled failure checks.

## Selected projects

This repository is the dedicated QA entry point. Selected projects, executable tests, documentation and CI evidence are maintained here; supporting labs are linked where they add distinct evidence.

| Project | Scope | Evidence |
|---|---|---|
| [Python API Automation](./api-automation) | REST client, pytest, schemas, negative cases, pagination and retry boundaries | 40 deterministic + 27 opt-in live tests; Python 3.10 and 3.12 CI passed |
| [Booking API QA](./qa-cases/api-contract-negative) | Contract testing, validation, authorization, idempotency and state transitions | 31 tests; 100% statement coverage for the named `app.py` and `store.py` modules |
| [Checkout Regression](./qa-cases/checkout-regression) | Cart, pricing, promotions, stock boundaries and checkout UI | 24 Playwright scenarios |
| [FinTech QA Platform](./fintech-qa-platform) | Payment/Ledger integration, webhook replay/retry, read-only multi-currency provider-to-ledger CSV reconciliation with JSON/Markdown/HTML reports, observability and evidence reporting | [CI run 50794165833](https://github.com/blvxx/qa-engineering-labs/actions/runs/50794165833): 39 pytest tests + 2 UI E2E; quality, Compose smoke/recovery and browser jobs passed; webhook and CSV report artifacts uploaded |
| [DWH Data Quality & ETL Testing](./dwh-data-quality-testing) | Airflow DAG, PostgreSQL raw/staging/core/mart, Python/SQL DQ gates, retries and reconciliation | 14 deterministic + 1 PostgreSQL integration test passed |
| [Playwright QA Lab](https://github.com/blvxx/E2E-Automation) | Two independent browser apps: Todo QA and the Workboard SPA | 30 browser scenarios (20 Todo + 10 Workboard) and 20 documented manual cases |

## Project inventory and test execution boundaries

[Machine-readable QA project inventory](./qa-project-inventory.json) records each local lab's README, dedicated dependency file, workflow, runtime/services, test commands and scope boundaries. The [inventory validator](./scripts/validate_qa_inventory.py) checks that those paths and workflow triggers remain aligned and that documented test counts stay synchronized.

Run the structural check from the repository root:

```bash
python scripts/validate_qa_inventory.py
```

The check is enforced by the [QA inventory CI workflow](./.github/workflows/qa-inventory.yml). It does **not** install dependencies or execute every child suite. API, Booking, Checkout, FinTech and DWH each retain an independent environment and CI workflow; the separate cross-browser E2E repository remains a separately managed project.
## Data platform and ETL testing

[Open DWH Data Quality & ETL Testing Platform](./dwh-data-quality-testing) — layered warehouse, Airflow orchestration, pre-promotion DQ gate, idempotent replay and mart reconciliation. Cube REST API and dbt remain clearly marked as design-only extensions.

## QA engineering documents

- [QA Engineering Strategy](./qa-engineering-strategy.md) — risk prioritisation, test levels, traceability, defect lifecycle, quality gates and release recommendation.
- [Mobile / Android TV / Smart TV Checklist](./qa-mobile-tv-checklist.md) — device matrix, installation, lifecycle, network, remote navigation and media scenarios.
- [QA & Commercial Problem-Solving Casebook](./qa-commercial-casebook.md) — e-commerce, financial integrity, wholesale order intake and AI-assisted support cases.

## Quality gates at a glance

![QA quality gates](./docs/qa-quality-gates.svg)

The gates describe the evidence path from requirements and risk analysis to an explicit release decision.

## How I approach quality

1. Clarify requirements, acceptance criteria, dependencies and assumptions.
2. Prioritise scenarios by user impact, likelihood and data/business risk.
3. Select the right level of testing: API, integration, UI, manual exploratory or device.
4. Cover positive, negative, boundary, state-transition and recovery behavior.
5. Keep test data isolated and execution reproducible.
6. Investigate failures using requests, responses, browser traces, logs and device/build context.
7. Verify fixes, run focused regression and communicate residual risk.

## FinTech QA lab — Payment Integration Assurance demonstration

The [service page](https://blvxx.github.io/portfolio/integration-qa.html) offers a narrow, fixed-scope independent QA pilot for one client-authorised sandbox integration. The [webhook reconciliation scenario](./fintech-qa-platform/scenarios/webhook-reconciliation/) demonstrates duplicate-event suppression and retry recovery. The [CSV export reconciliation utility](./fintech-qa-platform/docs/export-reconciliation.md) compares pseudonymised provider and ledger exports, detects missing/duplicate records and amount/currency mismatches, and keeps totals separate by currency. Both demonstrations use synthetic data only and are not evidence of a real client or payment-provider integration.

[FinTech CI run #50794165833](https://github.com/blvxx/qa-engineering-labs/actions/runs/50794165833) passed 39 pytest tests, 2 UI E2E tests, Compose smoke/recovery and all three CI jobs. It uploaded separate JSON/Markdown webhook and provider-to-ledger reconciliation evidence artifacts.

## Business-oriented QA

I connect test coverage with business outcomes:

- **E-commerce:** prevent incorrect totals, promotion errors, stock issues and duplicate orders.
- **Financial workflows:** protect transaction integrity, idempotency and ledger consistency.
- **Wholesale operations:** concept for validating Excel/CSV orders before processing.
- **Support operations:** AI-assisted triage and runbook retrieval with human review.

These are implemented portfolio sandboxes and commercial solution concepts, not claims of paid client deployments or measured customer savings. The casebook explains the risks, proposed value and metrics needed to validate a real pilot.

## CI evidence

- [API Automation — 40 deterministic tests passed on Python 3.10 and 3.12; live checks skipped](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474166)
- [Booking API — 31 tests, 100% statement coverage on app.py and store.py](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474045)
- [Checkout Regression — 24 Playwright scenarios](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627473985)
- [DWH Data Quality — 14 deterministic + 1 PostgreSQL integration test passed on unchanged DWH paths](https://github.com/blvxx/qa-engineering-labs/actions/runs/50516137570)
- [QA project inventory integrity — current-main commit 2a3f254, structure and evidence consistency](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474054)
- [FinTech QA Platform — latest main run: 39 pytest tests, 2 UI E2E tests, Compose smoke/recovery and webhook + JSON/Markdown/HTML reconciliation artifacts](https://github.com/blvxx/qa-engineering-labs/actions/runs/50794165833)
- [Playwright Todo — 20 scenarios across Chromium, Firefox and WebKit](https://github.com/blvxx/E2E-Automation/actions/workflows/playwright.yml)
- [Workboard SPA — 10 scenarios across Chromium, Firefox and WebKit](https://github.com/blvxx/E2E-Automation/actions/workflows/taskboard-spa.yml)

**Coverage note:** the Booking API's 100% figure is statement coverage for two named modules only; it is not branch coverage, full requirements coverage or proof of production quality. A successful workflow verifies only the checks included in that run.

## Scope and transparency

The automated case studies are independent portfolio projects and practice environments. Payment, booking, checkout and incident scenarios are synthetic. Public demo APIs may simulate writes. The Booking API uses an in-memory store and simplified test authentication. The checkout app has no real payment or inventory backend. The mobile/TV checklist is a reusable test-design artifact; actual device compatibility should be stated against the exact device, OS/firmware and app build tested.

---

**Artem Kalinin** · [GitHub](https://github.com/blvxx)


## Detailed QA evidence index

[Open the QA Engineering Evidence Index](./docs/qa-engineering-evidence-index.md) for the consolidated reviewer guide: test ownership, strategy, project evidence, cross-platform coverage, API and integration testing, automation and limitations.

