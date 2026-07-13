"""Markdown loading and text chunking utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(frozen=True)
class DocumentChunk:
    """A chunk of source text with enough metadata for citation."""

    document_id: str
    title: str
    path: str
    chunk_id: str
    text: str


def extract_title(markdown: str, fallback: str) -> str:
    """Return the first Markdown H1 title, or a filename-derived fallback."""

    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped.removeprefix("# ").strip()
    return fallback.replace("_", " ").replace("-", " ").title()


def clean_markdown(markdown: str) -> str:
    """Normalize markdown into plain text while preserving useful words."""

    text = re.sub(r"`([^`]+)`", r"\1", markdown)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def chunk_text(
    text: str,
    *,
    document_id: str,
    title: str,
    path: str,
    chunk_size: int = 120,
    overlap: int = 30,
) -> list[DocumentChunk]:
    """Split text into overlapping word chunks."""

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size")

    words = text.split()
    if not words:
        return []

    chunks: list[DocumentChunk] = []
    start = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk_words = words[start:end]
        chunk_index = len(chunks) + 1
        chunks.append(
            DocumentChunk(
                document_id=document_id,
                title=title,
                path=path,
                chunk_id=f"{document_id}-{chunk_index}",
                text=" ".join(chunk_words),
            )
        )

        if end == len(words):
            break
        start = end - overlap

    return chunks


def load_markdown_chunks(
    docs_dir: Path,
    *,
    chunk_size: int = 120,
    overlap: int = 30,
) -> list[DocumentChunk]:
    """Load all Markdown files in a directory and return source chunks."""

    chunks: list[DocumentChunk] = []
    for file_path in sorted(docs_dir.glob("*.md")):
        markdown = file_path.read_text(encoding="utf-8")
        title = extract_title(markdown, fallback=file_path.stem)
        text = clean_markdown(markdown)
        chunks.extend(
            chunk_text(
                text,
                document_id=file_path.stem,
                title=title,
                path=str(file_path),
                chunk_size=chunk_size,
                overlap=overlap,
            )
        )
    return chunks
