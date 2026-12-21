import csv

import pytest

from scripts.reconcile_exports import (
    read_export,
    reconcile_exports,
    render_html,
    render_markdown,
    write_report,
)


def records(items):
    return [
        {
            "payment_id": payment_id,
            "amount_minor": amount,
            "currency": currency,
            "row_number": index + 2,
        }
        for index, (payment_id, amount, currency) in enumerate(items)
    ]


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["payment_id", "amount_minor", "currency"])
        writer.writeheader()
        writer.writerows(rows)


def test_matching_records_pass_and_totals_are_reported_per_currency():
    report = reconcile_exports(
        records([("p1", 12500, "RUB"), ("p2", 3500, "KZT")]),
        records([("p1", 12500, "RUB"), ("p2", 3500, "KZT")]),
    )

    assert report["status"] == "PASS"
    assert report["summary"]["matched_records"] == 2
    assert report["summary"]["findings"] == 0
    assert report["totals_by_currency"]["RUB"]["difference_minor"] == 0
    assert report["totals_by_currency"]["KZT"]["difference_minor"] == 0


def test_currency_totals_are_never_combined_into_a_misleading_grand_total():
    report = reconcile_exports(
        records([("rub-1", 10000, "RUB"), ("kzt-1", 10000, "KZT")]),
        records([("rub-1", 10000, "RUB"), ("kzt-1", 9000, "KZT")]),
    )

    assert set(report["totals_by_currency"]) == {"RUB", "KZT"}
    assert report["totals_by_currency"]["RUB"]["difference_minor"] == 0
    assert report["totals_by_currency"]["KZT"]["difference_minor"] == 1000
    markdown = render_markdown(report)
    assert "| RUB |" in markdown
    assert "| KZT |" in markdown
    assert "grand total" not in markdown.lower()


def test_amount_mismatch_is_a_finding_without_exposing_payment_identifier():
    report = reconcile_exports(
        records([("secret-payment-123", 6900, "RUB")]),
        records([("secret-payment-123", 6800, "RUB")]),
    )

    assert report["status"] == "ATTENTION_REQUIRED"
    assert report["findings"][0]["type"] == "amount_mismatch"
    assert report["findings"][0]["payment_ref"] == "PAY-0001"
    assert "secret-payment-123" not in str(report)
    assert report["findings"][0]["provider_row_refs"] == ["provider:2"]
    assert report["findings"][0]["ledger_row_refs"] == ["ledger:2"]


def test_missing_provider_and_missing_ledger_rows_are_separate_findings():
    report = reconcile_exports(
        records([("provider-only", 1000, "RUB")]),
        records([("ledger-only", 1000, "RUB")]),
    )

    finding_types = {item["type"] for item in report["findings"]}
    assert finding_types == {"missing_provider_record", "missing_ledger_record"}
    assert report["summary"]["missing_provider_records"] == 1
    assert report["summary"]["missing_ledger_records"] == 1


def test_duplicate_ids_are_not_silently_overwritten():
    report = reconcile_exports(
        records([("p1", 1000, "RUB"), ("p1", 1000, "RUB")]),
        records([("p1", 1000, "RUB")]),
    )

    assert report["summary"]["duplicate_provider_ids"] == 1
    assert report["findings"][0]["type"] == "duplicate_provider_record"
    assert report["status"] == "ATTENTION_REQUIRED"


def test_currency_mismatch_is_not_treated_as_an_amount_match():
    report = reconcile_exports(
        records([("p1", 10000, "RUB")]),
        records([("p1", 10000, "KZT")]),
    )

    assert report["findings"][0]["type"] == "currency_mismatch"
    assert report["summary"]["currency_mismatches"] == 1


def test_rejects_empty_both_sources():
    with pytest.raises(ValueError, match="At least one export"):
        reconcile_exports([], [])


def test_rejects_unknown_data_classification():
    with pytest.raises(ValueError, match="data_classification"):
        reconcile_exports(records([("p1", 100, "RUB")]), [], "production")


def test_csv_reader_accepts_utf8_bom_and_normalizes_headers(tmp_path):
    path = tmp_path / "provider.csv"
    path.write_text(
        "\ufeffPayment_ID, Amount_Minor , Currency \np1,12500,rub\n",
        encoding="utf-8",
    )

    loaded = read_export(path, "Provider")
    assert loaded[0]["payment_id"] == "p1"
    assert loaded[0]["amount_minor"] == 12500
    assert loaded[0]["currency"] == "RUB"


@pytest.mark.parametrize(
    ("header", "row", "error"),
    [
        ("payment_id,amount_minor,currency", "p1,-1,RUB", "amount_minor"),
        ("payment_id,amount_minor,currency", "p1,1.25,RUB", "amount_minor"),
        ("payment_id,amount_minor,currency", "p1,100,US", "currency"),
        ("payment_id,amount_minor", "p1,100", "missing required columns"),
    ],
)
def test_csv_reader_rejects_invalid_input(tmp_path, header, row, error):
    path = tmp_path / "invalid.csv"
    path.write_text(f"{header}\n{row}\n", encoding="utf-8")

    with pytest.raises(ValueError, match=error):
        read_export(path, "Provider")


def test_write_report_creates_json_and_markdown_without_raw_payment_ids(tmp_path):
    report = reconcile_exports(
        records([("real-id-that-must-not-leak", 1000, "RUB")]),
        records([("real-id-that-must-not-leak", 900, "RUB")]),
        data_classification="sanitized",
    )

    json_path, markdown_path, html_path = write_report(report, tmp_path / "out")
    assert json_path.is_file()
    assert markdown_path.is_file()
    assert html_path.is_file()
    assert "sanitized" in json_path.read_text(encoding="utf-8")
    assert "real-id-that-must-not-leak" not in json_path.read_text(encoding="utf-8")
    assert "PAY-0001" in markdown_path.read_text(encoding="utf-8")
    html_report = html_path.read_text(encoding="utf-8")
    assert "PAY-0001" in html_report
    assert "real-id-that-must-not-leak" not in html_report
    assert '<html lang="en">' in html_report


def test_html_report_escapes_dynamic_finding_content():
    report = reconcile_exports(
        records([("p1", 1000, "RUB")]),
        records([("p1", 900, "RUB")]),
    )
    report["findings"][0]["details"] = "<script>alert('x')</script>"

    rendered = render_html(report)

    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "ATTENTION_REQUIRED" in rendered
