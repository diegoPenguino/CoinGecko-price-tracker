from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres
    postgres_host: str
    postgres_port: int
    postgres_db: str
    postgres_user: str
    postgres_password: str = Field(repr=False)

    # OpenAI
    openai_api_key: str = Field(repr=False)
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o-mini"

    # CoinGecko
    cg_base_url: str = "https://api.coingecko.com/api/v3"
    cg_api_key: str = Field(default="", repr=False)
    cg_vs_currency: str = "usd"
    cg_category_id: str = "layer-1"

    # ChromaDB
    chroma_persist_dir: str = "./chroma_data"

    # Anomaly detection
    anomaly_price_drop_threshold: float = 0.03
    ewma_span: int = 7

    log_level: str = "INFO"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()  # pyright: ignore[reportCallIssue]
