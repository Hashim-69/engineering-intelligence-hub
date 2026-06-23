"""Reranker module — re-scores retrieved chunks with a cross-encoder.

Uses ``cross-encoder/ms-marco-MiniLM-L-6-v2`` from HuggingFace to compute
a relevance score for each (query, chunk) pair. The cross-encoder sees
both texts jointly, giving much more accurate relevance judgements than
the bi-encoder retrieval stage.
"""

from __future__ import annotations

from sentence_transformers import CrossEncoder

from app.core.retriever import RetrievedChunk
from app.utils.logger import get_logger

logger = get_logger(__name__)

MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"
DEFAULT_TOP_N = 3

# ---------------------------------------------------------------------------
# Lazy singleton
# ---------------------------------------------------------------------------
_model: CrossEncoder | None = None


def _get_model() -> CrossEncoder:
    """Load the cross-encoder model (cached after first call)."""
    global _model
    if _model is None:
        logger.info("Loading cross-encoder '%s' …", MODEL_NAME)
        _model = CrossEncoder(MODEL_NAME)
        logger.info("Cross-encoder ready")
    return _model


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def rerank(
    query: str,
    chunks: list[RetrievedChunk],
    top_n: int = DEFAULT_TOP_N,
) -> list[RetrievedChunk]:
    """Re-rank *chunks* by cross-encoder relevance and return the top *top_n*.

    Parameters
    ----------
    query:
        The original user question.
    chunks:
        Candidate chunks from the retriever (typically 10–20).
    top_n:
        How many chunks to keep after re-ranking (default **3**).

    Returns
    -------
    list[RetrievedChunk]
        The *top_n* chunks, re-ordered by cross-encoder score (highest first).
        Each chunk's ``score`` is replaced with the cross-encoder score.
    """
    if not chunks:
        return []

    model = _get_model()

    # Build (query, passage) pairs for the cross-encoder.
    pairs = [(query, chunk.text) for chunk in chunks]

    logger.info(
        "Re-ranking %d chunk(s) with '%s' …",
        len(pairs),
        MODEL_NAME,
    )
    scores = model.predict(pairs)

    # Attach cross-encoder scores and sort descending.
    scored = sorted(
        zip(chunks, scores),
        key=lambda x: float(x[1]),
        reverse=True,
    )

    reranked: list[RetrievedChunk] = []
    for chunk, score in scored[:top_n]:
        reranked.append(
            RetrievedChunk(
                text=chunk.text,
                source=chunk.source,
                doc_type=chunk.doc_type,
                score=float(score),
            )
        )

    logger.info(
        "Re-ranked → kept top %d (scores: %s)",
        len(reranked),
        ", ".join(f"{c.score:.4f}" for c in reranked),
    )
    return reranked
