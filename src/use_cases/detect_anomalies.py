import logging

from src.domain.interfaces import AnomalyDetector, PriceRepository
from src.domain.models import PriceAnomaly

logger = logging.getLogger(__name__)


class DetectAnomalies:
    def __init__(self, repository: PriceRepository, detector: AnomalyDetector) -> None:
        self._repository = repository
        self._detector = detector

    def execute(self, product_id: str) -> PriceAnomaly | None:
        history = self._repository.get_price_history(product_id, limit=120)
        anomaly = self._detector.detect(history)

        if anomaly is not None:
            logger.info(
                f"anomaly detected for {product_id}: {anomaly.anomaly_type} with change {anomaly.pct_change:.2%}"
            )

        return anomaly
