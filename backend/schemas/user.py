from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

class UserLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
class UserRegisterRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    email: EmailStr

    password: str = Field(
        min_length=12,
        max_length=128,
        repr=False,
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:

        if not any(c.isupper() for c in value):
            raise ValueError(
                "Password must contain an uppercase letter."
            )

        if not any(c.islower() for c in value):
            raise ValueError(
                "Password must contain a lowercase letter."
            )

        if not any(c.isdigit() for c in value):
            raise ValueError(
                "Password must contain a number."
            )

        if not any(not c.isalnum() for c in value):
            raise ValueError(
                "Password must contain a special character."
            )

        return value


class UserRegisterResponse(BaseModel):

    id: UUID

    email: EmailStr

    role: str

    is_active: bool

    created_at: datetime

    message: str = "Registration successful."