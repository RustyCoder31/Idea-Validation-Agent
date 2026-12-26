from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import EmailStr, Field

from app.models.lead import LeadStatus
from app.models.run_lead import RunLeadStatus
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse


class LeadSourceResponse(IDTimestampMixin):
    workspace_id: UUID
    lead_id: UUID
    source_type: str
    source_record_id: str | None = None
    source_url: str | None = None
    captured_at: datetime


class LeadCreate(BaseSchema):
    first_name: str | None = Field(default=None, max_length=120)
    last_name: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    linkedin_url: str | None = Field(default=None, max_length=500)
    company_name: str | None = Field(default=None, max_length=255)
    company_website: str | None = Field(default=None, max_length=500)
    industry: str | None = Field(default=None, max_length=120)
    job_title: str | None = Field(default=None, max_length=255)
    country: str | None = Field(default=None, max_length=100)
    other_contact_details: dict[str, Any] = Field(default_factory=dict)


class LeadUpdate(BaseSchema):
    first_name: str | None = Field(default=None, max_length=120)
    last_name: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    linkedin_url: str | None = Field(default=None, max_length=500)
    company_name: str | None = Field(default=None, max_length=255)
    company_website: str | None = Field(default=None, max_length=500)
    industry: str | None = Field(default=None, max_length=120)
    job_title: str | None = Field(default=None, max_length=255)
    country: str | None = Field(default=None, max_length=100)
    other_contact_details: dict[str, Any] | None = None
    status: LeadStatus | None = None


class LeadResponse(IDTimestampMixin):
    workspace_id: UUID
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    linkedin_url: str | None = None
    company_name: str | None = None
    company_website: str | None = None
    industry: str | None = None
    job_title: str | None = None
    country: str | None = None
    other_contact_details: dict[str, Any] = Field(default_factory=dict)
    status: LeadStatus


class LeadDetailResponse(LeadResponse):
    sources: list[LeadSourceResponse] = Field(default_factory=list)


class LeadListResponse(PaginatedResponse[LeadResponse]):
    pass


class RunLeadQualificationUpdate(BaseSchema):
    status: RunLeadStatus
    icp_score: Decimal | None = Field(default=None, ge=Decimal(0), le=Decimal(1))
    qualification_explanation: str | None = Field(default=None, max_length=2000)


class RunLeadResponse(IDTimestampMixin):
    workspace_id: UUID
    validation_run_id: UUID
    lead_id: UUID
    lead_list_id: UUID | None = None
    icp_score: Decimal | None = None
    qualification_explanation: str | None = None
    scoring_evidence: dict[str, Any] = Field(default_factory=dict)
    status: RunLeadStatus
    lead: LeadResponse | None = None


class RunLeadListResponse(PaginatedResponse[RunLeadResponse]):
    pass
