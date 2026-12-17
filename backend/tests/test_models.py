import uuid
import pytest
from sqlalchemy.exc import IntegrityError
from app.db.session import SessionLocal
from app.models import MembershipStatus, User, Workspace, WorkspaceMember, WorkspaceRole

def test_create_and_retrieve_workspace_membership():
    db = SessionLocal()
    try:
        user = User(
            email=f"founder-{uuid.uuid4().hex[:6]}@proofloop.io",
            display_name="Essa",
        )
        workspace = Workspace(
            name="ProofLoop HQ",
            slug=f"proofloop-{uuid.uuid4().hex[:6]}",
        )
        db.add_all([user, workspace])
        db.flush()

        member = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=user.id,
            role=WorkspaceRole.OWNER,
            status=MembershipStatus.ACTIVE,
        )
        db.add(member)
        db.commit()

        # Retrieve via ORM relationships
        db.refresh(workspace)
        assert len(workspace.members) == 1
        assert workspace.members[0].user.email == user.email
        assert workspace.members[0].role == "owner"

        # Verify duplicate membership in the same workspace is blocked
        duplicate = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=user.id,
            role=WorkspaceRole.MEMBER,
        )
        db.add(duplicate)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()


from app.models import Project, RunConfiguration, ValidationRun


def test_project_multiple_runs_and_config_limit():
    db = SessionLocal()
    try:
        ws = Workspace(name="Task 5 WS", slug=f"ws-{uuid.uuid4().hex[:6]}")
        db.add(ws)
        db.flush()

        project = Project(
            workspace_id=ws.id,
            name="AI Discovery Tool",
            business_idea="Automated customer discovery interviews",
            industry="B2B SaaS",
            target_market="Early-stage founders",
        )
        db.add(project)
        db.flush()

        run1 = ValidationRun(workspace_id=ws.id, project_id=project.id, run_number=1)
        run2 = ValidationRun(workspace_id=ws.id, project_id=project.id, run_number=2)
        db.add_all([run1, run2])
        db.flush()

        cfg1 = RunConfiguration(validation_run_id=run1.id, lead_quantity=40, max_lead_quantity=100)
        cfg2 = RunConfiguration(validation_run_id=run2.id, lead_quantity=150, max_lead_quantity=300)
        db.add_all([cfg1, cfg2])
        db.commit()

        db.refresh(project)
        assert len(project.validation_runs) == 2
        assert run1.configuration.lead_quantity == 40
        assert run2.configuration.lead_quantity == 150

        with pytest.raises(ValueError, match="300"):
            RunConfiguration(validation_run_id=run1.id, max_lead_quantity=301)
    finally:
        db.close()
