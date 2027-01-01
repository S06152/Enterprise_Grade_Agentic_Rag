from fastapi import APIRouter, HTTPException, status

from src.backend.core.database.database import check_database_connection


router = APIRouter(
    prefix="/api/v1",
    tags=["Database"],
)


@router.get("/database/health")
def database_health():
    """Check PostgreSQL database connectivity."""

    connected = check_database_connection()

    if not connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable.",
        )

    return {
        "status": "healthy",
        "database": "postgresql",
        "connected": True,
    }