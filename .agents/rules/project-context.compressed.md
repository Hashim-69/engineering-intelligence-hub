---
description: Compressed always-on project context (token-dense version of project-context.md)
globs: **/*
---

# EIH Context

## Stack

- API: FastAPI+Pydantic → `backend/app/api/`
- RAG core: sentence-transformers, Qdrant, cross-encoder, google-genai → `backend/app/core/`
- Services: LangChain loaders, Supabase logger → `backend/app/services/`
- Frontend: Next.js 15 App Router, Tailwind v4, Framer Motion → `frontend/src/`
- Vector DB: Qdrant, `QDRANT_MODE=memory` (dev) / `server` (prod)
- LLM: Gemini 2.0 Flash via `google.genai` → `generator.py`

## Pipeline

```
query → dense(all-MiniLM-L6-v2, 384d) + sparse(BM25) → Qdrant prefetch 20×2 → RRF → 10 → cross-encoder(ms-marco-MiniLM-L-6-v2) → top 3 → Gemini 2.0 Flash (grounded) → answer+sources → Supabase query_logs
```

## Active vs Legacy ⚠️

USE: `embedder.py` `generator.py` `retriever.py` `reranker.py`
DO NOT EXTEND: `embeddings.py` `llm.py` `vector_store.py` `rag_service.py` — legacy, pending removal.

## Conventions

- Qdrant collection `eng_hub`: named vectors `dense` (384d cosine), `sparse` (dot)
- Point payload: `text`, `source` (filename), `doc_type` (pdf/markdown/text)
- Routes: `/api/v1/*`
- Frontend proxies via `src/app/api/*/route.ts` → `localhost:8000`. Browser never hits backend direct.
- Env: `backend/.env` (gitignored), `frontend/.env.local`
- Every `/query` → fire-and-forget log to Supabase `query_logs` via `query_logger.py`
