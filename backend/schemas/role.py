from typing import Literal

from pydantic import BaseModel


class ChangeRoleRequest(BaseModel):
    role: Literal["Admin", "Employee"]