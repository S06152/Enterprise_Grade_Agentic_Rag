from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from src.backend.model_registry import RevokedToken


# ==================================================
# Check Whether Token Is Revoked
# ==================================================

def is_token_revoked(
    db: Session,
    jti: str,
) -> bool:
    """
    Check whether a JWT access token
    has already been revoked.
    """

    revoked_token = db.get(
        RevokedToken,
        jti,
    )

    return revoked_token is not None


# ==================================================
# Revoke JWT Access Token
# ==================================================

def revoke_token(
    db: Session,
    *,
    jti: str,
    user_id: str,
    expires_at: datetime,
) -> None:
    """
    Persist JWT access-token revocation.

    A revoked token cannot be used again,
    even if its expiration time has not passed.
    """

    # Step 1: Avoid duplicate revocation
    if is_token_revoked(
        db=db,
        jti=jti,
    ):
        return

    # Step 2: Create revocation record
    revoked_token = RevokedToken(
        jti=jti,
        user_id=user_id,
        expires_at=expires_at,
        revoked_at=datetime.now(timezone.utc),
    )

    # Step 3: Persist in PostgreSQL
    try:
        db.add(revoked_token)

        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise