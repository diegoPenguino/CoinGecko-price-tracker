import logging
from decimal import Decimal

from src.domain.exceptions import PriceFetchError
from src.domain.interfaces import PriceRepository, ProductDataFetcher
from src.domain.models import PriceRecord

logger = logging.getLogger(__name__)


class FillPriceHistory:
    """Fill daily price history for all tracked products/coins."""

    def __init__(
        self, fetcher: ProductDataFetcher, repository: PriceRepository
    ) -> None:
        self._fetcher = fetcher
        self._repository = repository

    def execute(self, days: int = 30) -> int:
        product_ids = self._repository.list_product_ids()

        inserted = 0
        for product_id in product_ids:
            try:
                history = self._fetcher.fetch_price_history(
                    product_id=product_id, days=days
                )
            except PriceFetchError as exc:
                logger.warning(f"skipping {product_id} - fetch error: {exc}")
                continue

            for point in history:
                fetched_at = point.get("fetched_at")
                if fetched_at is None:
                    continue
                if self._repository.price_exists(
                    product_id=product_id, fetched_at=fetched_at
                ):
                    continue

                price_raw = point.get("current_price")
                if price_raw is None:
                    continue

                record = PriceRecord(
                    product_id=product_id,
                    title=str(point.get("name", product_id)),
                    price=Decimal(str(price_raw)),
                    currency=str(point.get("currency", "USD")),
                    fetched_at=fetched_at,
                )
                self._repository.save_price(record)
                inserted += 1

        logger.info(
            f"inserted {inserted} price records for {len(product_ids)} products"
        )
        return inserted
