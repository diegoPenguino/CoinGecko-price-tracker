from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


class AnomalyType(str, Enum):
    REAL_OPPORTUNITY = "real_opportunity"
    SOURCE_ERROR = "source_error"
    NORMAL = "normal"


class PriceRecord(BaseModel):
    product_id: str
    title: str
    price: Decimal
    currency: str
    source: str
    fetched_at: datetime


class PriceAnomaly(BaseModel):
    product_id: str
    anomaly_type: AnomalyType
    price_at_detection: Decimal
    baseline_price: Decimal
    pct_change: float
    z_score: float
    detected_at: datetime
    confidence: float = Field(ge=0.0, le=1.0)


class PriceAlert(BaseModel):
    product_id: str
    anomaly: PriceAnomaly
    explanation: str
    sources_cited: list[str]
    generated_at: datetime
