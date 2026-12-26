from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from app.schemas.common import BaseSchema, IDTimestampMixin


class UserCreate(BaseSchema):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=120)


class UserUpdate(BaseSchema):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)


class UserResponse(IDTimestampMixin):
    email: EmailStr
    display_name: str


class UserSummary(BaseSchema):
    id: UUID
    email: EmailStr
    display_name: str
    created_at: datetime
