"""Try semantic search from the terminal.

Run with:  python -m app.query_cli "flat with gym near a mall"
"""
import sys

import psycopg

from app.config import get_settings
from app.embeddings import embed_query

SQL = """
SELECT source_type, source_id, heading, left(text, 80) AS preview,
       embedding <=> %s::vector AS distance
FROM chunks
ORDER BY distance
LIMIT 5
"""


def main(question: str) -> None:
    with psycopg.connect(get_settings().database_url) as conn:
        rows = conn.execute(SQL, (embed_query(question),)).fetchall()
    print(f"Question: {question}\n")
    for source_type, source_id, heading, preview, distance in rows:
        print(f"{distance:.3f}  [{source_type}] {source_id} | {heading}")
        print(f"       {preview}...\n")


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "flat with gym near a mall")