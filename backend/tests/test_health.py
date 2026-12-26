from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.session import get_db
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_database_session_lifecycle():
    # 1. Verify get_db() yields a working session and closes cleanly
    db_gen = get_db()
    db = next(db_gen)
    result = db.execute(text("SELECT 1")).scalar()
    assert result == 1
    db_gen.close()  # Triggers the `finally: db.close()` block

    # 2. Verify FastAPI route using Depends(get_db) succeeds
    response = client.get("/health/database")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
