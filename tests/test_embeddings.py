import math

from app.embeddings import embed_query, embed_texts


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def test_embedding_dimension():
    assert len(embed_query("hi")) == 384


def test_embed_texts_one_vector_per_text():
    vectors = embed_texts(["first text", "second text"])
    assert len(vectors) == 2
    assert all(len(v) == 384 for v in vectors)


def test_embed_texts_empty_list():
    assert embed_texts([]) == []


def test_similar_meaning_is_closer():
    question = embed_query("2BHK flat in Baner")
    similar = embed_texts(["two bedroom apartment in Baner"])[0]
    unrelated = embed_texts(["documents needed for a home loan"])[0]
    assert cosine(question, similar) > cosine(question, unrelated)