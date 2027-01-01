from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.v1.health import router as health_router
from backend.api.v1.database import router as database_router
from backend.api.v1.auth import router as auth_router
from backend.api.v1.admin import router as admin_router

from backend.core.config import get_settings
from backend.api.v1.documents import router as documents_router
from backend.api.v1.document_processing import (
    router as document_processing_router,
)

from backend.api.v1.document_ingestion import (
    router as document_ingestion_router,
)
settings = get_settings()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Agentic RAG Platform Backend",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[],
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["Content-Type"],
    )

    app.include_router(health_router)
    app.include_router(database_router)
    app.include_router(auth_router)
    app.include_router(admin_router)
    app.include_router(documents_router)
    app.include_router(document_processing_router)
    app.include_router(document_ingestion_router)
    return app


app = create_app()