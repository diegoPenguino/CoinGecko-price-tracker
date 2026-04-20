from fastapi import APIRouter, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.config import settings
from src.domain.models import PriceAlert
from src.infrastructure.coingecko.client import CoinGeckoClient
from src.infrastructure.db.repository import SqlPriceRepository
from src.infrastructure.llm.openai_client import OpenAIAlertGenerator
from src.infrastructure.ml.anomaly_detector import IsolationForestDetector
from src.infrastructure.vector_store.chroma_store import ChromaVectorStore
from src.use_cases.detect_anomalies import DetectAnomalies
from src.use_cases.generate_alert import GenerateAlert
from src.use_cases.index_product_documents import IndexProductDocuments

router = APIRouter()

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine)


@router.post("/trigger/{product_id}", response_model=PriceAlert)
def trigger_alert(product_id: str) -> PriceAlert:
    session = SessionLocal()
    try:
        repo = SqlPriceRepository(session)

        detect_uc = DetectAnomalies(repo, IsolationForestDetector())
        anomaly = detect_uc.execute(product_id)
        if anomaly is None:
            raise HTTPException(status_code=404, detail="No anomaly detected")

        vector_store = ChromaVectorStore()
        fetcher = CoinGeckoClient()

        index_uc = IndexProductDocuments(fetcher, vector_store)
        index_uc.execute(product_id)

        generate_uc = GenerateAlert(repo, vector_store, OpenAIAlertGenerator())
        return generate_uc.execute(anomaly)
    finally:
        session.close()
