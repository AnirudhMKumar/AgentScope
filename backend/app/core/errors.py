"""Common API error contract and exception handlers."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorBody(BaseModel):
    """Stable details included in every API error response."""

    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    """Standard top-level JSON error envelope."""

    error: ErrorBody


class AppError(Exception):
    """Base class for expected platform errors."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int,
        details: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class DatabaseUnavailableError(AppError):
    """Raised when the readiness database probe cannot complete."""

    def __init__(self) -> None:
        super().__init__(
            code="database_unavailable",
            message="PostgreSQL is unavailable.",
            status_code=503,
        )


def _response(
    status_code: int, code: str, message: str, details: Any | None = None
) -> JSONResponse:
    payload = ErrorResponse(error=ErrorBody(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


def install_exception_handlers(app: FastAPI) -> None:
    """Install the standard error envelope for expected framework failures."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, error: AppError) -> JSONResponse:
        return _response(error.status_code, error.code, error.message, error.details)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, error: RequestValidationError
    ) -> JSONResponse:
        return _response(
            422, "validation_error", "Request validation failed.", jsonable_encoder(error.errors())
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(_request: Request, _error: IntegrityError) -> JSONResponse:
        return _response(
            409, "persistence_conflict", "Request conflicts with immutable stored data."
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_request: Request, error: StarletteHTTPException) -> JSONResponse:
        message = error.detail if isinstance(error.detail, str) else "HTTP request failed."
        return _response(error.status_code, "http_error", message)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, _error: Exception) -> JSONResponse:
        return _response(500, "internal_server_error", "Internal server error.")
