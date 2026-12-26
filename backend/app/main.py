from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import verify_database_connection
from app.core.error_handlers import register_exception_handlers
from app.db.session import get_db
from app.schemas.common import ErrorResponse

API_DESCRIPTION = """
Stage-gated, human-in-the-loop idea validation agent API.

### Authentication & Workspace Isolation
* **`X-User-Id`** *(UUID, required)*: Identifies the authenticated user on every protected endpoint.
* **`X-Workspace-Id`** *(UUID, required)*: Scopes every query and mutation strictly to the caller's active workspace membership (`OWNER`, `ADMIN`, or `MEMBER`). Cross-workspace access returns `403 Forbidden` or `404 Not Found`.

### Human-in-the-Loop Approval Gates
* **Gate 1 (`validation_plan`)** & **Gate 2 (`lead_list`)**: Require `OWNER` or `ADMIN` approval before advancing a run.
* **Gate 3 (`outreach_playbook`)**: Dispatching any email or voice outreach batch (`POST /api/v1/outreach/batches`) requires an approved Gate 3 approval matching the exact playbook version.

### Pagination
* Paginated list endpoints accept **`limit`** (`1..100`, default `20`) and **`offset`** (`>= 0`, default `0`) query parameters and return `{ items, total, limit, offset }`.
"""

OPENAPI_TAGS = [
    {"name": "Health", "description": "Service and PostgreSQL connectivity checks."},
    {
        "name": "Workspaces",
        "description": "Multi-tenant workspaces and role-based member management.",
    },
    {
        "name": "Projects",
        "description": "Startup ideas and validation project workspaces.",
    },
    {
        "name": "Validation Runs",
        "description": "Stage-gated validation run lifecycle and configuration.",
    },
    {
        "name": "Approvals",
        "description": "Human-in-the-loop Gate 1–3 review, approval, and rejection.",
    },
    {
        "name": "Leads",
        "description": "Workspace-deduplicated prospects and run-level ICP scoring.",
    },
    {
        "name": "Outreach",
        "description": "Approved outreach playbooks and idempotent dispatch batches.",
    },
    {
        "name": "Interactions",
        "description": "Immutable email threads, voice calls, transcripts, annotations, and customer signals.",
    },
    {
        "name": "Reports",
        "description": "Versioned GO / PIVOT / KILL validation reports with evidence references.",
    },
]

COMMON_ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Validation or domain rule error"},
    401: {
        "model": ErrorResponse,
        "description": "Missing or invalid X-User-Id authentication header",
    },
    403: {
        "model": ErrorResponse,
        "description": "Insufficient role or invalid workspace membership",
    },
    404: {
        "model": ErrorResponse,
        "description": "Resource not found in the active workspace",
    },
    409: {
        "model": ErrorResponse,
        "description": "State transition, duplicate, or approval conflict",
    },
    422: {
        "model": ErrorResponse,
        "description": "Request schema or query parameter validation error",
    },
}

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description=API_DESCRIPTION,
    openapi_tags=OPENAPI_TAGS,
    responses=COMMON_ERROR_RESPONSES,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["Health"], summary="Check API liveness")
def health_check():
    return {"status": "healthy"}


@app.get("/health/database", tags=["Health"], summary="Check PostgreSQL connectivity")
def database_health_check(db: Annotated[Session, Depends(get_db)]):
    db.execute(text("SELECT 1"))
    is_connected = verify_database_connection()
    return {
        "status": "healthy" if is_connected else "unhealthy",
        "database": "connected" if is_connected else "disconnected",
    }
