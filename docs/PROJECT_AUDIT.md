# QA Engineering Labs — project audit

**Audit date:** 2026-12-18

## Current shape

A QA monorepo with five isolated local labs — Python API Automation, Booking API contract testing, Checkout browser regression, a FinTech payment/ledger sandbox, and DWH data-quality testing — plus mobile/TV test-design materials. The separate Todo/Workboard cross-browser automation project is linked as an external supporting repository.

Each child project owns its own dependencies, setup instructions, services and CI workflow. The root repository is an index and inventory, not a combined test runner.

## Machine-readable project inventory

- `qa-project-inventory.json` maps each local lab to its directory, README, dependency file, workflow, runtime versions, services, test commands and scope boundary.
- The separate E2E Automation repository is explicitly marked as supporting/external rather than being presented as a local child project.
- `scripts/validate_qa_inventory.py` checks unique IDs and project paths, path containment, README/requirements/workflow existence, workflow ownership/path triggers, command declarations, data boundaries and synchronization of documented evidence summaries. A standard-library regression suite also covers strict schema-version typing and symlink-loop handling; inventory CI runs these tests before the structural check.
- [Inventory CI run](https://github.com/blvxx/qa-engineering-labs/actions/runs/50285990810) passed on commit `ed3303f0`. It validates metadata consistency only; it does not install dependencies or execute the child suites. The validator and manifest were unchanged in subsequent commits.

## Verified test evidence and boundaries

| Lab | Last verified successful run | Revision tested | Code-path check against current main |
|---|---|---|---|
| Python API Automation | [CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/49512840956) | `c8e9b3a7` | No changes under `api-automation/` after the run. |
| Booking API QA | [CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/49512737140) | `bb0d216c` | No changes under `qa-cases/api-contract-negative/` after the run. |
| Checkout Regression | [CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/49512745508) | `41dedc28` | No changes under `qa-cases/checkout-regression/` after the run. |
| FinTech QA Platform | [Current-main CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/50286194666) | `69837cd0` | Quality, Docker Compose smoke and UI E2E jobs all passed. |
| DWH Data Quality | [Current-main CI](https://github.com/blvxx/qa-engineering-labs/actions/runs/50287063224) | `2e9851a3` | PostgreSQL pipeline, DQ gates and unit tests all passed. |

The last comparison checks the relevant child directory, not every file in the monorepo. The table deliberately names the commit tested and does not imply that these workflows ran on the latest root documentation commit.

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
3. **Some evidence is historical.** API, Booking, Checkout and DWH references identify the last successful run on an unchanged child code path, not a new run on the latest root commit.
4. **Design-only extensions** (dbt/Cube/mobile device matrices) must not be presented as implemented or physically verified.
5. **Evidence conventions differ across children.** Standardize report naming and reviewer paths without merging environments.
6. **FinTech and DWH negative paths** should remain tied to business invariants, replay semantics and reconciliation.

## Priority

1. Add a read-only current-CI evidence summary that resolves exact run SHA, job conclusions and artifacts without changing child project environments.
2. Derive or cross-check documented test counts against test collection/report output, where this can be done without running every child suite in one environment.
3. Deepen FinTech/DWH negative paths and keep each flagship lab independently reproducible from its README.
