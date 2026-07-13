"""A small in-memory vector store with cosine similarity search."""

from __future__ import annotations

from dataclasses import dataclass
import math

from app.services.chunker import DocumentChunk
from app.services.embeddings import EmbeddingProvider


@dataclass(frozen=True)
class RetrievedChunk:
    """A retrieved chunk and its similarity score."""

    chunk: DocumentChunk
    score: float


def _normalize(vector: list[float]) -> list[float]:
    """Return a unit-length copy of the vector, or zeros if norm is 0."""

    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0:
        return vector
    return [v / norm for v in vector]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    """Compute cosine similarity between two dense vectors.

    For best performance, pass pre-normalized vectors — the function
    still handles un-normalized inputs correctly.
    """

    if not left or not right or len(left) != len(right):
        return 0.0

    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


class InMemoryVectorStore:
    """Stores chunk embeddings in memory for portfolio-friendly RAG demos.

    Vectors are pre-normalized at index time so that search only needs
    a dot product per chunk instead of a full cosine computation.
    """

    def __init__(self, chunks: list[DocumentChunk], vectors: list[list[float]]) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")

        self._chunks = chunks
        self._vectors = [_normalize(v) for v in vectors]

    @property
    def total_chunks(self) -> int:
        return len(self._chunks)

    @classmethod
    def from_chunks(
        cls,
        chunks: list[DocumentChunk],
        embedding_provider: EmbeddingProvider,
    ) -> "InMemoryVectorStore":
        vectors = embedding_provider.embed([chunk.text for chunk in chunks])
        return cls(chunks=chunks, vectors=vectors)

    def search(
        self,
        query: str,
        embedding_provider: EmbeddingProvider,
        *,
        top_k: int,
        min_score: float,
    ) -> list[RetrievedChunk]:
        """Return the top matching chunks above the similarity threshold."""

        query_vector = _normalize(embedding_provider.embed([query])[0])

        scored = [
            RetrievedChunk(
                chunk=chunk,
                score=sum(a * b for a, b in zip(query_vector, vector)),
            )
            for chunk, vector in zip(self._chunks, self._vectors)
        ]
        ranked = sorted(scored, key=lambda item: item.score, reverse=True)
        return [item for item in ranked if item.score >= min_score][:top_k]
