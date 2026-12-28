from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.models import RevokedToken


def is_token_revoked(
    db: Session,
    jti: str,
) -> bool:
    """Check whether a JWT access token has been revoked."""

    revoked_token = db.get(
        RevokedToken,
        jti,
    )

    return revoked_token is not None


def revoke_token(
    db: Session,
    *,
    jti: str,
    user_id: str,
    expires_at: datetime,
) -> None:
    """Persist JWT access-token revocation."""

    if is_token_revoked(
        db=db,
        jti=jti,
    ):
        return

    revoked_token = RevokedToken(
        jti=jti,
        user_id=user_id,
        expires_at=expires_at,
        revoked_at=datetime.now(timezone.utc),
    )

    db.add(revoked_token)

    db.commit()