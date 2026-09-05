from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class CandidateMatch:
    internal_record_id: str
    external_record_id: str
    score: Decimal
    amount: Decimal
    currency: str
    transaction_date: str
    reference_id: str | None
    amount_difference: Decimal
    date_difference_days: int
    same_merchant: bool
    same_currency: bool
    reference_match: bool
    reason: str
