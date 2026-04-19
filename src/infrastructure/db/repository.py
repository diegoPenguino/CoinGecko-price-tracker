from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from src.config import settings
from src.domain.interfaces import PriceRepository
from src.domain.models import PriceRecord
from src.infrastructure.db.models import PriceRecordOrm, ProductOrm


class SqlPriceRepository(PriceRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def save_price(self, record: PriceRecord) -> None:
        product = self._session.get(ProductOrm, record.product_id)
        if product is None:
            self._session.add(
                ProductOrm(
                    id=record.product_id,
                    title=record.title,
                    category_id=settings.cg_category_id,
                    source="coingecko",
                )
            )

        self._session.add(
            PriceRecordOrm(
                product_id=record.product_id,
                price=record.price,
                currency=record.currency,
                fetched_at=record.fetched_at,
            )
        )
        self._session.commit()

    def get_price_history(self, product_id: str, limit: int = 30) -> list[PriceRecord]:
        rows = (
            self._session.query(PriceRecordOrm)
            .filter(PriceRecordOrm.product_id == product_id)
            .order_by(PriceRecordOrm.fetched_at.desc())
            .limit(limit)
            .all()
        )
        product = self._session.get(ProductOrm, product_id)

        return [
            PriceRecord(
                product_id=row.product_id,
                title=product.title if product else "",
                price=row.price,
                currency=row.currency,
                fetched_at=row.fetched_at,
            )
            for row in rows
        ]

    def price_exists(self, product_id: str, fetched_at: datetime) -> bool:
        day_start = fetched_at.astimezone(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)

        row = (
            self._session.query(PriceRecordOrm.id)
            .filter(
                PriceRecordOrm.product_id == product_id,
                PriceRecordOrm.fetched_at >= day_start,
                PriceRecordOrm.fetched_at < day_end,
            )
            .first()
        )
        return row is not None

    def list_product_ids(self) -> list[str]:
        rows = self._session.query(ProductOrm.id).all()
        return [row[0] for row in rows]
