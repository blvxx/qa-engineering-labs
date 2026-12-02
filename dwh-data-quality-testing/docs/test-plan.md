# DWH Data Quality & ETL Test Plan

## System and objective

The lab loads the committed synthetic invoice CSV into PostgreSQL Raw, normalizes it into Staging, promotes valid rows into Core, and refreshes a daily Mart. The plan focuses on the small set of checks that can stop a one-off or scheduled load from publishing incomplete or invalid data.

The database has no customer dimension. This lab checks that `customer_id` is present, but does not claim customer foreign-key validation.

## Test levels

| Group | Command | Environment | Coverage |
|---|---|---|---|
| Deterministic source checks | `pytest -q` | Python only; no database or network | Required fields, ISO date/timestamp parsing, finite decimal constraints, uniqueness, domains and count reconciliation |
| PostgreSQL integration | `pytest -m integration -q` | Fresh, disposable PostgreSQL database via `WAREHOUSE_DSN` | Raw → Staging → Core → Mart, group-level aggregate reconciliation, persisted DQ result and fail-closed promotion |

The integration test writes synthetic data and builds the staging and Mart tables. CI uses an ephemeral PostgreSQL service. For local execution, use the Docker Compose warehouse and do not point `WAREHOUSE_DSN` at a database containing data you need to preserve.

## Core test cases

| ID | Stage | Scenario | Expected result | Risk addressed |
|---|---|---|---|---|
| ETL-01 | Raw → Staging → Core → Mart | Load committed clean CSV | 8 rows; source/staging counts agree; total is `403250.00`; each Mart date/currency/status group matches Core | Lost, duplicated or mis-aggregated data |
| ETL-02 | Staging gate | Change synthetic row 1 currency to `BTC` | DQ-005 fails with row and invoice ID; Core remains unchanged | Invalid facts reaching downstream reporting |
| ETL-03 | Source preflight | Invalid date/timestamp, malformed amount or value outside `NUMERIC(18,2)` | Load fails before Raw insert with field-level DQ rule | Silent cast, date drift, overflow or numeric rounding |
| ETL-04 | Source preflight | Duplicate invoice key or blank required value | DQ-002/DQ-003 identify the key/field | Ambiguous key selection and unusable records |
| ETL-05 | Source preflight | Unsupported currency/status | DQ-005 reports the value and source row | Unexpected domain values in reports |
| ETL-06 | Reconciliation | Source/target count differs | DQ-001 records observed and expected counts | Partial ingestion |

## Failure evidence

For ETL-02 the integration test deliberately corrupts only synthetic staging data. The test asserts the diagnostic includes `DQ-005`, `row 1`, and `INV-1001`, and checks that the gate wrote a failed rule row to `dq.results`. It does not call `build_core` after the failed gate, mirroring the DAG dependency that prevents promotion.

## Known boundaries

- PostgreSQL CI integration verifies the SQL transformations on a small teaching dataset, not query performance or MPP behavior.
- Source preflight validates the input file before it is written to Raw; relational integrity to customer entities is outside the current model because no customer table exists.
- The committed sample has no personal data. Do not substitute production exports into this lab.
