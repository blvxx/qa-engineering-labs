# QA Engineering Labs — development plan

**Plan date:** 2026-12-20

## P0 — test inventory and evidence

- [x] Add an automated inventory of child projects, dependency files, test commands and CI workflows.
- [x] Validate path containment, unique IDs, workflow ownership/path triggers, scope notes and root evidence-summary consistency in CI.
- [x] Add standard-library regression tests for strict schema-version types and symlink-loop handling; run them before structural validation in inventory CI.
- [ ] Automate a current CI evidence summary with exact tested commit SHA, workflow result, job conclusions and artifact links for each child. A manually reconciled snapshot for current main SHA `2a3f254` was published on 20 Dec; automatic discovery remains open.
- [ ] Derive or cross-check root README test counts against pytest/Playwright collection or report output; text consistency alone is not enough.
- [x] Keep mobile/TV design checklists visibly separate from physical-device results.
- [x] Replace stale Playwright repository/workflow links with the current Todo and Workboard workflow entry points.
- [x] Document historical CI runs as historical and distinguish code-path equivalence from a run on current main.

## P1 — deepen transactional and data quality coverage

- [x] FinTech: add a deterministic synthetic webhook replay → HTTP 503 retry → provider/ledger reconciliation scenario, JSON/Markdown reporting and CI artifact publication. Current-main run #50749916775 passed all 23 API tests, 2 UI E2E tests and all 3 jobs.
- [ ] FinTech: adapt the scenario to one real provider/receiver contract in a client-authorised sandbox; keep this separate from the offline synthetic runner.
- [ ] Booking API: maintain authorization, idempotency and state-transition coverage.
- [ ] Checkout: add boundary tests for price/promotion/stock consistency and keyboard accessibility.
- [ ] DWH: cover late-arriving rows, duplicate batches, rejected-row quarantine and mart reconciliation.

## P2 — automation reliability

- [ ] Reduce flaky Playwright selectors and record traces on failure.
- [ ] Standardize synthetic test-data setup/teardown and service health checks.
- [ ] Add mutation or contract-change checks to the highest-risk API rules.
- [ ] Document local Docker resource requirements and cleanup commands.

## P3 — portfolio presentation

- [ ] Select flagship cases and document role, problem, approach, test evidence and limitations.
- [ ] Add a per-project 5-minute reviewer path.
- [ ] Expand only where it adds distinct engineering evidence.

**Definition of done:** each child has reproducible setup/tests and published QA claims link to a run on the stated revision, with historical and current-main evidence clearly distinguished.

## Verification snapshot — 20 December 2026

- Current main SHA: `2a3f2541cb26ea2e88486f92f4e71186e66c9140`.
- API Automation: [run 50627474166](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474166) passed 40 deterministic tests on Python 3.10 and 3.12; live API job skipped.
- Booking API: [run 50627474045](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474045) passed 31 tests; statement coverage is 143/143 for `app.py` and `store.py`.
- Checkout Regression: [run 50627473985](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627473985) passed 24 Playwright scenarios.
- FinTech QA Platform: [run 50627474064](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474064) passed all three jobs: 18 API tests, 2 UI E2E tests, Compose smoke and local incident recovery drill.
- Inventory validator: [run 50627474054](https://github.com/blvxx/qa-engineering-labs/actions/runs/50627474054) passed workflow/path ownership and evidence consistency checks.
- DWH Data Quality: [run 50516137570](https://github.com/blvxx/qa-engineering-labs/actions/runs/50516137570) passed 14 deterministic + 1 PostgreSQL integration test on `febc7117`; DWH-owned files did not change in the workflow-only update to current main.
- API/Booking/Checkout/FinTech jobs were triggered by changes to their owned workflow files. FinTech now also supports `workflow_dispatch`; all affected child workflows have bounded timeouts.


## Fintech service packaging and market validation — 21 December 2026

- [x] Publish the [Fintech Support & QA service page](https://blvxx.github.io/portfolio/integration-qa.html) with a €99 introductory paid-pilot scope, access requirements, delivery target, exclusions and safe-data boundaries.
- [x] Publish the executable synthetic webhook → sync retry → ledger reconciliation demonstration and link it from the FinTech README/overview.
- [x] Verify current-main FinTech CI: [run #50749916775](https://github.com/blvxx/qa-engineering-labs/actions/runs/50749916775), SHA `8673bec684444a67840a37d5f046b1b64029c84f`; 23 API tests, 2 UI E2E tests, Compose smoke/recovery and report artifact all succeeded.
- [ ] Validate market demand with 15–20 individually selected integration agencies and SaaS companies. Do not mark the offer as commercially validated until at least one paid pilot is agreed and delivered.
- [ ] After a pilot, record the authorised environment, agreed scope, measured result and client-approved permission to publish any anonymised case study.

**Commercial validation boundary:** the synthetic demo proves the test/report workflow only. It does not show client adoption, revenue, demand, live PSP compatibility or production readiness.
