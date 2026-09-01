from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal


RecordType = Literal[
    "payment",
    "refund",
    "settlement",
    "bank_entry",
    "adjustment",
]


@dataclass(frozen=True, slots=True)
class CanonicalRecord:
    """
    Normalized representation of a financial record used by
    the deterministic reconciliation engine.
    """

    record_type: RecordType
    external_id: str
    merchant_id: int
    amount: Decimal
    currency: str
    transaction_date: datetime
    reference_id: str | None = None
    description: str | None = None


@dataclass(frozen=True, slots=True)
class MatchResult:
    """
    Result produced when comparing two canonical records.
    """

    matched: bool
    score: Decimal
    reason: str
    internal_record_id: str | None = None
    external_record_id: str | None = None


@dataclass(frozen=True, slots=True)
class ReconciliationSummary:
    """
    Aggregate result of a reconciliation run.
    """

    total_internal: int
    total_external: int
    matched: int
    unmatched_internal: int
    unmatched_external: int
    discrepancies: int

    @property
    def match_rate(self) -> Decimal:
        if self.total_internal == 0:
            return Decimal("0")

        return (
            Decimal(self.matched) / Decimal(self.total_internal)
        ) * Decimal("100")