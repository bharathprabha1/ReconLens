from __future__ import annotations

from decimal import Decimal

from app.exceptions.evidence import (
    CandidateEvidence,
    ExceptionEvidence,
    RecordEvidence,
)
from app.exceptions.types import (
    ExceptionSeverity,
    ExceptionType,
    ReconciliationException,
)
from app.reconciliation import CandidateMatch
from app.reconciliation.types import CanonicalRecord, MatchResult


class ExceptionClassifier:
    def classify(
        self,
        result: MatchResult,
        sequence_number: int,
        internal_record: CanonicalRecord | None = None,
        external_record: CanonicalRecord | None = None,
        candidates: list[CandidateMatch] | None = None,
    ) -> ReconciliationException | None:
        if result.matched:
            return None

        exception_id = f"RX-{sequence_number:05d}"

        internal_evidence = (
            self._to_evidence(internal_record)
            if internal_record is not None
            else None
        )

        external_evidence = (
            self._to_evidence(external_record)
            if external_record is not None
            else None
        )

        candidate_evidence = tuple(
            self._to_candidate_evidence(candidate)
            for candidate in (candidates or [])
        )

        amount_difference = None
        date_difference_days = None
        reference_match = False
        merchant_match = False
        currency_match = False

        if internal_record is not None and external_record is not None:
            amount_difference = abs(
                internal_record.amount - external_record.amount
            )

            date_difference_days = abs(
                (
                    internal_record.transaction_date.date()
                    - external_record.transaction_date.date()
                ).days
            )

            reference_match = (
                internal_record.reference_id is not None
                and internal_record.reference_id
                == external_record.reference_id
            )

            merchant_match = (
                internal_record.merchant_id
                == external_record.merchant_id
            )

            currency_match = (
                internal_record.currency.upper()
                == external_record.currency.upper()
            )

        evidence = ExceptionEvidence(
            internal=internal_evidence,
            external=external_evidence,
            amount_difference=amount_difference,
            date_difference_days=date_difference_days,
            reference_match=reference_match,
            merchant_match=merchant_match,
            currency_match=currency_match,
            candidates=candidate_evidence,
        )

        if result.reason == "no_match_found":
            exception_type = ExceptionType.UNMATCHED_INTERNAL
            severity = ExceptionSeverity.MEDIUM

            reason = (
                "The internal transaction could not be matched "
                "to an external settlement record."
            )

            recommended_action = (
                "Investigate settlement timing, reference data, "
                "and external settlement records."
            )

            financial_impact = (
                internal_record.amount
                if internal_record is not None
                else Decimal("0")
            )

        else:
            exception_type = ExceptionType.UNKNOWN
            severity = ExceptionSeverity.MEDIUM

            reason = (
                f"Reconciliation failed with reason: "
                f"{result.reason}."
            )

            recommended_action = (
                "Review the source records and reconciliation evidence."
            )

            financial_impact = Decimal("0")

        return ReconciliationException(
            exception_id=exception_id,
            exception_type=exception_type,
            severity=severity,
            internal_record_id=result.internal_record_id,
            external_record_id=result.external_record_id,
            financial_impact=financial_impact,
            reason=reason,
            recommended_action=recommended_action,
            evidence=evidence,
        )

    @staticmethod
    def _to_evidence(
        record: CanonicalRecord,
    ) -> RecordEvidence:
        return RecordEvidence(
            record_id=record.external_id,
            record_type=record.record_type,
            merchant_id=record.merchant_id,
            amount=record.amount,
            currency=record.currency,
            transaction_date=record.transaction_date,
            reference_id=record.reference_id,
            description=record.description,
        )

    @staticmethod
    def _to_candidate_evidence(
        candidate: CandidateMatch,
    ) -> CandidateEvidence:
        return CandidateEvidence(
            external_record_id=candidate.external_record_id,
            score=candidate.score,
            amount=candidate.amount,
            currency=candidate.currency,
            transaction_date=candidate.transaction_date,
            amount_difference=candidate.amount_difference,
            date_difference_days=candidate.date_difference_days,
            reference_id=candidate.reference_id,
            reference_match=candidate.reference_match,
            reason=candidate.reason,
        )
