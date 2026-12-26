from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.approval import ApprovalStage
from app.models.email_thread import EmailThread
from app.models.interaction import InteractionType
from app.models.report import ReportRecommendation
from app.models.transcript import TranscriptSource
from app.repositories.user_repository import UserRepository
from app.services.approval_service import ApprovalService
from app.services.interaction_service import InteractionService
from app.services.report_service import ReportService
from app.services.workspace_service import WorkspaceService


def test_api_v1_core_endpoints_lifecycle(client: TestClient, db: Session) -> None:
    user = UserRepository(db).create(
        email="api_user@proofloop.io", display_name="API User"
    )
    ws = WorkspaceService(db).create_workspace(
        creator_user_id=user.id,
        name="API Workspace",
        slug=f"api-{uuid4().hex[:6]}",
    )
    headers = {"X-User-Id": str(user.id), "X-Workspace-Id": str(ws.id)}

    # 1. Projects Endpoints
    proj_resp = client.post(
        "/api/v1/projects",
        json={
            "name": "API Idea",
            "business_idea": "Validate startup ideas fast",
            "industry": "B2B SaaS",
            "target_market": "Founders",
        },
        headers=headers,
    )
    assert proj_resp.status_code == 201
    project_id = proj_resp.json()["id"]

    list_proj = client.get("/api/v1/projects", headers=headers)
    assert list_proj.status_code == 200
    assert list_proj.json()["total"] == 1

    # 2. Validation Runs Endpoints
    run_resp = client.post(
        "/api/v1/validation-runs",
        json={"project_id": project_id, "configuration": {"lead_quantity": 40}},
        headers=headers,
    )
    assert run_resp.status_code == 201
    run_id = run_resp.json()["id"]

    status_resp = client.get(
        f"/api/v1/validation-runs/{run_id}/status", headers=headers
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "pending"

    patch_cfg = client.patch(
        f"/api/v1/validation-runs/{run_id}/configuration",
        json={"max_lead_quantity": 60},
        headers=headers,
    )
    assert patch_cfg.status_code == 200
    assert patch_cfg.json()["configuration"]["max_lead_quantity"] == 60

    # 3. Approvals Endpoints
    approval = ApprovalService(db).create_approval_request(
        workspace_id=ws.id,
        validation_run_id=run_id,
        approval_type="gate_1_plan",
        artifact_type=ApprovalStage.VALIDATION_PLAN,
        artifact_version=1,
    )
    pending_resp = client.get("/api/v1/approvals", headers=headers)
    assert pending_resp.status_code == 200
    assert pending_resp.json()["total"] == 1

    approve_resp = client.post(
        f"/api/v1/approvals/{approval.id}/approve",
        json={"comments": "LGTM"},
        headers=headers,
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "approved"

    # 4. Leads Endpoints
    lead_resp = client.post(
        "/api/v1/leads",
        json={"first_name": "Alex", "email": "alex@startup.io"},
        headers=headers,
    )
    assert lead_resp.status_code == 201
    lead_id = lead_resp.json()["id"]

    get_lead = client.get(f"/api/v1/leads/{lead_id}", headers=headers)
    assert get_lead.status_code == 200
    assert get_lead.json()["email"] == "alex@startup.io"

    # 5. Interactions & Transcript Endpoints
    thread = EmailThread(
        workspace_id=ws.id,
        validation_run_id=run_id,
        lead_id=lead_id,
        subject="Hello",
    )
    db.add(thread)
    db.flush()

    int_svc = InteractionService(db)
    interaction = int_svc.create_interaction(
        workspace_id=ws.id,
        validation_run_id=run_id,
        lead_id=lead_id,
        interaction_type=InteractionType.EMAIL,
        email_thread_id=thread.id,
    )
    int_svc.store_transcript(
        workspace_id=ws.id,
        interaction_id=interaction.id,
        source=TranscriptSource.MACHINE,
        turns=[{"speaker": "agent", "text": "Hi Alex!"}],
    )

    int_list = client.get("/api/v1/interactions", headers=headers)
    assert int_list.status_code == 200
    assert int_list.json()["total"] == 1

    tr_resp = client.get(
        f"/api/v1/interactions/{interaction.id}/transcript", headers=headers
    )
    assert tr_resp.status_code == 200
    assert len(tr_resp.json()["turns"]) == 1

    # 6. Reports & Versions Endpoints
    report = ReportService(db).create_report(
        workspace_id=ws.id,
        validation_run_id=run_id,
        overall_outcome="Validated demand",
        recommendation=ReportRecommendation.GO,
        findings=[],
        evidence_references=[],
        summary_metrics={"total_replies": 5},
    )

    rep_list = client.get("/api/v1/reports", headers=headers)
    assert rep_list.status_code == 200
    assert rep_list.json()["total"] == 1

    rep_detail = client.get(f"/api/v1/reports/{report.id}", headers=headers)
    assert rep_detail.status_code == 200
    assert rep_detail.json()["recommendation"] == "GO"

    rep_versions = client.get(
        f"/api/v1/reports/runs/{run_id}/versions", headers=headers
    )
    assert rep_versions.status_code == 200
    assert rep_versions.json()["total"] == 1
