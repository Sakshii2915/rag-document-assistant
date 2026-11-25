import re
from typing import List, Dict, Any
from backend.app.core.config import settings
from backend.app.core.logging import logger


class ChunkingService:
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or settings.DEFAULT_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.DEFAULT_CHUNK_OVERLAP

        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be strictly less than chunk_size")

    @staticmethod
    def split_into_sentences(text: str) -> List[str]:
        """Splits text into sentences based on punctuation and line breaks."""
        if not text:
            return []
        # Split on paragraph breaks first, then punctuation
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        sentences = []
        for p in paragraphs:
            # Regex for sentence boundaries followed by space and capital letter or end of string
            parts = re.split(r"(?<=[.!?])\s+", p)
            for part in parts:
                clean_part = part.strip()
                if clean_part:
                    sentences.append(clean_part)
        return sentences

    def chunk_text(self, text: str, chunk_size: int = None, chunk_overlap: int = None) -> List[str]:
        """
        Splits a string into overlapping chunks respecting sentence or word boundaries where possible.
        """
        size = chunk_size or self.chunk_size
        overlap = chunk_overlap or self.chunk_overlap

        if not text or len(text.strip()) == 0:
            return []

        text = text.strip()
        if len(text) <= size:
            return [text]

        sentences = self.split_into_sentences(text)
        if not sentences:
            sentences = [text]

        chunks: List[str] = []
        current_chunk_parts: List[str] = []
        current_len = 0

        for sentence in sentences:
            sentence_len = len(sentence)

            # If a single sentence exceeds chunk size, split it by words
            if sentence_len > size:
                if current_chunk_parts:
                    chunks.append(" ".join(current_chunk_parts))
                    current_chunk_parts = []
                    current_len = 0

                words = sentence.split()
                sub_chunk: List[str] = []
                sub_len = 0
                for word in words:
                    if sub_len + len(word) + 1 > size and sub_chunk:
                        chunks.append(" ".join(sub_chunk))
                        # Keep trailing words for overlap
                        overlap_words: List[str] = []
                        acc_len = 0
                        for w in reversed(sub_chunk):
                            if acc_len + len(w) + 1 <= overlap:
                                overlap_words.insert(0, w)
                                acc_len += len(w) + 1
                            else:
                                break
                        sub_chunk = overlap_words
                        sub_len = sum(len(w) for w in sub_chunk) + max(0, len(sub_chunk) - 1)

                    sub_chunk.append(word)
                    sub_len += len(word) + (1 if sub_len > 0 else 0)

                if sub_chunk:
                    chunks.append(" ".join(sub_chunk))
                continue

            # Standard sentence accumulation
            if current_len + sentence_len + (1 if current_len > 0 else 0) <= size:
                current_chunk_parts.append(sentence)
                current_len += sentence_len + (1 if current_len > 0 else 0)
            else:
                if current_chunk_parts:
                    chunk_text = " ".join(current_chunk_parts)
                    chunks.append(chunk_text)

                    # Build overlap from the end of current_chunk_parts
                    overlap_parts: List[str] = []
                    acc = 0
                    for part in reversed(current_chunk_parts):
                        if acc + len(part) + 1 <= overlap:
                            overlap_parts.insert(0, part)
                            acc += len(part) + 1
                        else:
                            break
                    current_chunk_parts = overlap_parts
                    current_len = sum(len(p) for p in current_chunk_parts) + max(0, len(current_chunk_parts) - 1)

                current_chunk_parts.append(sentence)
                current_len += sentence_len + (1 if current_len > 0 else 0)

        if current_chunk_parts:
            chunks.append(" ".join(current_chunk_parts))

        return [c for c in chunks if c.strip()]

    def chunk_document_pages(
        self,
        pages: List[Dict[str, Any]],
        chunk_size: int = None,
        chunk_overlap: int = None
    ) -> List[Dict[str, Any]]:
        """
        Chunks extracted pages while strictly preserving page numbers and assigning unique chunk indices.
        
        Input:
            pages: [{"page_number": 1, "text": "..."}, ...]
        
        Returns:
            List of dicts: [
                {
                    "chunk_index": 0,
                    "page_number": 1,
                    "chunk_text": "...",
                    "char_count": 450,
                    "word_count": 72,
                    "metadata": {...}
                },
                ...
            ]
        """
        size = chunk_size or self.chunk_size
        overlap = chunk_overlap or self.chunk_overlap

        result_chunks: List[Dict[str, Any]] = []
        global_chunk_index = 0

        for page in pages:
            page_num = page["page_number"]
            page_text = page.get("text", "")

            if not page_text or not page_text.strip():
                continue

            page_chunks = self.chunk_text(page_text, chunk_size=size, chunk_overlap=overlap)

            for p_chunk in page_chunks:
                char_count = len(p_chunk)
                word_count = len(p_chunk.split())

                result_chunks.append({
                    "chunk_index": global_chunk_index,
                    "page_number": page_num,
                    "chunk_text": p_chunk,
                    "char_count": char_count,
                    "word_count": word_count,
                    "chunk_metadata": {
                        "page_number": page_num,
                        "chunk_index": global_chunk_index,
                        "char_count": char_count,
                        "word_count": word_count,
                    }
                })
                global_chunk_index += 1

        logger.info(f"Chunked document into {len(result_chunks)} chunks across {len(pages)} pages.")
        return result_chunks
