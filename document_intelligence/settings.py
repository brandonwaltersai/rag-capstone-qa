"""Configuration is provided at runtime; keys and documents are never bundled."""

import json
import math
import os
import re
import secrets
from dataclasses import dataclass, field
from pathlib import Path

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024
MAX_TEXT_CHARS = 200_000
MAX_PDF_PAGES = 100
MAX_KEYS_FILE_BYTES = 64 * 1024


def _unique_principals(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate API principal")
        result[key] = value
    return result


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    keys: dict[str, str] = field(repr=False)

    embedding_backend: str = "none"
    embedding_model_path: Path | None = None
    min_similarity: float = 0.35
    generation_backend: str = "none"
    generation_model: str | None = None
    generation_port: int = 11434
    generation_timeout: float = 60
    max_inflight: int = 16
    max_principal_inflight: int = 4
    body_timeout_seconds: float = 15
    max_documents: int = 100
    max_passages: int = 2048
    audit_log: bool = False

    def __post_init__(self):
        for value, lower, upper in (
            (self.max_inflight, 1, 64),
            (self.max_principal_inflight, 1, self.max_inflight),
            (self.max_documents, 1, 10_000),
            (self.max_passages, 1, 100_000),
        ):
            if not isinstance(value, int) or isinstance(value, bool) or not lower <= value <= upper:
                raise ValueError("Invalid request or corpus budget")
        if not 0.1 <= self.body_timeout_seconds <= 120:
            raise ValueError("Invalid request body deadline")
        if not isinstance(self.audit_log, bool):
            raise ValueError("Invalid audit log setting")
        if self.generation_backend not in {"none", "ollama"}:
            raise ValueError("Invalid generation backend")
        if (self.generation_backend == "ollama") != (self.generation_model is not None):
            raise ValueError("A local generator model is required only for Ollama")
        if self.generation_model is not None and (
            not isinstance(self.generation_model, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}", self.generation_model)
        ):
            raise ValueError("Invalid generator model identifier")
        if not 1 <= self.generation_port <= 65535 or not 1 <= self.generation_timeout <= 120:
            raise ValueError("Invalid local generation settings")
        if self.embedding_backend not in {"none", "hashing", "sentence-transformers"}:
            raise ValueError("Invalid embedding backend")
        if (self.embedding_backend == "sentence-transformers") != (
            self.embedding_model_path is not None
        ):
            raise ValueError("A local model directory is required only for sentence-transformers")
        if not math.isfinite(self.min_similarity) or not 0 < self.min_similarity <= 1:
            raise ValueError("Similarity threshold must be within (0, 1]")
        if self.embedding_model_path is not None:
            object.__setattr__(self, "embedding_model_path", Path(self.embedding_model_path))
        if not 1 <= len(self.keys) <= 128:
            raise ValueError("Configure between 1 and 128 API principals")
        if any(not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", owner) for owner in self.keys):
            raise ValueError(
                "Principal names must be 1–64 ASCII letters, digits, underscores or hyphens"
            )
        if any(
            not isinstance(token, str)
            or len(token) < 32
            or len(token) > 256
            or not token.isascii()
            or not token.isprintable()
            or any(c.isspace() for c in token)
            for token in self.keys.values()
        ):
            raise ValueError(
                "API tokens must be distinct printable ASCII strings of 32–256 characters without spaces"
            )
        if len(set(self.keys.values())) != len(self.keys):
            raise ValueError("API tokens must be unique")
        object.__setattr__(self, "data_dir", Path(self.data_dir))
        object.__setattr__(self, "keys", dict(self.keys))

    @classmethod
    def from_env(cls):
        inline = os.environ.get("DOCINT_API_KEYS")
        keys_file = os.environ.get("DOCINT_API_KEYS_FILE")
        if (inline is None) == (keys_file is None):
            raise ValueError("Set exactly one of DOCINT_API_KEYS or DOCINT_API_KEYS_FILE")
        try:
            if keys_file is not None:
                with Path(keys_file).open("rb") as stream:
                    raw = stream.read(MAX_KEYS_FILE_BYTES + 1)
            else:
                raw = inline.encode("utf-8")
            if len(raw) > MAX_KEYS_FILE_BYTES:
                raise ValueError("API key configuration too large")
            keys = json.loads(raw, object_pairs_hook=_unique_principals)
        except (OSError, UnicodeError, json.JSONDecodeError):
            raise ValueError("Unable to read API key configuration") from None
        if not isinstance(keys, dict):
            raise ValueError("DOCINT_API_KEYS must be a JSON object")
        audit = os.environ.get("DOCINT_AUDIT_LOG", "0")
        if audit not in {"0", "1"}:
            raise ValueError("DOCINT_AUDIT_LOG must be 0 or 1")
        return cls(
            Path(os.environ.get("DOCINT_DATA_DIR", ".docint-data")),
            keys,
            os.environ.get("DOCINT_EMBEDDING_BACKEND", "none"),
            Path(os.environ["DOCINT_EMBEDDING_MODEL_PATH"])
            if os.environ.get("DOCINT_EMBEDDING_MODEL_PATH")
            else None,
            float(os.environ.get("DOCINT_MIN_SIMILARITY", "0.35")),
            os.environ.get("DOCINT_GENERATION_BACKEND", "none"),
            os.environ.get("DOCINT_GENERATION_MODEL") or None,
            int(os.environ.get("DOCINT_GENERATION_PORT", "11434")),
            float(os.environ.get("DOCINT_GENERATION_TIMEOUT", "60")),
            int(os.environ.get("DOCINT_MAX_INFLIGHT", "16")),
            int(os.environ.get("DOCINT_MAX_PRINCIPAL_INFLIGHT", "4")),
            float(os.environ.get("DOCINT_BODY_TIMEOUT", "15")),
            int(os.environ.get("DOCINT_MAX_DOCUMENTS", "100")),
            int(os.environ.get("DOCINT_MAX_PASSAGES", "2048")),
            audit == "1",
        )

    def principal_for_token(self, token: str) -> str | None:
        if not token.isascii() or len(token) > 256:
            return None
        match = None
        for principal, expected in self.keys.items():
            if secrets.compare_digest(token, expected):
                match = principal
        return match
