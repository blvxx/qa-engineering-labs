# QA Engineering Labs — project audit

**Audit date:** 2026-12-20

## Current shape

**Latest verification SHA:** `2a3f2541cb26ea2e88486f92f4e71186e66c9140` (20 December 2026). All current-main jobs listed below passed. The API live job was intentionally skipped; all fixtures and payment scenarios are synthetic/local.


A QA monorepo with five isolated local labs — Python API Automation, Booking API contract testing, Checkout browser regression, a FinTech payment/ledger sandbox, and DWH data-quality testing — plus mobile/TV test-design materials. The separate Todo/Workboard cross-browser automation project is linked as an external supporting repository.

Each child project owns its own dependencies, setup instructions, services and CI workflow. The root repository is an index and inventory, not a combined test runner.

## Machine-readable project inventory

- `qa-project-inventory.json` maps each local lab to its directory, README, dependency file, workflow, runtime versions, services, test commands and scope boundary.
- The separate E2E Automation repository is explicitly marked as supporting/external rather than being presented as a local child project.
- `scripts/validate_qa_inventory.py` checks unique IDs and project paths, path containment, README/requirements/workflow existence, workflow ownership/path triggers, command declarations, data boundaries and synchronization of documented evidence summaries. A standard-library regression suite also covers strict schema-version typing and symlink-loop handling; inventory CI runs these tests before the structural check.
- [Current-main inventory CI run](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474054) passed on commit `2a3f2541cb26ea2e88486f92f4e71186e66c9140`. It validates metadata consistency only; it does not install dependencies or execute the child suites.

## Verified test evidence and boundaries

| Lab | Latest verified successful run | Revision tested | Current evidence |
|---|---|---|---|
| Python API Automation | [Current-main CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474166) | `2a3f2541` | 40 deterministic tests passed on Python 3.10 and 3.12; optional live JSONPlaceholder job skipped. |
| Booking API QA | [Current-main CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474045) | `2a3f2541` | 31 tests passed; coverage is 143/143 statements across app.py and store.py; branch coverage is not measured. |
| Checkout Regression | [Current-main CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627473985) | `2a3f2541` | 24 Playwright test cases passed; traces and screenshots retained as artifacts. |
| FinTech QA Platform | [Current-main CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474064) | `2a3f2541` | All three jobs passed: 18 API tests, 2 UI E2E tests, Docker Compose payment-to-ledger smoke and local incident recovery drill. |
| DWH Data Quality | [Latest DWH CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/50516137570) | `febc7117` | 14 deterministic + 1 PostgreSQL integration test passed. DWH-owned files were unchanged by the later workflow-only update to current main. |

API, Booking, Checkout, FinTech and inventory jobs above ran on the same current-main SHA (`2a3f254`). DWH remains valid code-path evidence from the immediately preceding main commit because the later commit changed only the other four workflows; the DWH project and workflow files were untouched.

Supporting cross-browser UI evidence lives in [E2E Automation](https://github.com/blvxx/E2E-Automation): 20 Todo scenarios plus 10 Workboard scenarios across Chromium, Firefox and WebKit; the current main runs are [Playwright](https://github.com/blvxx/E2E-Automation/actions/runs/50269714123) and [Workboard](https://github.com/blvxx/E2E-Automation/actions/runs/50269714102).

## Strengths

- Explicit risk-based QA strategy and traceability approach.
- Executable evidence across API, contract, checkout, FinTech and DWH labs.
- Test levels cover unit/API/integration/UI/data quality and recovery checks.
- CI workflows are split by child project, supporting independent environments.
- Payment/ledger tests include business invariants and a guarded local fault-injection drill.
- Mobile/TV materials are explicitly described as test-design evidence rather than physical-device execution.
- Root README and the evidence index share the same documented summary counts; inventory CI now detects drift in those summary phrases.

## Gaps and risks

1. **No generated current-CI dashboard yet.** The inventory describes which workflow owns each lab but does not automatically resolve the latest run, tested SHA, job conclusions and artifact links.
2. **Counts are documented metadata, not generated test results.** The validator ensures the root README and evidence index agree; it does not independently derive pytest/Playwright counts from test files or reports.
3. **Evidence refreshed on current main.** API, Booking, Checkout and FinTech were executed on current-main SHA `2a3f254`; DWH was verified on `febc711` immediately before the workflow-only change and its owned files did not change.
4. **Design-only extensions** (dbt/Cube/mobile device matrices) must not be presented as implemented or physically verified.
5. **Evidence conventions differ across children.** Standardize report naming and reviewer paths without merging environments.
6. **FinTech and DWH negative paths** should remain tied to business invariants, replay semantics and reconciliation.

## Priority

1. Add a read-only current-CI evidence summary that resolves exact run SHA, job conclusions and artifacts without changing child project environments.
2. Derive or cross-check documented test counts against test collection/report output, where this can be done without running every child suite in one environment.
3. Deepen FinTech/DWH negative paths and keep each flagship lab independently reproducible from its README.


## FinTech service packaging follow-up — 21 December 2026

A focused follow-up converted the existing payment/ledger lab into a service demonstration without changing the boundary of the existing sandbox.

- Added a deterministic synthetic fixture with four webhook deliveries and three unique events. The repeated event is suppressed; a simulated HTTP 503 is recovered on retry with HTTP 201; a provider-to-ledger variance is detected for one payment.
- Added a report generator that emits JSON and client-readable Markdown, plus five tests for duplicate replay, retry recovery, reconciliation, conflicting replay and report limitations.
- Added report generation and artifact publication to the FinTech quality job.
- Published a separate service offer with fixed pilot scope, target turnaround, client-authorisation requirements and exclusions: https://blvxx.github.io/portfolio/integration-qa.html.
- Current-main revision: `8673bec684444a67840a37d5f046b1b64029c84f`. [FinTech workflow run #50749916775](https://github.com/blvxx/qa-engineering-labs/actions/runs/50749916775) passed all three jobs. Its JUnit artifact records 23 API tests, 0 failures and 0 errors; 2 browser E2E tests and the Compose smoke/recovery job also passed. The run uploaded the `fintech-webhook-reconciliation-demo` report artifact.
- The generated example report intentionally ends with `ATTENTION_REQUIRED`: provider settlement 278.00 RUB versus ledger 277.00 RUB, difference 1.00 RUB. This is a deliberately inserted synthetic finding, not an observed defect.

**Remaining commercial risk:** the runner simulates webhook delivery and sync outcomes locally. It does not connect to a real PSP, client endpoint or production ledger. No paid client pilot has been completed or validated at this point. The next acceptance gate is a real, written-authorisation sandbox pilot and an evidence-backed market response.
