from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.models import PriceAlert, PriceAnomaly, PriceRecord


class PriceRepository(ABC):
    @abstractmethod
    def save_price(self, record: PriceRecord) -> None:
        """Persist a price record."""

    @abstractmethod
    def get_price_history(self, product_id: str, limit: int = 90) -> list[PriceRecord]:
        """Return price history for a product, newest first."""

    @abstractmethod
    def price_exists(self, product_id: str, fetched_at: datetime) -> bool:
        """Check if a price snapshot already exists at the given time."""


class ProductDataFetcher(ABC):
    @abstractmethod
    def fetch_products(self, category_id: str, limit: int) -> list[dict]:
        """Fetch products from external source."""

    @abstractmethod
    def fetch_reviews(self, product_id: str) -> list[str]:
        """Fetch product reviews."""


class AnomalyDetector(ABC):
    @abstractmethod
    def detect(self, history: list[PriceRecord]) -> PriceAnomaly | None:
        """Detect anomaly from product history."""


class VectorStore(ABC):
    @abstractmethod
    def upsert_documents(
        self, product_id: str, texts: list[str], metadatas: list[dict]
    ) -> None:
        """Store or update product context documents."""

    @abstractmethod
    def query(self, product_id: str, query_text: str, n_results: int = 5) -> list[str]:
        """Retrieve product context documents."""


class AlertGenerator(ABC):
    @abstractmethod
    def generate(self, anomaly: PriceAnomaly, context_docs: list[str]) -> PriceAlert:
        """Generate final alert payload from anomaly and context."""
