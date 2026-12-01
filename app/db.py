from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

from app.config import get_settings

SCHEMA_PATH = Path(__file__).parent / "schema.sql"

_pool: ConnectionPool | None = None


def init_db(conn: psycopg.Connection) -> None:
    """Create the extension and all tables. Safe to run many times."""
    conn.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()
    register_vector(conn)


def _configure(conn: psycopg.Connection) -> None:
    # Teach every new pooled connection how to send/receive vector values.
    register_vector(conn)


def get_pool() -> ConnectionPool:
    """One shared pool of connections for the whole app.
    Call init_db once (python -m app.db) before using it."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            get_settings().database_url,
            configure=_configure,
            min_size=1,
            max_size=5,
            open=True,
        )
    return _pool


if __name__ == "__main__":
    with psycopg.connect(get_settings().database_url) as conn:
        init_db(conn)
    print("Schema ready in", get_settings().database_url.rsplit("/", 1)[-1])