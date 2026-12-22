"""Per-principal SQLite stores: no shared index or cross-principal ranking."""

import hashlib
import re
import sqlite3
import unicodedata
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .ingest import Section, chunk_sections
from .retrieval import (
    MAX_VECTOR_PASSAGES,
    RetrievalUnavailable,
    reciprocal_rank_fusion,
    vector_rank,
)

ACCENTS = "\u0300-\u036f"


def _words(text):
    return re.findall(rf"[^\W_]+(?:[{ACCENTS}]+[^\W_]*)*", text)


def _fold_accents(word):
    """Drop single accents, as FTS5's unicode61 tokenizer does by default."""
    return re.sub(
        rf"[{ACCENTS}]",
        "",
        "".join(
            parts[0]
            if len(parts := unicodedata.normalize("NFD", char)) == 2
            and re.match(rf"[{ACCENTS}]", parts[1])
            else char
            for char in word
        ),
    )


class QuotaExceeded(ValueError):
    """The principal has exhausted a document or indexed-passage budget."""


class DocumentStore:
    def __init__(self, directory: Path, principal: str, max_documents=100, max_passages=2048):
        self.max_documents = max_documents
        self.max_passages = max_passages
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
        doc = {
            "id": doc_id,
            "title": title,
            "source": source,
            "created_at": datetime.now(UTC).isoformat(),
            "chunk_count": len(chunks),
        }
        with self.connection() as conn:
            # BEGIN IMMEDIATE serializes the check and insert across concurrent
            # writers; quota decisions cannot race with a second insert.
            conn.execute("BEGIN IMMEDIATE")
            count, passages = conn.execute(
                "SELECT count(*),COALESCE(sum(chunk_count),0) FROM docs"
            ).fetchone()
            if count + 1 > self.max_documents or passages + len(chunks) > self.max_passages:
                raise QuotaExceeded("Document or indexed-passage budget exceeded")
            duplicate_of = self._title_of_copy(conn, [chunk.text for chunk in chunks])
            conn.execute(
                "INSERT INTO docs VALUES (:id,:title,:source,:created_at,:chunk_count)", doc
            )
            conn.executemany(
                "INSERT INTO passages VALUES (?,?,?,?)",
                (
                    (doc_id, f"{doc_id}:{i}", chunk.location, chunk.text)
                    for i, chunk in enumerate(chunks, 1)
                ),
            )
        return {**doc, "duplicate_of": duplicate_of}

    @staticmethod
    def _title_of_copy(conn, texts):
        """Title of a stored document with exactly these passages, if there is one."""
        stored = {}
        for row in conn.execute(
            """SELECT d.id, d.title, p.text FROM passages AS p JOIN docs AS d ON d.id=p.doc_id
            WHERE d.chunk_count=? ORDER BY p.rowid""",
            (len(texts),),
        ):
            stored.setdefault((row["id"], row["title"]), []).append(row["text"])
        return next((title for (_, title), copy in stored.items() if copy == texts), None)

    def list(self, limit: int, offset: int):
        with self.connection() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM docs ORDER BY created_at DESC,id LIMIT ? OFFSET ?",
                    (limit, offset),
                )
            ]

    def delete(self, doc_id: str):
        with self.connection() as conn:
            removed = conn.execute("DELETE FROM docs WHERE id=?", (doc_id,)).rowcount
            conn.execute("DELETE FROM passages WHERE doc_id=?", (doc_id,))
            return bool(removed)

    @staticmethod
    def _lexical(conn, query, limit):
        # Quote bounded alphanumeric tokens; never allow raw FTS syntax.
        # FTS5 folds case itself; casefold() here would turn "Straße" into
        # "strasse", which the index does not contain. lower() only removes repeats.
        unique = {}
        for word in _words(unicodedata.normalize("NFC", query)):
            unique.setdefault(word.lower(), word)
        tokens = list(unique.values())[:20]
        # FTS5 does not treat composed and decomposed text as equal in every
        # script (Korean, Vietnamese), so also search the decomposed spelling
        # where FTS5 would index it differently.
        folded = {_fold_accents(token) for token in tokens}
        decomposed = (unicodedata.normalize("NFD", token) for token in tokens)
        tokens += [token for token in decomposed if _fold_accents(token) not in folded]
        if not tokens:
            return []
        expression = " OR ".join('"' + token + '"' for token in tokens)
        rows = conn.execute(
            """SELECT p.doc_id, d.title, p.citation_id, p.location, p.text
            FROM passages AS p JOIN docs AS d ON d.id=p.doc_id
            WHERE passages MATCH ? ORDER BY bm25(passages), d.title, p.citation_id LIMIT ?""",
            (expression, limit),
        )
        return [dict(row) for row in rows]

    def search(self, query: str, top_k: int, mode="lexical", provider=None, min_similarity=0.35):
        if mode not in {"lexical", "vector", "hybrid"}:
            raise ValueError("Unknown retrieval mode")
        if mode != "lexical" and provider is None:
            raise RetrievalUnavailable("Vector retrieval is not configured")
        with self.connection() as conn:
            if mode == "lexical":
                return self._lexical(conn, query, top_k)
            # Both candidate lists use one read snapshot of this principal's own store.
            conn.execute("BEGIN")
            passages = [
                dict(row)
                for row in conn.execute(
                    """
                SELECT p.doc_id, d.title, p.citation_id, p.location, p.text
                FROM passages AS p JOIN docs AS d ON d.id=p.doc_id
                ORDER BY d.title, p.citation_id LIMIT ?
                """,
                    (MAX_VECTOR_PASSAGES + 1,),
                )
            ]
            if len(passages) > MAX_VECTOR_PASSAGES:
                raise RetrievalUnavailable("Vector passage limit exceeded")
            lexical = self._lexical(conn, query, MAX_VECTOR_PASSAGES) if mode == "hybrid" else []
        vector = vector_rank(query, passages, provider, min_similarity)
        return (
            vector[:top_k] if mode == "vector" else reciprocal_rank_fusion(lexical, vector, top_k)
        )
