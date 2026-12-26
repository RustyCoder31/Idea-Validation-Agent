from decimal import Decimal
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.approval import ApprovalStage, ApprovalStatus
from app.models.customer_signal import SignalStrength
from app.models.email_message import EmailDirection, EmailMessage
from app.models.email_thread import EmailThread
from app.models.interaction import InteractionType
from app.models.report import ReportRecommendation
from app.models.transcript import TranscriptSource
from app.models.workspace_member import WorkspaceRole
from app.repositories.user_repository import UserRepository
from app.services.approval_service import ApprovalService
from app.services.interaction_service import InteractionService
from app.services.lead_service import LeadService
from app.services.project_service import ProjectService
from app.services.report_service import ReportService
from app.services.validation_run_service import ValidationRunService
from app.services.workspace_service import WorkspaceService


def test_end_to_end_database_persistence(db: Session) -> None:
    # 1. Workspace & User Membership
    user_repo = UserRepository(db)
    owner = user_repo.create(email="int_owner@proofloop.io", display_name="Owner")
    teammate = user_repo.create(email="int_member@proofloop.io", display_name="Member")

    ws_svc = WorkspaceService(db)
    ws = ws_svc.create_workspace(
        creator_user_id=owner.id,
        name="Integration WS",
        slug=f"int-{uuid4().hex[:6]}",
    )
    member = ws_svc.add_member(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        target_user_id=teammate.id,
        role=WorkspaceRole.MEMBER,
    )
    assert member.workspace_id == ws.id

    # 2. Project & Validation Run Creation
    project = ProjectService(db).create_project(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        name="ProofLoop Integration Idea",
        business_idea="Automated B2B customer discovery",
        industry="B2B SaaS",
        target_market="Founders",
    )
    run = ValidationRunService(db).create_run(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        project_id=project.id,
        config_data={"max_lead_quantity": 50},
    )
    assert run.run_number == 1
    assert run.configuration is not None
    assert run.configuration.max_lead_quantity == 50

    # 3. Lead Persistence & Run Association
    lead_svc = LeadService(db)
    lead = lead_svc.create_or_deduplicate_lead(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        lead_data={
            "first_name": "Sarah",
            "last_name": "Jenkins",
            "email": "Sarah@Acme.io",
            "company_name": "Acme",
        },
        source_type="apollo",
        source_record_id="apollo-123",
    )
    assert lead.email_normalized == "sarah@acme.io"

    run_lead = lead_svc.associate_lead_with_run(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        icp_score=Decimal("0.910"),
        qualification_explanation="Strong ICP fit",
    )
    assert run_lead.icp_score == Decimal("0.910")

    # 4. Approval Persistence
    appr_svc = ApprovalService(db)
    approval = appr_svc.create_approval_request(
        workspace_id=ws.id,
        validation_run_id=run.id,
        approval_type="gate_1_plan",
        artifact_type=ApprovalStage.VALIDATION_PLAN,
        artifact_version=1,
    )
    decided = appr_svc.approve_artifact(
        workspace_id=ws.id,
        actor_user_id=owner.id,
        approval_id=approval.id,
        comments="Approved",
    )
    assert decided.status == ApprovalStatus.APPROVED

    # 5. Interaction, Transcript & Customer Signal Persistence
    thread = EmailThread(
        workspace_id=ws.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        subject="Discovery question",
    )
    db.add(thread)
    db.flush()

    msg = EmailMessage(
        workspace_id=ws.id,
        email_thread_id=thread.id,
        direction=EmailDirection.INBOUND,
        provider_message_id=f"msg-{uuid4().hex[:8]}",
        sender="sarah@acme.io",
        recipient="founder@proofloop.io",
        body_text="We spend 10 hours a week doing this manually.",
    )
    db.add(msg)
    db.flush()

    int_svc = InteractionService(db)
    interaction = int_svc.create_interaction(
        workspace_id=ws.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        interaction_type=InteractionType.EMAIL,
        email_thread_id=thread.id,
    )
    transcript = int_svc.store_transcript(
        workspace_id=ws.id,
        interaction_id=interaction.id,
        source=TranscriptSource.MACHINE,
        language="en",
        turns=[
            {"speaker": "lead", "text": "We spend 10 hours a week doing this manually."}
        ],
    )
    assert len(transcript.turns) == 1

    signal = int_svc.record_customer_signal(
        workspace_id=ws.id,
        validation_run_id=run.id,
        lead_id=lead.id,
        interaction_id=interaction.id,
        signal_type="pain_point",
        strength=SignalStrength.STRONG,
        quote_text="We spend 10 hours a week doing this manually.",
        email_message_id=msg.id,
    )
    assert signal.id is not None

    # 6. Report Persistence & Versioning
    rep_svc = ReportService(db)
    report_v1 = rep_svc.create_report(
        workspace_id=ws.id,
        validation_run_id=run.id,
        overall_outcome="Strong early demand",
        recommendation=ReportRecommendation.GO,
        findings=[{"title": "Manual workflow pain", "summary": "Confirmed by buyers"}],
        evidence_references=[{"signal_id": str(signal.id)}],
        summary_metrics={"response_rate": 0.25},
        actor_user_id=owner.id,
    )
    assert report_v1.version == 1
    assert report_v1.recommendation == ReportRecommendation.GO
