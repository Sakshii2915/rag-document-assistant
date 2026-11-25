from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from backend.app.services.embedding_service import EmbeddingService
from backend.app.services.vector_service import VectorService
from backend.app.schemas.chat import Citation
from backend.app.core.config import settings
from backend.app.core.logging import logger


class RetrievalService:
    def __init__(self, db: Session, embedding_service: Optional[EmbeddingService] = None):
        self.db = db
        self.embedding_service = embedding_service or EmbeddingService()
        self.vector_service = VectorService(db)

    def retrieve(
        self,
        query: str,
        top_k: int = None,
        similarity_threshold: float = None,
        document_ids: Optional[List[str]] = None
    ) -> Tuple[List[Dict[str, Any]], List[Citation]]:
        """
        Retrieves top relevant chunks for a user query and returns both the raw chunks
        and formatted Citation objects.
        """
        if not query or not query.strip():
            return [], []

        query_clean = query.strip()
        # 1. Embed user query
        query_vector = self.embedding_service.get_embedding(query_clean)

        # 2. Vector search in database
        retrieved_chunks = self.vector_service.search_similar_chunks(
            query_vector=query_vector,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
            document_ids=document_ids
        )

        # 3. Format citations
        citations: List[Citation] = []
        for ch in retrieved_chunks:
            # Create a clean excerpt (up to 200 chars)
            raw_text = ch["chunk_text"].strip()
            excerpt = raw_text[:220] + "..." if len(raw_text) > 220 else raw_text

            citations.append(Citation(
                document_id=ch["document_id"],
                document_name=ch["document_name"],
                page_number=ch["page_number"],
                chunk_index=ch["chunk_index"],
                excerpt=excerpt,
                similarity_score=ch["similarity_score"]
            ))

        logger.info(f"Retrieved {len(retrieved_chunks)} relevant chunks for query: '{query_clean[:50]}...'")
        return retrieved_chunks, citations

    @staticmethod
    def construct_context(retrieved_chunks: List[Dict[str, Any]]) -> str:
        """
        Formats retrieved chunks into a structured context string for LLM injection.
        Includes document name, page number, and chunk index.
        """
        if not retrieved_chunks:
            return "No relevant context found in uploaded documents."

        context_blocks = []
        for idx, ch in enumerate(retrieved_chunks, 1):
            block = (
                f"[Source {idx}] (Document: '{ch['document_name']}', Page: {ch['page_number']}, Chunk: {ch['chunk_index']}):\n"
                f"{ch['chunk_text']}"
            )
            context_blocks.append(block)

        return "\n\n---\n\n".join(context_blocks)
