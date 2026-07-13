"""Answer generation for grounded RAG responses."""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Literal, Protocol

from app.schemas import SourceSnippet


class MissingAPIKeyError(RuntimeError):
    """Raised when real LLM generation is requested without an API key."""


@dataclass(frozen=True)
class AnswerResult:
    """Generated answer plus model metadata."""

    answer: str
    model: str
    answer_mode: Literal["openai", "test", "none"]


class AnswerGenerator(Protocol):
    """Protocol for real and test answer generators."""

    def generate(self, *, question: str, sources: list[SourceSnippet]) -> AnswerResult:
        """Generate a grounded answer from retrieved sources."""


class OpenAIAnswerGenerator:
    """OpenAI-backed answer generator using Chat Completions API."""

    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    def generate(self, *, question: str, sources: list[SourceSnippet]) -> AnswerResult:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise MissingAPIKeyError(
                "OPENAI_API_KEY is required for real LLM answer generation."
            )

        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a source-grounded technical documentation assistant. "
                        "Answer only from the provided context. Cite sources using "
                        "their bracketed source IDs, such as [S1]. If the context does "
                        "not answer the question, say you do not know based on the "
                        "provided documentation."
                    ),
                },
                {
                    "role": "user",
                    "content": build_grounded_prompt(question=question, sources=sources),
                },
            ],
            temperature=0.0,
        )

        answer_text = response.choices[0].message.content
        if not answer_text or not answer_text.strip():
            raise ValueError(
                "Could not extract answer text from the LLM response. "
                "The response contained no usable text content."
            )

        return AnswerResult(
            answer=answer_text.strip(),
            model=self.model,
            answer_mode="openai",
        )


def build_grounded_prompt(*, question: str, sources: list[SourceSnippet]) -> str:
    """Create a RAG prompt with source labels the model can cite."""

    context_blocks = [
        (
            f"[{source.source_id}] {source.title}\n"
            f"Path: {source.path}\n"
            f"Excerpt: {source.excerpt}"
        )
        for source in sources
    ]

    context_text = "\n".join(context_blocks)

    return (
        "Question:\n"
        f"{question}\n\n"
        "Retrieved context:\n"
        f"{context_text}\n\n"
        "Answer with concise technical guidance and cite the sources you used."
    )
