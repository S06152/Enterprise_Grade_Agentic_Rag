from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class TestJobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"


class TestJobRequest(BaseModel):
    suite_id: str = Field(
        min_length=1,
        max_length=50,
        pattern=r"^[a-z0-9_]+$",
    )


class TestJobResponse(BaseModel):
    job_id: UUID
    suite_id: str
    status: TestJobStatus
    created_at: datetime


class TestJobResult(BaseModel):
    job_id: UUID
    suite_id: str
    status: TestJobStatus

    passed: int = 0
    failed: int = 0
    skipped: int = 0

    error_message: str | None = None