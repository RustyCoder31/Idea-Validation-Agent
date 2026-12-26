from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.approval import ApprovalStage
from app.models.dispatch_batch import DispatchChannel
from app.models.outreach_playbook import OutreachPlaybook
from app.models.workspace_member import WorkspaceRole
from app.repositories.user_repository import UserRepository
from app.services.approval_service import ApprovalService
from app.services.lead_service import LeadService
from app.services.project_service import ProjectService
from app.services.validation_run_service import ValidationRunService
from app.services.workspace_service import WorkspaceService


def test_cross_workspace_access_is_denied(client: TestClient, db: Session) -> None:
    user_repo = UserRepository(db)
    user_a = user_repo.create(email="alice@ws-a.io", display_name="Alice")
    user_b = user_repo.create(email="bob@ws-b.io", display_name="Bob")

    ws_svc = WorkspaceService(db)
    ws_a = ws_svc.create_workspace(
        creator_user_id=user_a.id, name="Workspace A", slug=f"wsa-{uuid4().hex[:6]}"
    )
    ws_b = ws_svc.create_workspace(
        creator_user_id=user_b.id, name="Workspace B", slug=f"wsb-{uuid4().hex[:6]}"
    )

    project_b = ProjectService(db).create_project(
        workspace_id=ws_b.id,
        actor_user_id=user_b.id,
        name="Secret B Project",
        business_idea="Confidential startup idea",
        industry="FinTech",
        target_market="CFOs",
    )

    # User A tries to spoof Workspace B's header -> 403 Forbidden
    resp_spoof = client.get(
        f"/api/v1/projects/{project_b.id}",
        headers={
            "X-User-Id": str(user_a.id),
            "X-Workspace-Id": str(ws_b.id),
        },
    )
    assert resp_spoof.status_code == 403

    # User A uses their own Workspace A header to query Project B's ID -> 404 Not Found
    resp_cross_id = client.get(
        f"/api/v1/projects/{project_b.id}",
        headers={
            "X-User-Id": str(user_a.id),
            "X-Workspace-Id": str(ws_a.id),
        },
    )
    assert resp_cross_id.status_code == 404


def test_invalid_workspace_membership_and_missing_headers_rejected(
    client: TestClient, db: Session
) -> None:
    user = UserRepository(db).create(email="outsider@io.com", display_name="Outsider")

    # Missing X-User-Id -> 401
    resp_no_user = client.get("/api/v1/workspaces")
    assert resp_no_user.status_code == 401

    # Random non-existent workspace UUID -> 403
    resp_bad_ws = client.get(
        "/api/v1/projects",
        headers={
            "X-User-Id": str(user.id),
            "X-Workspace-Id": str(uuid4()),
        },
    )
    assert resp_bad_ws.status_code == 403


def test_unauthorized_approval_via_api_is_denied(
    client: TestClient, db: Session
) -> None:
    user_repo = UserRepository(db)
    owner = user_repo.create(email="sec_owner@io.com", display_name="Owner")
    viewer = user_repo.create(email="sec_viewer@io.com", display_name="Viewer")

    ws_svc = WorkspaceService(db)
    ws = ws_svc.create_workspace(
        creator_user_id=owner.id, name="Sec WS", slug=f"sec-{uuid4().hex[:6]}"
    )
    ws_svc.add_member(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        target_user_id=viewer.id,
        role=WorkspaceRole.MEMBER,
    )
    project = ProjectService(db).create_project(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        name="Sec Idea",
        business_idea="Security test",
        industry="SaaS",
        target_market="Founders",
    )
    run = ValidationRunService(db).create_run(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        project_id=project.id,
        config_data={"max_lead_quantity": 20},
    )
    approval = ApprovalService(db).create_approval_request(
        workspace_id=ws.id,
        validation_run_id=run.id,
        approval_type="gate_1_plan",
        artifact_type=ApprovalStage.VALIDATION_PLAN,
        artifact_version=1,
    )

    resp = client.post(
        f"/api/v1/approvals/{approval.id}/approve",
        json={"comments": "Trying to bypass"},
        headers={
            "X-User-Id": str(viewer.id),
            "X-Workspace-Id": str(ws.id),
        },
    )
    assert resp.status_code == 403


def test_duplicate_dispatch_is_prevented(client: TestClient, db: Session) -> None:
    owner = UserRepository(db).create(
        email="disp_owner@io.com", display_name="Dispatch Owner"
    )
    ws = WorkspaceService(db).create_workspace(
        creator_user_id=owner.id, name="Dispatch WS", slug=f"disp-{uuid4().hex[:6]}"
    )
    project = ProjectService(db).create_project(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        name="Dispatch Idea",
        business_idea="Outreach safety",
        industry="SaaS",
        target_market="Founders",
    )
    run = ValidationRunService(db).create_run(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        project_id=project.id,
        config_data={"max_lead_quantity": 10},
    )

    # Create Playbook v1 and approve Gate 3
    playbook = OutreachPlaybook(
        workspace_id=ws.id,
        validation_run_id=run.id,
        version=1,
        email_strategy={"subject": "Quick question"},
    )
    db.add(playbook)
    db.flush()

    appr_svc = ApprovalService(db)
    approval = appr_svc.create_approval_request(
        workspace_id=ws.id,
        validation_run_id=run.id,
        approval_type="gate_3_outreach",
        artifact_type=ApprovalStage.OUTREACH_PLAYBOOK,
        artifact_version=1,
    )
    appr_svc.approve_artifact(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        approval_id=approval.id,
    )

    lead = LeadService(db).create_or_deduplicate_lead(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        lead_data={"email": "target@prospect.io", "first_name": "Target"},
    )

    headers = {"X-User-Id": str(owner.id), "X-Workspace-Id": str(ws.id)}
    payload = {
        "validation_run_id": str(run.id),
        "outreach_playbook_id": str(playbook.id),
        "approval_id": str(approval.id),
        "channel": DispatchChannel.EMAIL.value,
        "lead_ids": [str(lead.id)],
    }

    # First dispatch succeeds (201)
    first = client.post("/api/v1/outreach/batches", json=payload, headers=headers)
    assert first.status_code == 201

    # Duplicate dispatch for the same lead + playbook + channel is blocked (409 Conflict)
    second = client.post("/api/v1/outreach/batches", json=payload, headers=headers)
    assert second.status_code == 409
