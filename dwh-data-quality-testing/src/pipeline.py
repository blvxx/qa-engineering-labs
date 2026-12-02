import csv
import os
import uuid
from datetime import date
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

from quality_rules import validate_source_rows

ROOT = Path(__file__).resolve().parents[1]
DSN = os.getenv("WAREHOUSE_DSN", "postgresql://warehouse:warehouse_demo_only@localhost:5433/warehouse")

def connect():
    return psycopg2.connect(DSN)

def execute_sql_file(cursor, relative_path, params=None):
    cursor.execute((ROOT / relative_path).read_text(encoding="utf-8"), params or {})

def create_layers():
    with connect() as conn, conn.cursor() as cur:
        execute_sql_file(cur, "sql/00_create_layers.sql")

def ingest_source(batch_id=None, from_date=None, to_date=None):
    batch_id = batch_id or str(uuid.uuid4())
    start = date.fromisoformat(from_date) if from_date else None
    end = date.fromisoformat(to_date) if to_date else None
    if start and end and start > end:
        raise ValueError("from_date must be on or before to_date")
    with (ROOT / "data/source/invoices.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    findings = validate_source_rows(rows)
    if findings:
        raise ValueError(f"Source preflight failed; batch was not written: {findings}")
    if start:
        rows = [r for r in rows if date.fromisoformat(r["invoice_date"]) >= start]
    if end:
        rows = [r for r in rows if date.fromisoformat(r["invoice_date"]) <= end]
    values = [
        (batch_id, index, row["invoice_id"], row["customer_id"], row["invoice_date"],
         row["amount"], row["currency"], row["status"], row["source_updated_at"])
        for index, row in enumerate(rows, start=1)
    ]
    with connect() as conn, conn.cursor() as cur:
        # Re-running the same Airflow batch replaces that batch, not appends duplicates.
        cur.execute("DELETE FROM raw.invoice_events WHERE batch_id = %s::uuid", (batch_id,))
        if values:
            execute_values(
                cur,
                """INSERT INTO raw.invoice_events
                (batch_id, source_row, invoice_id, customer_id, invoice_date, amount, currency, status, source_updated_at)
                VALUES %s""",
                values,
            )
    return batch_id, len(rows)

def build_staging(batch_id):
    with connect() as conn, conn.cursor() as cur:
        execute_sql_file(cur, "sql/01_build_staging.sql", {"batch_id": batch_id})

def _record_checks(cur, checks):
    run_id = str(uuid.uuid4())
    for rule, passed, observed, expected, details in checks:
        cur.execute(
            """INSERT INTO dq.results
            (run_id, rule_id, status, observed_value, expected_value, details)
            VALUES (%s, %s, %s, %s, %s, %s)""",
            (run_id, rule, "PASS" if passed else "FAIL", str(observed), str(expected), details),
        )
    return run_id

def staging_quality_gate(batch_id):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM raw.invoice_events WHERE batch_id = %s::uuid", (batch_id,))
        raw_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM staging.invoices WHERE batch_id = %s::uuid", (batch_id,))
        stage_count = cur.fetchone()[0]
        cur.execute("""SELECT COUNT(*) FROM (
            SELECT invoice_id FROM staging.invoices WHERE batch_id = %s::uuid
            GROUP BY invoice_id HAVING COUNT(*) > 1
        ) d""", (batch_id,))
        duplicates = cur.fetchone()[0]
        invalid_categories = [
            ("DQ-003", "required fields", "NULLIF(TRIM(invoice_id), '') IS NULL OR NULLIF(TRIM(customer_id), '') IS NULL OR invoice_date IS NULL OR source_updated_at IS NULL"),
            ("DQ-004", "amount", "amount IS NULL OR amount <= 0 OR amount = 'NaN'::numeric"),
            ("DQ-005", "currency/status domain", "currency IS NULL OR status IS NULL OR currency NOT IN ('RUB', 'EUR', 'USD') OR status NOT IN ('paid', 'unpaid', 'overdue')"),
        ]
        invalid_checks = []
        for rule_id, label, predicate in invalid_categories:
            cur.execute(
                f"SELECT COUNT(*) FROM staging.invoices WHERE batch_id = %s::uuid AND ({predicate})",
                (batch_id,),
            )
            count = cur.fetchone()[0]
            cur.execute(
                f"""SELECT COALESCE(string_agg(
                    'row ' || source_row::text || ' invoice ' || COALESCE(invoice_id, '<blank>'),
                    ', ' ORDER BY source_row
                ), '') FROM (
                    SELECT source_row, invoice_id FROM staging.invoices
                    WHERE batch_id = %s::uuid AND ({predicate})
                    ORDER BY source_row LIMIT 5
                ) sample_rows""",
                (batch_id,),
            )
            samples = cur.fetchone()[0]
            invalid_checks.append((rule_id, count == 0, count, 0, f"Invalid {label}; {samples or 'no offending rows'}"))
        cur.execute("""SELECT COALESCE(string_agg(invoice_id, ', ' ORDER BY invoice_id), '')
            FROM (SELECT invoice_id FROM staging.invoices WHERE batch_id = %s::uuid
                  GROUP BY invoice_id HAVING COUNT(*) > 1) duplicates""", (batch_id,))
        duplicate_samples = cur.fetchone()[0]
        checks = [
            ("DQ-001", raw_count == stage_count, raw_count, stage_count, f"Raw rows={raw_count}; staging rows={stage_count} for batch {batch_id}"),
            ("DQ-002", duplicates == 0, duplicates, 0, f"Duplicate staging invoice keys: {duplicate_samples or 'none'}"),
            *invalid_checks,
        ]
        run_id = _record_checks(cur, checks)
    failures = [item for item in checks if not item[1]]
    if failures:
        raise RuntimeError(f"Pre-promotion DQ gate failed: {failures}")
    return {"run_id": run_id, "checks": len(checks), "status": "PASS"}

def build_core():
    with connect() as conn, conn.cursor() as cur:
        execute_sql_file(cur, "sql/02_build_core.sql")

def build_mart():
    with connect() as conn, conn.cursor() as cur:
        execute_sql_file(cur, "sql/03_build_mart.sql")

def quality_gate(batch_id):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM raw.invoice_events WHERE batch_id = %s::uuid", (batch_id,))
        source_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM staging.invoices WHERE batch_id = %s::uuid", (batch_id,))
        staging_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM (SELECT invoice_id FROM core.invoices GROUP BY invoice_id HAVING COUNT(*) > 1) d")
        duplicates = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(amount_total), 0) FROM mart.daily_invoice_summary")
        mart_total = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(amount), 0) FROM core.invoices")
        core_total = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(invoice_count), 0) FROM mart.daily_invoice_summary")
        mart_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM core.invoices")
        core_count = cur.fetchone()[0]
        cur.execute("""SELECT COUNT(*) FROM (
            SELECT COALESCE(c.invoice_date, m.invoice_date) AS invoice_date,
                   COALESCE(c.currency, m.currency) AS currency,
                   COALESCE(c.status, m.status) AS status
            FROM (
                SELECT invoice_date, currency, status, COUNT(*) AS invoice_count,
                       SUM(amount) AS amount_total
                FROM core.invoices GROUP BY invoice_date, currency, status
            ) c
            FULL OUTER JOIN mart.daily_invoice_summary m
              ON m.invoice_date = c.invoice_date
             AND m.currency = c.currency
             AND m.status = c.status
            WHERE c.invoice_date IS NULL OR m.invoice_date IS NULL
               OR c.invoice_count <> m.invoice_count
               OR c.amount_total <> m.amount_total
        ) mismatched_groups""")
        group_mismatches = cur.fetchone()[0]
        checks = [
            ("DQ-001", source_count == staging_count, source_count, staging_count, "Raw-to-staging count"),
            ("DQ-006", duplicates == 0, duplicates, 0, "Core key uniqueness"),
            ("DQ-007-amount", mart_total == core_total, mart_total, core_total, "Mart-to-core amount reconciliation"),
            ("DQ-007-count", mart_count == core_count, mart_count, core_count, "Mart-to-core count reconciliation"),
            ("DQ-007-groups", group_mismatches == 0, group_mismatches, 0, "Per-date/currency/status Mart groups match Core counts and totals"),
        ]
        run_id = _record_checks(cur, checks)
    failures = [item for item in checks if not item[1]]
    if failures:
        raise RuntimeError(f"Final DWH quality gate failed: {failures}")
    return {"run_id": run_id, "checks": len(checks), "status": "PASS"}

def run_pipeline():
    create_layers()
    batch_id, source_count = ingest_source()
    build_staging(batch_id)
    staging_quality_gate(batch_id)
    build_core()
    build_mart()
    return {"batch_id": batch_id, "source_rows": source_count, **quality_gate(batch_id)}

if __name__ == "__main__":
    print(run_pipeline())
