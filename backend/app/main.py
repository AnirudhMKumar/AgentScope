"""FastAPI application entry point for the Phase 1 platform foundation."""

from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.errors import install_exception_handlers


def create_app() -> FastAPI:
    """Create the backend with only the two Phase 1 routes."""
    application = FastAPI(
        title="AgentScope Backend",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    install_exception_handlers(application)
    application.include_router(health_router)
    return application


app = create_app()
