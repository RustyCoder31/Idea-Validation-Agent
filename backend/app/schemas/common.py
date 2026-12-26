from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class BaseSchema(BaseModel):
    """Base Pydantic schema configured for ORM model conversion."""

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
    )


class IDTimestampMixin(BaseSchema):
    """Common read-only identity and audit timestamp fields."""

    id: UUID
    created_at: datetime
    updated_at: datetime


class PaginationParams(BaseSchema):
    """Validated query parameters for paginated list endpoints."""

    limit: int = Field(default=20, ge=1, le=100, description="Max items per page")
    offset: int = Field(default=0, ge=0, description="Number of items to skip")


class PaginatedResponse(BaseSchema, Generic[T]):
    """Standard envelope for paginated list responses."""

    items: list[T]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)


class ErrorDetail(BaseSchema):
    """Structured field-level or domain error detail."""

    field: str | None = None
    message: str


class ErrorResponse(BaseSchema):
    """Standard API error envelope across all 4xx/5xx responses."""

    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)
