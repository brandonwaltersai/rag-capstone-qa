"""Bounded, local-only vector ranking and reciprocal rank fusion.

No vectors or source text are cached across requests or principals.
"""

import re
from hashlib import blake2b
from math import isfinite, sqrt
from pathlib import Path
from threading import Lock
from typing import Protocol

from .diagnostics import log_failure

MAX_VECTOR_PASSAGES = 256
MAX_EMBEDDING_DIM = 4096
RRF_OFFSET = 60


class RetrievalUnavailable(RuntimeError):
    """Requested retrieval mode cannot be executed safely."""


class EmbeddingProvider(Protocol):
    name: str

    def encode(self, texts: list[str]) -> list[list[float]]: ...


class HashingEncoder:
    """Deterministic char-trigram baseline, NOT a learned semantic encoder."""

    name = "hashing-char3-2048-v1"
    dimension = 2048

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * self.dimension
            for token in re.findall(r"[^\W_]+", text.casefold()):
                token = "^" + token + "$"
                for i in range(len(token) - 2):
                    digest = blake2b(token[i : i + 3].encode(), digest_size=8).digest()
                    bucket = int.from_bytes(digest, "big") % self.dimension
                    vector[bucket] += 1.0
            vectors.append(vector)
        return vectors


class LocalSentenceEncoder:
    """Load an operator-supplied Sentence Transformers directory, CPU only."""

    name = "local-sentence-transformers"

    def __init__(self, model_path: Path):
        path = model_path.resolve(strict=True)
        if not path.is_dir():
            raise ValueError("Embedding model must be an existing local directory")
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(
            str(path), device="cpu", local_files_only=True, trust_remote_code=False
        )
        self._lock = Lock()

    def encode(self, texts: list[str]) -> list[list[float]]:
        with self._lock:
            return self._model.encode(
                texts,
                batch_size=16,
                convert_to_numpy=True,
                show_progress_bar=False,
                normalize_embeddings=True,
            ).tolist()


def make_provider(backend: str, model_path: Path | None = None) -> EmbeddingProvider | None:
    if backend == "none" and model_path is None:
        return None
    if backend == "hashing" and model_path is None:
        return HashingEncoder()
    if backend == "sentence-transformers" and model_path is not None:
        return LocalSentenceEncoder(model_path)
    raise ValueError("Invalid embedding backend/model configuration")


def _normalized_vectors(raw, expected: int):
    if len(raw) != expected:
        raise ValueError("Unexpected embedding count")
    dimension = len(raw[0])
    if not 1 <= dimension <= MAX_EMBEDDING_DIM:
        raise ValueError("Unexpected embedding dimension")
    normalized = []
    for vector in raw:
        if len(vector) != dimension or not all(isfinite(x) for x in vector):
            raise ValueError("Invalid embedding")
        norm = sqrt(sum(x * x for x in vector))
        if not isfinite(norm):
            raise ValueError("Invalid vector norm")
        normalized.append([x / norm for x in vector] if norm else None)
    return normalized


def vector_rank(
    query: str, passages: list[dict], provider: EmbeddingProvider, min_similarity: float
) -> list[dict]:
    if not passages:
        return []
    if len(passages) > MAX_VECTOR_PASSAGES:
        raise RetrievalUnavailable("Vector passage limit exceeded")
    try:
        vectors = _normalized_vectors(
            provider.encode([query] + [p["text"] for p in passages]), len(passages) + 1
        )
        if vectors[0] is None:
            return []
        scored = []
        for passage, vector in zip(passages, vectors[1:], strict=True):
            if vector is not None:
                score = sum(a * b for a, b in zip(vectors[0], vector, strict=True))
                if score >= min_similarity:
                    scored.append((score, passage))
        return [
            p
            for _, p in sorted(
                scored, key=lambda item: (-item[0], item[1]["title"], item[1]["citation_id"])
            )
        ]
    except Exception as error:
        log_failure("embedding", error)
        # Do not return provider diagnostics or document content to callers.
        raise RetrievalUnavailable("Embedding provider failed") from None


def reciprocal_rank_fusion(lexical: list[dict], vector: list[dict], top_k: int):
    scores, passages = {}, {}
    for ranking in (lexical, vector):
        for rank, passage in enumerate(ranking, 1):
            key = passage["citation_id"]
            passages[key] = passage
            scores[key] = scores.get(key, 0.0) + 1 / (RRF_OFFSET + rank)
    keys = sorted(scores, key=lambda key: (-scores[key], passages[key]["title"], key))
    return [passages[key] for key in keys[:top_k]]
