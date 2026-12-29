"""
Pydantic schemas for Email OTP-based password recovery.

Workflow:
1. Request OTP
2. Verify OTP
3. Reset password
"""

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
)


# ==================================================
# Request Email OTP
# ==================================================

class ForgotPasswordRequest(BaseModel):
    """Request an OTP for a registered email address."""

    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    """Generic response to prevent account enumeration."""

    message: str


# ==================================================
# Verify Email OTP
# ==================================================

class VerifyResetOTPRequest(BaseModel):
    """Verify the six-digit password-reset OTP."""

    email: EmailStr

    otp: str = Field(
        ...,
        min_length=6,
        max_length=6,
        description="Six-digit email verification code",
    )

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, value: str) -> str:
        if not value.isascii() or not value.isdigit():
            raise ValueError(
                "OTP must contain exactly six ASCII digits."
            )
        return value


class VerifyResetOTPResponse(BaseModel):
    """Return short-lived password-reset authorization."""

    message: str

    reset_token: str


# ==================================================
# Reset Password
# ==================================================

class ResetPasswordRequest(BaseModel):
    """Reset password after successful OTP verification."""

    reset_token: str = Field(
        ...,
        min_length=32,
        description="Single-use reset authorization token",
    )

    new_password: str = Field(
        ...,
        min_length=8,
        max_length=20,
    )


class ResetPasswordResponse(BaseModel):
    """Password-reset result."""

    message: str