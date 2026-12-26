from fastapi import APIRouter

from app.api.v1.endpoints import (
    approvals,
    interactions,
    leads,
    outreach,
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
api_router.include_router(leads.router)
api_router.include_router(outreach.router)
api_router.include_router(interactions.router)
api_router.include_router(reports.router)
