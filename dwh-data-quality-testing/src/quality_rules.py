"""Small, deterministic source checks for the invoice ETL lab."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

ALLOWED_CURRENCIES = {"RUB", "EUR", "USD"}
ALLOWED_STATUSES = {"paid", "unpaid", "overdue"}
REQUIRED_FIELDS = (
    "invoice_id",
    "customer_id",
    "invoice_date",
    "amount",
    "currency",
    "status",
    "source_updated_at",
)


def _finding(rule_id: str, details: str) -> dict[str, str]:
    return {"rule_id": rule_id, "status": "FAIL", "details": details}


def validate_source_rows(rows: Sequence[Mapping[str, object]]) -> list[dict[str, str]]:
    """Return actionable findings for the CSV source contract.

    This is deliberately a compact preflight for a one-off or scheduled load:
    it validates required fields, parseable typed fields, money precision,
    unique business keys and known domains before rows are promoted.
    """
    findings: list[dict[str, str]] = []
    invoice_ids = [
        value.strip()
        for row in rows
        if isinstance((value := row.get("invoice_id")), str) and value.strip()
    ]
    duplicates = sorted(
        invoice_id for invoice_id, count in Counter(invoice_ids).items() if count > 1
    )
    if duplicates:
        findings.append(_finding("DQ-002", f"Duplicate invoice IDs: {duplicates}"))

    for index, row in enumerate(rows, start=1):
        row_label = f"source row {index}"
        for field in REQUIRED_FIELDS:
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                findings.append(
                    _finding(
                        "DQ-003", f"{row_label}: required field '{field}' is blank"
                    )
                )

        invoice_date = row.get("invoice_date")
        if isinstance(invoice_date, str) and invoice_date.strip():
            try:
                date.fromisoformat(invoice_date.strip())
            except ValueError:
                findings.append(
                    _finding(
                        "DQ-003", f"{row_label}: invoice_date is not a valid ISO date"
                    )
                )

        updated_at = row.get("source_updated_at")
        if isinstance(updated_at, str) and updated_at.strip():
            try:
                parsed_timestamp = datetime.fromisoformat(updated_at.strip())
                if parsed_timestamp.utcoffset() is None:
                    raise ValueError("timezone offset is required")
            except ValueError:
                findings.append(
                    _finding(
                        "DQ-003",
                        f"{row_label}: source_updated_at must be an ISO timestamp with timezone",
                    )
                )

        try:
            amount = Decimal(str(row.get("amount")))
            if not amount.is_finite() or amount <= 0 or amount > Decimal("9999999999999999.99"):
                raise InvalidOperation
            if amount != amount.quantize(Decimal("0.01")):
                raise InvalidOperation
        except (InvalidOperation, TypeError, ValueError):
            findings.append(
                _finding(
                    "DQ-004",
                    f"{row_label}: amount must fit NUMERIC(18,2) and be exactly representable to 2 places",
                )
            )

        currency = str(row.get("currency") or "").strip().upper()
        if currency not in ALLOWED_CURRENCIES:
            findings.append(
                _finding("DQ-005", f"{row_label}: unsupported currency {currency!r}")
            )
        status = str(row.get("status") or "").strip().lower()
        if status not in ALLOWED_STATUSES:
            findings.append(
                _finding("DQ-005", f"{row_label}: unsupported status {status!r}")
            )
    return findings


def is_reconciled(source_count: int, target_count: int) -> bool:
    """Compare source and target row counts for one selected batch."""
    return source_count == target_count
