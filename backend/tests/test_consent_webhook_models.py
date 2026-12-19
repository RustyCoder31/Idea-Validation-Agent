# import pytest
# from sqlalchemy.exc import IntegrityError
# from sqlalchemy.orm import Session

# from app.models import (
#     ConsentChannel,
#     ConsentRecord,
#     ConsentStatus,
#     VerificationStatus,
#     WebhookEvent,
# )
# from app.models.evidence import values_sql
# from tests.support import make_lead, make_workspace, rolled_back_session


# @pytest.fixture
# def db():
#     with rolled_back_session() as session:
#         yield session


# def test_values_sql_builds_a_check_expression():
#     assert (
#         values_sql("status", VerificationStatus)
#         == "status IN ('unreviewed', 'ai_labeled', 'human_verified', "
#         "'rejected', 'excluded')"
#     )


# # def test_consent_defaults_to_unknown(db: Session):
# #     workspace = make_workspace(db)
# #     lead = make_lead(db, workspace)
# #     consent = ConsentRecord(
# #         workspace_id=workspace.id,
# #         lead_id=lead.id,
# #         channel=ConsentChannel.EMAIL,
# #         source="import",
# #     )
# #     db.add(consent)
# #     db.flush()
# #     assert consent.consent_status == ConsentStatus.UNKNOWN
# #     assert consent.recorded_at is not None
# #     assert consent.created_at is not None


# # def test_consent_with_an_unknown_channel_is_rejected(db: Session):
# #     workspace = make_workspace(db)
# #     lead = make_lead(db, workspace)
# #     db.add(
# #         ConsentRecord(
# #             workspace_id=workspace.id,
# #             lead_id=lead.id,
# #             channel="carrier_pigeon",
# #             source="import",
# #         )
# #     )
# #     with pytest.raises(IntegrityError):
# #         db.flush()


# # def test_consent_with_an_unknown_status_value_is_rejected(db: Session):
# #     workspace = make_workspace(db)
# #     lead = make_lead(db, workspace)
# #     db.add(
# #         ConsentRecord(
# #             workspace_id=workspace.id,
# #             lead_id=lead.id,
# #             channel=ConsentChannel.VOICE,
# #             consent_status="maybe",
# #             source="import",
# #         )
# #     )
# #     with pytest.raises(IntegrityError):
# #         db.flush()


# # def test_workspace_with_a_consent_record_cannot_be_deleted(db: Session):
# #     workspace = make_workspace(db)
# #     lead = make_lead(db, workspace)
# #     db.add(
# #         ConsentRecord(
# #             workspace_id=workspace.id,
# #             lead_id=lead.id,
# #             channel=ConsentChannel.EMAIL,
# #             consent_status=ConsentStatus.GRANTED,
# #             source="web_form",
# #         )
# #     )
# #     db.flush()
# #     db.delete(workspace)
# #     with pytest.raises(IntegrityError):
# #         db.flush()


# def test_saving_the_same_webhook_twice_is_rejected(db: Session):
#     db.add(WebhookEvent(provider="resend", external_event_id="evt_1"))
#     db.flush()
#     db.add(WebhookEvent(provider="resend", external_event_id="evt_1"))
#     with pytest.raises(IntegrityError):
#         db.flush()


# def test_same_event_id_from_another_provider_is_allowed(db: Session):
#     db.add(WebhookEvent(provider="resend", external_event_id="evt_1"))
#     db.add(WebhookEvent(provider="vapi", external_event_id="evt_1"))
#     db.flush()


# def test_webhook_workspace_is_optional_and_defaults_are_set(db: Session):
#     event = WebhookEvent(provider="resend", external_event_id="evt_2")
#     db.add(event)
#     db.flush()
#     assert event.workspace_id is None
#     assert event.payload == {}
#     assert event.processing_status == "received"
#     assert event.processed_at is None
