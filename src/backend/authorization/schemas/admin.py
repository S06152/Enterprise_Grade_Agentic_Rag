from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


# ==================================================
# User Role Update Request
# ==================================================

class UserRoleUpdateRequest(BaseModel):
    """
    Request to change a user's role.

    Only Admin and Employee roles are supported.
    """

    role: Literal["Admin", "Employee"]


# ==================================================
# Admin User Response
# ==================================================

class AdminUserResponse(BaseModel):
    """
    User information returned to an Admin.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


# ==================================================
# Role Update Response
# ==================================================

class UserRoleUpdateResponse(BaseModel):
    """
    Response after a successful role change.
    """

    user_id: str
    email: str
    previous_role: str
    new_role: str
    message: str