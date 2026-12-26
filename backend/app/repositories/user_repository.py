from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, email: str, display_name: str) -> User:
        user = User(email=email.strip().lower(), display_name=display_name)
        self.db.add(user)
        self.db.flush()
        return user

    def get_by_id(self, user_id: UUID) -> User | None:
        return self.db.scalar(select(User).where(User.id == user_id))

    def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        return self.db.scalar(select(User).where(User.email == normalized))

    def update(self, user: User, *, display_name: str | None = None) -> User:
        if display_name is not None:
            user.display_name = display_name
        self.db.flush()
        return user
