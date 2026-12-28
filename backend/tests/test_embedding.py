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


def test_fastembed_singleton_and_semantic_ranking():
    import numpy as np
    e1 = EmbeddingService()
    e2 = EmbeddingService()
    assert e1._get_model() is e2._get_model()

    q = np.array(e1.get_embedding("How does diabetic retinopathy screening work with AI?"), dtype=np.float32)
    relevant = np.array(e1.get_embedding("Deep learning models detect diabetic retinopathy from retinal fundus images."), dtype=np.float32)
    unrelated = np.array(e1.get_embedding("Quarterly corporate tax filing deadlines and accounting ledgers."), dtype=np.float32)

    assert float(np.dot(q, relevant)) > float(np.dot(q, unrelated)) + 0.15


def test_production_embedding_fails_loudly_without_fallback():
    from unittest.mock import patch
    from backend.app.core.config import Settings
    from backend.app.services import embedding_service

    prod_cfg = Settings(_env_file=None, ENVIRONMENT="production")
    embedding_service._model_instances.clear()
    try:
        with patch.object(embedding_service, "settings", prod_cfg), \
             patch.dict("sys.modules", {"fastembed": None}):
            svc = EmbeddingService(model_name="missing-prod-model")
            with pytest.raises(RuntimeError, match="Failed to load FastEmbed model"):
                svc.get_embedding("test")
    finally:
        embedding_service._model_instances.clear()
