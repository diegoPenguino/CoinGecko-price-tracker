from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DECIMAL,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ProductOrm(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    category_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    prices: Mapped[list["PriceRecordOrm"]] = relationship(back_populates="product")
    anomalies: Mapped[list["AnomalyOrm"]] = relationship(back_populates="product")


class PriceRecordOrm(Base):
    __tablename__ = "price_records"
    __table_args__ = (
        UniqueConstraint("product_id", "fetched_at", name="uq_product_fetch"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), nullable=False)
    price: Mapped[Decimal] = mapped_column(DECIMAL(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    product: Mapped["ProductOrm"] = relationship(back_populates="prices")


class AnomalyOrm(Base):
    __tablename__ = "anomalies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), nullable=False)
    anomaly_type: Mapped[str] = mapped_column(String(32), nullable=False)
    price_at_detection: Mapped[Decimal] = mapped_column(DECIMAL(14, 2), nullable=False)
    baseline_price: Mapped[Decimal] = mapped_column(DECIMAL(14, 2), nullable=False)
    pct_change: Mapped[float] = mapped_column(Float, nullable=False)
    z_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text)

    product: Mapped["ProductOrm"] = relationship(back_populates="anomalies")
