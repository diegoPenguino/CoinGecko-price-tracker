class BaseError(Exception):
    """Base exception for all domain errors."""


class PriceFetchError(BaseError):
    """Raised when price data cannot be fetched or stored."""


class AnomalyDetectionError(BaseError):
    """Raised when anomaly detection fails for a product/coin."""


class AlertGenerationError(BaseError):
    """Raised when RAG-based alert generation fails."""


class ProductNotFoundError(BaseError):
    """Raised when a product/coin does not exist in the database."""
