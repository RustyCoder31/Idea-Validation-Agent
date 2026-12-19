import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    EmailDirection,
    EmailMessage,
    EmailThread,
    Interaction,
    InteractionType,
    Recording,
    VoiceCall,
)
from tests.support import (
    make_call,
    make_consent,
    make_lead,
    make_run,
    make_thread,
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
    return workspace, run, lead


def interaction(workspace, run, lead, interaction_type, thread=None, call=None):
    return Interaction(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        interaction_type=interaction_type,
        email_thread_id=thread.id if thread else None,
        voice_call_id=call.id if call else None,
    )


def test_email_interaction_with_a_thread_is_accepted(db: Session):
    workspace, run, lead = setup(db)
    thread = make_thread(db, run, lead)
    db.add(interaction(workspace, run, lead, InteractionType.EMAIL, thread=thread))
    db.flush()


def test_voice_interaction_with_a_call_is_accepted(db: Session):
    workspace, run, lead = setup(db)
    call = make_call(db, run, lead)
    db.add(interaction(workspace, run, lead, InteractionType.VOICE, call=call))
    db.flush()


def test_interaction_with_both_ids_is_rejected(db: Session):
    workspace, run, lead = setup(db)
    thread = make_thread(db, run, lead)
    call = make_call(db, run, lead)
    db.add(
        interaction(
            workspace, run, lead, InteractionType.EMAIL, thread=thread, call=call
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_interaction_with_neither_id_is_rejected(db: Session):
    workspace, run, lead = setup(db)
    db.add(interaction(workspace, run, lead, InteractionType.EMAIL))
    with pytest.raises(IntegrityError):
        db.flush()


def test_interaction_with_the_wrong_id_for_its_type_is_rejected(db: Session):
    workspace, run, lead = setup(db)
    thread = make_thread(db, run, lead)
    db.add(interaction(workspace, run, lead, InteractionType.VOICE, thread=thread))
    with pytest.raises(IntegrityError):
        db.flush()


def test_interaction_with_an_unknown_type_is_rejected(db: Session):
    workspace, run, lead = setup(db)
    thread = make_thread(db, run, lead)
    db.add(interaction(workspace, run, lead, "smoke_signal", thread=thread))
    with pytest.raises(IntegrityError):
        db.flush()


def test_one_thread_cannot_have_two_interactions(db: Session):
    workspace, run, lead = setup(db)
    thread = make_thread(db, run, lead)
    db.add(interaction(workspace, run, lead, InteractionType.EMAIL, thread=thread))
    db.flush()
    db.add(interaction(workspace, run, lead, InteractionType.EMAIL, thread=thread))
    with pytest.raises(IntegrityError):
        db.flush()


def test_workspace_holding_an_interaction_cannot_be_deleted(db: Session):
    workspace, run, lead = setup(db)
    thread = make_thread(db, run, lead)
    db.add(interaction(workspace, run, lead, InteractionType.EMAIL, thread=thread))
    db.flush()
    db.delete(workspace)
    with pytest.raises(IntegrityError):
        db.flush()


def test_duplicate_provider_message_id_in_same_thread_is_rejected(db: Session):
    workspace, run, lead = setup(db)
    thread = make_thread(db, run, lead)
    for _ in range(2):
        db.add(
            EmailMessage(
                workspace_id=workspace.id,
                email_thread_id=thread.id,
                direction=EmailDirection.INBOUND,
                provider_message_id="msg_1",
                sender="a@example.com",
                recipient="b@example.com",
                body_text="hello",
            )
        )
    with pytest.raises(IntegrityError):
        db.flush()


def test_same_provider_message_id_in_another_thread_is_allowed(db: Session):
    workspace, run, lead = setup(db)
    first = make_thread(db, run, lead)
    second = make_thread(db, run, lead)
    for thread in (first, second):
        db.add(
            EmailMessage(
                workspace_id=workspace.id,
                email_thread_id=thread.id,
                direction=EmailDirection.OUTBOUND,
                provider_message_id="msg_1",
                sender="a@example.com",
                recipient="b@example.com",
                body_text="hello",
            )
        )
    db.flush()


def test_email_message_with_unknown_direction_is_rejected(db: Session):
    workspace, run, lead = setup(db)
    thread = make_thread(db, run, lead)
    db.add(
        EmailMessage(
            workspace_id=workspace.id,
            email_thread_id=thread.id,
            direction="sideways",
            provider_message_id="msg_1",
            sender="a@example.com",
            recipient="b@example.com",
            body_text="hello",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_duplicate_provider_thread_id_in_same_workspace_is_rejected(db: Session):
    workspace, run, lead = setup(db)
    for _ in range(2):
        db.add(
            EmailThread(
                workspace_id=workspace.id,
                validation_run_id=run.id,
                lead_id=lead.id,
                provider_thread_id="thr_1",
            )
        )
    with pytest.raises(IntegrityError):
        db.flush()


def test_voice_call_defaults_and_duplicate_provider_call_id(db: Session):
    workspace, run, lead = setup(db)
    call = VoiceCall(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        provider_call_id="call_1",
    )
    db.add(call)
    db.flush()
    assert call.status == "queued"
    assert call.duration_seconds is None
    db.add(
        VoiceCall(
            workspace_id=workspace.id,
            validation_run_id=run.id,
            lead_id=lead.id,
            provider_call_id="call_1",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_negative_call_duration_is_rejected(db: Session):
    workspace, run, lead = setup(db)
    db.add(
        VoiceCall(
            workspace_id=workspace.id,
            validation_run_id=run.id,
            lead_id=lead.id,
            duration_seconds=-5,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_recording_is_a_pointer_and_needs_a_consent_record(db: Session):
    workspace, run, lead = setup(db)
    call = make_call(db, run, lead)
    consent = make_consent(db, workspace, lead)
    recording = Recording(
        workspace_id=workspace.id,
        voice_call_id=call.id,
        consent_record_id=consent.id,
        storage_key="recordings/2026/12/call_1.mp3",
        content_type="audio/mpeg",
        size_bytes=1234,
    )
    db.add(recording)
    db.flush()
    assert not hasattr(Recording, "audio_bytes")
    db.add(
        Recording(
            workspace_id=workspace.id,
            voice_call_id=call.id,
            storage_key="recordings/2026/12/call_2.mp3",
            content_type="audio/mpeg",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_consent_record_used_by_a_recording_cannot_be_deleted(db: Session):
    workspace, run, lead = setup(db)
    call = make_call(db, run, lead)
    consent = make_consent(db, workspace, lead)
    db.add(
        Recording(
            workspace_id=workspace.id,
            voice_call_id=call.id,
            consent_record_id=consent.id,
            storage_key="recordings/x.mp3",
            content_type="audio/mpeg",
        )
    )
    db.flush()
    db.delete(consent)
    with pytest.raises(IntegrityError):
        db.flush()
