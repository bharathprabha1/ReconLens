from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class RawRecord:
    """
    Raw record read from an external CSV source.

    Values remain strings until normalization.
    """

    source: str
    row_number: int
    data: dict[str, str]


@dataclass(frozen=True, slots=True)
class NormalizedRecord:
    """
    Normalized financial record ready for reconciliation.
    """

    record_type: str
    external_id: str
    merchant_id: int
    amount: Decimal
    currency: str
    transaction_date: datetime
    reference_id: str | None = None
    description: str | None = None