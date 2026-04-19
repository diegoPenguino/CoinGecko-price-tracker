import logging
from datetime import datetime, timezone
from decimal import Decimal

from src.domain.exceptions import PriceFetchError
from src.domain.interfaces import PriceRepository, ProductDataFetcher
from src.domain.models import PriceRecord

logger = logging.getLogger(__name__)


class FetchPrices:
    def __init__(
        self, fetcher: ProductDataFetcher, repository: PriceRepository
    ) -> None:
        self._fetcher = fetcher
        self._repository = repository

    def execute(self, category_id: str, limit: int = 50) -> int:
        """Fetch category prices from external API and store new records."""
        products = self._fetcher.fetch_products(category_id=category_id, limit=limit)
        inserted = 0

        for product in products:
            product_id = str(product.get("id", ""))
            if not product_id:
                continue

            price_raw = product.get("current_price", product.get("price"))
            if price_raw is None:
                logger.warning(f"skipping {product_id} - missing price")
                continue

            fetched_at = datetime.now(timezone.utc)
            if self._repository.price_exists(
                product_id=product_id, fetched_at=fetched_at
            ):
                logger.debug(
                    f"skipping {product_id} - price already exists for {fetched_at}"
                )
                continue

            record = PriceRecord(
                product_id=product_id,
                title=str(product.get("name", product.get("title", ""))),
                price=Decimal(str(price_raw)),
                currency=str(product.get("currency", "USD")),
                fetched_at=fetched_at,
            )

            try:
                self._repository.save_price(record)
                inserted += 1
            except Exception as exc:
                raise PriceFetchError(
                    f"failed to save price for product {product_id}"
                ) from exc

        logger.info(f"fetch completed: {inserted} inserted (category={category_id})")
        return inserted
