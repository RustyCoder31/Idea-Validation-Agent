import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import inspect, text

from app.db.base import Base
from tests.conftest import TEST_DATABASE_URL, test_engine

BACKEND_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_EXE = str(Path(sys.executable).parent / "alembic")


def _run_alembic(*args: str) -> None:
    env = {**os.environ, "DATABASE_URL": TEST_DATABASE_URL}
    subprocess.run(
        [ALEMBIC_EXE, *args],
        cwd=str(BACKEND_DIR),
        env=env,
        check=True,
    )


def test_migrations_upgrade_downgrade_and_reapply() -> None:
    Base.metadata.drop_all(bind=test_engine)
    with test_engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))

    try:
        # 1. Fresh database migration succeeds
        _run_alembic("upgrade", "head")
        inspector = inspect(test_engine)
        tables = set(inspector.get_table_names())
        assert "workspaces" in tables
        assert "validation_runs" in tables
        assert "approvals" in tables
        assert "reports" in tables

        # 2. Migration rollback works
        _run_alembic("downgrade", "base")
        inspector = inspect(test_engine)
        remaining = set(inspector.get_table_names()) - {"alembic_version"}
        assert remaining == set()

        # 3. Migration reapplication works
        _run_alembic("upgrade", "head")
        inspector = inspect(test_engine)
        assert "workspaces" in set(inspector.get_table_names())
    finally:
        Base.metadata.create_all(bind=test_engine)
