import uuid
from collections.abc import Generator

import pytest
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models import (
    AuditLog,
    Project,
    User,
    ValidationRun,
    ValidationRunStatus,
    WorkflowEvent,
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


def test_audit_log_records_action_and_preserves_log_if_user_deleted(db: Session):
    user = User(
        email=f"approver-{uuid.uuid4().hex[:6]}@proofloop.io",
        display_name="Approver",
    )
    workspace = Workspace(name="Audit WS", slug=f"audit-{uuid.uuid4().hex[:8]}")
    db.add_all([user, workspace])
    db.flush()

    target_id = uuid.uuid4()
    log = AuditLog(
        workspace_id=workspace.id,
        actor_user_id=user.id,
        action="approval.approved",
        resource_type="approval",
        resource_id=target_id,
        details={"gate": 1, "version": 2},
    )
    db.add(log)
    db.flush()
    assert log.created_at is not None
    assert log.details["version"] == 2

    # Deleting actor user sets actor_user_id to NULL without erasing audit trail
    db.delete(user)
    db.flush()
    db.refresh(log)
    assert log.actor_user_id is None


def test_workflow_event_logs_validation_run_state_transitions(db: Session):
    workspace = Workspace(name="Workflow WS", slug=f"wf-{uuid.uuid4().hex[:8]}")
    db.add(workspace)
    db.flush()

    project = Project(
        workspace_id=workspace.id,
        name="Workflow Project",
        business_idea="B2B outreach validation",
        industry="SaaS",
        target_market="Founders",
    )
    db.add(project)
    db.flush()

    run = ValidationRun(workspace_id=workspace.id, project_id=project.id)
    db.add(run)
    db.flush()

    event = WorkflowEvent(
        workspace_id=workspace.id,
        validation_run_id=run.id,
        event_type="run.status_changed",
        from_status=ValidationRunStatus.PENDING,
        to_status=ValidationRunStatus.COMPLETED,
        metadata_json={"triggered_by": "system"},
    )
    db.add(event)
    db.flush()

    assert event.created_at is not None
    assert event.from_status == "pending"
    assert event.to_status == "completed"
    assert event.metadata_json == {"triggered_by": "system"}
