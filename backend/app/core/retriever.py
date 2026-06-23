"""Retriever module — hybrid search over the Qdrant ``eng_hub`` collection.

Combines **dense** semantic search (sentence-transformers all-MiniLM-L6-v2)
with **sparse** BM25 keyword search, merged via Reciprocal Rank Fusion (RRF).

Reuses the same model and Qdrant client singletons from the embedder module.
"""

from __future__ import annotations

from dataclasses import dataclass

from qdrant_client.http.models import Fusion, FusionQuery, Prefetch

from app.core.embedder import (
    COLLECTION_NAME,
    DENSE_VECTOR_NAME,
    MODEL_NAME,
    SPARSE_VECTOR_NAME,
    _get_client,
    _get_model,
)
from app.core.sparse import encode_sparse
from app.utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_TOP_K = 5
# How many candidates each branch (dense / sparse) fetches before RRF fusion.
PREFETCH_LIMIT = 20


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class RetrievedChunk:
    """A single search result returned by :func:`retrieve`."""

    text: str
    source: str
    doc_type: str
    score: float

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "source": self.source,
            "doc_type": self.doc_type,
            "score": round(self.score, 4),
        }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def retrieve(query: str, top_k: int = DEFAULT_TOP_K) -> list[RetrievedChunk]:
    """Run hybrid search and return the *top_k* best chunks.

    Pipeline
    --------
    1. Encode the query into a **dense** vector (all-MiniLM-L6-v2).
    2. Encode the query into a **sparse** BM25 vector.
    3. Issue two ``Prefetch`` branches against Qdrant — one per vector.
    4. Fuse the two candidate sets with **Reciprocal Rank Fusion (RRF)**.
    5. Return the top-k results ranked by the fused score.

    Parameters
    ----------
    query:
        Natural-language question or search string.
    top_k:
        Number of results to return (default **5**).

    Returns
    -------
    list[RetrievedChunk]
        Ranked results, each containing ``text``, ``source``, ``doc_type``,
        and a fused ``score``.
    """
    if not query.strip():
        logger.warning("retrieve called with an empty query")
        return []

    model = _get_model()
    client = _get_client()

    # --- 1. Dense encoding ---
    logger.info("Encoding query (%d chars) — dense '%s'", len(query), MODEL_NAME)
    dense_vector = model.encode(query).tolist()

    # --- 2. Sparse encoding ---
    sparse_vector = encode_sparse(query)
    logger.info(
        "Encoded query — sparse BM25 (%d non-zero terms)",
        len(sparse_vector.indices),
    )

    # --- 3 & 4. Hybrid search with RRF fusion ---
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        prefetch=[
            Prefetch(
                query=dense_vector,
                using=DENSE_VECTOR_NAME,
                limit=PREFETCH_LIMIT,
            ),
            Prefetch(
                query=sparse_vector,
                using=SPARSE_VECTOR_NAME,
                limit=PREFETCH_LIMIT,
            ),
        ],
        query=FusionQuery(fusion=Fusion.RRF),
        limit=top_k,
        with_payload=True,
    )

    # --- 5. Build results ---
    chunks: list[RetrievedChunk] = []
    for point in results.points:
        payload = point.payload or {}
        chunks.append(
            RetrievedChunk(
                text=payload.get("text", ""),
                source=payload.get("source", "unknown"),
                doc_type=payload.get("doc_type", "unknown"),
                score=point.score,
            )
        )

    logger.info(
        "Hybrid search returned %d chunk(s) (top RRF score=%.4f)",
        len(chunks),
        chunks[0].score if chunks else 0.0,
    )
    return chunks
