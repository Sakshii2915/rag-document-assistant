import pytest
from backend.app.services.chunking_service import ChunkingService


def test_chunking_service_initialization_validation():
    with pytest.raises(ValueError):
        ChunkingService(chunk_size=100, chunk_overlap=100)
    with pytest.raises(ValueError):
        ChunkingService(chunk_size=100, chunk_overlap=150)


def test_chunk_short_text():
    chunker = ChunkingService(chunk_size=500, chunk_overlap=50)
    text = "This is a brief introductory paragraph."
    chunks = chunker.chunk_text(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_chunk_text_with_overlap():
    chunker = ChunkingService(chunk_size=100, chunk_overlap=25)
    text = (
        "First sentence discussing machine learning algorithms. "
        "Second sentence covering deep neural networks and transformer architectures. "
        "Third sentence describing deployment procedures."
    )
    chunks = chunker.chunk_text(text)
    assert len(chunks) > 1
    for c in chunks:
        assert len(c) <= 150  # Allows for word-boundary padding


def test_chunk_document_pages_preserves_page_numbers():
    chunker = ChunkingService(chunk_size=150, chunk_overlap=30)
    pages = [
        {"page_number": 1, "text": "Page one provides introduction to computer vision systems and medical scanners."},
        {"page_number": 2, "text": "Page two details FDA compliance criteria and patient privacy protections."}
    ]
    chunks = chunker.chunk_document_pages(pages)
    assert len(chunks) >= 2
    # Check page numbers
    page_numbers = [c["page_number"] for c in chunks]
    assert 1 in page_numbers
    assert 2 in page_numbers
    # Check index continuity
    for idx, c in enumerate(chunks):
        assert c["chunk_index"] == idx
        assert "chunk_metadata" in c
        assert c["chunk_metadata"]["page_number"] == c["page_number"]


def test_chunk_empty_document():
    chunker = ChunkingService()
    chunks = chunker.chunk_document_pages([{"page_number": 1, "text": "   "}])
    assert len(chunks) == 0
