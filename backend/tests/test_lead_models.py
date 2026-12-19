from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Lead,
    LeadSource,
    RunLead,
)
from tests.support import make_run, make_workspace, rolled_back_session


@pytest.fixture
def db():
    with rolled_back_session() as session:
        yield session


def test_email_is_normalized_automatically(db: Session):
    workspace = make_workspace(db)
    lead = Lead(workspace_id=workspace.id, email="  Jane.Doe@Example.COM ")
    assert lead.email_normalized == "jane.doe@example.com"
    lead.email = None
    assert lead.email_normalized is None


def test_duplicate_email_in_other_case_is_rejected_in_same_workspace(db: Session):
    workspace = make_workspace(db)
    db.add(Lead(workspace_id=workspace.id, email="a@example.com"))
    db.flush()
    db.add(Lead(workspace_id=workspace.id, email="A@Example.com"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_same_email_is_allowed_in_another_workspace(db: Session):
    first = make_workspace(db)
    second = make_workspace(db)
    db.add(Lead(workspace_id=first.id, email="a@example.com"))
    db.add(Lead(workspace_id=second.id, email="A@Example.com"))
    db.flush()


def test_leads_without_email_do_not_clash(db: Session):
    workspace = make_workspace(db)
    db.add_all([Lead(workspace_id=workspace.id), Lead(workspace_id=workspace.id)])
    db.flush()


def test_duplicate_linkedin_url_is_rejected_in_same_workspace(db: Session):
    workspace = make_workspace(db)
    url = "https://www.linkedin.com/in/jane-doe"
    db.add(Lead(workspace_id=workspace.id, linkedin_url=url))
    db.flush()
    db.add(Lead(workspace_id=workspace.id, linkedin_url=url))
    with pytest.raises(IntegrityError):
        db.flush()


def test_lead_source_stores_payload_and_defaults(db: Session):
    workspace = make_workspace(db)
    lead = Lead(workspace_id=workspace.id, email="b@example.com")
    db.add(lead)
    db.flush()
    source = LeadSource(
        workspace_id=workspace.id, lead_id=lead.id, source_type="apollo"
    )
    db.add(source)
    db.flush()
    assert source.raw_payload == {}
    assert source.captured_at is not None


def test_run_lead_cannot_be_added_twice_for_same_run_and_lead(db: Session):
    workspace = make_workspace(db)
    run = make_run(db, workspace)
    lead = Lead(workspace_id=workspace.id, email="c@example.com")
    db.add(lead)
    db.flush()
    db.add(
        RunLead(workspace_id=workspace.id, validation_run_id=run.id, lead_id=lead.id)
    )
    db.flush()
    db.add(
        RunLead(workspace_id=workspace.id, validation_run_id=run.id, lead_id=lead.id)
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_icp_score_above_one_is_rejected(db: Session):
    workspace = make_workspace(db)
    run = make_run(db, workspace)
    lead = Lead(workspace_id=workspace.id, email="d@example.com")
    db.add(lead)
    db.flush()
    db.add(
        RunLead(
            workspace_id=workspace.id,
            validation_run_id=run.id,
            lead_id=lead.id,
            icp_score=Decimal("1.5"),
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_icp_score_inside_range_is_accepted(db: Session):
    workspace = make_workspace(db)
    run = make_run(db, workspace)
    lead = Lead(workspace_id=workspace.id, email="e@example.com")
    db.add(lead)
    db.flush()
    db.add(
        RunLead(
            workspace_id=workspace.id,
            validation_run_id=run.id,
            lead_id=lead.id,
            icp_score=Decimal("0.82"),
        )
    )
    db.flush()
