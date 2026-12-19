# AGENTS.md — QA Engineering Labs

## Repository role
A monorepo of independent QA automation and data-quality case studies. Each child project has its own dependencies, service topology and test command. Do not install or run all child requirements in one shared environment by default.

## First reads
Read root README.md, qa-project-inventory.json and qa-engineering-strategy.md. Then read the selected child README, test plan, pytest config, requirements and associated workflow in .github/workflows/.

## Child project map
- api-automation/: Python HTTP client/pytest REST suite, schemas and Postman materials.
- qa-cases/api-contract-negative/: contract, validation, authorization and idempotency cases.
- qa-cases/checkout-regression/: Playwright checkout regression scenarios.
- fintech-qa-platform/: FastAPI/payment-ledger sandbox with PostgreSQL, integration, observability and UI E2E.
- dwh-data-quality-testing/: Airflow/PostgreSQL layered DWH, SQL/Python checks and reconciliation.
- docs/: quality gate diagrams and evidence maps.
- Root markdown files: strategy, commercial casebook and mobile/TV test-design checklist.

## Rules
- Keep tests risk-based and traceable to requirements/business invariants.
- Use synthetic fixtures; never commit real tokens, payment data, personal data or client environments.
- For payment/ledger workflows, test invariants (idempotency, balanced entries, atomicity, authorization), not only HTTP status.
- For DWH tests, preserve source-to-mart provenance, data-quality gate ordering, replay/idempotency and reconciliation semantics.
- API live tests must stay opt-in and excluded from the deterministic default suite; ordinary CI must not depend on the public JSONPlaceholder service.
- DWH PostgreSQL integration tests must use an explicitly disposable database; keep source preflight and the fail-closed pre-promotion quality gate intact.
- Do not claim physical mobile/TV testing unless device/build/OS results are documented.
- Avoid brittle selectors and non-deterministic browser tests; retain traces/screenshots as CI artifacts where appropriate.
- Every known defect should have a reproducible case and regression test where automation is practical.
- Update root README counts and CI links only from successful current runs.

## Verification
Execute only the selected child project's test instructions unless the task explicitly asks for a full matrix. Record exact workflow, Python/Node version, services and result. Run `python scripts/validate_qa_inventory.py` after changing child paths, dependency ownership, workflow triggers or published evidence summaries. Root README is an index, not a universal test runner; never install every child dependency into one shared environment.
