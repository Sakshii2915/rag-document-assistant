import hashlib
import threading
import numpy as np
from typing import Dict, List
from backend.app.core.config import settings
from backend.app.core.logging import logger

_model_instances: Dict[str, object] = {}
_model_lock = threading.Lock()


_MODEL_ALIASES = {
    "all-MiniLM-L6-v2": "sentence-transformers/all-MiniLM-L6-v2",
}


class EmbeddingService:
    """Lightweight ONNX embedding service powered by FastEmbed (384-dim, zero PyTorch)."""

    def __init__(self, model_name: str = None):
        raw_name = (model_name or settings.EMBEDDING_MODEL).strip()
        self.model_name = _MODEL_ALIASES.get(raw_name, raw_name)
        self.dimension = settings.EMBEDDING_DIMENSION

    def _get_model(self):
        with _model_lock:
            cached = _model_instances.get(self.model_name)
            if cached is not None:
                return cached
            try:
                from fastembed import TextEmbedding
                logger.info(f"Loading FastEmbed ONNX model: {self.model_name}...")
                model = TextEmbedding(model_name=self.model_name)
                _model_instances[self.model_name] = model
                logger.info(f"FastEmbed model {self.model_name} loaded successfully.")
                return model
            except Exception as e:
                if settings.is_production:
                    raise RuntimeError(f"Failed to load FastEmbed model '{self.model_name}' in production: {e}") from e
                logger.error(f"Failed to load FastEmbed ({e}). Using deterministic fallback embedder (dev only).")
                _model_instances[self.model_name] = "FALLBACK"
                return "FALLBACK"

    def _fallback_embedding(self, text: str) -> List[float]:
        """
        Generates a deterministic 384-dimensional unit vector from text hash.
        Used only in isolated non-production environments if FastEmbed cannot be loaded.
        """
        seed = int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.RandomState(seed)
        vec = rng.randn(self.dimension).astype(np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def get_embedding(self, text: str) -> List[float]:
        """Generates a 384-dimensional embedding for a single string."""
        if not text:
            return [0.0] * self.dimension

        model = self._get_model()
        if model == "FALLBACK":
            return self._fallback_embedding(text)

        try:
            vec = next(model.embed([text]))
            result = vec.tolist() if hasattr(vec, "tolist") else list(vec)
            if len(result) != self.dimension:
                raise ValueError(f"Expected {self.dimension}-dim embedding, got {len(result)}")
            return result
        except Exception as e:
            if settings.is_production:
                raise RuntimeError(f"Embedding generation failed in production: {e}") from e
            logger.error(f"Error generating embedding: {e}. Using deterministic fallback.")
            return self._fallback_embedding(text)

    def get_embeddings_batch(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """Generates 384-dimensional embeddings for a list of strings in batches."""
        if not texts:
            return []

        model = self._get_model()
        if model == "FALLBACK":
            return [self._fallback_embedding(t) for t in texts]

        try:
            embeddings = list(model.embed(texts, batch_size=batch_size))
            return [vec.tolist() if hasattr(vec, "tolist") else list(vec) for vec in embeddings]
        except Exception as e:
            if settings.is_production:
                raise RuntimeError(f"Batch embedding generation failed in production: {e}") from e
            logger.error(f"Error in batch embedding generation: {e}. Using fallback.")
            return [self._fallback_embedding(t) for t in texts]
