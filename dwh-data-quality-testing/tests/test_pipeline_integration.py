"""One compact PostgreSQL run proving ETL success and fail-closed promotion."""

from __future__ import annotations

import os
from decimal import Decimal

import pytest

from pipeline import (
    build_core,
    build_mart,
    build_staging,
    connect,
    create_layers,
    ingest_source,
    quality_gate,
    staging_quality_gate,
)

pytestmark = pytest.mark.integration
BATCH_ID = "3c863180-0c1e-5d04-bc7a-6c8c0ab6f13e"
DEFECT_BATCH_ID = "f5382937-d26a-58ec-83f8-d3e784686e8b"


def test_etl_reconciles_clean_batch_and_blocks_invalid_staging_row() -> None:
    if not os.getenv("WAREHOUSE_DSN"):
        pytest.skip("Set WAREHOUSE_DSN to an empty, disposable PostgreSQL database")

    create_layers()
    batch_id, source_rows = ingest_source(batch_id=BATCH_ID)
    build_staging(batch_id)
    pre_promotion = staging_quality_gate(batch_id)
    build_core()
    build_mart()
    final = quality_gate(batch_id)

    assert source_rows == 8
    assert pre_promotion["status"] == "PASS"
    assert final["status"] == "PASS"
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*), SUM(amount) FROM core.invoices")
        core_count, core_total = cursor.fetchone()
        cursor.execute(
            "SELECT SUM(invoice_count), SUM(amount_total) FROM mart.daily_invoice_summary"
        )
        mart_count, mart_total = cursor.fetchone()
    assert core_count == mart_count == 8
    assert core_total == mart_total == Decimal("403250.00")

    # Inject a synthetic domain defect after staging. The gate must diagnose it
    # and stop before the core promotion step is called.
    defect_batch, _ = ingest_source(batch_id=DEFECT_BATCH_ID)
    build_staging(defect_batch)
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            """UPDATE staging.invoices SET currency = 'BTC'
               WHERE batch_id = %s::uuid AND source_row = 1""",
            (defect_batch,),
        )
    with pytest.raises(
        RuntimeError, match=r"DQ-005.*currency/status domain.*row 1 invoice INV-1001"
    ):
        staging_quality_gate(defect_batch)

    with connect() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM core.invoices")
        assert cursor.fetchone()[0] == 8
        cursor.execute(
            """SELECT COUNT(*) FROM dq.results
               WHERE rule_id = 'DQ-005' AND status = 'FAIL'"""
        )
        assert cursor.fetchone()[0] == 1
