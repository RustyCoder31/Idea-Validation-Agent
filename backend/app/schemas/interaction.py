from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.email_message import EmailDirection
from app.models.interaction import InteractionType
from app.models.voice_call import VoiceCallStatus
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse


class EmailMessageResponse(BaseSchema):
    id: UUID
    email_thread_id: UUID
    direction: EmailDirection
    provider_message_id: str
    sender: str
    recipient: str
    body_text: str
    sent_at: datetime
    created_at: datetime


class EmailThreadResponse(BaseSchema):
    id: UUID
    workspace_id: UUID
    validation_run_id: UUID
    lead_id: UUID
    subject: str | None = None
    provider_thread_id: str | None = None
    created_at: datetime
    messages: list[EmailMessageResponse] = Field(default_factory=list)


class RecordingResponse(BaseSchema):
    id: UUID
    voice_call_id: UUID
    storage_key: str
    content_type: str
    size_bytes: int | None = None
    created_at: datetime


class VoiceCallResponse(IDTimestampMixin):
    workspace_id: UUID
    validation_run_id: UUID
    lead_id: UUID
    provider_call_id: str | None = None
    status: VoiceCallStatus
    started_at: datetime | None = None
    duration_seconds: int | None = None
    recordings: list[RecordingResponse] = Field(default_factory=list)


class InteractionResponse(BaseSchema):
    id: UUID
    workspace_id: UUID
    validation_run_id: UUID
    lead_id: UUID
    interaction_type: InteractionType
    email_thread_id: UUID | None = None
    voice_call_id: UUID | None = None
    occurred_at: datetime
    created_at: datetime


class InteractionDetailResponse(InteractionResponse):
    email_thread: EmailThreadResponse | None = None
    voice_call: VoiceCallResponse | None = None


class InteractionListResponse(PaginatedResponse[InteractionResponse]):
    pass
