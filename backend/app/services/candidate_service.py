from __future__ import annotations

from decimal import Decimal

from app.reconciliation import CandidateMatch
from app.reconciliation.types import CanonicalRecord


class CandidateDiscoveryService:
    """
    Finds plausible external records for unmatched internal records.

    Candidate discovery is deterministic and does not confirm a match.
    """

    def __init__(
        self,
        amount_window: Decimal = Decimal("500.00"),
        date_window_days: int = 3,
    ) -> None:
        self.amount_window = amount_window
        self.date_window_days = date_window_days

    def find_candidates(
        self,
        internal: CanonicalRecord,
        external_records: list[CanonicalRecord],
        limit: int = 5,
    ) -> list[CandidateMatch]:
        candidates: list[CandidateMatch] = []

        for external in external_records:
            if internal.merchant_id != external.merchant_id:
                continue

            if internal.currency.upper() != external.currency.upper():
                continue

            amount_difference = abs(
                internal.amount - external.amount
            )

            if amount_difference > self.amount_window:
                continue

            date_difference_days = abs(
                (
                    internal.transaction_date.date()
                    - external.transaction_date.date()
                ).days
            )

            if date_difference_days > self.date_window_days:
                continue

            same_reference = (
                internal.reference_id is not None
                and internal.reference_id == external.reference_id
            )

            score = self._calculate_score(
                amount_difference=amount_difference,
                date_difference_days=date_difference_days,
                same_reference=same_reference,
                internal_amount=internal.amount,
            )

            reason = self._build_reason(
                amount_difference=amount_difference,
                date_difference_days=date_difference_days,
                same_reference=same_reference,
            )

            candidates.append(
                CandidateMatch(
                    internal_record_id=internal.external_id,
                    external_record_id=external.external_id,
                    score=score,
                    amount=external.amount,
                    currency=external.currency,
                    transaction_date=external.transaction_date.isoformat(),
                    reference_id=external.reference_id,
                    amount_difference=amount_difference,
                    date_difference_days=date_difference_days,
                    same_merchant=True,
                    same_currency=True,
                    reference_match=same_reference,
                    reason=reason,
                )
            )

        candidates.sort(
            key=lambda candidate: (
                candidate.score,
                -candidate.amount_difference,
                -candidate.date_difference_days,
            ),
            reverse=True,
        )

        return candidates[:limit]

    @staticmethod
    def _calculate_score(
        amount_difference: Decimal,
        date_difference_days: int,
        same_reference: bool,
        internal_amount: Decimal,
    ) -> Decimal:
        score = Decimal("0.50")

        if internal_amount == Decimal("0"):
            amount_similarity = (
                Decimal("1.00")
                if amount_difference == Decimal("0")
                else Decimal("0.00")
            )
        else:
            amount_similarity = max(
                Decimal("0"),
                Decimal("1")
                - (
                    amount_difference
                    / max(abs(internal_amount), Decimal("1"))
                ),
            )

        score += amount_similarity * Decimal("0.30")

        if date_difference_days == 0:
            score += Decimal("0.15")
        elif date_difference_days == 1:
            score += Decimal("0.10")

        if same_reference:
            score += Decimal("0.05")

        return min(
            score.quantize(Decimal("0.01")),
            Decimal("1.00"),
        )

    @staticmethod
    def _build_reason(
        amount_difference: Decimal,
        date_difference_days: int,
        same_reference: bool,
    ) -> str:
        reasons = [
            "same merchant",
            "same currency",
            f"amount difference {amount_difference}",
            f"date difference {date_difference_days} day(s)",
        ]

        if same_reference:
            reasons.append("reference matches")

        return "; ".join(reasons)
