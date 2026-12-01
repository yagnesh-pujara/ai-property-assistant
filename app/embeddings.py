"""Turn text into 384-number vectors with a small local model (free, no API key)."""
from functools import lru_cache

from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
DIMENSIONS = 384


@lru_cache(maxsize=1)
def get_model() -> TextEmbedding:
    # Loaded on first use, then reused. The first call downloads the model (~70 MB).
    return TextEmbedding(MODEL_NAME)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed passages (chunks we store)."""
    if not texts:
        return []
    return [vector.tolist() for vector in get_model().embed(texts)]


def embed_query(text: str) -> list[float]:
    """Embed a user's question. bge adds a 'search for passages' instruction for queries."""
    return next(iter(get_model().query_embed(text))).tolist()