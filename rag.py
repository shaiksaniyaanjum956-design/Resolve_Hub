
"""Retrieval over approved synthetic campus documents."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
APPROVED_DOCUMENTS = (
    "sample_campus_complaints.txt",
    "department_information.txt",
    "campus_support_faq.txt",
)
CHUNK_WORDS = 400
CHUNK_OVERLAP_WORDS = 50
MIN_RELEVANCE_SCORE = 0.25

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
_STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "does",
        "for",
        "from",
        "how",
        "i",
        "in",
        "is",
        "it",
        "me",
        "of",
        "on",
        "or",
        "please",
        "should",
        "the",
        "this",
        "to",
        "what",
        "when",
        "which",
        "who",
        "why",
        "with",
        "you",
        "your",
    }
)


@dataclass(frozen=True)
class DocumentChunk:
    """A text chunk with its approved source filename and retrieval score."""

    text: str
    source: str
    score: float = 0.0


@dataclass(frozen=True)
class RetrievalResult:
    """Matching chunks and safe warnings for documents that could not be read."""

    chunks: tuple[DocumentChunk, ...]
    errors: tuple[str, ...] = ()


def chunk_text(
    text: str,
    source: str,
    chunk_words: int = CHUNK_WORDS,
    overlap_words: int = CHUNK_OVERLAP_WORDS,
) -> list[DocumentChunk]:
    """Split text by whitespace into overlapping word-count chunks."""
    if chunk_words < 1:
        raise ValueError("chunk_words must be positive.")
    if overlap_words < 0 or overlap_words >= chunk_words:
        raise ValueError("overlap_words must be non-negative and smaller than chunk_words.")
    words = text.split()
    chunks: list[DocumentChunk] = []
    start = 0
    while start < len(words):
        end = min(start + chunk_words, len(words))
        chunks.append(DocumentChunk(text=" ".join(words[start:end]), source=source))
        if end == len(words):
            break
        start = end - overlap_words
    return chunks


def load_approved_documents(data_dir: str | Path = DATA_DIR) -> RetrievalResult:
    """Load only the configured campus text files and chunk their contents."""
    directory = Path(data_dir)
    chunks: list[DocumentChunk] = []
    errors: list[str] = []

    for filename in APPROVED_DOCUMENTS:
        path = directory / filename
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            errors.append(f"Could not read approved document: {filename}.")
            continue
        chunks.extend(chunk_text(text, source=filename))

    return RetrievalResult(chunks=tuple(chunks), errors=tuple(errors))


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in _TOKEN_PATTERN.findall(text.lower())
        if token not in _STOP_WORDS
    }


def retrieve_relevant_chunks(
    question: str,
    top_k: int = 5,
    data_dir: str | Path = DATA_DIR,
) -> RetrievalResult:
    """Rank approved chunks by informative-token overlap and enforce a threshold."""
    if not isinstance(question, str):
        raise ValueError("Question must be text.")
    if not 3 <= top_k <= 5:
        raise ValueError("top_k must be between 3 and 5.")

    loaded = load_approved_documents(data_dir)
    question_tokens = _tokens(question)
    if not question_tokens:
        return RetrievalResult(chunks=(), errors=loaded.errors)

    ranked: list[DocumentChunk] = []
    for chunk in loaded.chunks:
        chunk_tokens = _tokens(chunk.text)
        overlap = question_tokens.intersection(chunk_tokens)
        score = len(overlap) / len(question_tokens)
        if score >= MIN_RELEVANCE_SCORE:
            ranked.append(
                DocumentChunk(text=chunk.text, source=chunk.source, score=score)
            )

    ranked.sort(key=lambda chunk: chunk.score, reverse=True)
    return RetrievalResult(chunks=tuple(ranked[:top_k]), errors=loaded.errors)
