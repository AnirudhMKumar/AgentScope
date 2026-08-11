"""FastAPI application composition for the AgentScope modular monolith."""

from fastapi import FastAPI

from app.api.health import router as health_router
from app.benchmark.api.routes import router as benchmark_router
from app.core.errors import install_exception_handlers
from app.core.logging import RequestLoggingMiddleware, configure_logging
from app.core.request_limits import RequestSizeLimitMiddleware
from app.observability.api.routes import router as observability_router
from app.review.api.routes import router as review_router


def create_app() -> FastAPI:
    """Create the backend with platform, observability, review, and benchmark routes."""
    configure_logging()
    application = FastAPI(
        title="AgentScope Backend",
        version="0.5.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    application.add_middleware(RequestSizeLimitMiddleware)
    application.add_middleware(RequestLoggingMiddleware)
    install_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(observability_router)
    application.include_router(review_router)
    application.include_router(benchmark_router)
    return application


app = create_app()
