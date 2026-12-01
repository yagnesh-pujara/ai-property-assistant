import pytest

from app.search import build_listing_filters, search_documents, search_listings

PARKING_UNKNOWN = {"PL-005", "PL-018", "PL-030"}


# ---------- unit tests: no database needed ----------

def test_filters_empty_is_true():
    assert build_listing_filters() == ("TRUE", [])


def test_filters_price_and_bhk():
    where, params = build_listing_filters(max_price=8_000_000, bhk=2)
    assert "price_inr <= %s" in where
    assert "bhk = %s" in where
    assert params == [8_000_000, 2]


def test_filters_parking_true_needs_no_param():
    where, params = build_listing_filters(parking=True)
    assert where == "l.parking IS TRUE"
    assert params == []


# ---------- integration tests: real database ----------

@pytest.mark.integration
def test_max_price_respected(ingested_conn):
    hits = search_listings(ingested_conn, max_price=8_000_000)
    assert 0 < len(hits) <= 5
    assert all(hit.price_inr <= 8_000_000 for hit in hits)


@pytest.mark.integration
def test_no_2bhk_in_baner_under_80_lakh(ingested_conn):
    # The exact question pure semantic search got wrong.
    hits = search_listings(ingested_conn, locality="Baner", bhk=2, max_price=8_000_000)
    assert hits == []


@pytest.mark.integration
def test_locality_case_insensitive(ingested_conn):
    lower = search_listings(ingested_conn, locality="baner", bhk=2)
    proper = search_listings(ingested_conn, locality="Baner", bhk=2)
    assert [h.id for h in lower] == [h.id for h in proper]
    assert len(lower) > 0


@pytest.mark.integration
def test_parking_true_excludes_unknown(ingested_conn):
    hits = search_listings(ingested_conn, parking=True, limit=50)
    assert all(hit.parking is True for hit in hits)
    assert not PARKING_UNKNOWN & {hit.id for hit in hits}


@pytest.mark.integration
def test_query_ranks_within_filters(ingested_conn):
    hits = search_listings(ingested_conn, locality="Wakad", query="pet friendly society")
    assert all(hit.locality == "Wakad" for hit in hits)
    distances = [hit.distance for hit in hits]
    assert distances == sorted(distances)  # closest meaning first


@pytest.mark.integration
def test_documents_find_token_policy(ingested_conn):
    hits = search_documents(ingested_conn, "is the token amount refundable")
    assert hits[0].source_file == "brokerage-token-policy.md"
    assert len(hits) <= 4