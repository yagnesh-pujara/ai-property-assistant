"""Hybrid search: SQL filters for hard facts, vector similarity for meaning."""
from dataclasses import dataclass

import psycopg

from app.embeddings import embed_query


@dataclass
class ListingHit:
    id: str
    title: str
    locality: str
    price_inr: int
    bhk: int
    parking: bool | None
    snippet: str
    distance: float | None  # None when there was no free-text query


@dataclass
class DocHit:
    source_file: str
    heading: str
    text: str
    distance: float


def build_listing_filters(
    locality: str | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    bhk: int | None = None,
    parking: bool | None = None,
) -> tuple[str, list]:
    """Build a SQL WHERE fragment and its parameters. Values never go into the SQL text."""
    conditions: list[str] = []
    params: list = []
    if locality:
        conditions.append("l.locality ILIKE %s")
        params.append(locality.strip())
    if min_price is not None:
        conditions.append("l.price_inr >= %s")
        params.append(min_price)
    if max_price is not None:
        conditions.append("l.price_inr <= %s")
        params.append(max_price)
    if bhk is not None:
        conditions.append("l.bhk = %s")
        params.append(bhk)
    if parking is True:
        conditions.append("l.parking IS TRUE")  # unknown (NULL) does not count as yes
    elif parking is False:
        conditions.append("l.parking IS FALSE")
    return (" AND ".join(conditions) or "TRUE"), params


def search_listings(
    conn: psycopg.Connection,
    *,
    locality: str | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    bhk: int | None = None,
    parking: bool | None = None,
    query: str | None = None,
    limit: int = 5,
) -> list[ListingHit]:
    where, params = build_listing_filters(locality, min_price, max_price, bhk, parking)
    if query:
        # Rank the filtered listings by meaning.
        distance_sql = "c.embedding <=> %s::vector"
        order_sql = "distance"
        all_params = [embed_query(query), *params, limit]
    else:
        # No free text: just return the cheapest matches.
        distance_sql = "NULL::float"
        order_sql = "l.price_inr"
        all_params = [*params, limit]
    sql = (
        f"SELECT l.id, l.title, l.locality, l.price_inr, l.bhk, l.parking, c.text, "
        f"{distance_sql} AS distance "
        f"FROM listings l "
        f"JOIN chunks c ON c.source_type = 'listing' AND c.source_id = l.id "
        f"WHERE {where} "
        f"ORDER BY {order_sql} LIMIT %s"
    )
    rows = conn.execute(sql, all_params).fetchall()
    return [ListingHit(*row) for row in rows]


def search_documents(conn: psycopg.Connection, query: str, limit: int = 4) -> list[DocHit]:
    rows = conn.execute(
        "SELECT source_id, heading, text, embedding <=> %s::vector AS distance "
        "FROM chunks WHERE source_type = 'doc' "
        "ORDER BY distance LIMIT %s",
        (embed_query(query), limit),
    ).fetchall()
    return [DocHit(*row) for row in rows]