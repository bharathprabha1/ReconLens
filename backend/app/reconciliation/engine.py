from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from app.reconciliation.config import ReconciliationConfig
from app.reconciliation.exceptions import DuplicateRecordError
from app.reconciliation.types import (
    CanonicalRecord,
    MatchResult,
    ReconciliationSummary,
)


class ReconciliationEngine:
    """
    Deterministic reconciliation engine.

    Matching priority:
    1. Exact reference ID match.
    2. Amount + date match within configured tolerance.

    Each external record can be matched only once.
    """

    def __init__(
        self,
        config: ReconciliationConfig | None = None,
    ) -> None:
        self.config = config or ReconciliationConfig()

    def reconcile(
        self,
        internal_records: list[CanonicalRecord],
        external_records: list[CanonicalRecord],
    ) -> tuple[list[MatchResult], ReconciliationSummary]:
        self._validate_duplicates(internal_records)
        self._validate_duplicates(external_records)

        results: list[MatchResult] = []
        used_external_ids: set[str] = set()

        for internal in internal_records:
            match = self._find_match(
                internal,
                external_records,
                used_external_ids,
            )

            results.append(match)

            if match.matched and match.external_record_id is not None:
                used_external_ids.add(match.external_record_id)

        matched_count = sum(1 for result in results if result.matched)

        unmatched_internal = len(internal_records) - matched_count
        unmatched_external = len(external_records) - len(used_external_ids)

        summary = ReconciliationSummary(
            total_internal=len(internal_records),
            total_external=len(external_records),
            matched=matched_count,
            unmatched_internal=unmatched_internal,
            unmatched_external=unmatched_external,
            discrepancies=unmatched_internal + unmatched_external,
        )

        return results, summary

    def _find_match(
        self,
        internal: CanonicalRecord,
        external_records: list[CanonicalRecord],
        used_external_ids: set[str],
    ) -> MatchResult:
        # Priority 1: exact reference match.
        if (
            self.config.allow_reference_match
            and internal.reference_id
        ):
            for external in external_records:
                if external.external_id in used_external_ids:
                    continue

                if (
                    external.reference_id == internal.reference_id
                    and self._records_compatible(internal, external)
                ):
                    return MatchResult(
                        matched=True,
                        score=Decimal("1.00"),
                        reason="exact_reference_match",
                        internal_record_id=internal.external_id,
                        external_record_id=external.external_id,
                    )

        # Priority 2: amount + date match.
        if self.config.allow_amount_date_match:
            for external in external_records:
                if external.external_id in used_external_ids:
                    continue

                if not self._records_compatible(internal, external):
                    continue

                if not self._amount_matches(internal, external):
                    continue

                if not self._date_matches(internal, external):
                    continue

                return MatchResult(
                    matched=True,
                    score=Decimal("0.90"),
                    reason="amount_date_match",
                    internal_record_id=internal.external_id,
                    external_record_id=external.external_id,
                )

        return MatchResult(
            matched=False,
            score=Decimal("0"),
            reason="no_match_found",
            internal_record_id=internal.external_id,
        )

    def _records_compatible(
        self,
        internal: CanonicalRecord,
        external: CanonicalRecord,
    ) -> bool:
        if (
            self.config.require_same_merchant
            and internal.merchant_id != external.merchant_id
        ):
            return False

        if (
            self.config.require_same_currency
            and internal.currency.upper() != external.currency.upper()
        ):
            return False

        return True

    def _amount_matches(
        self,
        internal: CanonicalRecord,
        external: CanonicalRecord,
    ) -> bool:
        difference = abs(internal.amount - external.amount)
        return difference <= self.config.amount_tolerance

    def _date_matches(
        self,
        internal: CanonicalRecord,
        external: CanonicalRecord,
    ) -> bool:
        difference = abs(
            internal.transaction_date - external.transaction_date
        )

        return difference <= timedelta(
            days=self.config.date_tolerance_days
        )

    @staticmethod
    def _validate_duplicates(
        records: list[CanonicalRecord],
    ) -> None:
        seen: set[str] = set()

        for record in records:
            if record.external_id in seen:
                raise DuplicateRecordError(
                    f"Duplicate record ID detected: {record.external_id}"
                )

            seen.add(record.external_id)