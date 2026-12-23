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

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Stage-gated, human-in-the-loop idea validation agent API",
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


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}


@app.get("/health/database", tags=["Health"])
def database_health_check(db: Annotated[Session, Depends(get_db)]):
    db.execute(text("SELECT 1"))
    is_connected = verify_database_connection()
    return {
        "status": "healthy" if is_connected else "unhealthy",
        "database": "connected" if is_connected else "disconnected",
    }
