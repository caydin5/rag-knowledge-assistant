"""FastAPI entry point for the RAG Knowledge Assistant."""

from __future__ import annotations

from functools import lru_cache
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app.schemas import AskRequest, AskResponse, SearchRequest, SearchResponse
from app.services.llm import MissingAPIKeyError
from app.services.rag import RAGService

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="RAG Knowledge Assistant",
    description=(
        "Source-grounded question answering over technical docs with retrieval, "
        "citations, and API-backed LLM generation."
    ),
    version="0.1.0",
)


@app.exception_handler(MissingAPIKeyError)
async def missing_api_key_handler(request: Request, exc: MissingAPIKeyError) -> JSONResponse:
    """Return a clean 503 when an API key is missing.

    This handles MissingAPIKeyError whether it fires during dependency
    resolution (e.g. EMBEDDING_PROVIDER=openai without OPENAI_API_KEY)
    or inside a request handler (e.g. /ask without OPENAI_API_KEY).
    """

    logger.warning(
        "Missing API key on %s %s: %s",
        request.method,
        request.url.path,
        exc,
    )
    return JSONResponse(
        status_code=503,
        content={"status": "error", "message": str(exc)},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return clean JSON for unexpected server errors."""

    logger.error(
        "Unhandled exception on %s %s: %s",
        request.method,
        request.url.path,
        exc,
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={"status": "error", "message": "An internal error occurred."},
    )


@lru_cache
def get_rag_service() -> RAGService:
    """Build and cache the RAG service for API requests."""

    docs_dir = Path(os.getenv("DOCS_DIR", "data/docs"))
    return RAGService.from_docs(docs_dir)


@app.get("/health")
def health_check(
    rag_service: RAGService = Depends(get_rag_service),
) -> dict[str, object]:
    """Health check endpoint."""

    return {
        "status": "ok",
        "indexed_chunks": rag_service.total_indexed_chunks,
    }


@app.post("/search", response_model=SearchResponse)
def search(
    payload: SearchRequest,
    rag_service: RAGService = Depends(get_rag_service),
) -> SearchResponse:
    """Retrieve source chunks without generating an answer."""

    return rag_service.search(
        question=payload.question,
        top_k=payload.top_k,
        min_score=payload.min_score,
    )


@app.post("/ask", response_model=AskResponse)
def ask(
    payload: AskRequest,
    rag_service: RAGService = Depends(get_rag_service),
) -> AskResponse:
    """Retrieve context and generate a source-grounded answer."""

    return rag_service.ask(
        question=payload.question,
        top_k=payload.top_k,
        min_score=payload.min_score,
    )
