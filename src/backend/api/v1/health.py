from fastapi import APIRouter

from src.backend.core.config import get_settings


router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """Check FastAPI application health."""

    settings = get_settings()

    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


@router.get("/ready")
async def readiness_check():
    """Check basic application readiness."""

    return {
        "status": "ready",
    }