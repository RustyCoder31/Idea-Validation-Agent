from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.models.dispatch_batch import DispatchBatchStatus, DispatchChannel
from app.models.dispatch_record import DispatchRecordStatus
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse


class OutreachPlaybookResponse(IDTimestampMixin):
    workspace_id: UUID
    validation_run_id: UUID
    version: int = Field(ge=1)
    email_strategy: dict[str, Any] = Field(default_factory=dict)
    voice_strategy: dict[str, Any] = Field(default_factory=dict)
    discovery_questions: list[str] = Field(default_factory=list)
    follow_up_rules: dict[str, Any] = Field(default_factory=dict)
    situation_matrix: dict[str, Any] = Field(default_factory=dict)
    no_pitch_rules: list[str] = Field(default_factory=list)


class DispatchBatchCreate(BaseSchema):
    validation_run_id: UUID
    outreach_playbook_id: UUID
    approval_id: UUID
    channel: DispatchChannel
    lead_ids: list[UUID] = Field(default_factory=list)


class DispatchBatchResponse(IDTimestampMixin):
    workspace_id: UUID
    validation_run_id: UUID
    outreach_playbook_id: UUID
    approval_id: UUID
    channel: DispatchChannel
    status: DispatchBatchStatus
    started_at: datetime | None = None
    completed_at: datetime | None = None


class DispatchRecordResponse(IDTimestampMixin):
    workspace_id: UUID
    dispatch_batch_id: UUID
    lead_id: UUID
    channel: DispatchChannel
    provider: str | None = None
    idempotency_key: str
    status: DispatchRecordStatus
    provider_reference: str | None = None
    error_text: str | None = None
    sent_at: datetime | None = None


class DispatchBatchDetailResponse(DispatchBatchResponse):
    total_records: int = 0
    sent_count: int = 0
    failed_count: int = 0
    records: list[DispatchRecordResponse] = Field(default_factory=list)


class DispatchBatchListResponse(PaginatedResponse[DispatchBatchResponse]):
    pass
