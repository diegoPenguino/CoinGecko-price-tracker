# FinUp Technical Task - Price Tracking System

This is a small price-tracking system with anomaly detection + RAG explanations.
Not much was tested sadly, but the main logic is there and can be extended.
Whole project was built for FinUp's technical task.

## What it does

- pulls prices from CoinGecko and stores them in Postgres
- runs anomaly detection on price history (EWMA + Isolation Forest)
- if anomaly exists, it can generate an alert using context docs + OpenAI
- has a chat endpoint that answers using vector context for one product/coin

## Main parts of project implemented

- ETL: To fetch current prices and fill history
- ML: To detect suspicious moves and classify anomaly type
- RAG: To index product/coin context, retrieve docs, generate explanation
- API: To provide endpoints to trigger alerts and ask chat questions

## Left to do:

- N8N integration, running in docker but not added
- Unit tests.
- Better documentation, as it was made a little on the fly...

## How to install everything

1. clone project
2. copy `.env.example` to `.env` and fill values (like OpenAI key, CoinGecko, etc)
3. create venv and install

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install --upgrade pip
pip install -e ".[dev]"
```

## Create Docker containers

```bash
docker compose up -d postgres n8n
```

## DB migration

```bash
alembic upgrade head
```

## Run API

```bash
uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload
```

## Quick test

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST "http://127.0.0.1:8000/chat/" \
  -H "Content-Type: application/json" \
  -d '{"product_id":"bitcoin","question":"Give me a quick summary!"}'
```

## API endpoints

Base URL: `http://127.0.0.1:8000`

1. Health

- `GET /health`
- simple check that API is alive

```bash
curl -s http://127.0.0.1:8000/health
```

Expected:

```json
{ "status": "ok, working!" }
```

2. Chat with product context

- `POST /chat/`
- body: `product_id`, `question`
- returns answer + how many context docs were used

```bash
curl -s -X POST "http://127.0.0.1:8000/chat/" \
  -H "Content-Type: application/json" \
  -d '{"product_id":"bitcoin","question":"Give me a quick summary!"}'
```

Example response:

```json
{ "answer": "...", "sources_used": 2 }
```

Notes:

- if it says `No product information available`, index docs first
- if OpenAI fails, API returns fallback context snippets instead of crashing

### How to index docs manually

There is no API endpoint for indexing right now, so run the following command:

```bash
python -c "from src.infrastructure.coingecko.client import CoinGeckoClient as F; from src.infrastructure.vector_store.chroma_store import ChromaVectorStore as V; from src.use_cases.index_product_documents import IndexProductDocuments as U; print(U(F(),V()).execute('bitcoin'))"
```

Some issues:

- CoinGecko does not contain reviews (`fetch_reviews` returns empty list)
- because of that, indexing includes a fallback from price history (30d summary + short-term momentum)
- so for coins like bitcoin you should still get docs indexed, but indexing is not really doing much for the moment

After indexing, retry chat:

```bash
curl -s -X POST "http://127.0.0.1:8000/chat/" \
  -H "Content-Type: application/json" \
  -d '{"product_id":"bitcoin","question":"Give me a quick summary!"}'
```

3. Trigger anomaly alert for one product

- `POST /alerts/trigger/{product_id}`
- runs: anomaly detection -> indexing -> LLM alert generation

```bash
curl -s -X POST "http://127.0.0.1:8000/alerts/trigger/bitcoin"
```

## Extra comments:

The idea initially was to use Mercado Libre API, but it was constantly returning 403 errors, so I switched to CoinGecko which is more straightforward for this task.

I personally did not like this decision, as the idea for mercado libre was to have actual reviews to work with RAG.

Also crypto is really volatile, so anomaly detection for crypto might have more false positives than for a more stable product, which is why i added EWMA to the equation.

Documentation is really missing, i might try to add some more later, really sorry about this.
