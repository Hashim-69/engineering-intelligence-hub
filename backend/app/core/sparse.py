"""BM25-style sparse encoder for hybrid search.

Converts text into a sparse vector of term weights compatible with Qdrant's
``SparseVector`` format. Terms are mapped to integer indices via stable
hashing and weighted with BM25 term-frequency saturation.

No corpus-level IDF is needed — at query time Qdrant's sparse index
handles the term-matching and the RRF fusion balances sparse vs. dense.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from qdrant_client.http.models import SparseVector

from app.utils.logger import get_logger

logger = get_logger(__name__)

# BM25 hyperparameters
K1 = 1.2  # TF saturation factor
B = 0.75  # Length normalisation factor
AVG_DL = 256.0  # Assumed average document length (tokens)

# Vocabulary ceiling — sparse index slots are mapped into [0, VOCAB_SIZE).
VOCAB_SIZE = 2**18  # 262 144 buckets — keeps the hash space collision-low

# Minimal English stop-words (high-frequency, low-signal terms).
STOP_WORDS: frozenset[str] = frozenset({
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "it", "as", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did",
    "will", "would", "could", "should", "may", "might", "shall", "can",
    "not", "no", "nor", "so", "if", "then", "than", "that", "this",
    "these", "those", "i", "me", "my", "we", "our", "you", "your",
    "he", "him", "his", "she", "her", "they", "them", "their", "its",
    "what", "which", "who", "whom", "how", "when", "where", "why",
    "all", "each", "every", "both", "few", "more", "most", "other",
    "some", "such", "only", "own", "same", "about", "up", "out",
})

_TOKEN_RE = re.compile(r"[a-z0-9_]+")


# ---------------------------------------------------------------------------
# Tokenisation
# ---------------------------------------------------------------------------

def tokenize(text: str) -> list[str]:
    """Lowercase, extract alphanumeric tokens, drop stop-words."""
    return [
        tok for tok in _TOKEN_RE.findall(text.lower())
        if tok not in STOP_WORDS and len(tok) > 1
    ]


def _term_to_index(term: str) -> int:
    """Map a term to a stable integer index via Python's built-in hash."""
    # hash() is deterministic within a single Python process; for
    # cross-process stability we use a simple FNV-1a-style hash.
    h = 0x811C9DC5
    for ch in term:
        h ^= ord(ch)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h % VOCAB_SIZE


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def encode_sparse(text: str) -> SparseVector:
    """Encode *text* as a BM25-weighted sparse vector.

    Returns a :class:`qdrant_client.http.models.SparseVector` with
    ``indices`` (int) and ``values`` (float).
    """
    tokens = tokenize(text)
    if not tokens:
        return SparseVector(indices=[], values=[])

    dl = len(tokens)  # document length
    tf_counts = Counter(tokens)

    indices: list[int] = []
    values: list[float] = []

    for term, tf in tf_counts.items():
        # BM25 term-frequency component (without IDF):
        #   tf_score = (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl/avgdl))
        numerator = tf * (K1 + 1)
        denominator = tf + K1 * (1 - B + B * dl / AVG_DL)
        score = numerator / denominator

        indices.append(_term_to_index(term))
        values.append(round(score, 4))

    # Sort by index for deterministic ordering.
    paired = sorted(zip(indices, values))
    indices = [p[0] for p in paired]
    values = [p[1] for p in paired]

    return SparseVector(indices=indices, values=values)
