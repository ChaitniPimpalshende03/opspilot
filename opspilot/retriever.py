"""Retrieval: split markdown runbooks into sections and rank them with TF-IDF."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass(frozen=True)
class Chunk:
    source: str   # file name without extension, e.g. "payments-api"
    heading: str  # section heading, e.g. "Restart procedure"
    text: str


def chunk_markdown(source: str, text: str) -> list[Chunk]:
    """Split a markdown document into one chunk per '## ' section."""
    chunks: list[Chunk] = []
    heading = "Overview"
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            chunks.append(Chunk(source, heading, body))

    for line in text.splitlines():
        if line.startswith("## "):
            flush()
            buf.clear()
            heading = line[3:].strip()
        elif line.startswith("# "):
            continue  # document title
        else:
            buf.append(line)
    flush()
    return chunks


class Retriever:
    def __init__(self, chunks: list[Chunk]):
        if not chunks:
            raise ValueError("Retriever needs at least one chunk")
        self.chunks = chunks
        self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self._matrix = self._vectorizer.fit_transform(
            [f"{c.source} {c.heading} {c.text}" for c in chunks]
        )

    @classmethod
    def from_directory(cls, directory: str | Path) -> "Retriever":
        chunks: list[Chunk] = []
        for path in sorted(Path(directory).glob("*.md")):
            chunks.extend(chunk_markdown(path.stem, path.read_text(encoding="utf-8")))
        return cls(chunks)

    def search(self, query: str, k: int = 3) -> list[tuple[Chunk, float]]:
        """Return up to k (chunk, score) pairs, best first, dropping zero-score matches."""
        if not query.strip():
            return []
        scores = cosine_similarity(self._vectorizer.transform([query]), self._matrix)[0]
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [(self.chunks[i], float(scores[i])) for i in ranked if scores[i] > 0]
