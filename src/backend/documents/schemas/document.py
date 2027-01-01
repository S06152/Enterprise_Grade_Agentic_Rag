from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    """Document metadata returned to authorized users."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_user_id: str
    filename: str
    file_type: str
    created_at: datetime
    updated_at: datetime
