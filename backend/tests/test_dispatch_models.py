import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    DispatchBatch,
    DispatchChannel,
    DispatchRecord,
    OutboxEvent,
)
from tests.support import (
    make_approval,
    make_lead,
    make_playbook,
    make_run,
    make_workspace,
    rolled_back_session,
)


@pytest.fixture
def db():
    with rolled_back_session() as session:
        yield session


def make_batch(db: Session):
    workspace = make_workspace(db)
    run = make_run(db, workspace)
    playbook = make_playbook(db, run)
    approval = make_approval(db, run)
    batch = DispatchBatch(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        outreach_playbook_id=playbook.id,
        approval_id=approval.id,
        channel=DispatchChannel.EMAIL,
    )
    db.add(batch)
    db.flush()
    return workspace, run, playbook, approval, batch


def test_batch_defaults_to_draft(db: Session):
    *_, batch = make_batch(db)
    assert batch.status == "draft"


def test_batch_without_approval_is_rejected(db: Session):
    workspace = make_workspace(db)
    run = make_run(db, workspace)
    playbook = make_playbook(db, run)
    db.add(
        DispatchBatch(
            workspace_id=workspace.id,
            validation_run_id=run.id,
            outreach_playbook_id=playbook.id,
            channel=DispatchChannel.EMAIL,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_batch_without_playbook_is_rejected(db: Session):
    workspace = make_workspace(db)
    run = make_run(db, workspace)
    approval = make_approval(db, run)
    db.add(
        DispatchBatch(
            workspace_id=workspace.id,
            validation_run_id=run.id,
            approval_id=approval.id,
            channel=DispatchChannel.EMAIL,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_batch_with_unknown_channel_is_rejected(db: Session):
    workspace = make_workspace(db)
    run = make_run(db, workspace)
    playbook = make_playbook(db, run)
    approval = make_approval(db, run)
    db.add(
        DispatchBatch(
            workspace_id=workspace.id,
            validation_run_id=run.id,
            outreach_playbook_id=playbook.id,
            approval_id=approval.id,
            channel="fax",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_approval_used_by_a_batch_cannot_be_deleted(db: Session):
    *_, approval, _batch = make_batch(db)
    db.delete(approval)
    with pytest.raises(IntegrityError):
        db.flush()


def test_same_idempotency_key_in_same_workspace_is_rejected(db: Session):
    workspace, _run, _playbook, _approval, batch = make_batch(db)
    first, second = make_lead(db, workspace), make_lead(db, workspace)
    db.add(
        DispatchRecord(
            workspace_id=workspace.id,
            dispatch_batch_id=batch.id,
            lead_id=first.id,
            idempotency_key="send-1",
            channel=DispatchChannel.EMAIL,
        )
    )
    db.flush()
    db.add(
        DispatchRecord(
            workspace_id=workspace.id,
            dispatch_batch_id=batch.id,
            lead_id=second.id,
            idempotency_key="send-1",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_same_lead_twice_in_one_batch_is_rejected(db: Session):
    workspace, _run, _playbook, _approval, batch = make_batch(db)
    lead = make_lead(db, workspace)
    db.add(
        DispatchRecord(
            workspace_id=workspace.id,
            dispatch_batch_id=batch.id,
            lead_id=lead.id,
            idempotency_key="send-1",
            channel=DispatchChannel.EMAIL,
        )
    )
    db.flush()
    db.add(
        DispatchRecord(
            workspace_id=workspace.id,
            dispatch_batch_id=batch.id,
            lead_id=lead.id,
            idempotency_key="send-2",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_record_defaults(db: Session):
    workspace, _run, _playbook, _approval, batch = make_batch(db)
    lead = make_lead(db, workspace)
    record = DispatchRecord(
        workspace_id=workspace.id,
        dispatch_batch_id=batch.id,
        lead_id=lead.id,
        idempotency_key="send-1",
        channel=DispatchChannel.EMAIL,
    )
    db.add(record)
    db.flush()
    assert record.status == "pending"
    assert record.error_text is None
    assert record.sent_at is None


def test_outbox_event_defaults(db: Session):
    workspace = make_workspace(db)
    event = OutboxEvent(
        workspace_id=workspace.id,
        aggregate_type="dispatch_record",
        aggregate_id=uuid.uuid4(),
        event_type="email.send_requested",
    )
    db.add(event)
    db.flush()
    assert event.payload == {}
    assert event.status == "pending"
    assert event.attempt_count == 0
    assert event.available_at is not None
    assert event.published_at is None


def test_outbox_negative_attempt_count_is_rejected(db: Session):
    workspace = make_workspace(db)
    db.add(
        OutboxEvent(
            workspace_id=workspace.id,
            aggregate_type="dispatch_record",
            aggregate_id=uuid.uuid4(),
            event_type="email.send_requested",
            attempt_count=-1,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()
