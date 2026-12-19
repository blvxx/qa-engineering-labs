# DWH Data Quality & ETL Testing Platform

[![DWH Data Quality CI](https://github.com/blvxx/qa-engineering-labs/actions/workflows/dwh-quality.yml/badge.svg)](https://github.com/blvxx/qa-engineering-labs/actions/workflows/dwh-quality.yml)

> Independent portfolio lab using synthetic invoice data. Not a production bank/DWH implementation and not prior commercial Airflow or Cube experience.

**Target roles:** QA Engineer · Data QA · ETL QA · Integration QA · Python QA Automation

A reproducible mini data warehouse demonstrating layered modelling, Airflow orchestration, SQL/Python checks and source-to-target reconciliation.

## Architecture

~~~mermaid
flowchart LR
 A[CSV Source] --> B[Raw] --> C[Staging] --> D[Core] --> E[Data Mart]
 F[Airflow DAG] -. orchestrates .-> B
 F -.-> C
 F -.-> D
 F -.-> E
 F --> G[Quality Gates]
~~~

- Raw: source batches with batch and row lineage.
- Staging: typed, normalised records.
- Core: current invoice entities.
- Mart: daily aggregates by currency and status.
- DQ: selected-batch row counts, uniqueness, required values, typed-field preflight, domain values and mart reconciliation by aggregate group.

## Implemented

- PostgreSQL raw/staging/core/mart/DQ schemas.
- Python ingestion and SQL transformations.
- Airflow DAG with pre-promotion validation, retries and a final reconciliation gate.
- Deterministic batch ID for safe task retry/replay.
- 14 deterministic Python tests for duplicate keys, required fields, ISO date/timestamp parsing, finite decimal precision, domain values and source/target count reconciliation.
- One PostgreSQL integration test that runs the clean synthetic source through Raw → Staging → Core → Mart, checks the count and total (`8` rows; `403250.00`), then injects a bad currency and verifies DQ-005 blocks Core promotion with a row-level diagnostic.
- GitHub Actions workflow against PostgreSQL.
- Synthetic source data and documented negative cases.

Cube REST API and dbt are extension points documented separately, not deployed components in this release.

## Run locally

Requirements: Docker Engine/Desktop and Docker Compose v2.

~~~bash
docker compose up -d warehouse
docker compose run --rm pipeline
~~~

Start Airflow:

~~~bash
docker compose up -d airflow
~~~

Open http://127.0.0.1:8080. Airflow standalone prints its generated local admin password in startup logs. Trigger DAG **dwh_data_quality_pipeline**. For a date-slice replay, provide from_date and to_date in DAG run configuration as ISO dates (YYYY-MM-DD). Do not expose this demo stack publicly.

Run unit tests:

~~~bash
python -m venv .venv
pip install -r requirements.txt
PYTHONPATH=src pytest -q
~~~

The default test command is deterministic and does not connect to PostgreSQL. To run the end-to-end DWH scenario, use a fresh, disposable warehouse. The integration case writes synthetic rows and rebuilds the staging and Mart tables:

~~~bash
docker compose up -d warehouse
docker compose run --rm pipeline sh -c "pip install --no-cache-dir -r requirements.txt && pytest -m integration -q"
~~~

CI runs the same integration case against an ephemeral PostgreSQL 16 service. The test deliberately mutates one synthetic staging row (`currency='BTC'`) to prove that the gate records DQ-005 and stops before promotion.

## Quality rules

| Rule | Check | Expected |
|---|---|---|
| DQ-001 | Raw/staging row counts | Equal for selected batch |
| DQ-002 | Staging invoice-key uniqueness | Duplicates block core promotion |
| DQ-003 | Required identifiers/dates | No NULL/blank required values |
| DQ-004 | Amount | Positive value representable as `NUMERIC(18,2)` without rounding |
| DQ-005 | Currency/status | Non-null and allow-listed values |
| DQ-006 | Core uniqueness | One row per invoice ID |
| DQ-007 | Mart/core reconciliation | Counts, totals and each date/currency/status group match |
| DQ-008 | Idempotency | Reprocessing does not duplicate core keys |

## Test evidence and risk rationale

| Check | Risk detected | Why it matters |
|---|---|---|
| Schema / required fields | Missing identifiers, dates or source timestamps | Prevents unusable records from reaching the current-state model |
| Type conversion | Invalid ISO date/timestamp or malformed amount | Catches conversion failures and silent numeric rounding before promotion |
| Uniqueness | Duplicate invoice keys in the batch | Prevents ambiguous current-record selection |
| Domain and business limits | Unknown status/currency, non-positive or over-precision amount | Blocks invalid business facts from polluting Core and Mart |
| Reconciliation | Lost/extra rows or altered grouped totals | Detects incomplete loads and aggregates that cancel out at grand-total level |
| Fail-closed gate | Invalid staging row reaches Core | Keeps a bad transient pipeline run from contaminating downstream outputs |

See [test plan](docs/test-plan.md), [test scenarios](docs/test-scenarios.md), [source-to-target mapping](docs/source-to-target.md), [Airflow recovery notes](docs/airflow-recovery.md) and [Cube extension design](docs/olap-cube-extension.md).


## Verified CI evidence

**Verified code revision:** `3c4ed81c` — [DWH Data Quality CI run 50456044786](https://github.com/blvxx/qa-engineering-labs/actions/runs/50456044786). The workflow compiled source and DAG code, ran PostgreSQL 16 pipeline gates, passed 14 deterministic tests and passed one PostgreSQL integration test covering grouped reconciliation and a fail-closed DQ-005 promotion gate. [Workflow history](https://github.com/blvxx/qa-engineering-labs/actions/workflows/dwh-quality.yml). Check the linked workflow for the actual status of each revision.

## Limitations

Synthetic data only; one PostgreSQL instance represents logical DWH layers; teaching-scale batch, not an MPP benchmark. There is no customer dimension, so customer foreign-key integrity is not modeled; required customer identifiers are checked instead. The date-slice replay demonstrates orchestration parameters, not a production CDC strategy. Cube and dbt are design-only future extensions. Demo credentials must never be reused in production.


The PostgreSQL integration and unit-test workflow is defined in [.github/workflows/dwh-quality.yml](../.github/workflows/dwh-quality.yml).
