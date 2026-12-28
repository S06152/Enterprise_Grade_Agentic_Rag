from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


# ==================================================
# User Registration Request
# ==================================================

class UserRegisterRequest(BaseModel):
    """Validate new user registration requests."""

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
        """Validate password complexity."""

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


# ==================================================
# User Registration Response
# ==================================================

class UserRegisterResponse(BaseModel):
    """Response returned after successful registration."""

    id: UUID

    email: EmailStr

    role: str

    is_active: bool

    created_at: datetime

    message: str = "Registration successful."


# ==================================================
# User Login Request
# ==================================================

class UserLoginRequest(BaseModel):
    """Validate existing user login requests."""

    model_config = ConfigDict(
        extra="forbid",
    )

    email: EmailStr

    password: str = Field(
        min_length=1,
        max_length=128,
        repr=False,
    )


# ==================================================
# User Login Response
# ==================================================

class UserLoginResponse(BaseModel):
    """Return JWT authentication information."""

    access_token: str

    token_type: str = "bearer"

    expires_in: int