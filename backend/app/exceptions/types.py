from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.exceptions.evidence import ExceptionEvidence


class ExceptionType(str, __import__("enum").Enum):
    UNMATCHED_INTERNAL = "unmatched_internal"
    UNMATCHED_EXTERNAL = "unmatched_external"
    AMOUNT_MISMATCH = "amount_mismatch"
    CURRENCY_MISMATCH = "currency_mismatch"
    DATE_MISMATCH = "date_mismatch"
    DUPLICATE = "duplicate"
    UNKNOWN = "unknown"


class ExceptionSeverity(str, __import__("enum").Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass(frozen=True, slots=True)
class ReconciliationException:
    exception_id: str
    exception_type: ExceptionType
    severity: ExceptionSeverity
    internal_record_id: str | None
    external_record_id: str | None
    financial_impact: Decimal
    reason: str
    recommended_action: str
    evidence: ExceptionEvidence | None = None
