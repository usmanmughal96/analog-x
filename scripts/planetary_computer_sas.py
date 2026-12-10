"""Bounded retry helper for public Microsoft Planetary Computer SAS requests.

This module intentionally uses only the Python standard library so the retry
policy can be unit-tested before optional raster/HTTP dependencies are installed.
"""
from __future__ import annotations

import time
from typing import Any, Callable

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def _is_transport_error(error: Exception) -> bool:
    """Recognize common network exceptions without importing requests."""
    module = error.__class__.__module__
    return isinstance(error, OSError) or module.startswith("requests.")


def get_collection_sas(
    http_get: Callable[..., Any],
    token_url: str,
    *,
    timeout: tuple[int, int] = (20, 60),
    max_attempts: int = 4,
    retry_delay_seconds: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
    on_retry: Callable[[Exception, int, float], None] | None = None,
) -> str:
    """Fetch a collection token with bounded retries for transient failures.

    Retries only HTTP 429/500/502/503/504 and common transport exceptions.
    Permanent HTTP errors, malformed JSON and successful responses without a
    token fail immediately. Delays grow exponentially and cap at eight seconds.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if retry_delay_seconds < 0:
        raise ValueError("retry_delay_seconds cannot be negative")

    last_error: Exception | None = None
    for attempt in range(max_attempts):
        try:
            response = http_get(token_url, timeout=timeout)
        except Exception as exc:
            if not _is_transport_error(exc):
                raise
            last_error = exc
        else:
            status_code = getattr(response, "status_code", None)
            if status_code in RETRYABLE_STATUS_CODES:
                try:
                    response.raise_for_status()
                except Exception as exc:
                    last_error = exc
                else:
                    last_error = RuntimeError(
                        f"Planetary Computer SAS endpoint returned retryable HTTP {status_code}"
                    )
            else:
                response.raise_for_status()
                payload = response.json()
                token = payload.get("token") if isinstance(payload, dict) else None
                if not token:
                    raise RuntimeError(
                        "Planetary Computer SAS token response contained no token"
                    )
                return str(token)

        if attempt + 1 >= max_attempts:
            if last_error is not None:
                raise last_error
            raise RuntimeError(
                "Planetary Computer SAS token request failed without an error response"
            )

        delay = min(retry_delay_seconds * (2 ** attempt), 8.0)
        next_attempt = attempt + 2
        if on_retry is not None:
            on_retry(last_error or RuntimeError("unknown transient error"), next_attempt, delay)
        if delay:
            sleep(delay)

    raise RuntimeError("Planetary Computer SAS retry loop exited unexpectedly")
