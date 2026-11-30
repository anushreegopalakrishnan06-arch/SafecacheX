import pytest
from app.services.query.embedding import embedding_service


def test_embedding_dimension():
    text = "Semantic caching reduces latency and LLM costs."
    vec = embedding_service.get_embedding(text)
    assert len(vec) == 384
    # Check L2 normalization: sqrt(sum(x^2)) ~= 1.0
    norm = sum(x * x for x in vec) ** 0.5
    assert abs(norm - 1.0) < 1e-3


def test_cosine_similarity_identical_and_different():
    text1 = "How do I configure Redis cache eviction?"
    text2 = "How do I configure Redis cache eviction?"
    text3 = "What is the recipe for chocolate chip cookies?"

    vec1 = embedding_service.get_embedding(text1)
    vec2 = embedding_service.get_embedding(text2)
    vec3 = embedding_service.get_embedding(text3)

    sim_identical = embedding_service.cosine_similarity(vec1, vec2)
    sim_different = embedding_service.cosine_similarity(vec1, vec3)

    assert sim_identical >= 0.99
    assert sim_different < sim_identical
    assert -1.0 <= sim_different <= 1.0
