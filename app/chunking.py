"""Split documents and listings into chunks ready for embedding."""
import hashlib
import re
from dataclasses import dataclass

TOKENS_PER_WORD = 1.3  # rough average for English text
HEADING_RE = re.compile(r"^(#{1,2})\s+(.+?)\s*$")


@dataclass(frozen=True)
class Chunk:
    source_type: str  # "doc" or "listing"
    source_id: str  # file name for docs, listing id for listings
    heading: str  # e.g. "Viewing Policy > Rescheduling"
    text: str
    content_hash: str


def make_hash(source_id: str, heading: str, text: str) -> str:
    return hashlib.sha256(f"{source_id}|{heading}|{text}".encode("utf-8")).hexdigest()


def _split_sections(text: str) -> list[tuple[str, str]]:
    """Return (heading_path, body) pairs, splitting on # and ## headings."""
    sections: list[tuple[str, str]] = []
    h1 = ""
    h2 = ""
    body: list[str] = []

    def flush() -> None:
        content = "\n".join(body).strip()
        if content:
            path = f"{h1} > {h2}" if h1 and h2 else (h1 or h2)
            sections.append((path, content))
        body.clear()

    for line in text.splitlines():
        match = HEADING_RE.match(line)
        if match:
            flush()
            level, title = len(match.group(1)), match.group(2)
            if level == 1:
                h1, h2 = title, ""
            else:
                h2 = title
        else:
            body.append(line)
    flush()
    return sections


def _windows(words: list[str], max_words: int, overlap_words: int) -> list[list[str]]:
    """Cut a long list of words into overlapping windows."""
    step = max_words - overlap_words
    pieces = []
    for start in range(0, len(words), step):
        pieces.append(words[start : start + max_words])
        if start + max_words >= len(words):
            break
    return pieces


def chunk_document(
    text: str, source_file: str, max_tokens: int = 400, overlap_tokens: int = 50
) -> list[Chunk]:
    max_words = int(max_tokens / TOKENS_PER_WORD)
    overlap_words = int(overlap_tokens / TOKENS_PER_WORD)
    chunks = []
    for heading, body in _split_sections(text):
        for piece in _windows(body.split(), max_words, overlap_words):
            piece_text = " ".join(piece)
            content_hash = make_hash(source_file, heading, piece_text)
            chunks.append(Chunk("doc", source_file, heading, piece_text, content_hash))
    return chunks


def format_inr(amount: int) -> str:
    """7_800_000 -> '78 lakh', 12_800_000 -> '1.28 crore'."""
    if amount >= 10_000_000:
        return f"{amount / 10_000_000:g} crore"
    return f"{amount / 100_000:g} lakh"


def listing_card(listing: dict) -> Chunk:
    """One searchable text 'card' per listing."""
    parking = {True: "yes", False: "no"}.get(listing["parking"], "unknown")
    text = (
        f"{listing['title']}. Locality: {listing['locality']}. "
        f"{listing['bhk']} BHK, {listing['area_sqft']} sq ft, "
        f"price {format_inr(listing['price_inr'])}. "
        f"Parking: {parking}. Furnishing: {listing['furnishing']}. "
        f"Amenities: {', '.join(listing['amenities'])}. {listing['description']}"
    )
    content_hash = make_hash(listing["id"], listing["title"], text)
    return Chunk("listing", listing["id"], listing["title"], text, content_hash)