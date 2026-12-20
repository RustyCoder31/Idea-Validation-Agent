from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.models.validation_run import ValidationRunStatus
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse

class RunConfigurationInput(BaseSchema):
    max_lead_quantity: int = Field(default=100, ge=1, le=300)
    email_outreach_enabled: bool = True
    voice_outreach_enabled: bool = False
    voice_call_duration_limit_sec: int = Field(default=300, ge=60, le=900)
    target_response_count: int = Field(default=15, ge=1, le=300)

class RunConfigurationUpdate(BaseSchema):
    max_lead_quantity: int | None = Field(default=None, ge=1, le=300)
    email_outreach_enabled: bool | None = None
    voice_outreach_enabled: bool | None = None
    voice_call_duration_limit_sec: int | None = Field(default=None, ge=60, le=900)
    target_response_count: int | None = Field(default=None, ge=1, le=300)

class RunConfigurationResponse(IDTimestampMixin):
    validation_run_id: UUID
    max_lead_quantity: int
    email_outreach_enabled: bool
    voice_outreach_enabled: bool
    voice_call_duration_limit_sec: int
    target_response_count: int

class ValidationRunCreate(BaseSchema):
    project_id: UUID
    configuration: RunConfigurationInput = Field(default_factory=RunConfigurationInput)

class ValidationRunStatusResponse(BaseSchema):
    id: UUID
    status: ValidationRunStatus
    started_at: datetime | None = None
    completed_at: datetime | None = None
    failure_info: dict[str, Any] | None = None

class ValidationRunResponse(IDTimestampMixin):
    workspace_id: UUID
    project_id: UUID
    run_number: int
    status: ValidationRunStatus
    started_at: datetime | None = None
    completed_at: datetime | None = None

class ValidationRunDetailResponse(ValidationRunResponse):
    failure_info: dict[str, Any] | None = None
    configuration: RunConfigurationResponse | None = None

class ValidationRunListResponse(PaginatedResponse[ValidationRunResponse]):
    pass
