from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.models.validation_run import ValidationRunStatus
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse


class RunConfigurationInput(BaseSchema):
    lead_quantity: int = Field(default=50, ge=1, le=300)
    max_lead_quantity: int = Field(default=300, ge=1, le=300)
    icp_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    min_qualifying_responses: int = Field(default=10, ge=1, le=300)
    email_outreach_enabled: bool = True
    voice_outreach_enabled: bool = False
    voice_call_duration_limit_sec: int = Field(default=300, ge=60, le=900)
    extra_settings: dict[str, Any] = Field(default_factory=dict)


class RunConfigurationUpdate(BaseSchema):
    lead_quantity: int | None = Field(default=None, ge=1, le=300)
    max_lead_quantity: int | None = Field(default=None, ge=1, le=300)
    icp_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    min_qualifying_responses: int | None = Field(default=None, ge=1, le=300)
    email_outreach_enabled: bool | None = None
    voice_outreach_enabled: bool | None = None
    voice_call_duration_limit_sec: int | None = Field(default=None, ge=60, le=900)
    extra_settings: dict[str, Any] | None = None


class RunConfigurationResponse(IDTimestampMixin):
    validation_run_id: UUID
    lead_quantity: int
    max_lead_quantity: int
    icp_threshold: float
    min_qualifying_responses: int
    email_outreach_enabled: bool
    voice_outreach_enabled: bool
    voice_call_duration_limit_sec: int
    extra_settings: dict[str, Any]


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
