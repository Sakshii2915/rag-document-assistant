import pytest
from backend.app.services.retrieval_service import RetrievalService
from backend.app.services.llm_service import LLMService


def test_context_construction():
    mock_chunks = [
        {
            "chunk_id": "c1",
            "document_id": "d1",
            "document_name": "research_paper.pdf",
            "page_number": 3,
            "chunk_index": 5,
            "chunk_text": "Neural network optimization relies on stochastic gradient descent.",
            "similarity_score": 0.88,
            "metadata": {}
        },
        {
            "chunk_id": "c2",
            "document_id": "d1",
            "document_name": "research_paper.pdf",
            "page_number": 4,
            "chunk_index": 6,
            "chunk_text": "Learning rate schedules prevent divergence in transformer training.",
            "similarity_score": 0.82,
            "metadata": {}
        }
    ]

    context = RetrievalService.construct_context(mock_chunks)
    assert "[Source 1] (Document: 'research_paper.pdf', Page: 3, Chunk: 5):" in context
    assert "Neural network optimization relies on stochastic gradient descent." in context
    assert "[Source 2] (Document: 'research_paper.pdf', Page: 4, Chunk: 6):" in context
    assert "Learning rate schedules prevent divergence in transformer training." in context


def test_missing_context_llm_response():
    llm_service = LLMService()
    # When no chunks are retrieved (out of scope or empty db)
    answer, is_fallback = llm_service.generate_answer(
        question="What were the quarterly profits of Boeing in 1982?",
        context="No relevant context found in uploaded documents.",
        retrieved_chunks=[]
    )
    assert "cannot find sufficient information" in answer.lower()
    assert is_fallback is False


def test_grounded_mock_answer_generation():
    llm_service = LLMService()
    mock_chunks = [
        {
            "chunk_id": "c1",
            "document_id": "d1",
            "document_name": "annual_report.pdf",
            "page_number": 2,
            "chunk_index": 1,
            "chunk_text": "Total revenue grew by 24 percent driven by strong enterprise subscription demand.",
            "similarity_score": 0.91,
            "metadata": {}
        }
    ]
    context = RetrievalService.construct_context(mock_chunks)
    answer, is_fallback = llm_service.generate_answer(
        question="How much did revenue grow?",
        context=context,
        retrieved_chunks=mock_chunks
    )
    assert is_fallback is True  # In test environment without OpenAI key
    assert "annual_report.pdf" in answer
    assert "Page 2" in answer
    assert "24 percent" in answer
