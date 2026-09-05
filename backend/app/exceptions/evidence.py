from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class RecordEvidence:
    record_id: str
    record_type: str
    merchant_id: int
    amount: Decimal
    currency: str
    transaction_date: datetime
    reference_id: str | None = None
    description: str | None = None


@dataclass(frozen=True, slots=True)
class CandidateEvidence:
    external_record_id: str
    score: Decimal
    amount: Decimal
    currency: str
    transaction_date: str
    amount_difference: Decimal
    date_difference_days: int
    reference_id: str | None
    reference_match: bool
    reason: str


@dataclass(frozen=True, slots=True)
class ExceptionEvidence:
    internal: RecordEvidence | None
    external: RecordEvidence | None
    amount_difference: Decimal | None
    date_difference_days: int | None
    reference_match: bool
    merchant_match: bool
    currency_match: bool
    candidates: tuple[CandidateEvidence, ...] = ()
