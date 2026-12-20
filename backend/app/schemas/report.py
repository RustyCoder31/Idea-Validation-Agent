from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.models.report import ReportRecommendation
from app.schemas.common import BaseSchema, IDTimestampMixin, PaginatedResponse

class ReportResponse(IDTimestampMixin):
    workspace_id: UUID
    validation_run_id: UUID
    version: int = Field(ge=1)
    overall_outcome: str
    recommendation: ReportRecommendation
    generated_at: datetime

class ReportDetailResponse(ReportResponse):
    findings: list[dict[str, Any]] = Field(default_factory=list)
    evidence_references: list[dict[str, Any]] = Field(default_factory=list)
    summary_metrics: dict[str, Any] = Field(default_factory=dict)

class ReportListResponse(PaginatedResponse[ReportResponse]):
    pass
