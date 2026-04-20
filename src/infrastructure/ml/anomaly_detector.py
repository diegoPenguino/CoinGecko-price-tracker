import logging
from datetime import datetime, timezone
from decimal import Decimal

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from src.config import settings
from src.domain.exceptions import AnomalyDetectionError
from src.domain.interfaces import AnomalyDetector
from src.domain.models import AnomalyType, PriceAnomaly, PriceRecord

logger = logging.getLogger(__name__)

MIN_HISTORY_POINTS = 5
RECENT_WINDOW_POINTS = 30


class IsolationForestDetector(AnomalyDetector):

    def __init__(self, contamination: float = 0.1) -> None:
        self._contamination = contamination
        self._threshold = settings.anomaly_price_drop_threshold
        self._ewma_span = settings.ewma_span
        self._rand_seed = 2212

    def detect(self, history: list[PriceRecord]) -> PriceAnomaly | None:
        if not history:
            return None

        if len(history) < MIN_HISTORY_POINTS:
            logger.info(
                f"not enough history for {history[0].product_id} ({len(history)} points)"
            )
            return None

        try:
            history_sorted = sorted(history, key=lambda r: r.fetched_at)
            prices = pd.Series([float(r.price) for r in history_sorted], dtype=float)
            n = len(prices)
            window_size = RECENT_WINDOW_POINTS if n > RECENT_WINDOW_POINTS else n
            recent_prices = prices.iloc[-window_size:]

            ewma_series = recent_prices.ewm(span=self._ewma_span).mean()
            ewma_baseline = float(ewma_series.iloc[-1])
            current_price = float(recent_prices.iloc[-1])
            prev_price = (
                float(recent_prices.iloc[-2])
                if len(recent_prices) > 1
                else current_price
            )

            delta = current_price - ewma_baseline
            denom_a = max(ewma_baseline, 1e-9)
            denom_b = max(prev_price, 1e-9)

            pct_change = delta / denom_a
            one_step_return = (current_price - prev_price) / denom_b

            model = IsolationForest(
                contamination=self._contamination,
                random_state=self._rand_seed,
            )
            reshaped = np.asarray(recent_prices, dtype=float).reshape(-1, 1)
            predictions = model.fit_predict(reshaped)
            scores = model.score_samples(reshaped)
            score_cutoff = float(np.quantile(scores, self._contamination))

            isolation_flagged = False
            if predictions[-1] == -1:
                isolation_flagged = True
            if scores[-1] <= score_cutoff:
                isolation_flagged = True

            threshold_flagged = False
            if abs(pct_change) >= self._threshold:
                threshold_flagged = True

            shock_limit = max(0.03, self._threshold * 0.75)
            shock_flagged = False
            if abs(one_step_return) >= shock_limit:
                shock_flagged = True

            should_alert = isolation_flagged or threshold_flagged or shock_flagged
            if should_alert is False:
                return None

            z_denom = recent_prices.std() + 1e-9
            z_score = float((current_price - recent_prices.mean()) / z_denom)

            conf_raw = (score_cutoff - scores[-1]) / (abs(score_cutoff) + 1e-9)
            confidence = float(
                np.clip(
                    conf_raw,
                    0,
                    1,
                )
            )

            anomaly_type = self._classify(pct_change)
            logger.info(
                f"anomaly detected for {history_sorted[-1].product_id}: pct_change={pct_change * 100:.2f}%, type={anomaly_type}"
            )

            return PriceAnomaly(
                product_id=history_sorted[-1].product_id,
                anomaly_type=anomaly_type,
                price_at_detection=Decimal(str(current_price)),
                baseline_price=Decimal(str(round(ewma_baseline, 2))),
                pct_change=round(pct_change, 4),
                z_score=round(z_score, 4),
                detected_at=datetime.now(timezone.utc),
                confidence=round(confidence, 4),
            )
        except Exception as exc:
            raise AnomalyDetectionError("Error detecting anomaly") from exc

    @staticmethod
    def _classify(pct_change: float) -> AnomalyType:
        if pct_change < -0.60:
            return AnomalyType.SOURCE_ERROR
        if pct_change < 0:
            return AnomalyType.REAL_OPPORTUNITY
        return AnomalyType.NORMAL
