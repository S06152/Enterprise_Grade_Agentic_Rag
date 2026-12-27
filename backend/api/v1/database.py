from fastapi import APIRouter, HTTPException

from backend.core.database import check_database_connection


router = APIRouter(
    prefix="/api/v1",
    tags=["Database"],
)


@router.get("/database/health")
def database_health():

    connected = check_database_connection()

    if not connected:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable.",
        )

    return {
        "status": "healthy",
        "database": "postgresql",
        "connected": True,
    }