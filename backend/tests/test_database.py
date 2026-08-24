from sqlalchemy import text

from app.core.db import SessionLocal


def test_database_connection():
    db = SessionLocal()

    try:
        result = db.execute(text("SELECT 1"))
        assert result.scalar_one() == 1
    finally:
        db.close()