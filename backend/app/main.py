"""FastAPI application composition for the AgentScope modular monolith."""

from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.errors import install_exception_handlers
from app.core.request_limits import RequestSizeLimitMiddleware
from app.observability.api.routes import router as observability_router


def create_app() -> FastAPI:
    """Create the backend with platform and Phase 2 observability routes."""
    application = FastAPI(
        title="AgentScope Backend",
        version="0.2.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    application.add_middleware(RequestSizeLimitMiddleware)
    install_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(observability_router)
    return application


app = create_app()
