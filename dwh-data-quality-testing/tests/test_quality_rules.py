"""Deterministic source-to-staging preflight checks using synthetic rows."""

from __future__ import annotations

import pytest

from quality_rules import is_reconciled, validate_source_rows


def valid_row(**changes: object) -> dict[str, object]:
    row: dict[str, object] = {
        "invoice_id": "INV-1",
        "customer_id": "CUST-1",
        "invoice_date": "2026-11-01",
        "amount": "100.00",
        "currency": "RUB",
        "status": "paid",
        "source_updated_at": "2026-11-02T10:00:00+00:00",
    }
    row.update(changes)
    return row


def test_valid_synthetic_source_row_passes_preflight() -> None:
    assert validate_source_rows([valid_row()]) == []


def test_duplicate_invoice_key_is_reported_with_the_key() -> None:
    findings = validate_source_rows(
        [valid_row(invoice_id=" INV-1 "), valid_row(invoice_id="INV-1")]
    )

    assert findings == [
        {
            "rule_id": "DQ-002",
            "status": "FAIL",
            "details": "Duplicate invoice IDs: ['INV-1']",
        }
    ]


@pytest.mark.parametrize(
    "amount",
    ["", "NaN", "Infinity", "0", "-0.01", "1.234", "99999999999999999", "not-money"],
)
def test_invalid_amount_conversion_is_reported_with_row_and_field(amount: str) -> None:
    findings = validate_source_rows([valid_row(amount=amount)])

    assert any(
        item["rule_id"] == "DQ-004"
        and "source row 1" in item["details"]
        and "amount" in item["details"]
        for item in findings
    )


def test_required_and_date_fields_report_what_needs_correction() -> None:
    findings = validate_source_rows(
        [
            valid_row(
                customer_id=" ",
                invoice_date="31/11/2026",
                source_updated_at="2026-11-02T10:00:00",
            )
        ]
    )
    messages = [item["details"] for item in findings if item["rule_id"] == "DQ-003"]

    assert any("customer_id" in message and "blank" in message for message in messages)
    assert any(
        "invoice_date" in message and "ISO date" in message for message in messages
    )
    assert any(
        "source_updated_at" in message and "timezone" in message for message in messages
    )


def test_unknown_currency_and_status_are_reported_separately() -> None:
    findings = validate_source_rows([valid_row(currency="BTC", status="pending")])
    domain_findings = [item for item in findings if item["rule_id"] == "DQ-005"]

    assert len(domain_findings) == 2
    assert any("currency 'BTC'" in item["details"] for item in domain_findings)
    assert any("status 'pending'" in item["details"] for item in domain_findings)


def test_batch_count_reconciliation_detects_missing_or_extra_rows() -> None:
    assert is_reconciled(8, 8)
    assert not is_reconciled(8, 7)
    assert not is_reconciled(8, 9)


def test_amount_with_trailing_zero_is_exact_at_target_precision() -> None:
    assert validate_source_rows([valid_row(amount="1.230")]) == []
