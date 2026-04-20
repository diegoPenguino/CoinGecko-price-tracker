from fastapi import APIRouter
from openai import OpenAI
from pydantic import BaseModel

from src.config import settings
from src.infrastructure.vector_store.chroma_store import ChromaVectorStore

router = APIRouter()


class ChatRequest(BaseModel):
    product_id: str
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources_used: int


@router.post("/", response_model=ChatResponse)
def conversational_chat(request: ChatRequest) -> ChatResponse:
    vector_store = ChromaVectorStore()
    context_docs = vector_store.query(request.product_id, request.question, n_results=5)

    if not context_docs:
        return ChatResponse(answer="No product information available", sources_used=0)

    context = "\n\n".join([f"[{i + 1}] {doc}" for i, doc in enumerate(context_docs)])
    client = OpenAI(api_key=settings.openai_api_key)

    try:
        response = client.chat.completions.create(
            model=settings.openai_chat_model,
            messages=[
                {
                    "role": "system",
                    "content": "Answer only using provided context and cite source numbers.",
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {request.question}",
                },
            ],
            temperature=0.1,
        )
        answer = response.choices[0].message.content or "No answer."
        return ChatResponse(answer=answer, sources_used=len(context_docs))
    except Exception:
        fallback = "LLM unavailable right now. Context snippets:\n" + "\n".join(
            [f"- {doc[:220]}" for doc in context_docs[:3]]
        )
        return ChatResponse(answer=fallback, sources_used=len(context_docs))
