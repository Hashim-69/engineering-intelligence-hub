"""Shared helper utilities."""

from __future__ import annotations

import json
from typing import Any


def count_tokens(text: str) -> int:
    """Return a rough token count by splitting on whitespace.

    This is a fast heuristic; for exact counts use a proper tokenizer.
    """
    return len(text.split())


def sanitize_metadata(meta: dict[str, Any] | None) -> dict[str, Any]:
    """Ensure every value in *meta* is JSON-serializable.

    Non-serializable values are converted to their string representation.
    Returns an empty dict when *meta* is ``None``.
    """
    if meta is None:
        return {}

    clean: dict[str, Any] = {}
    for key, value in meta.items():
        try:
            json.dumps(value)
            clean[key] = value
        except (TypeError, ValueError):
            clean[key] = str(value)
    return clean
