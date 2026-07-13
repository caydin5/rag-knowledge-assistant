"""Shared test fixtures for the RAG Knowledge Assistant."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is on sys.path before importing app modules.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app, get_rag_service  # noqa: E402
from app.schemas import SourceSnippet  # noqa: E402
from app.services.embeddings import HashingEmbeddingProvider  # noqa: E402
from app.services.llm import AnswerResult  # noqa: E402
from app.services.rag import RAGService  # noqa: E402


class FakeAnswerGenerator:
    """Deterministic answer generator for tests."""

    def generate(self, *, question: str, sources: list[SourceSnippet]) -> AnswerResult:
        return AnswerResult(
            answer=f"The answer is grounded in {sources[0].source_id}. [{sources[0].source_id}]",
            model="fake-llm",
            answer_mode="test",
        )


@pytest.fixture()
def rag_service() -> RAGService:
    """Build a RAG service using local embeddings and a fake LLM."""

    return RAGService.from_docs(
        Path("data/docs"),
        embedding_provider=HashingEmbeddingProvider(),
        answer_generator_factory=FakeAnswerGenerator,
    )


@pytest.fixture()
def api_client(rag_service: RAGService):
    """FastAPI test client with the RAG service dependency overridden."""

    app.dependency_overrides[get_rag_service] = lambda: rag_service
    yield TestClient(app)
    app.dependency_overrides.clear()
