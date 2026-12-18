"""Shared test helpers for the lead, consent and evidence model tests."""

import uuid
from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.core.database import engine
from app.models import (
    Approval,
    ConsentChannel,
    ConsentRecord,
    EmailMessage,
    EmailThread,
    Interaction,
    Lead,
    OutreachPlaybook,
    Project,
    Transcript,
    TranscriptTurn,
    ValidationRun,
    VoiceCall,
    Workspace,
)


@contextmanager
def rolled_back_session() -> Generator[Session, None, None]:
    """A session inside an outer transaction that is always rolled back.

    Use it from a fixture in each test file:

        @pytest.fixture
        def db():
            with rolled_back_session() as session:
                yield session
    """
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


def make_workspace(db: Session) -> Workspace:
    workspace = Workspace(name="Test", slug=f"test-{uuid.uuid4().hex[:8]}")
    db.add(workspace)
    db.flush()
    return workspace


def make_run(db: Session, workspace: Workspace) -> ValidationRun:
    project = Project(
        workspace_id=workspace.id, name="Idea", business_idea="A test idea"
    )
    db.add(project)
    db.flush()
    run = ValidationRun(workspace_id=workspace.id, project_id=project.id)
    db.add(run)
    db.flush()
    return run


def make_lead(db: Session, workspace: Workspace) -> Lead:
    lead = Lead(workspace_id=workspace.id, email=f"{uuid.uuid4().hex[:8]}@example.com")
    db.add(lead)
    db.flush()
    return lead


def make_playbook(db: Session, run: ValidationRun) -> OutreachPlaybook:
    playbook = OutreachPlaybook(workspace_id=run.workspace_id, validation_run_id=run.id)
    db.add(playbook)
    db.flush()
    return playbook


def make_approval(db: Session, run: ValidationRun) -> Approval:
    approval = Approval(
        workspace_id=run.workspace_id,
        validation_run_id=run.id,
        approval_type="outreach_playbook",
        artifact_type="outreach_playbook",
        status="approved",
    )
    db.add(approval)
    db.flush()
    return approval


def make_consent(db: Session, workspace: Workspace, lead: Lead) -> ConsentRecord:
    consent = ConsentRecord(
        workspace_id=workspace.id,
        lead_id=lead.id,
        channel=ConsentChannel.RECORDING,
        consent_status="granted",
        source="test",
    )
    db.add(consent)
    db.flush()
    return consent


def make_thread(db: Session, run: ValidationRun, lead: Lead) -> EmailThread:
    thread = EmailThread(
        workspace_id=run.workspace_id, validation_run_id=run.id, lead_id=lead.id
    )
    db.add(thread)
    db.flush()
    return thread


def make_call(db: Session, run: ValidationRun, lead: Lead) -> VoiceCall:
    call = VoiceCall(
        workspace_id=run.workspace_id, validation_run_id=run.id, lead_id=lead.id
    )
    db.add(call)
    db.flush()
    return call


def make_interaction(db: Session, run: ValidationRun, lead: Lead) -> Interaction:
    call = make_call(db, run, lead)
    interaction = Interaction(
        workspace_id=run.workspace_id,
        validation_run_id=run.id,
        lead_id=lead.id,
        interaction_type="voice",
        voice_call_id=call.id,
    )
    db.add(interaction)
    db.flush()
    return interaction


def make_transcript(db: Session, interaction: Interaction) -> Transcript:
    transcript = Transcript(
        workspace_id=interaction.workspace_id,
        interaction_id=interaction.id,
        source="machine",
    )
    db.add(transcript)
    db.flush()
    return transcript


def make_turn(
    db: Session, transcript: Transcript, turn_index: int = 0
) -> TranscriptTurn:
    turn = TranscriptTurn(
        workspace_id=transcript.workspace_id,
        transcript_id=transcript.id,
        turn_index=turn_index,
        speaker="customer",
        text="I would pay for that.",
    )
    db.add(turn)
    db.flush()
    return turn


def make_message(db: Session, run: ValidationRun, lead: Lead) -> EmailMessage:
    thread = make_thread(db, run, lead)
    message = EmailMessage(
        workspace_id=run.workspace_id,
        email_thread_id=thread.id,
        direction="inbound",
        provider_message_id=uuid.uuid4().hex,
        sender="a@example.com",
        recipient="b@example.com",
        body_text="We lose hours on this every week.",
    )
    db.add(message)
    db.flush()
    return message
