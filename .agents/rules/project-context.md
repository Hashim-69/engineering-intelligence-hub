---
description: Always-on project context for the Engineering Intelligence Hub
globs: **/*
---

# Engineering Intelligence Hub — Project Context

## Architecture

| Layer | Stack | Directory |
|-------|-------|-----------|
| API | FastAPI, Pydantic | `backend/app/api/` |
| RAG Core | sentence-transformers, Qdrant, cross-encoder, google-genai | `backend/app/core/` |
| Services | LangChain loaders, Supabase logger | `backend/app/services/` |
| Frontend | Next.js 15 (App Router), Tailwind v4, Framer Motion | `frontend/src/` |
| Vector DB | Qdrant (in-memory dev, server prod) | config: `QDRANT_MODE` |
| LLM | Gemini 2.0 Flash via `google.genai` SDK | `backend/app/core/generator.py` |

## Query Pipeline

```
Question → dense encode (all-MiniLM-L6-v2, 384-dim)
         + sparse encode (BM25 term vectors)
         → Qdrant hybrid search (prefetch 20 per branch)
         → RRF fusion → 10 candidates
         → cross-encoder rerank (ms-marco-MiniLM-L-6-v2) → top 3
         → Gemini 2.0 Flash (grounded, system prompt forbids hallucination)
         → answer + sources → Supabase query_logs
```

## Active vs Legacy Files

| Active (use these) | Legacy (do NOT extend) |
|---------------------|------------------------|
| `embedder.py` — hybrid dense+sparse embedding + Qdrant storage | `embeddings.py` — old LangChain HuggingFace wrapper |
| `generator.py` — Gemini via `google.genai` | `llm.py` — old LangChain LLM wrapper |
| `retriever.py` — hybrid search + RRF fusion | `vector_store.py` — old LangChain Qdrant store |
| `reranker.py` — cross-encoder reranking | `rag_service.py` — old monolithic RAG orchestrator |

New work MUST use the active files. Legacy files exist only for reference and will be removed.

## Key Conventions

- **Qdrant collection**: `eng_hub` with named vectors `dense` (384-dim cosine) and `sparse` (sparse dot).
- **Metadata per point**: `text`, `source` (original filename), `doc_type` (pdf/markdown/text).
- **API prefix**: all routes under `/api/v1/`.
- **Frontend proxies**: Next.js API routes in `src/app/api/*/route.ts` proxy to `localhost:8000`. Browser never calls backend directly.
- **Env vars**: stored in `backend/.env` (gitignored). Frontend uses `frontend/.env.local`.
- **Query logging**: every `/query` response is logged to Supabase `query_logs` table via fire-and-forget in `query_logger.py`.
