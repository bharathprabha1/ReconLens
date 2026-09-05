class IngestionError(Exception):
    """Base exception for ingestion errors."""


class CSVReadError(IngestionError):
    """Raised when a CSV file cannot be read."""


class CSVValidationError(IngestionError):
    """Raised when CSV data is invalid or missing required fields."""


class NormalizationError(IngestionError):
    """Raised when a raw record cannot be normalized."""