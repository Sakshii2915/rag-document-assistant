import pytest
from backend.app.services.embedding_service import EmbeddingService


def test_embedding_dimension():
    embedder = EmbeddingService()
    vec = embedder.get_embedding("Vector embeddings represent semantic concepts.")
    assert isinstance(vec, list)
    assert len(vec) == 384
    # Check values are floats
    assert all(isinstance(x, (float, int)) for x in vec)


def test_batch_embeddings():
    embedder = EmbeddingService()
    texts = [
        "First document text about deep learning.",
        "Second document text discussing vector search algorithms.",
        "Third document text explaining natural language processing."
    ]
    batch_vecs = embedder.get_embeddings_batch(texts)
    assert len(batch_vecs) == 3
    for v in batch_vecs:
        assert len(v) == 384


def test_empty_text_embedding():
    embedder = EmbeddingService()
    vec = embedder.get_embedding("")
    assert len(vec) == 384
    assert all(x == 0.0 for x in vec)
