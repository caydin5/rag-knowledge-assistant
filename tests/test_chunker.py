"""Tests for markdown loading, chunking, and vector utilities."""

from __future__ import annotations

import pytest

from app.services.chunker import clean_markdown, chunk_text, extract_title
from app.services.vector_store import cosine_similarity


# --- extract_title ---


def test_extract_title_uses_first_h1():
    markdown = "# Workspace API\n\nBody text"

    assert extract_title(markdown, fallback="fallback") == "Workspace API"


def test_extract_title_falls_back_on_no_h1():
    """When no H1 exists, the fallback (derived from filename) should be used."""

    markdown = "## Not an H1\n\nBody text"

    assert extract_title(markdown, fallback="workspace_api") == "Workspace Api"


# --- clean_markdown ---


def test_clean_markdown_removes_markup_but_keeps_terms():
    markdown = "# Title\nUse `POST /workspaces` with [docs](https://example.com)."

    cleaned = clean_markdown(markdown)

    assert "Title" in cleaned
    assert "POST /workspaces" in cleaned
    assert "docs" in cleaned
    assert "`" not in cleaned


def test_clean_markdown_handles_empty_string():
    assert clean_markdown("") == ""


# --- chunk_text ---


def test_chunk_text_uses_overlap():
    text = "one two three four five six seven eight nine ten"

    chunks = chunk_text(
        text,
        document_id="doc",
        title="Doc",
        path="doc.md",
        chunk_size=5,
        overlap=2,
    )

    assert len(chunks) == 3
    assert chunks[0].text == "one two three four five"
    assert chunks[1].text.startswith("four five")
    assert chunks[2].text.startswith("seven eight")


def test_chunk_text_empty_input():
    """Empty text should return an empty list, not crash."""

    chunks = chunk_text(
        "",
        document_id="doc",
        title="Doc",
        path="doc.md",
    )

    assert chunks == []


def test_chunk_text_rejects_zero_chunk_size():
    with pytest.raises(ValueError, match="chunk_size must be positive"):
        chunk_text("some text", document_id="d", title="T", path="p", chunk_size=0)


def test_chunk_text_rejects_overlap_equal_to_chunk_size():
    with pytest.raises(ValueError, match="overlap must be"):
        chunk_text("some text", document_id="d", title="T", path="p", chunk_size=5, overlap=5)


def test_chunk_text_assigns_sequential_chunk_ids():
    text = "a b c d e f g h i j"

    chunks = chunk_text(
        text,
        document_id="test",
        title="Test",
        path="test.md",
        chunk_size=5,
        overlap=0,
    )

    assert chunks[0].chunk_id == "test-1"
    assert chunks[1].chunk_id == "test-2"


# --- cosine_similarity ---


def test_cosine_similarity_identical_vectors():
    vec = [1.0, 0.0, 0.0]
    assert cosine_similarity(vec, vec) == pytest.approx(1.0)


def test_cosine_similarity_orthogonal_vectors():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_cosine_similarity_mismatched_lengths():
    """Mismatched vector lengths should return 0.0, not crash."""

    assert cosine_similarity([1.0, 0.0], [1.0, 0.0, 0.0]) == 0.0


def test_cosine_similarity_empty_vectors():
    assert cosine_similarity([], []) == 0.0
