class FinUpError(Exception):
    """Base exception for all domain errors."""


class PriceIngestionError(FinUpError):
    """Raised when price data cannot be fetched or stored."""


class AnomalyDetectionError(FinUpError):
    """Raised when anomaly detection fails for a product."""


class AlertGenerationError(FinUpError):
    """Raised when RAG-based alert generation fails."""


class ProductNotFoundError(FinUpError):
    """Raised when a product does not exist in the database."""
