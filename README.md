# RAG Knowledge Assistant — Source-Grounded Q&A over Technical Docs

A FastAPI-based RAG service that answers questions over technical documentation using chunking, embeddings, vector search, source attribution, and API-backed LLM answer generation.

This project demonstrates a production-minded RAG pattern:

```text
Markdown docs
-> chunking with overlap
-> embeddings
-> vector search
-> grounded prompt construction
-> LLM answer generation
-> cited answer with source snippets
```

The `/search` endpoint exposes retrieval by itself. The `/ask` endpoint performs retrieval and then generates a source-grounded answer with an LLM.

---

## Why I Built This

RAG is one of the most common patterns in applied AI engineering. This project focuses on the parts that matter in real systems:

- chunking source documents into retrievable context
- embedding chunks for similarity search
- retrieving only the most relevant snippets
- generating answers from retrieved context
- returning citations and excerpts for auditability
- refusing to answer when no retrieved source passes the threshold

The goal is not to train a model from scratch. The goal is to show a clean LLM application architecture with hallucination-control boundaries.

---

## Features

- FastAPI backend
- Pydantic request/response schemas
- Markdown document ingestion
- Overlapping text chunks
- Deterministic local embeddings for reproducible retrieval tests
- Optional OpenAI embeddings via `EMBEDDING_PROVIDER=openai`
- OpenAI-backed answer generation for real LLM responses
- Source snippets with scores, document IDs, and excerpts
- Retrieval-only `/search` endpoint
- Retrieval + generation `/ask` endpoint
- Unit and API tests with pytest (30 tests)

---

## Architecture

```mermaid
flowchart TD
    A[Markdown Docs] --> B[Chunk Text]
    B --> C[Embed Chunks]
    C --> D[In-Memory Vector Store]
    E[User Question] --> F[Embed Query]
    F --> G[Vector Search]
    D --> G
    G --> H{Sources Above Threshold?}
    H -->|No| I[Return Not Enough Information]
    H -->|Yes| J[Build Grounded Prompt]
    J --> K[OpenAI Answer Generation]
    K --> L[Return Answer + Citations]
```

---

## Project Structure

```text
rag-knowledge-assistant/
  app/
    __init__.py
    main.py
    schemas.py
    services/
      __init__.py
      chunker.py
      embeddings.py
      llm.py
      rag.py
      vector_store.py
  data/
    docs/
      support_escalation.md
      usage_reports.md
      workspace_api.md
  tests/
    conftest.py
    test_api.py
    test_chunker.py
    test_retrieval.py
  README.md
  requirements.txt
  .env.example
  .gitignore
  .dockerignore
  Dockerfile
  Makefile
```

---

## API Endpoints

### `GET /health`

Returns service status and the number of indexed chunks.

```json
{
  "status": "ok",
  "indexed_chunks": 3
}
```

### `POST /search`

Retrieves source chunks without generating an answer.

```json
{
  "question": "How do I create a workspace for a new customer?",
  "top_k": 3,
  "min_score": 0.05
}
```

### `POST /ask`

Retrieves source chunks and calls the configured LLM to generate a grounded answer.

```json
{
  "question": "What headers are required when creating a workspace?",
  "top_k": 3,
  "min_score": 0.05
}
```

Example response:

```json
{
  "question": "What headers are required when creating a workspace?",
  "answer": "Workspace creation requires an Authorization bearer token and an Idempotency-Key header. [S1]",
  "sources": [
    {
      "source_id": "S1",
      "document_id": "workspace_api",
      "title": "Workspace Management API",
      "path": "data/docs/workspace_api.md",
      "chunk_id": "workspace_api-1",
      "score": 0.3481,
      "excerpt": "The Workspace Management API creates and configures customer workspaces..."
    }
  ],
  "grounded": true,
  "model": "gpt-4.1-mini",
  "answer_mode": "openai",
  "total_indexed_chunks": 3
}
```

---

## Hallucination Control

The system uses three simple guardrails:

- `/ask` retrieves source chunks before generation.
- The prompt instructs the model to answer only from retrieved context and cite source IDs.
- If no chunk passes `min_score`, the service returns a non-grounded response instead of calling the LLM.

This does not make hallucination impossible, but it makes the answer path inspectable and source-grounded.

---

## Running Locally

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a local environment file:

```bash
cp .env.example .env
```

Set your API key:

```bash
OPENAI_API_KEY=your_api_key_here
```

Run the API:

```bash
uvicorn app.main:app --reload
```

Open Swagger UI:

```text
http://127.0.0.1:8000/docs
```

---

## Running Tests

The tests use a fake answer generator so they do not require an API key.

```bash
python -m pytest
```

---

## Development and Validation

I built the retrieval and generation pipeline, then used Claude and Codex as independent reviewers to examine failure paths, grounding behavior, and API compatibility. Suggested changes were validated through source inspection, dependency checks, runtime experiments, and automated tests.

The review process identified and corrected an OpenAI SDK incompatibility, missing-key handling, citation validation weaknesses, Docker packaging issues, and an undersized document corpus.

---

## Configuration

```text
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4.1-mini
EMBEDDING_PROVIDER=local
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
DOCS_DIR=data/docs
```

`EMBEDDING_PROVIDER=local` keeps retrieval deterministic for local testing. Set `EMBEDDING_PROVIDER=openai` to use OpenAI embeddings.

---

## Roadmap

- Persist embeddings to disk
- Add document upload and re-indexing endpoint
- Add streaming answer generation
- Add stricter citation validation
- Add evaluation cases for answer faithfulness
- Add deployment configuration
