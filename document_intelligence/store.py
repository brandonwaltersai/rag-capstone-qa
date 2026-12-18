"""Per-principal SQLite stores: no shared index or cross-principal ranking."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import sqlite3
from uuid import uuid4
from .ingest import Section, chunk_sections

class DocumentStore:
    def __init__(self, directory: Path, principal: str):
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        # The principal never becomes a literal path component.
        self.path = directory / (hashlib.sha256(principal.encode()).hexdigest() + ".sqlite3")
        with self.connection() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS docs (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, source TEXT NOT NULL,
                created_at TEXT NOT NULL, chunk_count INTEGER NOT NULL
            )""")
            conn.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS passages USING fts5(
                doc_id UNINDEXED, citation_id UNINDEXED, location UNINDEXED, text,
                tokenize='unicode61'
            )""")
        self.path.chmod(0o600)

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def add(self, title: str, source: str, sections: list[Section]):
        doc_id = uuid4().hex
        chunks = list(chunk_sections(sections))
        doc = {"id": doc_id, "title": title, "source": source,
               "created_at": datetime.now(timezone.utc).isoformat(), "chunk_count": len(chunks)}
        with self.connection() as conn:
            conn.execute("INSERT INTO docs VALUES (:id,:title,:source,:created_at,:chunk_count)", doc)
            conn.executemany("INSERT INTO passages VALUES (?,?,?,?)",
                ((doc_id, f"{doc_id}:{i}", chunk.location, chunk.text) for i, chunk in enumerate(chunks, 1)))
        return doc

    def list(self, limit: int, offset: int):
        with self.connection() as conn:
            return [dict(row) for row in conn.execute(
                "SELECT * FROM docs ORDER BY created_at DESC,id LIMIT ? OFFSET ?", (limit, offset))]

    def delete(self, doc_id: str):
        with self.connection() as conn:
            removed = conn.execute("DELETE FROM docs WHERE id=?", (doc_id,)).rowcount
            conn.execute("DELETE FROM passages WHERE doc_id=?", (doc_id,))
            return bool(removed)

    def search(self, query: str, top_k: int):
        # Build a quoted, bounded FTS expression from alphanumeric tokens only.
        # Never interpret user input as raw FTS syntax.
        tokens = list(dict.fromkeys(re.findall(r"[^\W_]+", query.casefold())))[:20]
        if not tokens:
            return []
        expression = " OR ".join('"' + token + '"' for token in tokens)
        with self.connection() as conn:
            rows = conn.execute("""SELECT p.doc_id, d.title, p.citation_id, p.location, p.text
                FROM passages AS p JOIN docs AS d ON d.id=p.doc_id
                WHERE passages MATCH ? ORDER BY bm25(passages), p.citation_id LIMIT ?""",
                (expression, top_k))
            return [dict(row) for row in rows]
