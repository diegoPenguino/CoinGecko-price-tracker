import logging

from src.domain.interfaces import ProductDataFetcher, VectorStore

logger = logging.getLogger(__name__)


class IndexProductDocuments:
    def __init__(self, fetcher: ProductDataFetcher, vector_store: VectorStore) -> None:
        self._fetcher = fetcher
        self._vector_store = vector_store

    def execute(self, product_id: str) -> int:
        reviews = self._fetcher.fetch_reviews(product_id)

        description_fetcher = getattr(self._fetcher, "fetch_item_description", None)
        description = ""
        if callable(description_fetcher):
            try:
                description = str(description_fetcher(product_id) or "")
            except Exception:
                description = ""

        texts: list[str] = []
        metadatas: list[dict] = []

        if description:
            texts.append(description)
            metadatas.append({"type": "description", "product_id": product_id})

        for i, review in enumerate(reviews[:20]):
            if not review:
                continue
            texts.append(review)
            metadatas.append({"type": "review", "idx": i, "product_id": product_id})

        if not texts:
            history = self._fetcher.fetch_price_history(product_id=product_id, days=30)
            prices = [
                float(p.get("current_price", 0.0))
                for p in history
                if p.get("current_price") is not None
            ]
            if prices:
                first_price = prices[0]
                last_price = prices[-1]
                high = max(prices)
                low = min(prices)
                change_pct = 0.0
                if first_price != 0:
                    change_pct = ((last_price - first_price) / first_price) * 100

                texts.append(
                    (
                        f"Asset {product_id} recent price context: last={last_price:.2f}, "
                        f"high={high:.2f}, low={low:.2f}, 30d_change={change_pct:.2f}%."
                    )
                )
                metadatas.append({"type": "price_summary", "product_id": product_id})

                tail = prices[-7:] if len(prices) >= 7 else prices
                if len(tail) >= 2:
                    moves = []
                    for i in range(1, len(tail)):
                        prev = tail[i - 1]
                        now = tail[i]
                        if prev == 0:
                            continue
                        moves.append(((now - prev) / prev) * 100)

                    if moves:
                        avg_move = sum(moves) / len(moves)
                        max_up = max(moves)
                        max_down = min(moves)
                        texts.append(
                            (
                                f"Short-term momentum for {product_id}: avg_daily_move={avg_move:.2f}%, "
                                f"max_up={max_up:.2f}%, max_down={max_down:.2f}% over recent days."
                            )
                        )
                        metadatas.append(
                            {"type": "momentum_summary", "product_id": product_id}
                        )

        if not texts:
            logger.warning(f"no documents to index for {product_id}")
            return 0

        self._vector_store.upsert_documents(product_id, texts, metadatas)
        logger.info(f"indexed {len(texts)} docs for {product_id}")
        return len(texts)
