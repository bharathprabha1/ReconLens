class ReconciliationError(Exception):
    """Base exception for ReconLens reconciliation errors."""


class InvalidRecordError(ReconciliationError):
    """Raised when a reconciliation record is invalid."""


class DuplicateRecordError(ReconciliationError):
    """Raised when duplicate records are detected."""


class MatchingError(ReconciliationError):
    """Raised when the reconciliation matching process fails."""