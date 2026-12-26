from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from backend.core.test_security import require_test_admin
from backend.schemas.test_jobs import TestJobRequest
from workers.testing.suite_registry import (
    APPROVED_SUITES,
    get_approved_suite,
)


router = APIRouter(
    prefix="/api/v1/admin/tests",
    tags=["Administration - Testing"],
    dependencies=[Depends(require_test_admin)],
)


@router.get("/suites")
async def list_test_suites():
    return {
        "suites": [
            {
                "suite_id": suite.suite_id,
                "timeout_seconds": suite.timeout_seconds,
            }
            for suite in APPROVED_SUITES.values()
        ]
    }


@router.post("/jobs", status_code=503)
async def create_test_job(request: TestJobRequest):
    try:
        get_approved_suite(request.suite_id)

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Unapproved test suite.",
        )

    raise HTTPException(
        status_code=503,
        detail="Test queue is not configured.",
    )