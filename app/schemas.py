"""Pydantic schemas for the RAG Knowledge Assistant API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SearchRequest(BaseModel):
    """Request body for retrieval-only search."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "question": "How do I create a workspace for a new customer?",
                "top_k": 3,
                "min_score": 0.05,
            }
        }
    )

    question: str = Field(..., min_length=3)
    top_k: int = Field(default=3, ge=1, le=8)
    min_score: float = Field(default=0.05, ge=0.0, le=1.0)


class AskRequest(SearchRequest):
    """Request body for RAG answer generation."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "question": "What headers are required when creating a workspace?",
                "top_k": 3,
                "min_score": 0.05,
            }
        }
    )


class SourceSnippet(BaseModel):
    """A retrieved source chunk used to ground an answer."""

    source_id: str
    document_id: str
    title: str
    path: str
    chunk_id: str
    score: float
    excerpt: str


class SearchResponse(BaseModel):
    """Response returned by retrieval-only search."""

    question: str
    sources: list[SourceSnippet]
    total_indexed_chunks: int


class AskResponse(BaseModel):
    """Response returned after retrieval plus answer generation."""

    question: str
    answer: str
    sources: list[SourceSnippet]
    grounded: bool
    model: str
    answer_mode: Literal["openai", "test", "none"]
    total_indexed_chunks: int
