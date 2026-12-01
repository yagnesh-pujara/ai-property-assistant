import pytest

from app.db import init_db

pytestmark = pytest.mark.integration

EXPECTED_TABLES = {"listings", "chunks", "viewings", "usage_counters"}


def test_init_db_creates_tables(db_conn):
    rows = db_conn.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
    ).fetchall()
    table_names = {row[0] for row in rows}
    assert EXPECTED_TABLES <= table_names


def test_vector_extension_installed(db_conn):
    row = db_conn.execute("SELECT extname FROM pg_extension WHERE extname = 'vector'").fetchone()
    assert row is not None


def test_init_db_is_idempotent(db_conn):
    # Running it again must not crash. Real apps run setup on every start.
    init_db(db_conn)
    init_db(db_conn)