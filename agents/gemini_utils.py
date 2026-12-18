"""Shared Gemini request helper with bounded retries for transient failures."""
from __future__ import annotations

import logging
import time
from typing import Any

logger = logging.getLogger(__name__)

_TRANSIENT_MARKERS = (
    "429",
    "500",
    "502",
    "503",
    "504",
    "unavailable",
    "resource_exhausted",
    "internal server error",
    "deadline exceeded",
    "temporarily",
)


def generate_content_with_retry(
    client: Any,
    *,
    model: str,
    contents: str,
    config: dict[str, Any] | None = None,
    attempts: int = 3,
    base_delay: float = 1.0,
) -> Any:
    """Call Gemini, retrying only transient service/rate-limit failures."""
    if attempts < 1:
        raise ValueError("attempts must be at least 1")

    for attempt in range(attempts):
        try:
            return client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            message = str(exc).lower()
            daily_quota_markers = (
                "quota exceeded",
                "requests per day",
                "per day limit exceeded",
                "free_tier_requests",
            )
            if any(marker in message for marker in daily_quota_markers):
                logger.error("Gemini daily quota exhausted; skipping retries.")
                raise
            transient = any(marker in message for marker in _TRANSIENT_MARKERS)
            if not transient or attempt == attempts - 1:
                raise
            delay = base_delay * (2 ** attempt)
            logger.warning(
                "Gemini temporarily unavailable; retrying in %.1f seconds "
                "(attempt %d/%d).",
                delay,
                attempt + 1,
                attempts,
            )
            time.sleep(delay)

    raise RuntimeError("Gemini request ended without a response")
