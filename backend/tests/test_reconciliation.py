from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from app.reconciliation.config import ReconciliationConfig
from app.reconciliation.engine import ReconciliationEngine
from app.reconciliation.exceptions import DuplicateRecordError
from app.reconciliation.types import CanonicalRecord


def make_record(
    record_type: str,
    external_id: str,
    merchant_id: int = 1,
    amount: str = "100.00",
    currency: str = "INR",
    date: datetime | None = None,
    reference_id: str | None = None,
) -> CanonicalRecord:
    return CanonicalRecord(
        record_type=record_type,
        external_id=external_id,
        merchant_id=merchant_id,
        amount=Decimal(amount),
        currency=currency,
        transaction_date=date or datetime(2026, 8, 25),
        reference_id=reference_id,
    )


def test_exact_reference_match():
    internal = make_record(
        "payment",
        "INT-001",
        reference_id="REF-001",
    )

    external = make_record(
        "settlement",
        "EXT-001",
        reference_id="REF-001",
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is True
    assert results[0].score == Decimal("1.00")
    assert results[0].reason == "exact_reference_match"
    assert results[0].external_record_id == "EXT-001"

    assert summary.matched == 1
    assert summary.unmatched_internal == 0
    assert summary.unmatched_external == 0
    assert summary.discrepancies == 0


def test_amount_date_match():
    internal = make_record(
        "payment",
        "INT-002",
        amount="250.00",
        date=datetime(2026, 8, 25),
    )

    external = make_record(
        "settlement",
        "EXT-002",
        amount="250.00",
        date=datetime(2026, 8, 26),
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is True
    assert results[0].score == Decimal("0.90")
    assert results[0].reason == "amount_date_match"
    assert summary.matched == 1


def test_amount_tolerance_is_respected():
    internal = make_record(
        "payment",
        "INT-003",
        amount="100.00",
    )

    external = make_record(
        "settlement",
        "EXT-003",
        amount="100.01",
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is True
    assert results[0].reason == "amount_date_match"
    assert summary.matched == 1


def test_amount_outside_tolerance_does_not_match():
    internal = make_record(
        "payment",
        "INT-004",
        amount="100.00",
    )

    external = make_record(
        "settlement",
        "EXT-004",
        amount="100.02",
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is False
    assert results[0].reason == "no_match_found"
    assert summary.matched == 0


def test_date_tolerance_is_respected():
    internal = make_record(
        "payment",
        "INT-005",
        date=datetime(2026, 8, 25),
    )

    external = make_record(
        "settlement",
        "EXT-005",
        date=datetime(2026, 8, 27),
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is True
    assert results[0].reason == "amount_date_match"


def test_date_outside_tolerance_does_not_match():
    internal = make_record(
        "payment",
        "INT-006",
        date=datetime(2026, 8, 25),
    )

    external = make_record(
        "settlement",
        "EXT-006",
        date=datetime(2026, 8, 28),
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is False
    assert results[0].reason == "no_match_found"


def test_different_merchants_do_not_match():
    internal = make_record(
        "payment",
        "INT-007",
        merchant_id=1,
    )

    external = make_record(
        "settlement",
        "EXT-007",
        merchant_id=2,
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is False
    assert summary.matched == 0


def test_different_currencies_do_not_match():
    internal = make_record(
        "payment",
        "INT-008",
        currency="INR",
    )

    external = make_record(
        "settlement",
        "EXT-008",
        currency="USD",
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is False
    assert summary.matched == 0


def test_unmatched_internal_record():
    internal = make_record(
        "payment",
        "INT-009",
        amount="500.00",
    )

    external = make_record(
        "settlement",
        "EXT-009",
        amount="100.00",
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external],
    )

    assert results[0].matched is False
    assert summary.total_internal == 1
    assert summary.total_external == 1
    assert summary.unmatched_internal == 1
    assert summary.unmatched_external == 1
    assert summary.discrepancies == 2


def test_external_record_can_only_be_matched_once():
    internal_1 = make_record(
        "payment",
        "INT-010",
        amount="100.00",
    )

    internal_2 = make_record(
        "payment",
        "INT-011",
        amount="100.00",
    )

    external = make_record(
        "settlement",
        "EXT-010",
        amount="100.00",
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal_1, internal_2],
        [external],
    )

    assert results[0].matched is True
    assert results[1].matched is False

    assert summary.matched == 1
    assert summary.unmatched_internal == 1
    assert summary.unmatched_external == 0


def test_duplicate_internal_record_ids_raise_error():
    internal_1 = make_record(
        "payment",
        "DUP-001",
    )

    internal_2 = make_record(
        "payment",
        "DUP-001",
    )

    external = make_record(
        "settlement",
        "EXT-011",
    )

    with pytest.raises(DuplicateRecordError):
        ReconciliationEngine().reconcile(
            [internal_1, internal_2],
            [external],
        )


def test_duplicate_external_record_ids_raise_error():
    internal = make_record(
        "payment",
        "INT-012",
    )

    external_1 = make_record(
        "settlement",
        "DUP-EXT-001",
    )

    external_2 = make_record(
        "settlement",
        "DUP-EXT-001",
    )

    with pytest.raises(DuplicateRecordError):
        ReconciliationEngine().reconcile(
            [internal],
            [external_1, external_2],
        )


def test_reference_match_has_priority_over_amount_date_match():
    internal = make_record(
        "payment",
        "INT-013",
        amount="100.00",
        reference_id="REF-013",
    )

    external_amount_match = make_record(
        "settlement",
        "EXT-013-A",
        amount="100.00",
    )

    external_reference_match = make_record(
        "settlement",
        "EXT-013-B",
        amount="999.00",
        reference_id="REF-013",
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal],
        [external_amount_match, external_reference_match],
    )

    assert results[0].matched is True
    assert results[0].reason == "exact_reference_match"
    assert results[0].external_record_id == "EXT-013-B"
    assert summary.matched == 1


def test_match_rate():
    internal_1 = make_record(
        "payment",
        "INT-014",
    )

    internal_2 = make_record(
        "payment",
        "INT-015",
        amount="200.00",
    )

    external = make_record(
        "settlement",
        "EXT-014",
    )

    results, summary = ReconciliationEngine().reconcile(
        [internal_1, internal_2],
        [external],
    )

    assert summary.matched == 1
    assert summary.total_internal == 2
    assert summary.match_rate == Decimal("50")