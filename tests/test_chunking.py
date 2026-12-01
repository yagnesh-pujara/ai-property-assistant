from itertools import pairwise

from app.chunking import chunk_document, format_inr, listing_card

SHORT_DOC = """# Viewing Policy

## Booking a visit

Site visits are free.

## Rescheduling

Tell us 3 hours before.
"""

SAMPLE_LISTING = {
    "id": "PL-999",
    "title": "2 BHK Apartment in Baner",
    "locality": "Baner",
    "price_inr": 7_800_000,
    "bhk": 2,
    "area_sqft": 1000,
    "floor": 5,
    "parking": None,
    "furnishing": "semi-furnished",
    "amenities": ["gym", "lift"],
    "possession": "ready to move",
    "description": "Near Balewadi High Street.",
}


def test_short_doc_one_chunk_per_section():
    chunks = chunk_document(SHORT_DOC, "viewing-policy.md")
    assert [c.heading for c in chunks] == [
        "Viewing Policy > Booking a visit",
        "Viewing Policy > Rescheduling",
    ]
    assert chunks[0].text == "Site visits are free."
    assert all(c.source_type == "doc" and c.source_id == "viewing-policy.md" for c in chunks)


def test_long_section_splits_with_overlap():
    words = [f"w{i}" for i in range(1000)]
    chunks = chunk_document("# Long\n\n" + " ".join(words), "long.md")
    assert len(chunks) >= 3
    for first, second in pairwise(chunks):
        assert first.text.split()[-38:] == second.text.split()[:38]
    # nothing lost: the last word is in the last chunk
    assert chunks[-1].text.split()[-1] == "w999"


def test_text_without_headings_still_chunks():
    # This is what PDF text looks like: no # markers.
    chunks = chunk_document("Just plain text from a PDF.", "rera-basics.pdf")
    assert len(chunks) == 1
    assert chunks[0].heading == ""


def test_hash_is_stable():
    first = [c.content_hash for c in chunk_document(SHORT_DOC, "a.md")]
    second = [c.content_hash for c in chunk_document(SHORT_DOC, "a.md")]
    assert first == second
    assert len(set(first)) == len(first)  # different chunks, different hashes


def test_empty_text_returns_empty_list():
    assert chunk_document("", "empty.md") == []


def test_format_inr():
    assert format_inr(7_800_000) == "78 lakh"
    assert format_inr(12_800_000) == "1.28 crore"


def test_listing_card_contains_key_facts():
    card = listing_card(SAMPLE_LISTING)
    assert card.source_type == "listing"
    assert card.source_id == "PL-999"
    assert "Baner" in card.text
    assert "2 BHK" in card.text
    assert "78 lakh" in card.text
    assert "Parking: unknown" in card.text