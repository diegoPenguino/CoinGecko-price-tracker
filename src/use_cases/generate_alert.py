import logging

from src.domain.interfaces import AlertGenerator, PriceRepository, VectorStore
from src.domain.models import PriceAlert, PriceAnomaly

logger = logging.getLogger(__name__)


class GenerateAlert:
    def __init__(
        self,
        repository: PriceRepository,
        vector_store: VectorStore,
        alert_generator: AlertGenerator,
    ) -> None:
        self._repository = repository
        self._vector_store = vector_store
        self._alert_generator = alert_generator

    def execute(self, anomaly: PriceAnomaly) -> PriceAlert:
        query = f"price drop {anomaly.pct_change * 100:.0f}% quality value risks"
        context_docs = self._vector_store.query(anomaly.product_id, query, n_results=5)
        alert = self._alert_generator.generate(anomaly, context_docs)
        logger.info(
            f"generated alert for {anomaly.product_id} with anomaly {anomaly.anomaly_type}"
        )
        return alert
