# AI Services

This folder is reserved for separately scaled retrieval and ingestion workers. The current FastAPI app keeps those services in-process for local development while preserving service boundaries:

- `backend/app/rag/embeddings.py`
- `backend/app/rag/retriever.py`
- `backend/app/services/ingestion.py`
- `backend/app/services/llm.py`

In production, move ingestion and reranking into queue workers without changing the API contracts.

