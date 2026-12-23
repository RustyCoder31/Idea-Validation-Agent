from fastapi import APIRouter

from app.api.v1.endpoints import (
    approvals,
    projects,
    reports,
    validation_runs,
    workspaces,
)

api_router = APIRouter()
api_router.include_router(workspaces.router)
api_router.include_router(projects.router)
api_router.include_router(validation_runs.router)
api_router.include_router(approvals.router)
api_router.include_router(reports.router)
