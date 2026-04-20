from fastapi import FastAPI

from src.api.routes import alerts, chat
from src.shared.logger import configure_logging

configure_logging()

app = FastAPI(title="CoinGecko Price Tracker", version="1.0.0")

app.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
app.include_router(chat.router, prefix="/chat", tags=["chat"])


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok, working!"}
