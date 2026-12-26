from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field

from app.models.annotation import AnnotationAuthorType
from app.models.customer_signal import SignalStrength
from app.models.evidence import VerificationStatus
from app.models.question_evaluation import EvaluatorType, QuestionOutcome
from app.models.transcript import TranscriptSource
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse


class AnnotationCreate(BaseSchema):
    label: str = Field(min_length=1, max_length=100)
    note: str | None = Field(default=None, max_length=2000)


class AnnotationResponse(IDTimestampMixin):
    workspace_id: UUID
    transcript_turn_id: UUID
    author_type: AnnotationAuthorType
    label: str
    note: str | None = None
    verification_status: VerificationStatus


class TranscriptTurnResponse(BaseSchema):
    id: UUID
    transcript_id: UUID
    turn_index: int
    speaker: str
    text: str
    start_offset_ms: int | None = None
    end_offset_ms: int | None = None
    created_at: datetime


class TranscriptResponse(BaseSchema):
    id: UUID
    workspace_id: UUID
    interaction_id: UUID
    language: str | None = None
    source: TranscriptSource
    verification_status: VerificationStatus
    created_at: datetime


class TranscriptDetailResponse(TranscriptResponse):
    turns: list[TranscriptTurnResponse] = Field(default_factory=list)


class CustomerSignalResponse(IDTimestampMixin):
    workspace_id: UUID
    validation_run_id: UUID
    lead_id: UUID
    interaction_id: UUID
    transcript_turn_id: UUID | None = None
    email_message_id: UUID | None = None
    signal_type: str
    strength: SignalStrength
    quote_text: str | None = None
    verification_status: VerificationStatus


class CustomerSignalListResponse(PaginatedResponse[CustomerSignalResponse]):
    pass


class QuestionEvaluationResponse(IDTimestampMixin):
    workspace_id: UUID
    question_instance_id: UUID
    outcome: QuestionOutcome
    score: Decimal | None = None
    rationale: str | None = None
    evaluator_type: EvaluatorType
    verification_status: VerificationStatus
