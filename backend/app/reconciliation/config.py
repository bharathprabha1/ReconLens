from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class ReconciliationConfig:
    """
    Configuration for deterministic reconciliation matching.
    """

    amount_tolerance: Decimal = Decimal("0.01")
    date_tolerance_days: int = 2

    require_same_currency: bool = True
    require_same_merchant: bool = True

    allow_reference_match: bool = True
    allow_amount_date_match: bool = True