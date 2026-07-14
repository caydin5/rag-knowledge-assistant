"""RAG orchestration service."""

from __future__ import annotations

from pathlib import Path
import os
from typing import Callable

from app.schemas import AskResponse, SearchResponse, SourceSnippet
from app.services.chunker import load_markdown_chunks
from app.services.embeddings import (
    EmbeddingProvider,
    HashingEmbeddingProvider,
    OpenAIEmbeddingProvider,
)
from app.services.llm import AnswerGenerator, OpenAIAnswerGenerator
from app.services.vector_store import InMemoryVectorStore, RetrievedChunk


AnswerGeneratorFactory = Callable[[], AnswerGenerator]


class RAGService:
    """Coordinates document retrieval and answer generation."""

    def __init__(
        self,
        *,
        vector_store: InMemoryVectorStore,
        embedding_provider: EmbeddingProvider,
        answer_generator_factory: AnswerGeneratorFactory | None = None,
    ) -> None:
        self.vector_store = vector_store
        self.embedding_provider = embedding_provider
        self.answer_generator_factory = answer_generator_factory or OpenAIAnswerGenerator

    @classmethod
    def from_docs(
        cls,
        docs_dir: Path,
        *,
        embedding_provider: EmbeddingProvider | None = None,
        answer_generator_factory: AnswerGeneratorFactory | None = None,
    ) -> "RAGService":
        if not docs_dir.is_dir():
            raise FileNotFoundError(
                f"Documentation directory not found: {docs_dir}. "
                f"Set DOCS_DIR to a directory containing .md files."
            )

        provider = embedding_provider or build_embedding_provider()
        chunks = load_markdown_chunks(docs_dir)
        vector_store = InMemoryVectorStore.from_chunks(chunks, provider)
        return cls(
            vector_store=vector_store,
            embedding_provider=provider,
            answer_generator_factory=answer_generator_factory,
        )

    @property
    def total_indexed_chunks(self) -> int:
        return self.vector_store.total_chunks

    def search(self, *, question: str, top_k: int, min_score: float) -> SearchResponse:
        retrieved = self.vector_store.search(
            question,
            self.embedding_provider,
            top_k=top_k,
            min_score=min_score,
        )
        return SearchResponse(
            question=question,
            sources=to_source_snippets(retrieved),
            total_indexed_chunks=self.total_indexed_chunks,
        )

    def ask(self, *, question: str, top_k: int, min_score: float) -> AskResponse:
        search_response = self.search(
            question=question,
            top_k=top_k,
            min_score=min_score,
        )

        if not search_response.sources:
            return AskResponse(
                question=question,
                answer=(
                    "I do not know based on the indexed documentation. "
                    "No source chunks passed the retrieval threshold."
                ),
                sources=[],
                grounded=False,
                model="none",
                answer_mode="none",
                total_indexed_chunks=self.total_indexed_chunks,
            )

        generator = self.answer_generator_factory()
        generated = generator.generate(
            question=question,
            sources=search_response.sources,
        )

        return AskResponse(
            question=question,
            answer=generated.answer,
            sources=search_response.sources,
            grounded=_has_citations(generated.answer, search_response.sources),
            model=generated.model,
            answer_mode=generated.answer_mode,
            total_indexed_chunks=self.total_indexed_chunks,
        )


def build_embedding_provider() -> EmbeddingProvider:
    """Build the configured embedding provider."""

    provider_name = os.getenv("EMBEDDING_PROVIDER", "local").lower()
    if provider_name == "openai":
        return OpenAIEmbeddingProvider()
    return HashingEmbeddingProvider()


def to_source_snippets(retrieved: list[RetrievedChunk]) -> list[SourceSnippet]:
    """Convert retrieved chunks into response-friendly source snippets."""

    snippets: list[SourceSnippet] = []
    for index, item in enumerate(retrieved, start=1):
        chunk = item.chunk
        snippets.append(
            SourceSnippet(
                source_id=f"S{index}",
                document_id=chunk.document_id,
                title=chunk.title,
                path=chunk.path,
                chunk_id=chunk.chunk_id,
                score=round(item.score, 4),
                excerpt=chunk.text,
            )
        )
    return snippets


def _has_citations(answer: str, sources: list[SourceSnippet]) -> bool:
    """Check whether the answer cites at least one retrieved source.

    Only exact bracketed tags matching retrieved sources count.
    For example, if sources contain S1 and S2, only ``[S1]`` and
    ``[S2]`` are accepted — bare ``S1`` or unknown ``[S99]`` are not.
    """

    for source in sources:
        if f"[{source.source_id}]" in answer:
            return True

    return False

