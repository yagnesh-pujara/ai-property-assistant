import json
import re
from pathlib import Path

DATA = Path("data")
LISTING_KEYS = {
    "id", "title", "locality", "price_inr", "bhk", "area_sqft", "floor",
    "parking", "furnishing", "amenities", "possession", "description",
}


def load_listings() -> list[dict]:
    return json.loads((DATA / "listings.json").read_text(encoding="utf-8"))


def test_listings_count_and_ids():
    ids = [listing["id"] for listing in load_listings()]
    assert len(ids) == 40
    assert len(set(ids)) == 40  # no duplicate ids
    assert all(re.fullmatch(r"PL-\d{3}", i) for i in ids)


def test_listings_required_fields():
    for listing in load_listings():
        assert set(listing) == LISTING_KEYS, listing["id"]
        assert isinstance(listing["price_inr"], int) and listing["price_inr"] > 0
        assert 1 <= listing["bhk"] <= 5


def test_localities_between_6_and_8():
    localities = {listing["locality"] for listing in load_listings()}
    assert 6 <= len(localities) <= 8


def test_some_parking_missing():
    missing = [x for x in load_listings() if x["parking"] is None]
    assert len(missing) >= 3


def test_docs_present():
    docs = DATA / "docs"
    assert len(list(docs.glob("*.md"))) == 4
    assert len(list(docs.glob("*.pdf"))) == 2