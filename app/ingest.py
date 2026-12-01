"""Load listings and documents into Postgres: rows, chunks and embeddings.

Run with:  python -m app.ingest
"""
import json
from dataclasses import dataclass
from pathlib import Path

import psycopg
from pypdf import PdfReader

from app.chunking import Chunk, chunk_document, listing_card
from app.config import get_settings
from app.db import init_db
from app.embeddings import embed_texts

LISTING_COLUMNS = [
    "id", "title", "locality", "price_inr", "bhk", "area_sqft", "floor",
    "parking", "furnishing", "amenities", "possession", "description",
]
DOC_SUFFIXES = {".md", ".pdf"}


@dataclass
class IngestReport:
    listings_upserted: int
    chunks_added: int
    chunks_skipped: int
    chunks_removed: int


def read_document(path: Path) -> str:
    if path.suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return path.read_text(encoding="utf-8")


def upsert_listings(conn: psycopg.Connection, listings: list[dict]) -> int:
    columns = ", ".join(LISTING_COLUMNS)
    placeholders = ", ".join(["%s"] * len(LISTING_COLUMNS))
    updates = ", ".join(f"{col} = EXCLUDED.{col}" for col in LISTING_COLUMNS[1:])
    sql = (
        f"INSERT INTO listings ({columns}) VALUES ({placeholders}) "
        f"ON CONFLICT (id) DO UPDATE SET {updates}"
    )
    rows = [[listing[col] for col in LISTING_COLUMNS] for listing in listings]
    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    return len(rows)


def collect_chunks(listings: list[dict], docs_dir: Path) -> list[Chunk]:
    chunks = [listing_card(listing) for listing in listings]
    for path in sorted(docs_dir.iterdir()):
        if path.suffix in DOC_SUFFIXES:
            chunks.extend(chunk_document(read_document(path), path.name))
    return chunks


def embedding_input(chunk: Chunk) -> str:
    # Put the heading in front so "Rescheduling" helps a question about rescheduling match.
    if chunk.source_type == "doc" and chunk.heading:
        return f"{chunk.heading}\n{chunk.text}"
    return chunk.text


def remove_stale_chunks(conn: psycopg.Connection, current_hashes: list[str]) -> int:
    """Delete chunks whose text no longer exists in the source files."""
    cur = conn.execute("DELETE FROM chunks WHERE content_hash <> ALL(%s)", (current_hashes,))
    return cur.rowcount


def store_new_chunks(conn: psycopg.Connection, chunks: list[Chunk]) -> tuple[int, int]:
    """Embed and insert only chunks we haven't stored before. Returns (added, skipped)."""
    hashes = [chunk.content_hash for chunk in chunks]
    rows = conn.execute(
        "SELECT content_hash FROM chunks WHERE content_hash = ANY(%s)", (hashes,)
    ).fetchall()
    existing = {row[0] for row in rows}
    new_chunks = [chunk for chunk in chunks if chunk.content_hash not in existing]

    vectors = embed_texts([embedding_input(chunk) for chunk in new_chunks])
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO chunks (source_type, source_id, heading, text, embedding, content_hash) "
            "VALUES (%s, %s, %s, %s, %s::vector, %s) ON CONFLICT (content_hash) DO NOTHING",
            [
                (c.source_type, c.source_id, c.heading, c.text, vector, c.content_hash)
                for c, vector in zip(new_chunks, vectors)
            ],
        )
    return len(new_chunks), len(chunks) - len(new_chunks)


def ingest_all(conn: psycopg.Connection, data_dir: Path = Path("data")) -> IngestReport:
    listings = json.loads((data_dir / "listings.json").read_text(encoding="utf-8"))
    listings_upserted = upsert_listings(conn, listings)
    chunks = collect_chunks(listings, data_dir / "docs")
    removed = remove_stale_chunks(conn, [chunk.content_hash for chunk in chunks])
    added, skipped = store_new_chunks(conn, chunks)
    conn.commit()
    return IngestReport(listings_upserted, added, skipped, removed)


if __name__ == "__main__":
    with psycopg.connect(get_settings().database_url) as connection:
        init_db(connection)
        print(ingest_all(connection))