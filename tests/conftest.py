import psycopg
import pytest

from app.config import get_settings
from app.db import init_db

APP_TABLES = ["viewings", "chunks", "listings", "usage_counters"]


@pytest.fixture
def db_conn():
    """A connection to the TEST database with the schema created.
    Every table is emptied after each test, so tests never affect each other."""
    with psycopg.connect(get_settings().test_database_url) as conn:
        init_db(conn)
        yield conn
        conn.rollback()
        conn.execute(f"TRUNCATE {', '.join(APP_TABLES)} RESTART IDENTITY CASCADE")
        conn.commit()

@pytest.fixture
def ingested_conn(db_conn):
    """Test database with all listings and documents loaded."""
    from app.ingest import ingest_all

    ingest_all(db_conn)
    return db_conn