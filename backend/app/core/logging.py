"""Minimal JSON operational logging with privacy-safe allowlisted fields."""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from time import perf_counter
from typing import Any
from uuid import uuid4

from starlette.types import ASGIApp, Message, Receive, Scope, Send

request_id_context: ContextVar[str | None] = ContextVar("request_id", default=None)
SAFE_FIELDS = (
    "event",
    "request_id",
    "method",
    "route",
    "status_code",
    "duration_ms",
    "error_code",
    "project_id",
    "session_id",
    "run_id",
    "outcome",
)


class JsonFormatter(logging.Formatter):
    """Serialize only explicit safe operational fields."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": "agentscope-backend",
            "event": getattr(record, "event", "application_log"),
        }
        for name in SAFE_FIELDS:
            value = getattr(record, name, None)
            if value is not None:
                payload[name] = value
        return json.dumps(payload, separators=(",", ":"), sort_keys=True)


def configure_logging() -> None:
    logger = logging.getLogger("agentscope")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.disabled = False
    logger.setLevel(logging.INFO)
    logger.propagate = False


def log_event(event: str, **fields: Any) -> None:
    safe = {name: value for name, value in fields.items() if name in SAFE_FIELDS}
    safe["event"] = event
    safe.setdefault("request_id", request_id_context.get())
    logger = logging.getLogger("agentscope")
    logger.disabled = False
    logger.info(event, extra=safe)


class RequestLoggingMiddleware:
    """Emit one structured record and return a correlation identifier."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid4())
        token = request_id_context.set(request_id)
        started = perf_counter()
        status_code = 500

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            route = scope.get("route")
            normalized = getattr(route, "path", None) or "<unmatched>"
            log_event(
                "http_request",
                method=scope["method"],
                route=normalized,
                status_code=status_code,
                duration_ms=round((perf_counter() - started) * 1000, 3),
            )
            request_id_context.reset(token)
