import os
from typing import List, Dict, Any, Tuple
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.schemas.chat import Citation


class LLMService:
    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
        self.model = model or settings.OPENAI_MODEL
        self.client = None

        if self.api_key and self.api_key.strip() and not self.api_key.startswith("your-"):
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")

    def generate_answer(
        self,
        question: str,
        context: str,
        retrieved_chunks: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]] = None
    ) -> Tuple[str, bool]:
        """
        Generates an answer to the user's question using OpenAI LLM or Mock Fallback.
        
        Returns:
            Tuple[str, bool]: (generated_answer, is_fallback)
        """
        # If no context found at all
        if not retrieved_chunks:
            return (
                "I cannot find sufficient information in the provided document(s) to answer this question. "
                "Please ensure the relevant documents are uploaded or try rephrasing your question.",
                False
            )

        # Real OpenAI Call
        if self.client:
            try:
                return self._call_openai(question, context, conversation_history), False
            except Exception as e:
                logger.error(f"OpenAI API error: {e}")
                if not settings.MOCK_LLM_IF_NO_KEY:
                    raise RuntimeError(f"OpenAI generation failed: {str(e)}")
                # If mock allowed on failure, fallback
                return self._generate_mock_answer(question, retrieved_chunks, error_note=str(e)), True

        # When OpenAI API Key is not configured
        if not settings.MOCK_LLM_IF_NO_KEY:
            raise ValueError(
                "OPENAI_API_KEY is not configured. Please set your valid OpenAI API key in .env to use the LLM."
            )

        return self._generate_mock_answer(question, retrieved_chunks), True

    def _call_openai(
        self,
        question: str,
        context: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """Invokes OpenAI Chat Completion with strict grounding prompt."""
        system_prompt = (
            "You are a precise, highly reliable Document Assistant AI. "
            "Your task is to answer the user's question based strictly on the retrieved document excerpts provided below.\n\n"
            "STRICT RULES:\n"
            "1. Answer ONLY using the facts explicitly stated in the provided context. Do NOT assume, extrapolate, or bring outside knowledge.\n"
            "2. Whenever citing information, mention the document name and page number directly in the text (e.g. '[Doc: filename.pdf, Page: 3]').\n"
            "3. If the provided context does not contain enough evidence to answer the question accurately, reply exactly:\n"
            "   'I cannot find sufficient information in the provided documents to answer this question.'\n"
            "4. Do not pretend to know things not present in the excerpts.\n"
            "5. Keep responses concise, well-structured, professional, and clear."
        )

        messages = [{"role": "system", "content": system_prompt}]

        # Append recent conversation history if provided (up to 4 messages for context)
        if conversation_history:
            for msg in conversation_history[-4:]:
                messages.append({"role": msg["role"], "content": msg["content"]})

        user_content = f"CONTEXT FROM UPLOADED DOCUMENTS:\n{context}\n\nUSER QUESTION: {question}"
        messages.append({"role": "user", "content": user_content})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,
            max_tokens=800
        )
        return response.choices[0].message.content.strip()

    def _generate_mock_answer(
        self,
        question: str,
        retrieved_chunks: List[Dict[str, Any]],
        error_note: str = None
    ) -> str:
        """
        Generates an intelligent context-grounded response for testing/demo when an OpenAI key is not configured.
        """
        top_chunk = retrieved_chunks[0]
        doc_name = top_chunk["document_name"]
        page_num = top_chunk["page_number"]
        top_text = top_chunk["chunk_text"].strip()

        # Extract first 2-3 sentences of top chunk
        sentences = [s.strip() for s in top_text.split(".") if len(s.strip()) > 15]
        excerpt_summary = ". ".join(sentences[:3]) + "." if sentences else top_text[:250] + "..."

        banner = (
            "*(Note: Running in local demonstration mode. Configure `OPENAI_API_KEY` in `.env` for production GPT-4o completions.)*\n\n"
        )
        if error_note:
            banner = f"*(Note: OpenAI API error ({error_note}). Displaying grounded retrieved context.)*\n\n"

        answer = (
            f"{banner}"
            f"Based on **{doc_name}** (Page {page_num}), the retrieved document states:\n\n"
            f"> \"{excerpt_summary}\"\n\n"
            f"This addresses your query: *\"{question}\"* using semantic vector retrieval with confidence score **{top_chunk['similarity_score']}**."
        )

        if len(retrieved_chunks) > 1:
            second_chunk = retrieved_chunks[1]
            answer += (
                f"\n\nAdditional supporting context was found in **{second_chunk['document_name']}** (Page {second_chunk['page_number']}) "
                f"with similarity **{second_chunk['similarity_score']}**."
            )

        return answer
