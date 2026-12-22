import numpy as np
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.models.document import Document, DocumentChunk, DocumentEmbedding
from backend.app.core.config import settings
from backend.app.core.logging import logger


class VectorService:
    def __init__(self, db: Session):
        self.db = db
        # Check dialect
        self.is_postgres = (self.db.bind.dialect.name == "postgresql")

    def search_similar_chunks(
        self,
        query_vector: List[float],
        top_k: int = None,
        similarity_threshold: float = None,
        document_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Executes semantic vector similarity search against stored document embeddings.
        
        Args:
            query_vector: 384-dimensional embedding of the query.
            top_k: Maximum number of chunks to return.
            similarity_threshold: Minimum cosine similarity score (0.0 to 1.0).
            document_ids: Optional list of document IDs to restrict search to.
        
        Returns:
            List of dicts: [
                {
                    "chunk_id": str,
                    "document_id": str,
                    "document_name": str,
                    "page_number": int,
                    "chunk_index": int,
                    "chunk_text": str,
                    "similarity_score": float,
                    "metadata": dict
                },
                ...
            ]
        """
        k = top_k or settings.TOP_K
        threshold = similarity_threshold if similarity_threshold is not None else settings.SIMILARITY_THRESHOLD

        if self.is_postgres:
            return self._search_postgres(query_vector, k, threshold, document_ids)
        else:
            return self._search_sqlite(query_vector, k, threshold, document_ids)

    def _search_postgres(
        self,
        query_vector: List[float],
        top_k: int,
        threshold: float,
        document_ids: Optional[List[str]]
    ) -> List[Dict[str, Any]]:
        """Vector search using PostgreSQL pgvector cosine distance `<=>`."""
        try:
            # pgvector distance: cosine_distance = 1 - cosine_similarity
            # Max distance = 1 - threshold
            max_distance = max(0.0, 1.0 - threshold)
            
            # Format vector for pgvector: '[0.1, 0.2, ...]'
            vector_str = "[" + ",".join(str(float(x)) for x in query_vector) + "]"

            doc_filter = ""
            params = {
                "query_vector": vector_str,
                "max_distance": max_distance,
                "top_k": top_k
            }

            if document_ids:
                doc_filter = "AND c.document_id = ANY(:doc_ids)"
                params["doc_ids"] = document_ids

            sql_query = text(f"""
                SELECT 
                    c.id AS chunk_id,
                    c.document_id,
                    d.filename AS document_name,
                    c.page_number,
                    c.chunk_index,
                    c.chunk_text,
                    c.chunk_metadata,
                    1 - (e.embedding <=> CAST(:query_vector AS vector)) AS similarity_score
                FROM document_embeddings e
                JOIN document_chunks c ON e.chunk_id = c.id
                JOIN documents d ON c.document_id = d.id
                WHERE (e.embedding <=> CAST(:query_vector AS vector)) <= :max_distance
                {doc_filter}
                ORDER BY e.embedding <=> CAST(:query_vector AS vector) ASC
                LIMIT :top_k
            """)

            rows = self.db.execute(sql_query, params).fetchall()
            results = []
            for r in rows:
                results.append({
                    "chunk_id": str(r.chunk_id),
                    "document_id": str(r.document_id),
                    "document_name": r.document_name,
                    "page_number": int(r.page_number),
                    "chunk_index": int(r.chunk_index),
                    "chunk_text": r.chunk_text,
                    "similarity_score": round(float(r.similarity_score), 4),
                    "metadata": r.chunk_metadata or {}
                })
            return results

        except Exception as e:
            self.db.rollback()
            from backend.app.core.config import settings
            if settings.is_production and not settings.USE_SQLITE_FALLBACK:
                logger.error(f"PostgreSQL pgvector search error: {e}")
                raise
            logger.error(f"PostgreSQL pgvector search error: {e}. Falling back to Python cosine search.")
            return self._search_sqlite(query_vector, top_k, threshold, document_ids)

    def _search_sqlite(
        self,
        query_vector: List[float],
        top_k: int,
        threshold: float,
        document_ids: Optional[List[str]]
    ) -> List[Dict[str, Any]]:
        """Cosine similarity search computed via NumPy for SQLite or fallback mode."""
        query = (
            self.db.query(DocumentChunk, DocumentEmbedding, Document)
            .join(DocumentEmbedding, DocumentChunk.id == DocumentEmbedding.chunk_id)
            .join(Document, DocumentChunk.document_id == Document.id)
        )

        if document_ids:
            query = query.filter(DocumentChunk.document_id.in_(document_ids))

        rows = query.all()
        if not rows:
            return []

        q_vec = np.array(query_vector, dtype=np.float32)
        q_norm = np.linalg.norm(q_vec)
        if q_norm == 0:
            return []

        scored_chunks = []
        for chunk, embedding_obj, doc in rows:
            raw_emb = embedding_obj.embedding
            if isinstance(raw_emb, list):
                e_vec = np.array(raw_emb, dtype=np.float32)
            elif hasattr(raw_emb, "tolist"):
                e_vec = np.array(raw_emb.tolist(), dtype=np.float32)
            else:
                continue

            e_norm = np.linalg.norm(e_vec)
            if e_norm == 0:
                continue

            # Cosine similarity: (A . B) / (||A|| * ||B||)
            sim = float(np.dot(q_vec, e_vec) / (q_norm * e_norm))

            if sim >= threshold:
                scored_chunks.append({
                    "chunk_id": str(chunk.id),
                    "document_id": str(doc.id),
                    "document_name": doc.filename,
                    "page_number": int(chunk.page_number),
                    "chunk_index": int(chunk.chunk_index),
                    "chunk_text": chunk.chunk_text,
                    "similarity_score": round(sim, 4),
                    "metadata": chunk.chunk_metadata or {}
                })

        # Sort descending by similarity
        scored_chunks.sort(key=lambda x: x["similarity_score"], reverse=True)
        return scored_chunks[:top_k]
