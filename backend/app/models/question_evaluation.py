import uuid
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.evidence import EvidenceOwnedMixin, VerificationStatus, values_sql


class QuestionOutcome(StrEnum):
    ANSWERED = "answered"
    PARTIALLY_ANSWERED = "partially_answered"
    DEFLECTED = "deflected"
    DECLINED = "declined"
    NO_RESPONSE = "no_response"


class EvaluatorType(StrEnum):
    HUMAN = "human"
    AI = "ai"


class QuestionEvaluation(UUIDPrimaryKeyMixin, TimestampMixin, EvidenceOwnedMixin, Base):
    """The grade of how a question went. Stored apart from the question itself."""

    __tablename__ = "question_evaluations"
    __table_args__ = (
        CheckConstraint(values_sql("outcome", QuestionOutcome), name="outcome_valid"),
        CheckConstraint(
            values_sql("evaluator_type", EvaluatorType), name="evaluator_type_valid"
        ),
        CheckConstraint(
            values_sql("verification_status", VerificationStatus),
            name="verification_status_valid",
        ),
        CheckConstraint("score IS NULL OR score BETWEEN 0 AND 1", name="score_range"),
    )

    question_instance_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("question_instances.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    score: Mapped[Decimal | None] = mapped_column(Numeric(4, 3), nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluator_type: Mapped[str] = mapped_column(String(16), nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32),
        default=VerificationStatus.UNREVIEWED,
        index=True,
        nullable=False,
    )
