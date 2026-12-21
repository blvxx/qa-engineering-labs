import copy

import pytest

from scripts.webhook_reconciliation_demo import (
    MAX_SYNC_ATTEMPTS,
    RETRYABLE_HTTP_STATUSES,
    load_scenario,
    render_markdown,
    run_scenario,
)


def test_demo_suppresses_duplicate_webhook_without_replaying_sync():
    report = run_scenario(load_scenario())

    assert report["summary"]["deliveries_received"] == 6
    assert report["summary"]["unique_events"] == 5
    assert report["summary"]["duplicate_deliveries_suppressed"] == 1
    assert report["summary"]["state_events_applied"] == 4
    assert report["summary"]["stale_out_of_order_events_ignored"] == 1
    assert report["summary"]["payment_state_count"] == 3

    duplicate = next(item for item in report["deliveries"] if item["disposition"] == "duplicate_suppressed")
    assert duplicate["sync_attempts"] == []
    assert duplicate["sync_result"] == "not_replayed"



def test_demo_ignores_out_of_order_state_event_without_syncing_it():
    report = run_scenario(load_scenario())
    delayed = next(item for item in report["deliveries"] if item["delivery_no"] == 4)
    final_state = next(item for item in report["payment_states"] if item["payment_id"] == "pay_demo_1001")

    assert delayed["disposition"] == "stale_out_of_order"
    assert delayed["state_disposition"] == "stale_sequence_ignored"
    assert delayed["sync_attempts"] == []
    assert delayed["sync_result"] == "not_attempted"
    assert delayed["current_event_sequence"] == 3
    assert delayed["current_payment_state"] == "captured"
    assert final_state == {
        "payment_id": "pay_demo_1001",
        "event_sequence": 3,
        "payment_state": "captured",
    }


def test_demo_rejects_newer_event_sequence_that_regresses_payment_state():
    scenario = load_scenario()
    delayed = next(item for item in scenario["deliveries"] if item["delivery_no"] == 4)
    delayed["event_sequence"] = 4

    with pytest.raises(ValueError, match="Payment state regression"):
        run_scenario(scenario)


def test_demo_rejects_duplicate_event_id_with_changed_state():
    scenario = load_scenario()
    duplicate = scenario["deliveries"][1]
    duplicate["payment_state"] = "captured"

    with pytest.raises(ValueError, match="Conflicting duplicate event_id"):
        run_scenario(scenario)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("event_sequence", 0, "positive integer event_sequence"),
        ("event_sequence", True, "positive integer event_sequence"),
        ("payment_state", "refunded", "outside payment_state_order"),
    ],
)
def test_demo_validates_event_sequence_and_payment_state(field, value, message):
    scenario = load_scenario()
    scenario["deliveries"][0][field] = value

    with pytest.raises(ValueError, match=message):
        run_scenario(scenario)


def test_demo_recovers_after_transient_sync_failure():
    report = run_scenario(load_scenario())

    recovered = next(item for item in report["deliveries"] if item["payment_id"] == "pay_demo_1002")
    assert recovered["sync_attempts"] == [
        {"attempt": 1, "http_status": 503},
        {"attempt": 2, "http_status": 201},
    ]
    assert recovered["sync_result"] == "recovered"
    assert report["summary"]["sync_errors_observed"] == 1
    assert report["summary"]["sync_recoveries_after_retry"] == 1
    assert report["summary"]["unrecovered_syncs"] == 0



@pytest.mark.parametrize(
    ("statuses", "expected_statuses", "expected_result", "expected_recovered", "expected_unrecovered"),
    [
        ([400, 201], [400], "failed", 0, 1),
        ([429, 503, 201, 201], [429, 503, 201], "recovered", 1, 0),
        ([503, 503, 503, 201], [503, 503, 503], "failed", 0, 1),
    ],
)
def test_demo_applies_bounded_retry_policy(
    statuses,
    expected_statuses,
    expected_result,
    expected_recovered,
    expected_unrecovered,
):
    scenario = load_scenario()
    delivery = next(item for item in scenario["deliveries"] if item["payment_id"] == "pay_demo_1002")
    delivery["sync_statuses"] = statuses

    report = run_scenario(scenario)
    result = next(item for item in report["deliveries"] if item["payment_id"] == "pay_demo_1002")

    assert [item["http_status"] for item in result["sync_attempts"]] == expected_statuses
    assert result["sync_result"] == expected_result
    assert report["summary"]["sync_recoveries_after_retry"] == expected_recovered
    assert report["summary"]["unrecovered_syncs"] == expected_unrecovered
    assert report["retry_policy"]["max_attempts"] == MAX_SYNC_ATTEMPTS == 3
    assert report["retry_policy"]["retryable_http_statuses"] == sorted(RETRYABLE_HTTP_STATUSES)

def test_demo_detects_provider_to_ledger_amount_difference():
    report = run_scenario(load_scenario())

    assert report["status"] == "ATTENTION_REQUIRED"
    assert report["summary"]["provider_total_minor"] == 27800
    assert report["summary"]["ledger_total_minor"] == 27700
    assert report["summary"]["difference_minor"] == 100
    assert report["summary"]["discrepancies_found"] == 1
    assert report["findings"][0]["payment_id"] == "pay_demo_1003"
    assert report["findings"][0]["difference_minor"] == 100


def test_demo_rejects_conflicting_replay_of_same_event_id():
    scenario = load_scenario()
    conflicting = copy.deepcopy(scenario)
    conflicting["deliveries"][1]["amount_minor"] = 12600

    with pytest.raises(ValueError, match="Conflicting duplicate event_id"):
        run_scenario(conflicting)


def test_demo_rejects_mixed_currency_totals_instead_of_adding_them():
    scenario = load_scenario()
    scenario["provider_settlement"].append(
        {"payment_id": "pay_demo_eur_1", "amount_minor": 1000, "currency": "EUR"}
    )
    scenario["ledger_postings"].append(
        {"payment_id": "pay_demo_eur_1", "amount_minor": 1000, "currency": "EUR"}
    )

    with pytest.raises(ValueError, match="Use reconcile_exports.py for multi-currency exports"):
        run_scenario(scenario)


def test_markdown_report_explains_finding_and_synthetic_scope():
    report = run_scenario(load_scenario())
    markdown = render_markdown(report)

    assert "ATTENTION_REQUIRED" in markdown
    assert "100 minor units" not in markdown
    assert "1.00 RUB" in markdown
    assert "Synthetic demonstration data" in markdown
    assert "Synthetic retry policy" in markdown
    assert "408, 425, 429, 500, 502, 503, 504" in markdown
    assert "Payment state ordering" in markdown
    assert "Out-of-order stale state events ignored: **1**" in markdown
    assert "`captured`" in markdown
    assert "not a production audit or compliance certification" in markdown
