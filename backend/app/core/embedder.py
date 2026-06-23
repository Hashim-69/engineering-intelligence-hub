"""Embedder module — encodes LangChain documents and stores them in Qdrant.

Uses sentence-transformers directly (no LangChain wrapper) for dense
embeddings and a BM25-style sparse encoder for keyword vectors.
The Qdrant collection stores **both** under named vectors so the
retriever can run hybrid search with RRF fusion.
"""

from __future__ import annotations

import uuid
from pathlib import PurePosixPath

from langchain_core.documents import Document
from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    PointStruct,
    SparseVectorParams,
    VectorParams,
)
from sentence_transformers import SentenceTransformer

from app.config import settings
from app.core.sparse import encode_sparse
from app.utils.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
COLLECTION_NAME = "eng_hub"
VECTOR_SIZE = 384
MODEL_NAME = "all-MiniLM-L6-v2"

DENSE_VECTOR_NAME = "dense"
SPARSE_VECTOR_NAME = "sparse"


# ---------------------------------------------------------------------------
# Lazy singletons — created once per process
# ---------------------------------------------------------------------------
_model: SentenceTransformer | None = None
_client: QdrantClient | None = None


def _get_model() -> SentenceTransformer:
    """Load the sentence-transformer model (cached after first call)."""
    global _model
    if _model is None:
        logger.info("Loading embedding model '%s' …", MODEL_NAME)
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def _get_client() -> QdrantClient:
    """Return a Qdrant client, creating the collection if needed.

    Uses in-memory storage when ``QDRANT_MODE=memory`` (no server required),
    or connects to a remote Qdrant instance when ``QDRANT_MODE=server``.
    """
    global _client
    if _client is None:
        if settings.QDRANT_MODE == "memory":
            _client = QdrantClient(":memory:")
            logger.info("Using Qdrant in-memory mode (no server)")
        else:
            _client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
            logger.info("Connected to Qdrant at %s:%s", settings.QDRANT_HOST, settings.QDRANT_PORT)
        _ensure_collection(_client)
    return _client


def _ensure_collection(client: QdrantClient) -> None:
    """Create the ``eng_hub`` collection with dense + sparse vector config.

    If the collection already exists with the old (flat-vector) schema it
    is **recreated** to support hybrid search.
    """
    existing = {c.name for c in client.get_collections().collections}

    if COLLECTION_NAME in existing:
        info = client.get_collection(COLLECTION_NAME)
        # Detect old flat-vector schema (no named vectors).
        has_named_dense = (
            isinstance(info.config.params.vectors, dict)
            and DENSE_VECTOR_NAME in info.config.params.vectors
        )
        has_sparse = bool(
            info.config.params.sparse_vectors
            and SPARSE_VECTOR_NAME in info.config.params.sparse_vectors
        )

        if has_named_dense and has_sparse:
            logger.info("Qdrant collection '%s' already configured for hybrid search", COLLECTION_NAME)
            return

        # Old schema → recreate.
        logger.warning(
            "Recreating collection '%s' — upgrading to hybrid (dense + sparse) vectors",
            COLLECTION_NAME,
        )
        client.delete_collection(COLLECTION_NAME)

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config={
            DENSE_VECTOR_NAME: VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        },
        sparse_vectors_config={
            SPARSE_VECTOR_NAME: SparseVectorParams(),
        },
    )
    logger.info(
        "Created Qdrant collection '%s' (dense=%d-dim cosine + BM25 sparse)",
        COLLECTION_NAME,
        VECTOR_SIZE,
    )


# ---------------------------------------------------------------------------
# Payload helpers
# ---------------------------------------------------------------------------

def _extract_source(doc: Document) -> str:
    """Pull a clean filename from the document metadata."""
    raw = doc.metadata.get("source", "unknown")
    # If it looks like a path, return just the filename.
    if "/" in raw or "\\" in raw:
        return PurePosixPath(raw).name
    return raw


def _extract_doc_type(doc: Document) -> str:
    """Determine the document type from metadata or filename heuristics."""
    # Honour explicit metadata first.
    if "doc_type" in doc.metadata:
        return doc.metadata["doc_type"]
    if "source_type" in doc.metadata:
        return doc.metadata["source_type"]

    source = doc.metadata.get("source", "")
    ext = PurePosixPath(source).suffix.lower()
    type_map = {
        ".pdf": "pdf",
        ".md": "markdown",
        ".txt": "text",
        ".py": "code",
        ".js": "code",
        ".ts": "code",
        ".java": "code",
        ".go": "code",
        ".rs": "code",
        ".cpp": "code",
        ".c": "code",
        ".h": "code",
        ".yaml": "config",
        ".yml": "config",
        ".json": "config",
        ".toml": "config",
    }
    return type_map.get(ext, "unknown")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def embed_and_store(documents: list[Document]) -> int:
    """Embed *documents* and upsert them into the ``eng_hub`` collection.

    Each Qdrant point contains:
        - **dense vector**: 384-dim embedding from all-MiniLM-L6-v2
        - **sparse vector**: BM25-weighted term vector for keyword matching
        - **payload**:
            - ``text``     – the chunk's full text
            - ``source``   – source filename
            - ``doc_type`` – pdf | markdown | text | code | config | unknown

    Returns the number of points stored.
    """
    if not documents:
        logger.warning("embed_and_store called with an empty document list")
        return 0

    model = _get_model()
    client = _get_client()

    # --- encode all chunks ---
    texts = [doc.page_content for doc in documents]

    # Dense embeddings (batch).
    logger.info("Encoding %d chunk(s) with '%s' (dense) …", len(texts), MODEL_NAME)
    dense_vectors = model.encode(texts, show_progress_bar=len(texts) > 50)

    # Sparse embeddings (per-chunk BM25).
    logger.info("Encoding %d chunk(s) with BM25 (sparse) …", len(texts))
    sparse_vectors = [encode_sparse(t) for t in texts]

    # --- build Qdrant points ---
    points: list[PointStruct] = []
    for doc, dense_vec, sparse_vec in zip(documents, dense_vectors, sparse_vectors):
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector={
                DENSE_VECTOR_NAME: dense_vec.tolist(),
                SPARSE_VECTOR_NAME: sparse_vec,
            },
            payload={
                "text": doc.page_content,
                "source": _extract_source(doc),
                "doc_type": _extract_doc_type(doc),
            },
        )
        points.append(point)

    # --- upsert in batches of 256 ---
    batch_size = 256
    for i in range(0, len(points), batch_size):
        batch = points[i : i + batch_size]
        client.upsert(collection_name=COLLECTION_NAME, points=batch)
        logger.info(
            "Upserted batch %d–%d (%d points)",
            i + 1,
            min(i + batch_size, len(points)),
            len(batch),
        )

    logger.info(
        "✅ Stored %d points in '%s' (dense + sparse)",
        len(points),
        COLLECTION_NAME,
    )
    return len(points)
