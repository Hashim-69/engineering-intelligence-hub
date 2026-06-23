import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile

from app.core.embedder import embed_and_store
from app.core.generator import generate_answer
from app.core.reranker import rerank
from app.core.retriever import retrieve
from app.models.schemas import (
    IngestResponse,
    QueryLogEntry,
    QueryRequest,
    QueryResponse,
)
from app.services import ingestion_pipeline
from app.services import query_logger
from app.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

# Map file extensions to ingestion pipeline source types.
EXT_TO_SOURCE_TYPE = {
    ".pdf": "pdf",
    ".md": "markdown",
    ".txt": "text",
    ".py": "text",
    ".js": "text",
    ".ts": "text",
    ".java": "text",
    ".go": "text",
    ".rs": "text",
    ".cpp": "text",
    ".c": "text",
    ".h": "text",
    ".yaml": "text",
    ".yml": "text",
    ".json": "text",
    ".toml": "text",
    ".cfg": "text",
    ".ini": "text",
    ".csv": "text",
    ".html": "text",
    ".xml": "text",
    ".rst": "text",
}


# ---------------------------------------------------------------------------
# POST /query
# ---------------------------------------------------------------------------

@router.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest) -> QueryResponse:
    """Embed the question → retrieve → re-rank → generate → log to Supabase."""
    logger.info("Query received: %s", request.question[:120])
    try:
        # 1. Retrieve top-10 candidates via hybrid search (dense + sparse)
        chunks = retrieve(request.question, top_k=10)
        logger.info("Retrieved %d candidate chunk(s)", len(chunks))

        # 2. Re-rank with cross-encoder → keep top 3
        top_chunks = rerank(request.question, chunks, top_n=3)
        logger.info("Re-ranked to %d chunk(s)", len(top_chunks))

        # 3. Generate grounded answer via Gemini 2.0 Flash
        result = generate_answer(request.question, top_chunks)

        # 4. Log to Supabase (fire-and-forget, won't block response)
        query_logger.log_query(
            question=request.question,
            answer=result.answer,
            sources=result.sources,
            model=result.model,
        )

        return QueryResponse(
            answer=result.answer,
            sources=result.sources,
            model=result.model,
        )
    except Exception as e:
        logger.exception("Query failed")
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# GET /history
# ---------------------------------------------------------------------------

@router.get("/history", response_model=list[QueryLogEntry])
async def history() -> list[QueryLogEntry]:
    """Return the 10 most recent query log entries."""
    try:
        rows = query_logger.get_recent(limit=10)
        return [QueryLogEntry(**row) for row in rows]
    except Exception as e:
        logger.exception("Failed to fetch history")
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# POST /ingest
# ---------------------------------------------------------------------------

@router.post("/ingest", response_model=IngestResponse)
async def ingest(file: UploadFile) -> IngestResponse:
    """Accept a file upload → load → chunk → embed → store in Qdrant."""
    filename = file.filename or "upload"
    suffix = Path(filename).suffix.lower()
    source_type = EXT_TO_SOURCE_TYPE.get(suffix)

    if source_type is None:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Supported: {', '.join(sorted(EXT_TO_SOURCE_TYPE))}",
        )

    logger.info("Ingest started: %s (type=%s)", filename, source_type)

    try:
        # 1. Save the upload to a temp file (preserving extension for loaders)
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        logger.info("Saved upload to %s (%d bytes)", tmp_path, len(content))

        # 2. Load & chunk via the ingestion pipeline
        chunks = ingestion_pipeline.run(tmp_path, source_type)

        # Tag every chunk with the original filename
        for doc in chunks:
            doc.metadata["source"] = filename

        logger.info("Chunked into %d pieces", len(chunks))

        # 3. Embed with sentence-transformers & store in Qdrant eng_hub
        stored = embed_and_store(chunks)

        # 4. Clean up temp file
        Path(tmp_path).unlink(missing_ok=True)

        return IngestResponse(
            message=f"Successfully ingested {stored} chunks from {filename}",
            filename=filename,
            doc_type=source_type,
            chunks=stored,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Ingest failed for %s", filename)
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------

@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}
