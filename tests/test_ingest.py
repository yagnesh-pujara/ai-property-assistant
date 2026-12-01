import pytest

from app.ingest import ingest_all

pytestmark = pytest.mark.integration


def test_ingest_counts(db_conn):
    report = ingest_all(db_conn)
    assert report.listings_upserted == 40
    assert report.chunks_added > 40  # 40 listing cards + document chunks

    listing_rows = db_conn.execute("SELECT count(*) FROM listings").fetchone()[0]
    chunk_rows = db_conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    assert listing_rows == 40
    assert chunk_rows == report.chunks_added


def test_pdf_documents_are_ingested(db_conn):
    ingest_all(db_conn)
    pdf_chunks = db_conn.execute(
        "SELECT count(*) FROM chunks WHERE source_id = 'rera-basics.pdf'"
    ).fetchone()[0]
    assert pdf_chunks >= 1


def test_ingest_is_idempotent(db_conn):
    first = ingest_all(db_conn)
    second = ingest_all(db_conn)
    assert second.chunks_added == 0
    assert second.chunks_skipped == first.chunks_added
    assert second.chunks_removed == 0