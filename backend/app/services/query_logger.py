"""Query logger — persists every Q&A pair to the Supabase ``query_logs`` table.

Table schema (create this in Supabase SQL editor):

    create table query_logs (
        id         uuid primary key default gen_random_uuid(),
        question   text not null,
        answer     text not null,
        sources    jsonb not null default '[]',
        model      text,
        created_at timestamptz not null default now()
    );

    -- Index for fetching recent queries quickly
    create index idx_query_logs_created_at on query_logs (created_at desc);
"""

from __future__ import annotations

from supabase import create_client, Client

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Lazy singleton
# ---------------------------------------------------------------------------
_client: Client | None = None


def _get_client() -> Client | None:
    """Return the Supabase client, or None if credentials are missing."""
    global _client
    if _client is None:
        if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
            logger.warning("SUPABASE_URL / SUPABASE_KEY not set — query logging disabled")
            return None
        _client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        logger.info("Supabase client initialised")
    return _client


TABLE = "query_logs"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def log_query(question: str, answer: str, sources: list[str], model: str) -> None:
    """Insert a row into ``query_logs``. Fails silently so queries still work."""
    client = _get_client()
    if client is None:
        return

    try:
        client.table(TABLE).insert({
            "question": question,
            "answer": answer,
            "sources": sources,
            "model": model,
        }).execute()
        logger.info("Logged query to Supabase")
    except Exception:
        logger.exception("Failed to log query to Supabase — continuing anyway")


def get_recent(limit: int = 10) -> list[dict]:
    """Fetch the *limit* most recent query logs, newest first."""
    client = _get_client()
    if client is None:
        return []

    try:
        result = (
            client
            .table(TABLE)
            .select("id, question, answer, sources, model, created_at")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return result.data
    except Exception:
        logger.exception("Failed to fetch query history from Supabase")
        return []
