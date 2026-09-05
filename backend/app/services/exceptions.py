class ServiceError(Exception):
    """Base exception for service-layer errors."""


class InvalidReconciliationInputError(ServiceError):
    """Raised when reconciliation input is invalid."""