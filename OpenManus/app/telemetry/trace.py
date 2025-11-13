import json
from typing import Optional

import structlog
from fastapi import Request

HEADER_NAME = "X-Manus-Trace-Id"

# Flag indicating whether structlog.contextvars is available
try:
    from structlog.contextvars import (
        bind_contextvars,
        clear_contextvars,
        merge_contextvars,
    )

    _HAS_STRUCTLOG_CONTEXTVARS = True
except Exception:  # pragma: no cover - best-effort optional dependency
    bind_contextvars = clear_contextvars = merge_contextvars = None
    _HAS_STRUCTLOG_CONTEXTVARS = False


def generate_trace_id() -> str:
    """
    Generate a new trace ID.

    Uses uuid4().hex-equivalent logic via structlog or stdlib where possible,
    but the exact implementation detail is intentionally minimal and stable.
    """
    # Local import to avoid introducing a new global dependency pattern elsewhere.
    import uuid

    return uuid.uuid4().hex


def _extract_trace_id_from_json_body(request: Request) -> Optional[str]:
    """
    Best-effort extraction of `trace_id` from JSON body.

    - Non-blocking for non-JSON or invalid JSON.
    - Does NOT raise on errors; returns None instead.
    - Only used when header is absent.
    """
    # Only attempt for likely JSON content types
    content_type = request.headers.get("content-type", "")
    if "application/json" not in content_type.lower():
        return None

    # Body may already have been consumed by other middleware/routers.
    # To preserve backwards-compatibility and avoid side effects,
    # we:
    #   - use request.body() (cached by Starlette once read),
    #   - never mutate request.stream(),
    #   - swallow any parsing errors.
    async def _inner() -> Optional[str]:
        try:
            raw = await request.body()
            if not raw:
                return None
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                return None
            if isinstance(data, dict):
                trace_id = data.get("trace_id")
                if isinstance(trace_id, str) and trace_id:
                    return trace_id
            return None
        except Exception:
            return None

    # Return coroutine; caller decides whether to await.
    return _inner  # type: ignore[return-value]


async def get_trace_id_from_request(request: Request) -> str:
    """
    Resolve trace ID for an incoming request:

    Priority:
    1) X-Manus-Trace-Id header
    2) JSON body field `trace_id` (best-effort, tolerant of non-JSON)
    3) Newly generated trace ID

    Backwards-compatible: if no external trace ID is supplied, behaves
    exactly like previous random ID generation.
    """
    # 1) Header
    header_trace_id = request.headers.get(HEADER_NAME)
    if header_trace_id:
        return header_trace_id

    # 2) JSON body (best-effort, without breaking non-JSON)
    extractor = _extract_trace_id_from_json_body(request)
    if extractor is not None:
        # When _extract_trace_id_from_json_body returns a coroutine factory,
        # call and await it here.
        try:
            maybe_coro = extractor(request)  # type: ignore[operator]
        except TypeError:
            # Older path: extractor already is coroutine function bound to request
            maybe_coro = extractor  # type: ignore[assignment]
        try:
            trace_from_body = await maybe_coro  # type: ignore[func-returns-value]
        except Exception:
            trace_from_body = None
        if trace_from_body:
            return trace_from_body

    # 3) Fallback
    return generate_trace_id()


def set_trace_context(trace_id: str) -> None:
    """
    Bind the trace ID into the logging context if structlog.contextvars is available.

    Uses `correlation_id` as the canonical key, matching existing patterns.
    """
    if _HAS_STRUCTLOG_CONTEXTVARS and bind_contextvars is not None:
        try:
            bind_contextvars(correlation_id=trace_id)
        except Exception:
            # Best-effort only; do not break request handling.
            pass


def clear_trace_context() -> None:
    """
    Clear any bound structlog contextvars if available.
    """
    if _HAS_STRUCTLOG_CONTEXTVARS and clear_contextvars is not None:
        try:
            clear_contextvars()
        except Exception:
            # Best-effort only; do not break request handling.
            pass


def get_current_trace_id(default: Optional[str] = None) -> Optional[str]:
    """
    Retrieve the currently bound trace ID from structlog.contextvars if available.

    Returns:
        - correlation_id value if present
        - `default` otherwise (None by default)

    This is a helper for downstream components that want to read the active
    trace without threading it through every function call.
    """
    if _HAS_STRUCTLOG_CONTEXTVARS and merge_contextvars is not None:
        try:
            ctx = merge_contextvars()
            if not isinstance(ctx, dict):
                return default
            value = ctx.get("correlation_id")
            if isinstance(value, str) and value:
                return value
        except Exception:
            return default
    return default