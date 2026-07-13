"""Embedding providers used by the in-memory retriever."""

from __future__ import annotations

import hashlib
import math
import os
import re
from typing import Protocol, Sequence

from app.services.llm import MissingAPIKeyError


class EmbeddingProvider(Protocol):
    """Protocol implemented by local and API-backed embedding providers."""

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one vector per input text."""


class HashingEmbeddingProvider:
    """Deterministic local embeddings for tests and offline retrieval demos."""

    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = re.findall(r"[a-z0-9]+", text.lower())

        for token in tokens:
            digest = hashlib.md5(token.encode("utf-8")).hexdigest()
            index = int(digest[:8], 16) % self.dimensions
            sign = 1.0 if int(digest[8:10], 16) % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]


class OpenAIEmbeddingProvider:
    """OpenAI embeddings provider for API-backed vector search."""

    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise MissingAPIKeyError(
                "OPENAI_API_KEY is required for OpenAI embeddings."
            )

        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.embeddings.create(input=list(texts), model=self.model)
        ordered = sorted(response.data, key=lambda item: item.index)
        return [list(item.embedding) for item in ordered]

