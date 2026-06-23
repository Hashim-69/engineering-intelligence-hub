"""Generator module — produces grounded answers via Gemini 2.0 Flash.

Uses the ``google-genai`` SDK (the current, maintained package).
The model is instructed to answer **only** from the supplied context chunks
and to explicitly state when the context is insufficient.
"""

from __future__ import annotations

from dataclasses import dataclass

from google import genai
from google.genai import types

from app.config import settings
from app.core.retriever import RetrievedChunk
from app.utils.logger import get_logger

logger = get_logger(__name__)

MODEL_NAME = "gemini-flash-latest"

# ---------------------------------------------------------------------------
# Lazy singleton
# ---------------------------------------------------------------------------
_client: genai.Client | None = None


def _get_client() -> genai.Client:
    """Return a cached Gemini client."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.GOOGLE_API_KEY)
        logger.info("Initialised Gemini client for model '%s'", MODEL_NAME)
    return _client


# ---------------------------------------------------------------------------
# Prompt construction
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
You are a precise technical assistant for the Engineering Intelligence Hub.

RULES — follow these strictly:
1. Answer the user's question using ONLY the context chunks provided below.
2. If the context does not contain enough information to answer, respond with:
   "I don't have enough information in the provided context to answer this question."
3. Do NOT use any prior knowledge. Do NOT hallucinate or invent facts.
4. Cite the source filename when referencing a specific chunk (e.g. [source: filename]).
5. Keep the answer clear, concise, and well-structured.\
"""


def _build_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    """Assemble the full prompt with numbered context blocks."""
    context_parts: list[str] = []
    for i, chunk in enumerate(chunks, 1):
        context_parts.append(
            f"--- Chunk {i} [source: {chunk.source}] [type: {chunk.doc_type}] ---\n"
            f"{chunk.text}"
        )

    context_block = "\n\n".join(context_parts)

    return (
        f"=== CONTEXT ===\n{context_block}\n\n"
        f"=== QUESTION ===\n{question}\n\n"
        f"=== ANSWER ==="
    )


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class GeneratedAnswer:
    """The model's response together with the sources it was grounded on."""

    answer: str
    sources: list[str]
    model: str

    def to_dict(self) -> dict:
        return {
            "answer": self.answer,
            "sources": self.sources,
            "model": self.model,
        }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_answer(question: str, chunks: list[RetrievedChunk]) -> GeneratedAnswer:
    """Produce a grounded answer to *question* using *chunks* as context.

    Parameters
    ----------
    question:
        The user's natural-language question.
    chunks:
        Retrieved context chunks (typically from :func:`app.core.retriever.retrieve`).

    Returns
    -------
    GeneratedAnswer
        Contains the ``answer`` text, a deduplicated ``sources`` list, and
        the ``model`` name used.
    """
    if not chunks:
        logger.warning("generate_answer called with no context chunks")
        return GeneratedAnswer(
            answer="I don't have enough information in the provided context to answer this question.",
            sources=[],
            model=MODEL_NAME,
        )

    client = _get_client()
    prompt = _build_prompt(question, chunks)

    logger.info(
        "Generating answer with '%s' — %d context chunk(s), question length %d chars",
        MODEL_NAME,
        len(chunks),
        len(question),
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,
            max_output_tokens=1024,
        ),
    )
    answer_text = response.text.strip()

    # Deduplicated, ordered list of source filenames.
    sources: list[str] = list(dict.fromkeys(c.source for c in chunks))

    logger.info("Answer generated (%d chars, %d source(s))", len(answer_text), len(sources))

    return GeneratedAnswer(
        answer=answer_text,
        sources=sources,
        model=MODEL_NAME,
    )
