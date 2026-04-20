import logging

import chromadb
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction

from src.config import settings
from src.domain.interfaces import VectorStore

logger = logging.getLogger(__name__)


class ChromaVectorStore(VectorStore):
    def __init__(self) -> None:
        self._client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        self._embedding = OpenAIEmbeddingFunction(
            api_key=settings.openai_api_key,
            model_name=settings.openai_embedding_model,
        )

    def _collection(self, product_id: str):
        return self._client.get_or_create_collection(
            name=f"product_{product_id}",
            embedding_function=self._embedding,
        )

    def upsert_documents(
        self, product_id: str, texts: list[str], metadatas: list[dict]
    ) -> None:
        if not texts:
            return
        col = self._collection(product_id)
        ids = [f"{product_id}_{i}" for i in range(len(texts))]
        col.upsert(documents=texts, metadatas=metadatas, ids=ids)
        logger.info("upserted %d docs for %s", len(texts), product_id)

    def query(self, product_id: str, query_text: str, n_results: int = 5) -> list[str]:
        col = self._collection(product_id)
        out = col.query(query_texts=[query_text], n_results=n_results)
        docs = out.get("documents", [[]])[0]
        return [d for d in docs if isinstance(d, str)]
