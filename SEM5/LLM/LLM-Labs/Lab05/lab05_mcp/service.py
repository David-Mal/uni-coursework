"""Deterministic domain layer for the fictional MCP course service."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import sqlite3
from pathlib import Path


DOCUMENTS_PATH = Path(__file__).with_name("data") / "course_documents.json"
_WORDS = re.compile(r"[a-z0-9]+")
_STOPWORDS = {"a", "and", "are", "for", "in", "is", "of", "on", "the", "to", "what", "when"}


def load_documents(path: Path = DOCUMENTS_PATH) -> list[dict[str, str]]:
    documents = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(documents, list):
        raise ValueError("The document fixture must be a list.")
    return documents


def search_documents(query: str, path: Path = DOCUMENTS_PATH, limit: int = 3) -> list[dict[str, object]]:
    """A lexical baseline; this is not an embedding or answer model."""
    terms = set(_WORDS.findall(query.lower())) - _STOPWORDS
    if not terms:
        return []
    scored = []
    for document in load_documents(path):
        text = f"{document['title']} {document['text']}".lower()
        score = len(terms & set(_WORDS.findall(text)))
        if score:
            scored.append({"id": document["id"], "title": document["title"],
                           "text": document["text"], "score": score,
                           "uri": f"course://document/{document['id']}"})
    return sorted(scored, key=lambda row: (-row["score"], row["id"]))[:limit]


def approval_token(secret: bytes, request_id: str, student_alias: str, topic: str) -> str:
    """A host-created capability bound to the exact proposed write."""
    payload = json.dumps([request_id, student_alias, topic], ensure_ascii=False, separators=(",", ":"))
    return hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def valid_approval(secret: bytes, token: str, request_id: str, student_alias: str, topic: str) -> bool:
    return bool(token) and hmac.compare_digest(
        token, approval_token(secret, request_id, student_alias, topic)
    )


def save_consultation(path: Path, request_id: str, student_alias: str, topic: str) -> dict[str, str]:
    """Persist an approved request once, using a unique ID as the idempotency key."""
    if not re.fullmatch(r"[A-Za-z0-9-]{1,40}", request_id):
        return {"status": "invalid", "message": "request_id must be 1–40 letters, digits, or hyphens."}
    if not student_alias.strip() or not topic.strip() or len(topic) > 200:
        return {"status": "invalid", "message": "A short alias and a topic of at most 200 characters are required."}
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS consultations "
            "(request_id TEXT PRIMARY KEY, student_alias TEXT NOT NULL, topic TEXT NOT NULL)"
        )
        existing = connection.execute(
            "SELECT student_alias, topic FROM consultations WHERE request_id = ?", (request_id,)
        ).fetchone()
        if existing:
            status = "already_exists" if existing == (student_alias, topic) else "conflict"
            return {"status": status, "request_id": request_id}
        connection.execute(
            "INSERT INTO consultations VALUES (?, ?, ?)", (request_id, student_alias, topic)
        )
    return {"status": "created", "request_id": request_id}
