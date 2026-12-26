from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User
from app.repositories.user_repository import UserRepository


def authenticate_dev_user(db: Session, x_user_id: UUID | None) -> User:
    """Isolated development auth adapter. Replace with JWT/OAuth verification in production."""
    if getattr(settings, "environment", "development") == "production":
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail={
                "code": "auth_not_configured",
                "message": "Production authentication provider must be configured.",
            },
        )

    if x_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "unauthenticated", "message": "Missing X-User-Id header."},
        )

    user = UserRepository(db).get_by_id(x_user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "unauthenticated", "message": "Invalid user credentials."},
        )
    return user
