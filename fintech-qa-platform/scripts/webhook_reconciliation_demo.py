"""Generate a deterministic, synthetic webhook-to-ledger QA report."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCENARIO = PROJECT_ROOT / "scenarios" / "webhook-reconciliation" / "scenario.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "reports" / "webhook-reconciliation-demo"
RETRYABLE_HTTP_STATUSES = frozenset({408, 425, 429, 500, 502, 503, 504})
MAX_SYNC_ATTEMPTS = 3


def load_scenario(path: Path = DEFAULT_SCENARIO) -> dict[str, Any]:
    """Load a local JSON scenario; no network or external services are used."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"Unable to read scenario file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Scenario file is not valid JSON: {path}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Scenario root must be a JSON object.")
    return payload


def _validate_amount(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer in minor currency units.")
    return value


def _money_index(records: Any, label: str) -> dict[str, dict[str, Any]]:
    if not isinstance(records, list):
        raise ValueError(f"{label} must be an array.")
    indexed: dict[str, dict[str, Any]] = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError(f"Every {label} item must be an object.")
        payment_id = record.get("payment_id")
        currency = record.get("currency")
        if not isinstance(payment_id, str) or not payment_id.strip():
            raise ValueError(f"{label} items require a non-empty payment_id.")
        if not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha():
            raise ValueError(f"{label} items require a three-letter currency code.")
        if payment_id in indexed:
            raise ValueError(f"Duplicate payment_id in {label}: {payment_id}")
        indexed[payment_id] = {
            "amount_minor": _validate_amount(record.get("amount_minor"), f"{label}.{payment_id}.amount_minor"),
            "currency": currency.upper(),
        }
    return indexed


def _format_money(amount_minor: int | None, currency: str) -> str:
    if amount_minor is None:
        return "missing"
    if currency.upper() in {"RUB", "EUR", "USD", "GBP"}:
        sign = "-" if amount_minor < 0 else ""
        value = abs(amount_minor)
        return f"{sign}{value // 100}.{value % 100:02d} {currency.upper()}"
    return f"{amount_minor} {currency.upper()} minor units"


def run_scenario(scenario: dict[str, Any]) -> dict[str, Any]:
    """Process synthetic deliveries, simulate sync responses and reconcile totals."""
    if not isinstance(scenario, dict):
        raise ValueError("Scenario must be an object.")

    scenario_id = scenario.get("scenario_id")
    currency = scenario.get("currency")
    deliveries = scenario.get("deliveries")
    if not isinstance(scenario_id, str) or not scenario_id.strip():
        raise ValueError("scenario_id is required.")
    if not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha():
        raise ValueError("Scenario currency must be a three-letter code.")
    if not isinstance(deliveries, list) or not deliveries:
        raise ValueError("deliveries must be a non-empty array.")

    currency = currency.upper()
    state_order = scenario.get("payment_state_order")
    if (
        not isinstance(state_order, list)
        or not state_order
        or any(not isinstance(state, str) or not state.strip() for state in state_order)
    ):
        raise ValueError("payment_state_order must be a non-empty array of state names.")

    state_order = [state.strip().lower() for state in state_order]
    if len(set(state_order)) != len(state_order):
        raise ValueError("payment_state_order must not contain duplicate states.")
    state_ranks = {state: rank for rank, state in enumerate(state_order)}

    seen_events: dict[str, tuple[str, int, str, int, str]] = {}
    payment_states: dict[str, dict[str, Any]] = {}
    delivery_results: list[dict[str, Any]] = []
    sync_errors = 0
    recovered_after_retry = 0
    unrecovered_syncs = 0
    state_events_applied = 0
    stale_out_of_order_events_ignored = 0

    for delivery in deliveries:
        if not isinstance(delivery, dict):
            raise ValueError("Every delivery must be an object.")
        event_id = delivery.get("event_id")
        payment_id = delivery.get("payment_id")
        event_currency = delivery.get("currency", currency)
        delivery_no = delivery.get("delivery_no")
        amount_minor = _validate_amount(
            delivery.get("amount_minor"),
            f"delivery {delivery_no}.amount_minor",
        )
        event_sequence = delivery.get("event_sequence")
        payment_state = delivery.get("payment_state")

        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError(f"Delivery {delivery_no} requires event_id.")
        if not isinstance(payment_id, str) or not payment_id.strip():
            raise ValueError(f"Delivery {delivery_no} requires payment_id.")
        if not isinstance(event_currency, str) or event_currency.upper() != currency:
            raise ValueError(f"Delivery {delivery_no} uses an unexpected currency.")
        if (
            isinstance(event_sequence, bool)
            or not isinstance(event_sequence, int)
            or event_sequence < 1
        ):
            raise ValueError(f"Delivery {delivery_no} requires a positive integer event_sequence.")
        if not isinstance(payment_state, str) or payment_state.strip().lower() not in state_ranks:
            raise ValueError(
                f"Delivery {delivery_no} has a payment_state outside payment_state_order."
            )
        payment_state = payment_state.strip().lower()
        fingerprint = (payment_id, amount_minor, currency, event_sequence, payment_state)

        if event_id in seen_events:
            if seen_events[event_id] != fingerprint:
                raise ValueError(
                    f"Conflicting duplicate event_id {event_id}: the payload changed between deliveries."
                )
            delivery_results.append(
                {
                    "delivery_no": delivery_no,
                    "event_id": event_id,
                    "payment_id": payment_id,
                    "event_sequence": event_sequence,
                    "payment_state": payment_state,
                    "disposition": "duplicate_suppressed",
                    "state_disposition": "duplicate_suppressed",
                    "sync_attempts": [],
                    "sync_result": "not_replayed",
                }
            )
            continue

        seen_events[event_id] = fingerprint
        current_state = payment_states.get(payment_id)
        if current_state and event_sequence <= current_state["event_sequence"]:
            stale_out_of_order_events_ignored += 1
            delivery_results.append(
                {
                    "delivery_no": delivery_no,
                    "event_id": event_id,
                    "payment_id": payment_id,
                    "event_sequence": event_sequence,
                    "payment_state": payment_state,
                    "disposition": "stale_out_of_order",
                    "state_disposition": "stale_sequence_ignored",
                    "current_event_sequence": current_state["event_sequence"],
                    "current_payment_state": current_state["payment_state"],
                    "sync_attempts": [],
                    "sync_result": "not_attempted",
                }
            )
            continue

        if (
            current_state
            and state_ranks[payment_state] < state_ranks[current_state["payment_state"]]
        ):
            raise ValueError(
                f"Payment state regression for {payment_id}: "
                f"{current_state['payment_state']} -> {payment_state} "
                f"at newer event_sequence {event_sequence}."
            )

        payment_states[payment_id] = {
            "event_sequence": event_sequence,
            "payment_state": payment_state,
        }
        state_events_applied += 1

        statuses = delivery.get("sync_statuses")
        if not isinstance(statuses, list) or not statuses:
            raise ValueError(f"First delivery of event {event_id} requires at least one sync status.")

        for status_code in statuses:
            if (
                isinstance(status_code, bool)
                or not isinstance(status_code, int)
                or not 100 <= status_code <= 599
            ):
                raise ValueError(f"Invalid HTTP status in sync_statuses for event {event_id}.")

        attempts: list[dict[str, int]] = []
        sync_succeeded = False
        for attempt_no, status_code in enumerate(statuses[:MAX_SYNC_ATTEMPTS], start=1):
            attempts.append({"attempt": attempt_no, "http_status": status_code})
            if 200 <= status_code < 300:
                sync_succeeded = True
                break
            sync_errors += 1
            if status_code not in RETRYABLE_HTTP_STATUSES:
                break

        if sync_succeeded and len(attempts) > 1:
            recovered_after_retry += 1
        if not sync_succeeded:
            unrecovered_syncs += 1

        delivery_results.append(
            {
                "delivery_no": delivery_no,
                "event_id": event_id,
                "payment_id": payment_id,
                "event_sequence": event_sequence,
                "payment_state": payment_state,
                "disposition": "accepted",
                "state_disposition": "applied",
                "sync_attempts": attempts,
                "sync_result": "recovered" if sync_succeeded and len(attempts) > 1 else (
                    "posted" if sync_succeeded else "failed"
                ),
            }
        )

    provider = _money_index(scenario.get("provider_settlement"), "provider_settlement")
    ledger = _money_index(scenario.get("ledger_postings"), "ledger_postings")
    for source_name, source_records in (("provider_settlement", provider), ("ledger_postings", ledger)):
        unexpected_currencies = sorted(
            {record["currency"] for record in source_records.values() if record["currency"] != currency}
        )
        if unexpected_currencies:
            raise ValueError(
                f"{source_name} contains currencies outside this single-currency demo: "
                f"{', '.join(unexpected_currencies)}. Use reconcile_exports.py for multi-currency exports."
            )
    payment_ids = sorted(set(provider) | set(ledger))
    reconciliation: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []

    for payment_id in payment_ids:
        source_record = provider.get(payment_id)
        ledger_record = ledger.get(payment_id)
        source_amount = source_record["amount_minor"] if source_record else None
        ledger_amount = ledger_record["amount_minor"] if ledger_record else None
        source_currency = source_record["currency"] if source_record else None
        ledger_currency = ledger_record["currency"] if ledger_record else None
        item_currency = source_currency or ledger_currency or currency
        same_currency = source_currency == ledger_currency if source_record and ledger_record else False
        difference = source_amount - ledger_amount if source_amount is not None and ledger_amount is not None else None
        matched = difference == 0 and same_currency

        reconciliation.append(
            {
                "payment_id": payment_id,
                "provider_amount_minor": source_amount,
                "ledger_amount_minor": ledger_amount,
                "difference_minor": difference,
                "currency": item_currency,
                "status": "matched" if matched else "mismatch",
            }
        )

        if not matched:
            findings.append(
                {
                    "id": f"FIN-{len(findings) + 1:03d}",
                    "severity": "medium",
                    "title": "Provider settlement and ledger do not reconcile",
                    "payment_id": payment_id,
                    "provider_amount_minor": source_amount,
                    "ledger_amount_minor": ledger_amount,
                    "difference_minor": difference,
                    "currency": item_currency,
                    "reason": "Missing record, amount difference or currency difference.",
                }
            )

    provider_total = sum(record["amount_minor"] for record in provider.values())
    ledger_total = sum(record["amount_minor"] for record in ledger.values())
    summary = {
        "deliveries_received": len(deliveries),
        "unique_events": len(seen_events),
        "duplicate_deliveries_suppressed": sum(
            1 for item in delivery_results if item["disposition"] == "duplicate_suppressed"
        ),
        "sync_errors_observed": sync_errors,
        "sync_recoveries_after_retry": recovered_after_retry,
        "unrecovered_syncs": unrecovered_syncs,
        "state_events_applied": state_events_applied,
        "stale_out_of_order_events_ignored": stale_out_of_order_events_ignored,
        "payment_state_count": len(payment_states),
        "reconciliation_items": len(reconciliation),
        "discrepancies_found": len(findings),
        "provider_total_minor": provider_total,
        "ledger_total_minor": ledger_total,
        "difference_minor": provider_total - ledger_total,
    }

    return {
        "scenario_id": scenario_id,
        "title": scenario.get("title", scenario_id),
        "currency": currency,
        "data_classification": "synthetic",
        "payment_state_order": state_order,
        "payment_states": [
            {
                "payment_id": payment_id,
                "event_sequence": state["event_sequence"],
                "payment_state": state["payment_state"],
            }
            for payment_id, state in sorted(payment_states.items())
        ],
        "retry_policy": {
            "max_attempts": MAX_SYNC_ATTEMPTS,
            "retryable_http_statuses": sorted(RETRYABLE_HTTP_STATUSES),
            "note": "Illustrative generic policy; provider-specific retry rules must be verified separately.",
        },
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "ATTENTION_REQUIRED" if findings or unrecovered_syncs else "PASS",
        "summary": summary,
        "deliveries": delivery_results,
        "reconciliation": reconciliation,
        "findings": findings,
        "limitations": [
            "All accounts, events, amounts and records are synthetic.",
            "The script simulates delivery and sync outcomes; it does not call a payment provider or write to a real ledger.",
            "Payment status progression is a synthetic linear sequence; provider-specific branching and terminal-state rules are not simulated.",
            "An event with a sequence not newer than the current payment state is ignored; a newer sequence that regresses the configured state order is rejected.",
            "Retry classification is illustrative; real backoff delays, Retry-After headers, network exceptions and provider-specific rules are not simulated.",
            "This report is an example of test evidence, not a production audit or compliance certification.",
        ],
    }


def render_markdown(report: dict[str, Any]) -> str:
    currency = report["currency"]
    summary = report["summary"]
    lines = [
        f"# Integration QA report — {report['scenario_id']}",
        "",
        f"**Scenario:** {report['title']}",
        f"**Disposition:** `{report['status']}`",
        f"**Generated (UTC):** {report['generated_at_utc']}",
        "**Data classification:** Synthetic demonstration data",
        "",
        "## Executive summary",
        "",
        f"- Webhook deliveries received: **{summary['deliveries_received']}**",
        f"- Unique events processed: **{summary['unique_events']}**",
        f"- Duplicate deliveries safely suppressed: **{summary['duplicate_deliveries_suppressed']}**",
        f"- Payment state events applied: **{summary['state_events_applied']}**",
        f"- Out-of-order stale state events ignored: **{summary['stale_out_of_order_events_ignored']}**",
        f"- Payments with a final state: **{summary['payment_state_count']}**",
        f"- Transient sync errors observed: **{summary['sync_errors_observed']}**",
        f"- Syncs recovered after retry: **{summary['sync_recoveries_after_retry']}**",
        f"- Unrecovered syncs: **{summary['unrecovered_syncs']}**",
        f"- Reconciliation mismatches: **{summary['discrepancies_found']}**",
        f"- Provider settlement total: **{_format_money(summary['provider_total_minor'], currency)}**",
        f"- Ledger total: **{_format_money(summary['ledger_total_minor'], currency)}**",
        f"- Provider minus ledger: **{_format_money(summary['difference_minor'], currency)}**",
        "",
        "## Synthetic retry policy",
        "",
        f"- Maximum sync attempts: **{report['retry_policy']['max_attempts']}**",
        f"- Retryable HTTP statuses: **{', '.join(str(code) for code in report['retry_policy']['retryable_http_statuses'])}**",
        "- A non-retryable status stops further attempts; real delays and provider-specific rules are not simulated.",
        "",
        "## Payment state ordering",
        "",
        f"- Configured state order: **{' → '.join(report['payment_state_order'])}**",
        "- Older or repeated sequence numbers are ignored before downstream sync.",
        "- A newer sequence that moves to an earlier configured state is rejected.",
        "",
        "| Payment | Last accepted sequence | Final state |",
        "|---|---:|---|",
    ]
    for item in report["payment_states"]:
        lines.append(
            f"| `{item['payment_id']}` | {item['event_sequence']} | `{item['payment_state']}` |"
        )

    lines.extend(
        [
            "",
            "## Delivery and synchronisation evidence",
            "",
            "| Delivery | Event | Payment | State event | Outcome | Attempts |",
            "|---:|---|---|---|---|---|",
        ]
    )
    for item in report["deliveries"]:
        attempts = ", ".join(str(entry["http_status"]) for entry in item["sync_attempts"])
        if not attempts:
            attempts = "not attempted" if item["sync_result"] == "not_attempted" else "not replayed"
        state_event = (
            f"#{item['event_sequence']} `{item['payment_state']}` "
            f"({item['state_disposition']})"
        )
        lines.append(
            f"| {item['delivery_no']} | `{item['event_id']}` | `{item['payment_id']}` | "
            f"{state_event} | {item['disposition']} / {item['sync_result']} | {attempts} |"
        )

    lines.extend(
        [
            "",
            "## Provider-to-ledger reconciliation",
            "",
            "| Payment | Provider | Ledger | Difference (provider − ledger) | Result |",
            "|---|---:|---:|---:|---|",
        ]
    )
    for item in report["reconciliation"]:
        lines.append(
            f"| `{item['payment_id']}` | {_format_money(item['provider_amount_minor'], item['currency'])} | "
            f"{_format_money(item['ledger_amount_minor'], item['currency'])} | "
            f"{_format_money(item['difference_minor'], item['currency'])} | {item['status']} |"
        )

    lines.extend(["", "## Findings", ""])
    if report["findings"]:
        for finding in report["findings"]:
            lines.append(
                f"- **{finding['id']} · {finding['severity'].upper()}** — {finding['title']} "
                f"for `{finding['payment_id']}`. Provider: "
                f"{_format_money(finding['provider_amount_minor'], finding['currency'])}; ledger: "
                f"{_format_money(finding['ledger_amount_minor'], finding['currency'])}; difference: "
                f"{_format_money(finding['difference_minor'], finding['currency'])}."
            )
    else:
        lines.append("No reconciliation differences were found in the supplied scenario.")

    lines.extend(["", "## Scope and limitations", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    lines.extend(
        [
            "",
            "## Recommended next action",
            "",
            "Trace the affected payment through the source event, sync mapping, persisted ledger record and reconciliation job. "
            "Confirm the correct amount with the system owner, fix the mapping or write path, then rerun the same scenario "
            "and the agreed regression checks.",
            "",
        ]
    )
    return "\n".join(lines)


def write_report(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "webhook-reconciliation-report.json"
    markdown_path = output_dir / "webhook-reconciliation-report.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    return json_path, markdown_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a local-only synthetic webhook, sync and ledger reconciliation report."
    )
    parser.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO, help="Path to a synthetic JSON scenario.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT, help="Directory for JSON and Markdown reports.")
    args = parser.parse_args()

    try:
        report = run_scenario(load_scenario(args.scenario))
        json_path, markdown_path = write_report(report, args.output_dir)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")

    print(f"Scenario: {report['scenario_id']}")
    print(f"Disposition: {report['status']}")
    print(f"JSON report: {json_path}")
    print(f"Markdown report: {markdown_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
