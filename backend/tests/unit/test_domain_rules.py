from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, ValidationRuleError
from app.models.approval import ApprovalStage, ApprovalStatus
from app.models.validation_run import ValidationRunStatus
from app.models.workspace_member import WorkspaceRole
from app.repositories.user_repository import UserRepository
from app.schemas.validation_run import RunConfigurationInput
from app.services.approval_service import ApprovalService
from app.services.lead_service import LeadService
from app.services.outreach_service import OutreachService
from app.services.project_service import ProjectService
from app.services.validation_run_service import ValidationRunService
from app.services.workspace_service import WorkspaceService


def test_run_configuration_schema_rejects_excessive_leads() -> None:
    with pytest.raises(ValidationError):
        RunConfigurationInput(max_lead_quantity=301)

    with pytest.raises(ValidationError):
        RunConfigurationInput(max_lead_quantity=0)


def test_service_enforces_max_lead_quantity_cap(db: Session) -> None:
    user = UserRepository(db).create(
        email="unit1@proofloop.io", display_name="Unit User"
    )
    ws = WorkspaceService(db).create_workspace(
        creator_user_id=user.id, name="Unit WS", slug=f"unit-{uuid4().hex[:6]}"
    )
    project = ProjectService(db).create_project(
        workspace_id=ws.id,
        actor_user_id=user.id,
        name="Idea 1",
        business_idea="Automated customer discovery",
        industry="B2B SaaS",
        target_market="Founders",
    )

    with pytest.raises(ValidationRuleError, match="max_lead_quantity"):
        ValidationRunService(db).create_run(
            workspace_id=ws.id,
            actor_user_id=user.id,
            project_id=project.id,
            config_data={"max_lead_quantity": 500},
        )


def test_lead_limit_enforcement_on_run_association(db: Session) -> None:
    user = UserRepository(db).create(
        email="unit2@proofloop.io", display_name="Unit User 2"
    )
    ws = WorkspaceService(db).create_workspace(
        creator_user_id=user.id, name="Unit WS 2", slug=f"unit-{uuid4().hex[:6]}"
    )
    project = ProjectService(db).create_project(
        workspace_id=ws.id,
        actor_user_id=user.id,
        name="Idea 2",
        business_idea="Automated discovery",
        industry="B2B",
        target_market="CTOs",
    )
    run = ValidationRunService(db).create_run(
        workspace_id=ws.id,
        actor_user_id=user.id,
        project_id=project.id,
        config_data={"max_lead_quantity": 1},
    )

    lead_svc = LeadService(db)
    lead1 = lead_svc.create_or_deduplicate_lead(
        workspace_id=ws.id,
        actor_user_id=user.id,
        lead_data={"email": "first@example.com", "first_name": "First"},
    )
    lead2 = lead_svc.create_or_deduplicate_lead(
        workspace_id=ws.id,
        actor_user_id=user.id,
        lead_data={"email": "second@example.com", "first_name": "Second"},
    )

    lead_svc.associate_lead_with_run(
        workspace_id=ws.id,
        actor_user_id=user.id,
        validation_run_id=run.id,
        lead_id=lead1.id,
    )

    with pytest.raises(ValidationRuleError, match="max_lead_quantity"):
        lead_svc.associate_lead_with_run(
            workspace_id=ws.id,
            actor_user_id=user.id,
            validation_run_id=run.id,
            lead_id=lead2.id,
        )


def test_validation_run_state_transition_rules(db: Session) -> None:
    user = UserRepository(db).create(
        email="unit3@proofloop.io", display_name="Unit User 3"
    )
    ws = WorkspaceService(db).create_workspace(
        creator_user_id=user.id, name="Unit WS 3", slug=f"unit-{uuid4().hex[:6]}"
    )
    project = ProjectService(db).create_project(
        workspace_id=ws.id,
        actor_user_id=user.id,
        name="Idea 3",
        business_idea="AI validation",
        industry="SaaS",
        target_market="Founders",
    )
    run_svc = ValidationRunService(db)
    run = run_svc.create_run(
        workspace_id=ws.id,
        actor_user_id=user.id,
        project_id=project.id,
        config_data={"max_lead_quantity": 25},
    )

    # Cannot jump directly from PENDING -> COMPLETED
    with pytest.raises(ConflictError, match="Invalid state transition"):
        run_svc.transition_status(
            workspace_id=ws.id,
            run_id=run.id,
            target_status=ValidationRunStatus.COMPLETED,
        )

    # Valid transitions: PENDING -> RUNNING -> COMPLETED
    run = run_svc.transition_status(
        workspace_id=ws.id,
        run_id=run.id,
        target_status=ValidationRunStatus.RUNNING,
    )
    assert run.started_at is not None

    run = run_svc.transition_status(
        workspace_id=ws.id,
        run_id=run.id,
        target_status=ValidationRunStatus.COMPLETED,
    )
    assert run.completed_at is not None

    # Terminal state cannot reopen
    with pytest.raises(ConflictError, match="Invalid state transition"):
        run_svc.transition_status(
            workspace_id=ws.id,
            run_id=run.id,
            target_status=ValidationRunStatus.RUNNING,
        )


def test_approval_rules_prevent_viewer_and_double_decisions(db: Session) -> None:
    user_repo = UserRepository(db)
    owner = user_repo.create(email="owner@proofloop.io", display_name="Owner")
    member = user_repo.create(email="member@proofloop.io", display_name="Member")

    ws_svc = WorkspaceService(db)
    ws = ws_svc.create_workspace(
        creator_user_id=owner.id, name="Approval WS", slug=f"appr-{uuid4().hex[:6]}"
    )
    ws_svc.add_member(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        target_user_id=member.id,
        role=WorkspaceRole.MEMBER,
    )
    project = ProjectService(db).create_project(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        name="Idea 4",
        business_idea="Testing gates",
        industry="SaaS",
        target_market="Founders",
    )
    run = ValidationRunService(db).create_run(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        project_id=project.id,
        config_data={"max_lead_quantity": 10},
    )

    appr_svc = ApprovalService(db)
    approval = appr_svc.create_approval_request(
        workspace_id=ws.id,
        validation_run_id=run.id,
        approval_type="gate_1_plan",
        artifact_type=ApprovalStage.VALIDATION_PLAN,
        artifact_version=1,
    )

    # Regular MEMBER cannot approve
    with pytest.raises(ForbiddenError):
        appr_svc.approve_artifact(
            workspace_id=ws.id,
            actor_user_id=member.id,
            approval_id=approval.id,
        )

    # OWNER approves successfully
    decided = appr_svc.approve_artifact(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        approval_id=approval.id,
        comments="Looks great",
    )
    assert decided.status == ApprovalStatus.APPROVED

    # Double decision is blocked
    with pytest.raises(ConflictError, match="already been resolved"):
        appr_svc.reject_artifact(
            workspace_id=ws.id,
            actor_user_id=owner.id,
            approval_id=approval.id,
        )


def test_idempotency_key_format_is_deterministic() -> None:
    from app.models.dispatch_batch import DispatchChannel

    run_id = uuid4()
    lead_id = uuid4()
    key1 = OutreachService.build_idempotency_key(
        validation_run_id=run_id,
        playbook_version=2,
        lead_id=lead_id,
        channel=DispatchChannel.EMAIL,
    )
    key2 = OutreachService.build_idempotency_key(
        validation_run_id=run_id,
        playbook_version=2,
        lead_id=lead_id,
        channel=DispatchChannel.EMAIL,
    )
    assert key1 == key2
    assert "pb:v2" in key1
