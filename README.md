# Engineering Intelligence Hub

A **Retrieval-Augmented Generation (RAG)** system that lets you ingest engineering documents, search them with hybrid retrieval (dense + sparse + cross-encoder re-ranking), and get answers grounded in your docs via Gemini 2.0 Flash.

## Project Structure

```
engineering-intelligence-hub/
├── backend/                  # FastAPI + RAG pipeline
│   ├── app/
│   │   ├── api/routes.py           # POST /query, /ingest, GET /history, /health
│   │   ├── config.py               # Pydantic settings
│   │   ├── main.py                 # FastAPI entrypoint
│   │   ├── core/
│   │   │   ├── embedder.py         # Dense + sparse embedding → Qdrant
│   │   │   ├── generator.py        # Gemini 2.0 Flash generation
│   │   │   ├── reranker.py         # Cross-encoder re-ranking
│   │   │   ├── retriever.py        # Hybrid search (dense + BM25 + RRF)
│   │   │   └── sparse.py           # BM25 sparse encoder
│   │   ├── models/schemas.py       # Pydantic request/response models
│   │   └── services/
│   │       ├── ingestion_pipeline.py
│   │       └── query_logger.py     # Supabase query history
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env                        # Credentials (gitignored)
│
├── frontend/                 # Next.js 15 + Tailwind v4
│   └── src/app/
│       ├── layout.tsx
│       ├── page.tsx                # Chat UI + history sidebar
│       └── globals.css             # Dark theme
│
├── docker-compose.yml        # Orchestrates Qdrant + backend
└── README.md
```

## Quick Start

### 1. Configure

```bash
cd backend
cp .env.example .env
# Edit .env — add your GOOGLE_API_KEY, SUPABASE_URL, SUPABASE_KEY
```

### 2. Create the Supabase table (one-time)

Run in your Supabase SQL editor:

```sql
create table query_logs (
    id         uuid primary key default gen_random_uuid(),
    question   text not null,
    answer     text not null,
    sources    jsonb not null default '[]',
    model      text,
    created_at timestamptz not null default now()
);
create index idx_query_logs_created_at on query_logs (created_at desc);
```

### 3. Start the backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

> Qdrant runs in-memory by default (`QDRANT_MODE=memory`). For persistent storage, use Docker: `docker compose up qdrant -d` from the project root and set `QDRANT_MODE=server` in `.env`.

### 4. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000**.

## API Endpoints

All endpoints are prefixed with `/api/v1`.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/query` | Ask a question — retrieves, re-ranks, generates |
| `POST` | `/ingest` | Upload a file (PDF, MD, TXT, code) |
| `GET` | `/history` | Last 10 query logs from Supabase |
| `GET` | `/health` | Health check |

## Query Pipeline

```
Question → dense encode (all-MiniLM-L6-v2) + sparse encode (BM25)
    → Qdrant hybrid search (20 candidates × 2 branches)
    → RRF fusion → 10 candidates
    → Cross-encoder re-rank (ms-marco-MiniLM-L-6-v2) → top 3
    → Gemini 2.0 Flash (grounded generation)
    → Answer + sources → log to Supabase
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_API_KEY` | *(required)* | Google API key for Gemini |
| `QDRANT_HOST` | `localhost` | Qdrant server host |
| `QDRANT_PORT` | `6333` | Qdrant server port |
| `QDRANT_MODE` | `memory` | `memory` or `server` |
| `SUPABASE_URL` | *(optional)* | Supabase project URL |
| `SUPABASE_KEY` | *(optional)* | Supabase anon key |

## License

MIT
