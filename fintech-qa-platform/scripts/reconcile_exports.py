"""Read-only provider-to-ledger CSV reconciliation for synthetic or sanitized exports."""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PROJECT_ROOT / "reports" / "export-reconciliation"
REQUIRED_COLUMNS = {"payment_id", "amount_minor", "currency"}
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")


def read_export(path: Path, label: str) -> list[dict[str, Any]]:
    """Read one CSV export and normalize its required fields."""
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError(f"{label} CSV has no header row.")

            if any(not isinstance(header, str) or not header.strip() for header in reader.fieldnames):
                raise ValueError(f"{label} CSV contains an empty column name.")
            normalized_headers = [header.strip().lower() for header in reader.fieldnames]
            if len(normalized_headers) != len(set(normalized_headers)):
                raise ValueError(f"{label} CSV contains duplicate column names.")

            missing = REQUIRED_COLUMNS - set(normalized_headers)
            if missing:
                raise ValueError(
                    f"{label} CSV is missing required columns: {', '.join(sorted(missing))}."
                )

            column_map = {
                normalized: original
                for normalized, original in zip(normalized_headers, reader.fieldnames, strict=True)
            }
            records: list[dict[str, Any]] = []

            for row_number, raw in enumerate(reader, start=2):
                if None in raw:
                    raise ValueError(f"{label} CSV row {row_number}: more values than header columns.")
                if not raw or all(value is None or not value.strip() for value in raw.values()):
                    continue

                payment_id = (raw.get(column_map["payment_id"]) or "").strip()
                amount_text = (raw.get(column_map["amount_minor"]) or "").strip()
                currency = (raw.get(column_map["currency"]) or "").strip().upper()

                if not payment_id:
                    raise ValueError(f"{label} CSV row {row_number}: payment_id is empty.")
                if not re.fullmatch(r"[0-9]+", amount_text):
                    raise ValueError(
                        f"{label} CSV row {row_number}: amount_minor must be a non-negative integer."
                    )
                if not CURRENCY_PATTERN.fullmatch(currency):
                    raise ValueError(
                        f"{label} CSV row {row_number}: currency must be a three-letter ASCII code."
                    )

                records.append(
                    {
                        "payment_id": payment_id,
                        "amount_minor": int(amount_text),
                        "currency": currency,
                        "row_number": row_number,
                    }
                )
    except OSError as exc:
        raise ValueError(f"Unable to read {label} CSV: {path}") from exc
    except csv.Error as exc:
        raise ValueError(f"Unable to parse {label} CSV: {path}") from exc

    return records


def _format_money(amount_minor: int, currency: str) -> str:
    """Format common two-decimal currencies; retain integer units for others."""
    if currency in {"RUB", "EUR", "USD", "GBP", "KZT", "UZS", "AMD", "KGS", "AZN", "BYN"}:
        sign = "-" if amount_minor < 0 else ""
        value = abs(amount_minor)
        return f"{sign}{value // 100}.{value % 100:02d} {currency}"
    return f"{amount_minor} {currency} minor units"


def _build_totals(
    provider_records: list[dict[str, Any]],
    ledger_records: list[dict[str, Any]],
) -> dict[str, dict[str, int]]:
    totals: dict[str, dict[str, int]] = {}

    for source_name, records in (
        ("provider_total_minor", provider_records),
        ("ledger_total_minor", ledger_records),
    ):
        for record in records:
            currency = record["currency"]
            if currency not in totals:
                totals[currency] = {
                    "provider_total_minor": 0,
                    "ledger_total_minor": 0,
                    "difference_minor": 0,
                    "provider_rows": 0,
                    "ledger_rows": 0,
                }
            totals[currency][source_name] += record["amount_minor"]
            row_key = "provider_rows" if source_name == "provider_total_minor" else "ledger_rows"
            totals[currency][row_key] += 1

    for amounts in totals.values():
        amounts["difference_minor"] = (
            amounts["provider_total_minor"] - amounts["ledger_total_minor"]
        )

    return dict(sorted(totals.items()))


def reconcile_exports(
    provider_records: list[dict[str, Any]],
    ledger_records: list[dict[str, Any]],
    data_classification: str = "synthetic",
) -> dict[str, Any]:
    """Compare provider settlement rows with ledger postings by payment identifier."""
    if data_classification not in {"synthetic", "sanitized"}:
        raise ValueError("data_classification must be 'synthetic' or 'sanitized'.")
    if not provider_records and not ledger_records:
        raise ValueError("At least one export must contain records.")

    provider_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    ledger_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in provider_records:
        provider_index[record["payment_id"]].append(record)
    for record in ledger_records:
        ledger_index[record["payment_id"]].append(record)

    payment_ids = sorted(set(provider_index) | set(ledger_index))
    payment_refs = {payment_id: f"PAY-{index:04d}" for index, payment_id in enumerate(payment_ids, 1)}
    findings: list[dict[str, Any]] = []
    matched_count = 0
    missing_provider_count = 0
    missing_ledger_count = 0
    duplicate_provider_count = 0
    duplicate_ledger_count = 0
    amount_mismatch_count = 0
    currency_mismatch_count = 0

    def add_finding(
        finding_type: str,
        severity: str,
        payment_id: str,
        provider_rows: list[dict[str, Any]],
        ledger_rows: list[dict[str, Any]],
        details: str,
    ) -> None:
        findings.append(
            {
                "id": f"REC-{len(findings) + 1:03d}",
                "type": finding_type,
                "severity": severity,
                "payment_ref": payment_refs[payment_id],
                "provider_row_refs": [f"provider:{row['row_number']}" for row in provider_rows],
                "ledger_row_refs": [f"ledger:{row['row_number']}" for row in ledger_rows],
                "provider_amount_minor": provider_rows[0]["amount_minor"] if len(provider_rows) == 1 else None,
                "provider_currency": provider_rows[0]["currency"] if len(provider_rows) == 1 else None,
                "ledger_amount_minor": ledger_rows[0]["amount_minor"] if len(ledger_rows) == 1 else None,
                "ledger_currency": ledger_rows[0]["currency"] if len(ledger_rows) == 1 else None,
                "details": details,
            }
        )

    for payment_id in payment_ids:
        provider_rows = provider_index.get(payment_id, [])
        ledger_rows = ledger_index.get(payment_id, [])

        if len(provider_rows) > 1:
            duplicate_provider_count += 1
            add_finding(
                "duplicate_provider_record",
                "high",
                payment_id,
                provider_rows,
                ledger_rows,
                "More than one provider row uses the same payment identifier; matching is ambiguous.",
            )
        if len(ledger_rows) > 1:
            duplicate_ledger_count += 1
            add_finding(
                "duplicate_ledger_record",
                "high",
                payment_id,
                provider_rows,
                ledger_rows,
                "More than one ledger row uses the same payment identifier; check for duplicate postings or a split-entry model.",
            )
        if len(provider_rows) > 1 or len(ledger_rows) > 1:
            continue

        if not provider_rows:
            missing_provider_count += 1
            add_finding(
                "missing_provider_record",
                "high",
                payment_id,
                provider_rows,
                ledger_rows,
                "A ledger posting exists without a matching provider settlement row.",
            )
            continue
        if not ledger_rows:
            missing_ledger_count += 1
            add_finding(
                "missing_ledger_record",
                "high",
                payment_id,
                provider_rows,
                ledger_rows,
                "A provider settlement row has no matching ledger posting.",
            )
            continue

        provider_row = provider_rows[0]
        ledger_row = ledger_rows[0]
        if provider_row["currency"] != ledger_row["currency"]:
            currency_mismatch_count += 1
            add_finding(
                "currency_mismatch",
                "high",
                payment_id,
                provider_rows,
                ledger_rows,
                "The provider and ledger records use different currency codes.",
            )
        elif provider_row["amount_minor"] != ledger_row["amount_minor"]:
            amount_mismatch_count += 1
            add_finding(
                "amount_mismatch",
                "medium",
                payment_id,
                provider_rows,
                ledger_rows,
                "The provider and ledger amounts differ.",
            )
        else:
            matched_count += 1

    totals_by_currency = _build_totals(provider_records, ledger_records)
    summary = {
        "provider_rows": len(provider_records),
        "ledger_rows": len(ledger_records),
        "unique_payment_ids": len(payment_ids),
        "matched_records": matched_count,
        "findings": len(findings),
        "missing_provider_records": missing_provider_count,
        "missing_ledger_records": missing_ledger_count,
        "duplicate_provider_ids": duplicate_provider_count,
        "duplicate_ledger_ids": duplicate_ledger_count,
        "amount_mismatches": amount_mismatch_count,
        "currency_mismatches": currency_mismatch_count,
    }

    return {
        "report_version": "1.0",
        "report_type": "provider_ledger_export_reconciliation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "data_classification": data_classification,
        "status": "ATTENTION_REQUIRED" if findings else "PASS",
        "summary": summary,
        "totals_by_currency": totals_by_currency,
        "findings": findings,
        "limitations": [
            "Payment identifiers are replaced with report references; original identifiers are not written to the report.",
            "One row per payment identifier per source is assumed. Split captures, fees, refunds or journal lines require a composite matching key and a separately agreed rule.",
            "A matching amount does not prove that the underlying transaction was authorised, settled or correctly classified.",
            "The tool reads CSV files only. It does not connect to a bank, payment provider, database or API and does not modify source files.",
            "For client work, export only the agreed fields, pseudonymise identifiers before analysis and run locally in an approved private workspace.",
        ],
    }


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Provider-to-ledger reconciliation report",
        "",
        f"**Result:** {report['status']}  ",
        f"**Generated (UTC):** {report['generated_at_utc']}  ",
        f"**Data classification:** {report['data_classification']}",
        "",
        "## Executive summary",
        "",
        f"- Provider rows: **{summary['provider_rows']}**",
        f"- Ledger rows: **{summary['ledger_rows']}**",
        f"- Matched records: **{summary['matched_records']}**",
        f"- Findings: **{summary['findings']}**",
        f"- Missing provider records: **{summary['missing_provider_records']}**",
        f"- Missing ledger records: **{summary['missing_ledger_records']}**",
        f"- Duplicate provider identifiers: **{summary['duplicate_provider_ids']}**",
        f"- Duplicate ledger identifiers: **{summary['duplicate_ledger_ids']}**",
        f"- Amount mismatches: **{summary['amount_mismatches']}**",
        f"- Currency mismatches: **{summary['currency_mismatches']}**",
        "",
        "## Totals by currency",
        "",
        "| Currency | Provider rows | Provider total | Ledger rows | Ledger total | Difference (provider − ledger) |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    for currency, totals in report["totals_by_currency"].items():
        lines.append(
            f"| {currency} | {totals['provider_rows']} | "
            f"{_format_money(totals['provider_total_minor'], currency)} | "
            f"{totals['ledger_rows']} | {_format_money(totals['ledger_total_minor'], currency)} | "
            f"{_format_money(totals['difference_minor'], currency)} |"
        )

    lines.extend(["", "## Findings", ""])
    if report["findings"]:
        for finding in report["findings"]:
            lines.append(
                f"- **{finding['id']} · {finding['severity'].upper()} · {finding['type']}** "
                f"({finding['payment_ref']}): {finding['details']} "
                f"Provider rows: {', '.join(finding['provider_row_refs']) or 'none'}; "
                f"ledger rows: {', '.join(finding['ledger_row_refs']) or 'none'}."
            )
    else:
        lines.append("No differences were found in the supplied exports.")

    lines.extend(["", "## Scope and limitations", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    lines.extend(
        [
            "",
            "## Recommended next action",
            "",
            "Investigate each finding against the source system using the row references. "
            "Confirm whether the difference is a missing posting, duplicate, amount mapping, "
            "currency mapping or an intentionally split accounting entry before changing data.",
            "",
        ]
    )
    return "\n".join(lines)


def render_html(report: dict[str, Any]) -> str:
    """Render a self-contained, offline HTML report with escaped dynamic values."""
    summary = report["summary"]

    def esc(value: Any) -> str:
        return html.escape(str(value), quote=True)

    status_class = "attention" if report["status"] == "ATTENTION_REQUIRED" else "pass"
    metric_items = [
        ("Provider rows", summary["provider_rows"]),
        ("Ledger rows", summary["ledger_rows"]),
        ("Matched", summary["matched_records"]),
        ("Findings", summary["findings"]),
    ]
    metrics_html = "\n".join(
        f'<article class="metric"><span>{esc(label)}</span><strong>{esc(value)}</strong></article>'
        for label, value in metric_items
    )

    total_rows: list[str] = []
    for currency, totals in report["totals_by_currency"].items():
        total_rows.append(
            "<tr>"
            f"<td>{esc(currency)}</td>"
            f"<td>{esc(totals['provider_rows'])}</td>"
            f"<td>{esc(_format_money(totals['provider_total_minor'], currency))}</td>"
            f"<td>{esc(totals['ledger_rows'])}</td>"
            f"<td>{esc(_format_money(totals['ledger_total_minor'], currency))}</td>"
            f"<td>{esc(_format_money(totals['difference_minor'], currency))}</td>"
            "</tr>"
        )

    findings_rows: list[str] = []
    for finding in report["findings"]:
        provider_refs = ", ".join(finding["provider_row_refs"]) or "none"
        ledger_refs = ", ".join(finding["ledger_row_refs"]) or "none"
        findings_rows.append(
            "<tr>"
            f"<td><strong>{esc(finding['id'])}</strong><br><span class=\"muted\">{esc(finding['payment_ref'])}</span></td>"
            f"<td><span class=\"severity {esc(finding['severity'])}\">{esc(finding['severity'].upper())}</span></td>"
            f"<td>{esc(finding['type'])}</td>"
            f"<td>{esc(finding['details'])}</td>"
            f"<td>{esc(provider_refs)}</td>"
            f"<td>{esc(ledger_refs)}</td>"
            "</tr>"
        )

    if not findings_rows:
        findings_rows.append('<tr><td colspan="6">No differences were found in the supplied exports.</td></tr>')

    limitations_html = "\n".join(f"<li>{esc(item)}</li>" for item in report["limitations"])
    generated = esc(report["generated_at_utc"])
    classification = esc(report["data_classification"])
    status = esc(report["status"])

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>Provider-to-ledger reconciliation report</title>
  <style>
    :root {{ font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; color: #17212b; background: #f3f6f9; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 32px 18px; }}
    main {{ max-width: 1120px; margin: 0 auto; }}
    header, section {{ background: #fff; border: 1px solid #dce4ec; border-radius: 14px; padding: 24px; margin-bottom: 18px; }}
    h1 {{ font-size: clamp(26px, 4vw, 36px); margin: 0 0 8px; letter-spacing: -.04em; }}
    h2 {{ font-size: 19px; margin: 0 0 16px; }}
    p, li {{ line-height: 1.55; }}
    .meta {{ color: #5d6b79; font-size: 13px; }}
    .status {{ display: inline-block; font-weight: 800; border-radius: 999px; padding: 7px 12px; font-size: 12px; }}
    .status.attention {{ color: #7a3512; background: #ffeddc; border: 1px solid #f3c6a0; }}
    .status.pass {{ color: #14532d; background: #dcfce7; border: 1px solid #a7e4ba; }}
    .metrics {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
    .metric {{ background: #f7f9fb; border: 1px solid #e1e8ef; border-radius: 10px; padding: 16px; }}
    .metric span {{ display: block; color: #5d6b79; font-size: 12px; }}
    .metric strong {{ display: block; font-size: 28px; margin-top: 5px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; vertical-align: top; border-bottom: 1px solid #e4eaf0; padding: 11px 9px; }}
    th {{ background: #f7f9fb; color: #425466; font-size: 11px; text-transform: uppercase; letter-spacing: .04em; }}
    .severity {{ display: inline-block; border-radius: 5px; padding: 3px 6px; background: #f1f5f9; font-size: 10px; font-weight: 800; }}
    .severity.high {{ color: #991b1b; background: #fee2e2; }}
    .severity.medium {{ color: #92400e; background: #fef3c7; }}
    .muted {{ color: #64748b; font-size: 11px; }}
    .notice {{ color: #536273; font-size: 12px; }}
    footer {{ color: #687787; font-size: 11px; padding: 8px 2px; }}
    @media (max-width: 760px) {{ body {{ padding: 15px 9px; }} header, section {{ padding: 17px; }} .metrics {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} section {{ overflow-x: auto; }} table {{ min-width: 650px; }} }}
    @media print {{ body {{ background: #fff; padding: 0; }} header, section {{ break-inside: avoid; border-color: #cbd5e1; }} .metrics {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }} }}
  </style>
</head>
<body>
<main>
  <header>
    <p class="meta">FINTECH SUPPORT &amp; QA · EXPORT RECONCILIATION</p>
    <h1>Provider-to-ledger reconciliation report</h1>
    <p><span class="status {status_class}">{status}</span></p>
    <p class="meta">Generated (UTC): {generated} · Data classification: {classification}</p>
  </header>
  <section>
    <h2>Executive summary</h2>
    <div class="metrics">{metrics_html}</div>
    <p class="notice">This report compares the supplied rows under the agreed matching key. It is not an accounting opinion or proof that the underlying transactions were authorised or settled.</p>
  </section>
  <section>
    <h2>Totals by currency</h2>
    <table>
      <thead><tr><th>Currency</th><th>Provider rows</th><th>Provider total</th><th>Ledger rows</th><th>Ledger total</th><th>Difference</th></tr></thead>
      <tbody>{''.join(total_rows)}</tbody>
    </table>
    <p class="notice">Totals are calculated independently by currency. Different currencies are never added into one grand total.</p>
  </section>
  <section>
    <h2>Findings</h2>
    <table>
      <thead><tr><th>Reference</th><th>Severity</th><th>Type</th><th>Details</th><th>Provider rows</th><th>Ledger rows</th></tr></thead>
      <tbody>{''.join(findings_rows)}</tbody>
    </table>
  </section>
  <section>
    <h2>Scope and limitations</h2>
    <ul>{limitations_html}</ul>
    <h2>Recommended next action</h2>
    <p>Investigate each finding against the source system using the row references. Confirm whether the difference is a missing posting, duplicate, amount mapping, currency mapping or an intentionally split accounting entry before changing any financial records.</p>
  </section>
  <footer>Generated locally from synthetic or pseudonymised CSV exports. Source files are read-only and are not embedded in this report.</footer>
</main>
</body>
</html>
"""


def write_report(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "export-reconciliation-report.json"
    markdown_path = output_dir / "export-reconciliation-report.md"
    html_path = output_dir / "export-reconciliation-report.html"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    html_path.write_text(render_html(report), encoding="utf-8")
    return json_path, markdown_path, html_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only provider-to-ledger CSV reconciliation; no network or writes."
    )
    parser.add_argument("--provider-csv", type=Path, required=True, help="Sanitized provider settlement CSV.")
    parser.add_argument("--ledger-csv", type=Path, required=True, help="Sanitized internal ledger CSV.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT, help="Private output directory.")
    parser.add_argument(
        "--data-classification",
        choices=("synthetic", "sanitized"),
        default="synthetic",
        help="Label the input data; client exports must be pseudonymised before use.",
    )
    args = parser.parse_args()

    try:
        provider = read_export(args.provider_csv, "Provider")
        ledger = read_export(args.ledger_csv, "Ledger")
        report = reconcile_exports(provider, ledger, args.data_classification)
        json_path, markdown_path, html_path = write_report(report, args.output_dir)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")

    print(f"Result: {report['status']}")
    print(f"Findings: {report['summary']['findings']}")
    print(f"JSON report: {json_path}")
    print(f"Markdown report: {markdown_path}")
    print(f"HTML report: {html_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
