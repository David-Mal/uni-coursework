"""Small, inspectable memory components for the guided notebook.

The SQLite store holds *selected* facts across threads. It is not a transcript
archive and is deliberately independent of the LangGraph thread checkpointer.
"""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


@dataclass(frozen=True)
class MemoryFact:
    owner: str
    key: str
    value: str
    source: str
    updated_at: str
    version: int


class FactStore:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS facts (
                owner TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
                source TEXT NOT NULL, updated_at TEXT NOT NULL,
                version INTEGER NOT NULL, PRIMARY KEY (owner, key))""")
            db.execute("""CREATE TABLE IF NOT EXISTS revisions (
                owner TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
                source TEXT NOT NULL, updated_at TEXT NOT NULL,
                version INTEGER NOT NULL)""")

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def remember(self, owner: str, key: str, value: str, source: str) -> MemoryFact:
        if not all(part.strip() for part in (owner, key, value, source)):
            raise ValueError("owner, key, value, and source must be non-empty")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            old = db.execute(
                "SELECT * FROM facts WHERE owner = ? AND key = ?", (owner, key)
            ).fetchone()
            if old and old["value"] == value and old["source"] == source:
                return MemoryFact(**dict(old))
            version = (old["version"] + 1) if old else 1
            db.execute("""INSERT INTO facts VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(owner, key) DO UPDATE SET
                value=excluded.value, source=excluded.source,
                updated_at=excluded.updated_at, version=excluded.version""",
                (owner, key, value, source, now, version))
            db.execute(
                "INSERT INTO revisions VALUES (?, ?, ?, ?, ?, ?)",
                (owner, key, value, source, now, version),
            )
        return MemoryFact(owner, key, value, source, now, version)

    def recall(self, owner: str) -> list[MemoryFact]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM facts WHERE owner = ? ORDER BY key", (owner,)
            ).fetchall()
        return [MemoryFact(**dict(row)) for row in rows]

    def history(self, owner: str, key: str) -> list[MemoryFact]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM revisions WHERE owner = ? AND key = ? ORDER BY version",
                (owner, key),
            ).fetchall()
        return [MemoryFact(**dict(row)) for row in rows]

    def forget(self, owner: str, key: str) -> bool:
        with self._connect() as db:
            result = db.execute(
                "DELETE FROM facts WHERE owner = ? AND key = ?", (owner, key)
            )
        return result.rowcount == 1


def memory_context(facts: list[MemoryFact], *, max_facts: int = 4) -> str:
    """Render a bounded, explicitly untrusted context block for a model call."""
    if max_facts < 0:
        raise ValueError("max_facts must be non-negative")
    selected = facts[:max_facts]
    if not selected:
        return "No stored project facts are available."
    return "\n".join(
        f"- {fact.key}: {fact.value} [source: {fact.source}; v{fact.version}]"
        for fact in selected
    )


_SLUG = re.compile(r"^[a-z][a-z0-9-]*$")
_LINK = re.compile(r"\[\[([a-z][a-z0-9-]*)\]\]")


class MemoryWiki:
    """A tiny Markdown wiki whose links form an inspectable directed graph."""

    def __init__(self, directory: Path):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)

    def _path(self, slug: str) -> Path:
        if not _SLUG.fullmatch(slug):
            raise ValueError("Page ID must be a simple lowercase slug")
        return self.directory / f"{slug}.md"

    def write_page(
        self, slug: str, title: str, body: str, *, links: list[str], sources: list[str]
    ) -> Path:
        if not title.strip() or not body.strip() or not sources:
            raise ValueError("A wiki page needs a title, body, and source")
        for link in links:
            self._path(link)
        path = self._path(slug)
        text = (
            f"# {title.strip()}\n\n{body.strip()}\n\n"
            f"Related: {', '.join(f'[[{link}]]' for link in links) or 'none'}\n\n"
            f"Sources: {', '.join(sources)}\n"
        )
        path.write_text(text, encoding="utf-8")
        return path

    def read_page(self, slug: str) -> str:
        return self._path(slug).read_text(encoding="utf-8")

    def graph(self) -> dict[str, list[str]]:
        return {
            path.stem: _LINK.findall(path.read_text(encoding="utf-8"))
            for path in sorted(self.directory.glob("*.md"))
        }

    def lint(self) -> dict[str, list[str]]:
        graph = self.graph()
        linked = {target for targets in graph.values() for target in targets}
        return {
            "broken_links": sorted(linked - graph.keys()),
            "orphan_pages": sorted(graph.keys() - linked),
        }

    def neighbours(self, slug: str) -> list[str]:
        graph = self.graph()
        if slug not in graph:
            raise KeyError(slug)
        incoming = {page for page, targets in graph.items() if slug in targets}
        return sorted(set(graph[slug]) | incoming)
