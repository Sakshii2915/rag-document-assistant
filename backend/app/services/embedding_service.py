import hashlib
import threading
import numpy as np
from typing import List
from backend.app.core.config import settings
from backend.app.core.logging import logger

_model_instance = None
_model_lock = threading.Lock()


class EmbeddingService:
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.dimension = settings.EMBEDDING_DIMENSION

    def _allow_fallback(self) -> bool:
        return settings.ALLOW_FALLBACK_EMBEDDINGS and not settings.is_production

    def _get_model(self):
        global _model_instance
        if _model_instance is None:
            with _model_lock:
                if _model_instance is None:
                    try:
                        from sentence_transformers import SentenceTransformer
                        logger.info(f"Loading SentenceTransformer model: {self.model_name}...")
                        try:
                            _model_instance = SentenceTransformer(self.model_name, local_files_only=True)
                        except Exception:
                            _model_instance = SentenceTransformer(self.model_name)
                        logger.info(f"Model {self.model_name} loaded successfully.")
                    except Exception as e:
                        if not self._allow_fallback():
                            logger.error(f"Fatal: failed to load embedding model '{self.model_name}': {e}")
                            raise RuntimeError(f"Embedding model unavailable: {self.model_name}") from e
                        logger.warning(f"Failed to load SentenceTransformer ({e}). Using deterministic fallback embedder (non-prod only).")
                        _model_instance = "FALLBACK"
        return _model_instance

    def _fallback_embedding(self, text: str) -> List[float]:
        """Deterministic unit vector for offline dev/test ONLY (disabled in production)."""
        seed = int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.RandomState(seed)
        vec = rng.randn(self.dimension).astype(np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def get_embedding(self, text: str) -> List[float]:
        if not text:
            return [0.0] * self.dimension

        model = self._get_model()
        if model == "FALLBACK":
            return self._fallback_embedding(text)

        try:
            vector = model.encode(text, normalize_embeddings=True)
            return vector.tolist() if hasattr(vector, "tolist") else list(vector)
        except Exception as e:
            if not self._allow_fallback():
                raise RuntimeError("Embedding inference failed.") from e
            logger.error(f"Error generating embedding: {e}. Using fallback (non-prod only).")
            return self._fallback_embedding(text)

    def get_embeddings_batch(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        if not texts:
            return []

        model = self._get_model()
        if model == "FALLBACK":
            return [self._fallback_embedding(t) for t in texts]

        try:
            embeddings = model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=False,
                normalize_embeddings=True,
            )
            return [vec.tolist() if hasattr(vec, "tolist") else list(vec) for vec in embeddings]
        except Exception as e:
            if not self._allow_fallback():
                raise RuntimeError("Batch embedding inference failed.") from e
            logger.error(f"Error in batch embedding generation: {e}. Using fallback (non-prod only).")
            return [self._fallback_embedding(t) for t in texts]
