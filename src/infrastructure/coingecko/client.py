import logging
from datetime import datetime, timezone
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings
from src.domain.exceptions import PriceFetchError
from src.domain.interfaces import ProductDataFetcher

logger = logging.getLogger(__name__)


class CoinGeckoClient(ProductDataFetcher):
    """HTTP client for CoinGecko endpoints used by ETL."""

    def __init__(self) -> None:
        self._base_url = settings.cg_base_url.rstrip("/")
        self._headers: dict[str, str] = {}
        if settings.cg_api_key:
            self._headers["x-cg-demo-api-key"] = settings.cg_api_key

        self._client = httpx.Client(timeout=15.0, headers=self._headers)
        self._vs_currency = settings.cg_vs_currency

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def _get(
        self, path: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any] | list[dict[str, Any]]:
        url = f"{self._base_url}{path}"
        try:
            response = self._client.get(url, params=params)
            if response.status_code == 429:
                raise PriceFetchError("CoinGecko rate limit hit")
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, (dict, list)):
                raise PriceFetchError("unexpected payload type from CoinGecko")
            return payload
        except httpx.HTTPError as exc:
            logger.exception(f"coingecko request failed: {path} {params}")
            raise PriceFetchError("failed to fetch CoinGecko data") from exc

    def fetch_products(self, category_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """Fetch market coins; output keeps fields needed by the use case."""
        coins: list[dict[str, Any]] = []
        page = 1
        per_page = min(limit, 250)

        while len(coins) < limit:
            data = self._get(
                "/coins/markets",
                params={
                    "vs_currency": self._vs_currency,
                    "category": category_id,
                    "order": "market_cap_desc",
                    "per_page": per_page,
                    "page": page,
                    "sparkline": "false",
                },
            )

            if not isinstance(data, list) or not data:
                break

            for row in data:
                if not isinstance(row, dict):
                    continue
                coins.append(
                    {
                        "id": row.get("id"),
                        "name": row.get("name", row.get("id", "")),
                        "current_price": row.get("current_price"),
                        "currency": self._vs_currency.upper(),
                    }
                )

            if len(data) < per_page:
                break
            page += 1

        logger.info(f"fetched {len(coins)} assets for category {category_id}")
        return coins[:limit]

    def fetch_reviews(self, product_id: str) -> list[str]:
        """Not offered by CoinGecko API; might be implemented with web scraping in the future."""
        return []

    def fetch_price_history(self, product_id: str, days: int) -> list[dict[str, Any]]:
        """Fetch daily historical prices using CoinGecko market chart endpoint."""
        data = self._get(
            f"/coins/{product_id}/market_chart",
            params={
                "vs_currency": self._vs_currency,
                "days": days,
                "interval": "daily",
            },
        )
        if not isinstance(data, dict):
            return []

        prices = data.get("prices", [])
        if not isinstance(prices, list):
            return []

        history: list[dict[str, Any]] = []
        for point in prices:
            if not isinstance(point, list) or len(point) < 2:
                continue

            timestamp_ms, raw_price = point[0], point[1]
            if not isinstance(timestamp_ms, (int, float)):
                continue
            if not isinstance(raw_price, (int, float)):
                continue

            history.append(
                {
                    "id": product_id,
                    "name": product_id,
                    "current_price": raw_price,
                    "currency": self._vs_currency.upper(),
                    "fetched_at": datetime.fromtimestamp(
                        timestamp_ms / 1000, tz=timezone.utc
                    ),
                }
            )

        return history
