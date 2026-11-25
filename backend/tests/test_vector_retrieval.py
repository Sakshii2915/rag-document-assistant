import uuid
import pytest
from backend.app.models.document import Document, DocumentChunk, DocumentEmbedding
from backend.app.services.vector_service import VectorService
from backend.app.services.embedding_service import EmbeddingService


def test_vector_similarity_search_and_ranking(db_session):
    embedder = EmbeddingService()
    vector_svc = VectorService(db_session)

    # 1. Create Document
    doc = Document(
        id=str(uuid.uuid4()),
        filename="ai_report.pdf",
        file_path="/tmp/ai_report.pdf",
        file_size=1024,
        processing_status="completed",
        total_chunks=2,
        total_pages=2
    )
    db_session.add(doc)
    db_session.commit()

    # 2. Add two distinct chunks
    text_a = "Machine learning algorithms are extensively applied to clinical diagnostic imaging and MRI scanning."
    text_b = "Ancient Roman architecture featured concrete domes, aqueducts, and the Colosseum."

    chunk_a = DocumentChunk(
        id=str(uuid.uuid4()),
        document_id=doc.id,
        chunk_text=text_a,
        page_number=1,
        chunk_index=0,
        chunk_metadata={"topic": "medicine"}
    )
    chunk_b = DocumentChunk(
        id=str(uuid.uuid4()),
        document_id=doc.id,
        chunk_text=text_b,
        page_number=2,
        chunk_index=1,
        chunk_metadata={"topic": "history"}
    )
    db_session.add_all([chunk_a, chunk_b])
    db_session.commit()

    # 3. Add embeddings
    emb_a = embedder.get_embedding(text_a)
    emb_b = embedder.get_embedding(text_b)

    db_session.add(DocumentEmbedding(id=str(uuid.uuid4()), chunk_id=chunk_a.id, embedding=emb_a))
    db_session.add(DocumentEmbedding(id=str(uuid.uuid4()), chunk_id=chunk_b.id, embedding=emb_b))
    db_session.commit()

    # 4. Search query related to medical imaging
    query = "How is machine learning used in hospital diagnostics and medical scans?"
    q_vec = embedder.get_embedding(query)

    results = vector_svc.search_similar_chunks(q_vec, top_k=2, similarity_threshold=0.0)

    assert len(results) == 2
    # The clinical AI chunk must rank higher than Roman architecture
    assert results[0]["chunk_id"] == chunk_a.id
    assert results[0]["page_number"] == 1
    assert results[0]["similarity_score"] > results[1]["similarity_score"]


def test_vector_filtering_by_document_id(db_session):
    embedder = EmbeddingService()
    vector_svc = VectorService(db_session)

    doc1 = Document(id=str(uuid.uuid4()), filename="doc1.pdf", file_path="/p1", file_size=100)
    doc2 = Document(id=str(uuid.uuid4()), filename="doc2.pdf", file_path="/p2", file_size=100)
    db_session.add_all([doc1, doc2])
    db_session.commit()

    chunk1 = DocumentChunk(id=str(uuid.uuid4()), document_id=doc1.id, chunk_text="Target text in doc 1", page_number=1, chunk_index=0)
    chunk2 = DocumentChunk(id=str(uuid.uuid4()), document_id=doc2.id, chunk_text="Target text in doc 2", page_number=1, chunk_index=0)
    db_session.add_all([chunk1, chunk2])
    db_session.commit()

    emb1 = embedder.get_embedding("Target text in doc 1")
    emb2 = embedder.get_embedding("Target text in doc 2")
    db_session.add(DocumentEmbedding(id=str(uuid.uuid4()), chunk_id=chunk1.id, embedding=emb1))
    db_session.add(DocumentEmbedding(id=str(uuid.uuid4()), chunk_id=chunk2.id, embedding=emb2))
    db_session.commit()

    q_vec = embedder.get_embedding("Target text")
    # Filter only to doc1
    results = vector_svc.search_similar_chunks(q_vec, top_k=5, document_ids=[doc1.id])
    assert len(results) == 1
    assert results[0]["document_id"] == doc1.id
