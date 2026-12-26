import uuid
from collections.abc import Generator
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models import (
    Annotation,
    AnnotationAuthorType,
    CustomerSignal,
    EvaluatorType,
    Interaction,
    InteractionType,
    Lead,
    Project,
    QuestionEvaluation,
    QuestionInstance,
    QuestionOutcome,
    SignalStrength,
    Transcript,
    TranscriptSource,
    TranscriptTurn,
    ValidationRun,
    VerificationStatus,
    VoiceCall,
    Workspace,
)


@pytest.fixture
def db() -> Generator[Session, None, None]:
    connection = engine.connect()
    outer = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        connection.close()


def seed_voice_interaction(
    db: Session,
) -> tuple[Workspace, ValidationRun, Lead, Interaction]:
    workspace = Workspace(name="Task 10 WS", slug=f"t10-{uuid.uuid4().hex[:8]}")
    db.add(workspace)
    db.flush()

    project = Project(
        workspace_id=workspace.id,
        name="Discovery Test",
        business_idea="Automated customer interviews",
        industry="B2B SaaS",
        target_market="Founders",
    )
    db.add(project)
    db.flush()

    run = ValidationRun(workspace_id=workspace.id, project_id=project.id)
    lead = Lead(workspace_id=workspace.id, email=f"lead-{uuid.uuid4().hex[:6]}@acme.io")
    db.add_all([run, lead])
    db.flush()

    call = VoiceCall(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        lead_id=lead.id,
    )
    db.add(call)
    db.flush()

    interaction = Interaction(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        interaction_type=InteractionType.VOICE,
        voice_call_id=call.id,
    )
    db.add(interaction)
    db.flush()
    return workspace, run, lead, interaction


def test_transcript_turns_enforce_order_and_valid_offsets(db: Session):
    workspace, _run, _lead, interaction = seed_voice_interaction(db)
    transcript = Transcript(
        workspace_id=workspace.id,
        interaction_id=interaction.id,
        language="en",
        source=TranscriptSource.MACHINE,
    )
    db.add(transcript)
    db.flush()
    assert transcript.verification_status == VerificationStatus.UNREVIEWED

    turn = TranscriptTurn(
        workspace_id=workspace.id,
        transcript_id=transcript.id,
        turn_index=0,
        speaker="Founder",
        text="We spend 10 hours a week on manual calls.",
        start_offset_ms=1000,
        end_offset_ms=4500,
    )
    db.add(turn)
    db.flush()

    # Duplicate turn_index in same transcript must fail
    db.add(
        TranscriptTurn(
            workspace_id=workspace.id,
            transcript_id=transcript.id,
            turn_index=0,
            speaker="Agent",
            text="Duplicate index",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_transcript_turn_end_offset_before_start_is_rejected(db: Session):
    workspace, _run, _lead, interaction = seed_voice_interaction(db)
    transcript = Transcript(
        workspace_id=workspace.id,
        interaction_id=interaction.id,
        source=TranscriptSource.HUMAN,
    )
    db.add(transcript)
    db.flush()

    db.add(
        TranscriptTurn(
            workspace_id=workspace.id,
            transcript_id=transcript.id,
            turn_index=0,
            speaker="Prospect",
            text="Invalid timing",
            start_offset_ms=5000,
            end_offset_ms=2000,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_annotation_and_customer_signal_require_source_and_track_verification(
    db: Session,
):
    workspace, run, lead, interaction = seed_voice_interaction(db)
    transcript = Transcript(
        workspace_id=workspace.id,
        interaction_id=interaction.id,
        source=TranscriptSource.MACHINE,
    )
    db.add(transcript)
    db.flush()

    turn = TranscriptTurn(
        workspace_id=workspace.id,
        transcript_id=transcript.id,
        turn_index=0,
        speaker="Prospect",
        text="I would pay $150 per run today.",
    )
    db.add(turn)
    db.flush()

    annotation = Annotation(
        workspace_id=workspace.id,
        transcript_turn_id=turn.id,
        author_type=AnnotationAuthorType.AI,
        label="willingness_to_pay",
        note="Explicit price anchor mentioned",
    )
    signal = CustomerSignal(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        interaction_id=interaction.id,
        transcript_turn_id=turn.id,
        signal_type="willingness_to_pay",
        strength=SignalStrength.STRONG,
        quote_text="I would pay $150 per run today.",
        verification_status=VerificationStatus.HUMAN_VERIFIED,
    )
    db.add_all([annotation, signal])
    db.flush()
    assert annotation.verification_status == VerificationStatus.UNREVIEWED
    assert signal.verification_status == VerificationStatus.HUMAN_VERIFIED


def test_customer_signal_without_transcript_turn_or_email_is_rejected(db: Session):
    workspace, run, lead, interaction = seed_voice_interaction(db)
    db.add(
        CustomerSignal(
            workspace_id=workspace.id,
            validation_run_id=run.id,
            lead_id=lead.id,
            interaction_id=interaction.id,
            signal_type="pain_point",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_question_evaluation_stores_grade_separately_and_enforces_score_bounds(
    db: Session,
):
    workspace, run, _lead, interaction = seed_voice_interaction(db)
    question = QuestionInstance(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        interaction_id=interaction.id,
        question_key="q_pain_frequency",
        question_text="How often do you run customer interviews?",
    )
    db.add(question)
    db.flush()

    evaluation = QuestionEvaluation(
        workspace_id=workspace.id,
        question_instance_id=question.id,
        outcome=QuestionOutcome.ANSWERED,
        score=Decimal("0.880"),
        rationale="Answered directly without leading.",
        evaluator_type=EvaluatorType.AI,
    )
    db.add(evaluation)
    db.flush()
    assert evaluation.verification_status == VerificationStatus.UNREVIEWED

    # Score > 1 must be rejected
    db.add(
        QuestionEvaluation(
            workspace_id=workspace.id,
            question_instance_id=question.id,
            outcome=QuestionOutcome.DEFLECTED,
            score=Decimal("1.250"),
            evaluator_type=EvaluatorType.HUMAN,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()
