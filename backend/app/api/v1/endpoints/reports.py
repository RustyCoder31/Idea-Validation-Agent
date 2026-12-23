from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import ActiveMembership, CurrentUser, DBSession
from app.schemas.common import PaginationParams
from app.schemas.report import (
    ReportDetailResponse,
    ReportListResponse,
    ReportResponse,
)
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("", response_model=ReportListResponse)
def list_reports(
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    validation_run_id: UUID | None = None,
    pagination: PaginationParams = Depends(),
) -> ReportListResponse:
    items, total = ReportService(db).list_reports(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        validation_run_id=validation_run_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return ReportListResponse(
        items=[ReportResponse.model_validate(r) for r in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.get("/{report_id}", response_model=ReportDetailResponse)
def get_report(
    report_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> ReportDetailResponse:
    report = ReportService(db).get_report(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        report_id=report_id,
    )
    return ReportDetailResponse.model_validate(report)

@router.get("/runs/{validation_run_id}/versions", response_model=ReportListResponse)
def list_report_versions(
    validation_run_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    pagination: PaginationParams = Depends(),
) -> ReportListResponse:
    items, total = ReportService(db).list_reports(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        validation_run_id=validation_run_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return ReportListResponse(
        items=[ReportResponse.model_validate(r) for r in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
