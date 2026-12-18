from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Annotation,
    AnnotationAuthorType,
    CustomerSignal,
    QuestionEvaluation,
    QuestionInstance,
    Transcript,
    TranscriptTurn,
    VerificationStatus,
)
from tests.support import (
    make_interaction,
    make_lead,
    make_message,
    make_run,
    make_transcript,
    make_turn,
    make_workspace,
    rolled_back_session,
)


@pytest.fixture
def db():
    with rolled_back_session() as session:
        yield session


def setup(db: Session):
    workspace = make_workspace(db)
    run = make_run(db, workspace)
    lead = make_lead(db, workspace)
    interaction = make_interaction(db, run, lead)
    return workspace, run, lead, interaction


def test_transcript_defaults_to_unreviewed(db: Session):
    *_, interaction = setup(db)
    transcript = make_transcript(db, interaction)
    assert transcript.verification_status == VerificationStatus.UNREVIEWED


def test_transcript_with_unknown_source_is_rejected(db: Session):
    workspace, *_, interaction = setup(db)
    db.add(
        Transcript(
            workspace_id=workspace.id, interaction_id=interaction.id, source="psychic"
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_same_turn_index_twice_in_one_transcript_is_rejected(db: Session):
    *_, interaction = setup(db)
    transcript = make_transcript(db, interaction)
    make_turn(db, transcript, 0)
    with pytest.raises(IntegrityError):
        make_turn(db, transcript, 0)


def test_same_turn_index_in_another_transcript_is_allowed(db: Session):
    *_, interaction = setup(db)
    make_turn(db, make_transcript(db, interaction), 0)
    make_turn(db, make_transcript(db, interaction), 0)


def test_turn_that_ends_before_it_starts_is_rejected(db: Session):
    workspace, *_, interaction = setup(db)
    transcript = make_transcript(db, interaction)
    db.add(
        TranscriptTurn(
            workspace_id=workspace.id,
            transcript_id=transcript.id,
            turn_index=0,
            speaker="agent",
            text="Hello",
            start_offset_ms=5000,
            end_offset_ms=1000,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_ai_annotation_defaults_to_an_unverified_status(db: Session):
    workspace, *_, interaction = setup(db)
    turn = make_turn(db, make_transcript(db, interaction))
    annotation = Annotation(
        workspace_id=workspace.id,
        transcript_turn_id=turn.id,
        author_type=AnnotationAuthorType.AI,
        label="willingness_to_pay",
    )
    db.add(annotation)
    db.flush()
    assert annotation.verification_status == VerificationStatus.UNREVIEWED


def test_annotation_with_unknown_author_type_is_rejected(db: Session):
    workspace, *_, interaction = setup(db)
    turn = make_turn(db, make_transcript(db, interaction))
    db.add(
        Annotation(
            workspace_id=workspace.id,
            transcript_turn_id=turn.id,
            author_type="robot",
            label="x",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def signal(workspace, run, lead, interaction, **kwargs):
    return CustomerSignal(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        interaction_id=interaction.id,
        signal_type="willingness_to_pay",
        quote_text="I would pay for that.",
        **kwargs,
    )


def test_signal_without_a_turn_or_an_email_message_is_rejected(db: Session):
    workspace, run, lead, interaction = setup(db)
    db.add(signal(workspace, run, lead, interaction))
    with pytest.raises(IntegrityError):
        db.flush()


def test_signal_pointing_to_a_turn_is_accepted(db: Session):
    workspace, run, lead, interaction = setup(db)
    turn = make_turn(db, make_transcript(db, interaction))
    item = signal(workspace, run, lead, interaction, transcript_turn_id=turn.id)
    db.add(item)
    db.flush()
    assert item.verification_status == VerificationStatus.UNREVIEWED
    assert item.strength == "moderate"


def test_signal_pointing_to_an_email_message_is_accepted(db: Session):
    workspace, run, lead, interaction = setup(db)
    message = make_message(db, run, lead)
    db.add(signal(workspace, run, lead, interaction, email_message_id=message.id))
    db.flush()


def test_signal_with_unknown_strength_is_rejected(db: Session):
    workspace, run, lead, interaction = setup(db)
    turn = make_turn(db, make_transcript(db, interaction))
    db.add(
        signal(
            workspace,
            run,
            lead,
            interaction,
            transcript_turn_id=turn.id,
            strength="huge",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_question_instance_and_evaluation_defaults(db: Session):
    workspace, run, _lead, interaction = setup(db)
    question = QuestionInstance(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        interaction_id=interaction.id,
        question_key="q1_last_time",
        question_text="Tell me about the last time this happened.",
    )
    db.add(question)
    db.flush()
    evaluation = QuestionEvaluation(
        workspace_id=workspace.id,
        question_instance_id=question.id,
        outcome="answered",
        score=Decimal("0.8"),
        evaluator_type="ai",
    )
    db.add(evaluation)
    db.flush()
    assert evaluation.verification_status == VerificationStatus.UNREVIEWED


def test_question_evaluation_score_above_one_is_rejected(db: Session):
    workspace, run, _lead, _interaction = setup(db)
    question = QuestionInstance(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        question_key="q1",
        question_text="Tell me more.",
    )
    db.add(question)
    db.flush()
    db.add(
        QuestionEvaluation(
            workspace_id=workspace.id,
            question_instance_id=question.id,
            outcome="answered",
            score=Decimal("1.5"),
            evaluator_type="ai",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_workspace_holding_a_transcript_cannot_be_deleted(db: Session):
    workspace, *_, interaction = setup(db)
    make_transcript(db, interaction)
    db.delete(workspace)
    with pytest.raises(IntegrityError):
        db.flush()
