"""Full-text search over the guidelines, using SQLite FTS5."""

import re
import sqlite3
from importlib.resources import files
from threading import Lock

from pydantic import BaseModel

# Words so common that matching them says nothing about relevance.
_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "at",
        "be",
        "by",
        "for",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "the",
        "to",
        "with",
    ]
)
_NOTICE = "Not real underwriting guidance."


class GuidelineHit(BaseModel):
    id: str
    title: str
    excerpt: str


class GuidelineIndex:
    def __init__(self, texts: dict[str, str]) -> None:
        self.texts = texts
        # Agent tools run in worker threads, so share one connection behind a lock.
        self._lock = Lock()
        self._db = sqlite3.connect(":memory:", check_same_thread=False)
        self._db.execute(
            "CREATE VIRTUAL TABLE guidelines USING "
            "fts5(id UNINDEXED, title, body, tokenize = 'porter unicode61')"
        )
        for guideline_id, text in texts.items():
            title = text.splitlines()[0].split(": ", 1)[1]
            body = text.split(_NOTICE, 1)[1].strip()
            self._db.execute("INSERT INTO guidelines VALUES (?, ?, ?)", (guideline_id, title, body))

    @classmethod
    def load(cls) -> "GuidelineIndex":
        """Index the guidelines shipped with the package."""
        documents = files("quotecheck.guidelines").iterdir()
        return cls(
            {
                document.name.removesuffix(".md"): document.read_text(encoding="utf-8")
                for document in sorted(documents, key=lambda item: item.name)
                if document.name.endswith(".md")
            }
        )

    def search(self, query: str, limit: int = 3) -> list[GuidelineHit]:
        """The guidelines that best match any word of the query."""
        words = [word for word in re.findall(r"\w+", query.lower()) if word not in _STOPWORDS]
        if not words or limit <= 0:
            return []
        # Quoting each word stops the query being read as search syntax.
        match = " OR ".join(f'"{word}"' for word in words)
        with self._lock:
            rows = self._db.execute(
                "SELECT id, title, body FROM guidelines WHERE guidelines MATCH ? "
                "ORDER BY bm25(guidelines, 0.0, 5.0, 1.0), id LIMIT ?",
                (match, limit),
            ).fetchall()
        return [
            GuidelineHit(id=guideline_id, title=title, excerpt=body)
            for guideline_id, title, body in rows
        ]
