"""Global request-body size guard for JSON APIs."""

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.observability.domain.constants import MAX_REQUEST_BYTES


class RequestSizeLimitMiddleware:
    """Reject bodies over the Phase 2 limit before validation or persistence."""

    def __init__(self, app: ASGIApp, max_bytes: int = MAX_REQUEST_BYTES) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        length = headers.get(b"content-length")
        if length is not None and int(length) > self.max_bytes:
            body = (
                b'{"error":{"code":"request_too_large","message":'
                b'"Request body exceeds 192 KiB.","details":null}}'
            )
            await send(
                {
                    "type": "http.response.start",
                    "status": 413,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode("ascii")),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        consumed = 0

        async def limited_receive() -> Message:
            nonlocal consumed
            message = await receive()
            if message["type"] == "http.request":
                consumed += len(message.get("body", b""))
                if consumed > self.max_bytes:
                    raise _RequestBodyTooLarge
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _RequestBodyTooLarge:
            body = (
                b'{"error":{"code":"request_too_large","message":'
                b'"Request body exceeds 192 KiB.","details":null}}'
            )
            await send(
                {
                    "type": "http.response.start",
                    "status": 413,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode("ascii")),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})


class _RequestBodyTooLarge(Exception):
    pass
