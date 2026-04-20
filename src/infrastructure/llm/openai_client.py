import logging
from datetime import datetime, timezone

from openai import OpenAI

from src.config import settings
from src.domain.exceptions import AlertGenerationError
from src.domain.interfaces import AlertGenerator
from src.domain.models import PriceAlert, PriceAnomaly

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You aren an expert price analysis assitant, especially skilled at analyzing price drops and their implications for consumers.
Use only the provided context documents to generate a concise alert explaining the potential risks or reasons behind the price drop. Focus on consumer impact and actionable insights. If the context is insufficient to generate a meaningful alert, say so. Do not speculate beyond the provided information.
Be concise. Max 200 words.
Structure response as: Summary | Pros | Cons | Recommendation.
"""


class OpenAIAlertGenerator(AlertGenerator):
    def __init__(self) -> None:
        self._client = OpenAI(api_key=settings.openai_api_key)
        self._model = settings.openai_chat_model

    def generate(self, anomaly: PriceAnomaly, context_docs: list[str]) -> PriceAlert:
        if not context_docs:
            raise AlertGenerationError(
                f"no context docs for product {anomaly.product_id}"
            )

        context_block = "\n\n".join(
            [f"[Doc {i + 1}] {doc}" for i, doc in enumerate(context_docs)]
        )
        user_message = (
            f"Product ID: {anomaly.product_id}\n"
            f"Current price: {anomaly.price_at_detection}\n"
            f"Baseline price: {anomaly.baseline_price}\n"
            f"Change: {anomaly.pct_change * 100:.1f}%\n"
            f"Anomaly type: {anomaly.anomaly_type.value}\n"
            f"Confidence: {anomaly.confidence:.2f}\n\n"
            f"Context:\n{context_block}\n\n"
            "Generate the alert based on the above information."
        )

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.1,
            )
        except Exception as exc:  # noqa: BLE001
            raise AlertGenerationError(f"openai call failed: {exc}") from exc

        explanation = response.choices[0].message.content or ""
        sources = [f"Doc {i + 1}" for i in range(len(context_docs))]

        return PriceAlert(
            product_id=anomaly.product_id,
            anomaly=anomaly,
            explanation=explanation,
            sources_cited=sources,
            generated_at=datetime.now(timezone.utc),
        )
