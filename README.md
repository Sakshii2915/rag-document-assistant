---
title: DocuRAG AI — RAG Document Assistant
emoji: 📚
colorFrom: indigo
colorTo: slate
sdk: docker
app_port: 7860
pinned: false
---

# 📚 DocuRAG AI — Enterprise-Grade RAG Document Assistant

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg)](https://reactjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-336791.svg)](https://github.com/pgvector/pgvector)
[![SentenceTransformers](https://img.shields.io/badge/Embeddings-all--MiniLM--L6--v2-orange.svg)](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> An end-to-end Retrieval-Augmented Generation (RAG) platform enabling reliable, citation-grounded natural language question answering across multi-page PDF documents without hallucinations. Built for technical portfolio demonstration and production readiness.

---

## 📑 Table of Contents

- [Overview & Problem Statement](#-overview--problem-statement)
- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [RAG Pipeline Workflow](#-rag-pipeline-workflow)
- [Database Architecture](#-database-architecture)
- [Tech Stack](#-tech-stack)
- [Project Directory Structure](#-project-directory-structure)
- [Quick Start Guide](#-quick-start-guide)
  - [Option A: Docker Compose (One-Click)](#option-a-docker-compose-one-click)
  - [Option B: Local Development (Without Docker)](#option-b-local-development-without-docker)
- [Configuration & Environment Variables](#-configuration--environment-variables)
- [API Reference](#-api-reference)
- [Automated Testing](#-automated-testing)
- [Example Q&A Walkthrough](#-example-qa-walkthrough)
- [Known Limitations & Future Roadmap](#-known-limitations--future-roadmap)
- [Technical Interview Guide: How RAG Works](#-technical-interview-guide-how-rag-works)

---

## 🎯 Overview & Problem Statement

Standard Large Language Models (LLMs) suffer from hallucinations, lack domain-specific private document awareness, and cannot point to exact pages or source excerpts.

**DocuRAG AI** solves this problem by pairing **semantic vector search** with **grounded LLM synthesis**:
1. Users upload PDFs (e.g., medical reports, financial filings, compliance documents).
2. The application extracts page-aware clean text using **PyMuPDF**.
3. Text is split into sliding-window chunks with sentence boundary preservation.
4. Dense vector embeddings (384-dimensional) are generated via **Sentence Transformers (`all-MiniLM-L6-v2`)**.
5. Embeddings and document chunks are indexed in **PostgreSQL with the `pgvector` extension** (with fallback support for local testing).
6. When users ask questions, semantic cosine similarity retrieves the top-K chunks.
7. A prompt grounds the LLM to answer **strictly** from retrieved context, providing interactive page-number and document citations.

---

## ⚡ Key Features

- **Modern AI SaaS Dashboard**:
  - Dark-mode interface designed with Tailwind CSS, Lucide icons, and responsive layouts.
  - Interactive sidebar tracking recent conversations, active message history, and document counts.
- **Robust PDF Upload Engine**:
  - Drag-and-drop file upload with format (`.pdf`) and size (<=25MB) validation.
  - Page-by-page text extraction with PyMuPDF preserving 1-indexed page references.
  - Validation guards for corrupted PDFs, password-protected files, and scanned documents without OCR.
- **Semantic Vector Storage**:
  - Native PostgreSQL `pgvector` cosine distance operator (`<=>`).
  - Configurable top-K retrieval and similarity thresholds.
  - Multi-document retrieval with optional document-level filtering.
- **Strict Grounding & Hallucination Resistance**:
  - Zero-hallucination system prompt: explicitly states when info is unavailable rather than fabricating.
  - Dynamic citation cards showing Document Name, Page Number, and Semantic Match Score.
  - Citation Inspection Drawer: Click any citation to inspect the full source chunk excerpt.
- **Session Persistence**:
  - Full conversation history and message persistence in PostgreSQL.
  - Multi-turn conversation awareness for follow-up questions.
  - Cascading deletion: deleting a document removes all associated chunks, embeddings, and files.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Client ["Frontend (React + Vite + Tailwind CSS)"]
        UI["Modern Dashboard / Chat Interface"]
        Dropzone["PDF Drag & Drop Uploader"]
        CitationModal["Source Citation Inspector"]
    end

    subgraph API ["Backend (FastAPI REST API)"]
        DocsRouter["/api/documents"]
        ChatRouter["/api/chat/ask"]
        ConvRouter["/api/conversations"]
    end

    subgraph Pipeline ["Document Processing & RAG Engine"]
        PDFSvc["PDF Service (PyMuPDF)"]
        ChunkSvc["Chunking Service (Sliding Window)"]
        EmbedSvc["Embedding Service (all-MiniLM-L6-v2)"]
        VectorSvc["Vector Search Service"]
        LLMSvc["LLM Service (OpenAI GPT-4o / Mock Fallback)"]
    end

    subgraph Storage ["Database & Storage"]
        PG["PostgreSQL + pgvector"]
        Disk["Local Storage (/storage/uploads)"]
    end

    UI -->|Ask Question| ChatRouter
    Dropzone -->|Upload PDF| DocsRouter
    DocsRouter --> PDFSvc
    PDFSvc --> ChunkSvc
    ChunkSvc --> EmbedSvc
    EmbedSvc --> PG
    DocsRouter --> Disk

    ChatRouter --> EmbedSvc
    ChatRouter --> VectorSvc
    VectorSvc --> PG
    VectorSvc --> LLMSvc
    LLMSvc --> UI
    CitationModal <--> UI
```

---

## 🔄 RAG Pipeline Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Frontend as React Frontend
    participant API as FastAPI Backend
    participant Chunker as Chunking & PyMuPDF
    participant Embedder as Sentence Transformers
    participant VectorDB as PostgreSQL (pgvector)
    participant LLM as OpenAI (GPT-4o)

    Note over User, VectorDB: Phase 1: Ingestion & Indexing
    User->>Frontend: Uploads multi-page PDF
    Frontend->>API: POST /api/documents/upload
    API->>Chunker: Extract pages & split text into overlapping chunks
    Chunker->>Embedder: Generate 384d vector embeddings for chunks
    Embedder->>VectorDB: INSERT chunks & embeddings with document/page metadata
    API-->>Frontend: 201 Created (Document Indexed)

    Note over User, LLM: Phase 2: Retrieval-Augmented Generation
    User->>Frontend: "What is the sensitivity of clinical algorithms?"
    Frontend->>API: POST /api/chat/ask
    API->>Embedder: Generate 384d embedding for user query
    API->>VectorDB: Cosine similarity search (1 - (embedding <=> query_vec))
    VectorDB-->>API: Return top-K chunks meeting similarity threshold
    API->>API: Construct grounded context block with [Doc, Page] references
    API->>LLM: Submit system prompt + Context + User Question
    LLM-->>API: Grounded answer citing specific document pages
    API->>VectorDB: Persist user & assistant messages with citations
    API-->>Frontend: Return Answer + Structured Citations
    Frontend->>User: Display message with interactive citation badges
```

---

## 🗄️ Database Architecture

The relational schema implements UUID identifiers, foreign key cascades, and pgvector vector columns:

```mermaid
erDiagram
    documents ||--o{ document_chunks : "has chunks (cascade)"
    document_chunks ||--|| document_embeddings : "has embedding (cascade)"
    conversations ||--o{ chat_messages : "has messages (cascade)"

    documents {
        uuid id PK
        string filename
        string file_path
        int file_size
        datetime upload_timestamp
        string processing_status
        int total_chunks
        int total_pages
        text error_message
    }

    document_chunks {
        uuid id PK
        uuid document_id FK
        text chunk_text
        int page_number
        int chunk_index
        json chunk_metadata
    }

    document_embeddings {
        uuid id PK
        uuid chunk_id FK
        vector embedding "384 dimensions"
    }

    conversations {
        uuid id PK
        string title
        datetime created_at
        datetime updated_at
    }

    chat_messages {
        uuid id PK
        uuid conversation_id FK
        string role
        text content
        json sources
        datetime created_at
    }
```

---

## 💻 Tech Stack

| Component | Technology | Rationale |
| :--- | :--- | :--- |
| **Backend Framework** | FastAPI (Python 3.11+) | High performance asynchronous REST API with Pydantic validation and auto-generated Swagger UI |
| **ORM & Migrations** | SQLAlchemy 2.0 & Alembic | Clean relational mapping, connection pooling, and schema migration tracking |
| **Database** | PostgreSQL 16 + pgvector | Industry standard for unified relational and vector embeddings storage |
| **Text Extraction** | PyMuPDF (`fitz`) | Fast, accurate page-level text extraction with encryption and scanned PDF detection |
| **Embeddings** | Sentence-Transformers (`all-MiniLM-L6-v2`) | High-quality 384-dimensional dense semantic vectors with fast CPU inference |
| **LLM Generation** | OpenAI (`gpt-4o-mini` / `gpt-4o`) | State-of-the-art grounded conversational reasoning with graceful local demo fallback |
| **Frontend UI** | React 18, Vite, Tailwind CSS | Lightning-fast modern SPA with responsive glassmorphism aesthetic and Lucide icons |
| **Testing** | Pytest, HTTPX, TestClient | Automated test suite covering PDF ingestion, chunking, retrieval, and API lifecycles |
| **Containerization** | Docker, Docker Compose | Reproducible multi-service deployment orchestrating database, backend, and frontend |

---

## 🚀 Quick Start Guide

### Option A: Docker Compose (One-Click)

The simplest way to run the entire application stack:

```bash
# 1. Clone repository
git clone <repository_url>
cd rag-document-assistant

# 2. Configure environment
cp .env.example .env
# Edit .env and supply your OPENAI_API_KEY (optional for demo fallback)

# 3. Build and start all services (Postgres+pgvector, Backend, Frontend)
docker compose up --build
```

- **Frontend Application**: `http://localhost:5173`
- **Backend API & Docs**: `http://localhost:8000/docs`
- **PostgreSQL Database**: `localhost:5432`

---

### Option B: Local Development (Without Docker)

You can run the backend and frontend locally without Docker.

#### 1. Backend Setup

```bash
# Create virtual environment
python -m venv backend/venv

# Activate virtual environment
# On Windows:
backend\venv\Scripts\activate
# On Linux / macOS:
source backend/venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

# Configure environment
cp .env.example .env

# Run database migrations (or run backend which auto-initializes tables)
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

#### 2. Frontend Setup

```bash
# In a separate terminal
cd frontend

# Install npm dependencies
npm install

# Start Vite development server
npm run dev
```

Visit `http://localhost:5173` to interact with the assistant!

---

## ⚙️ Configuration & Environment Variables

Key settings configured in `.env`:

| Variable | Description | Default |
| :--- | :--- | :--- |
| `OPENAI_API_KEY` | OpenAI API Key for GPT-4o generation | *(Leave blank for local demo mode)* |
| `OPENAI_MODEL` | OpenAI Model identifier | `gpt-4o-mini` |
| `MOCK_LLM_IF_NO_KEY` | Provide grounded fallback answers if no API key is supplied | `true` |
| `DATABASE_URL` | PostgreSQL connection URL with pgvector | `postgresql://postgres:postgres@localhost:5432/rag_db` |
| `USE_SQLITE_FALLBACK` | Allow SQLite fallback when Postgres is not running locally | `true` |
| `EMBEDDING_MODEL` | Sentence Transformers model identifier | `all-MiniLM-L6-v2` |
| `EMBEDDING_DIMENSION` | Dimensionality of embeddings | `384` |
| `TOP_K` | Number of top chunks retrieved per question | `5` |
| `SIMILARITY_THRESHOLD` | Cosine similarity cut-off filter | `0.25` |
| `DEFAULT_CHUNK_SIZE` | Default text chunk size in characters | `600` |
| `DEFAULT_CHUNK_OVERLAP`| Default character overlap between chunks | `100` |
| `MAX_FILE_SIZE_MB` | Maximum allowed upload size in MB | `25` |

---

## 🔌 API Reference

### Health
- `GET /api/health` — Checks database connectivity, pgvector readiness, and LLM configuration.

### Documents
- `POST /api/documents/upload` — Upload and index a PDF file (multipart/form-data).
- `GET /api/documents` — List all uploaded documents with chunk counts and statuses.
- `GET /api/documents/{id}` — Get single document details including chunk breakdown.
- `DELETE /api/documents/{id}` — Delete a document and cascade-delete its chunks and vectors.

### Chat & Conversations
- `POST /api/chat/ask` — Submit user question, execute vector retrieval, and synthesize grounded answer.
- `GET /api/conversations` — List conversation sessions ordered by recent activity.
- `POST /api/conversations` — Create a new conversation session.
- `GET /api/conversations/{id}/messages` — Get message history with source citations.
- `DELETE /api/conversations/{id}` — Delete a conversation session.

Interactive Swagger documentation is available at `http://localhost:8000/docs`.

---

## 🧪 Automated Testing

The project includes unit, integration, and API tests executed via `pytest`:

```bash
# Run entire test suite
backend\venv\Scripts\python -m pytest backend/tests -v
```

### Test Coverage Highlights
- ✅ **PDF Extraction**: Text extraction, formatting normalization, page numbers.
- ✅ **PDF Validation**: Corrupted files, password-protected PDFs, scanned PDFs (no extractable text).
- ✅ **Text Chunking**: Sentence boundaries, chunk overlap, unique chunk IDs, and metadata.
- ✅ **Embedding Generation**: 384-dimensional vectors, batch processing, empty string handling.
- ✅ **Vector Retrieval**: Cosine similarity ranking, top-K limiting, score thresholding, document filtering.
- ✅ **RAG Pipeline**: Grounded context construction, missing-context handling, source citations.
- ✅ **API Endpoints**: Upload, list, delete with database cascades, conversation messaging.

---

## 💡 Example Q&A Walkthrough

1. **Upload Document**: Upload `healthcare_ai_study.pdf` (Page 1 covers clinical vision algorithms; Page 2 covers HIPAA and FDA compliance).
2. **User Question**:
   > *"What is the sensitivity percentage of machine learning algorithms in detecting diabetic retinopathy?"*
3. **Retrieval**:
   - Query embedding matches Chunk 0 from `healthcare_ai_study.pdf` (Page 1) with similarity score **0.91**.
4. **Answer Generated**:
   > *"According to **healthcare_ai_study.pdf** (Page 1), machine learning algorithms can detect diabetic retinopathy and pulmonary nodules with over 94 percent sensitivity. Additionally, adopting hospitals reported a 28 percent reduction in triage delay."*
5. **Citations Displayed**:
   - `[Doc: healthcare_ai_study.pdf, Page: 1, Match: 91%]`
   - Clicking citation opens the modal with the exact chunk excerpt.

---

## ⚠️ Known Limitations & Future Roadmap

- **Scanned PDF OCR**: Currently, scanned image-only PDFs are detected and rejected with a clear notification. Future version: integrate Tesseract OCR or cloud vision APIs.
- **Multi-Modal Support**: Add support for document figures, tables, and charts using vision-language models.
- **Reranking**: Integrate cross-encoder rerankers (e.g., `bge-reranker-large`) for higher retrieval precision.
- **User Authentication**: Expand single-user architecture to multi-tenant organization workspaces with JWT authentication.

---

## 🎓 Technical Interview Guide: How RAG Works

*Use this section to articulate your deep understanding during technical interviews:*

### 1. Why RAG instead of Fine-Tuning?
- **Recency & Dynamism**: Fine-tuning bakes static knowledge into model weights. RAG enables instant ingestion of new PDFs without hours of GPU retraining.
- **Hallucination Prevention**: RAG constrains the model's generation space strictly to retrieved context.
- **Auditability**: RAG provides exact page citations and excerpts, allowing human verification.

### 2. Chunking Trade-offs
- If chunks are **too small** (e.g., 50 characters), semantic context is fragmented and embeddings lose meaning.
- If chunks are **too large** (e.g., 5,000 characters), specific facts get diluted across broad paragraphs.
- **Our Solution**: Configurable sliding window (~600 characters) with sentence boundary detection and 100-character overlap prevents sentences from being split in half.

### 3. Vector Similarity: Cosine Distance
- Sentences are mapped to 384-dimensional dense vectors where semantic similarity corresponds to geometric angle.
- pgvector uses `<=>` (cosine distance). Similarity is computed as:
  $$\text{Cosine Similarity} = 1 - \text{Cosine Distance} = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\| \|\mathbf{v}\|}$$
- High-confidence chunks ($\ge \text{threshold}$) are fed into the LLM prompt.

---

## 📄 License

This project is licensed under the MIT License — see the LICENSE file for details.
