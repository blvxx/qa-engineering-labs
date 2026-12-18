# QA Engineering Labs — development plan

**Plan date:** 2026-12-18

## P0 — test inventory and evidence

- [ ] Add an automated inventory of child projects, dependencies, test commands and CI workflows.
- [ ] Generate a current CI evidence summary with commit SHA and run URL for each child, distinguishing historical from current-main results.
- [ ] Reconcile all root README test counts with actual declarations and recent successful runs; E2E counts and workflow links were corrected in this pass.
- [x] Keep mobile/TV design checklists visibly separate from physical-device results.
- [x] Replace stale Playwright repository/workflow links with the current Todo and Workboard workflow entry points.

## P1 — deepen transactional and data quality coverage

- [ ] FinTech: add failure-path tests for duplicate webhook, partial DB failure and ledger reconciliation.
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

**Definition of done:** each child has reproducible setup/tests and published QA claims link to current evidence.
