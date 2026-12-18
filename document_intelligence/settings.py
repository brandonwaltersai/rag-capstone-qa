"""Configuration is provided at runtime; keys and documents are never bundled."""
from dataclasses import dataclass, field
import json
import math
import os
from pathlib import Path
import re
import secrets

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024
MAX_TEXT_CHARS = 200_000
MAX_PDF_PAGES = 100

@dataclass(frozen=True)
class Settings:
    data_dir: Path
    keys: dict[str, str] = field(repr=False)

    embedding_backend: str = "none"
    embedding_model_path: Path | None = None
    min_similarity: float = 0.35

    def __post_init__(self):
        if self.embedding_backend not in {"none", "hashing", "sentence-transformers"}:
            raise ValueError("Invalid embedding backend")
        if (self.embedding_backend == "sentence-transformers") != (self.embedding_model_path is not None):
            raise ValueError("A local model directory is required only for sentence-transformers")
        if not math.isfinite(self.min_similarity) or not 0 < self.min_similarity <= 1:
            raise ValueError("Similarity threshold must be within (0, 1]")
        if self.embedding_model_path is not None:
            object.__setattr__(self, "embedding_model_path", Path(self.embedding_model_path))
        if not self.keys:
            raise ValueError("Configure at least one API principal")
        if any(not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", owner) for owner in self.keys):
            raise ValueError("Principal names must be 1–64 ASCII letters, digits, underscores or hyphens")
        if any(not isinstance(token, str) or len(token) < 32 or len(token) > 256
               or not token.isascii() or not token.isprintable() or any(c.isspace() for c in token)
               for token in self.keys.values()):
            raise ValueError("API tokens must be distinct printable ASCII strings of 32–256 characters without spaces")
        if len(set(self.keys.values())) != len(self.keys):
            raise ValueError("API tokens must be unique")
        object.__setattr__(self, "data_dir", Path(self.data_dir))
        object.__setattr__(self, "keys", dict(self.keys))

    @classmethod
    def from_env(cls):
        try:
            keys = json.loads(os.environ["DOCINT_API_KEYS"])
        except (KeyError, json.JSONDecodeError) as exc:
            raise ValueError("Set DOCINT_API_KEYS to a JSON object of principal names and tokens") from exc
        if not isinstance(keys, dict):
            raise ValueError("DOCINT_API_KEYS must be a JSON object")
        return cls(Path(os.environ.get("DOCINT_DATA_DIR", ".docint-data")), keys,
                   os.environ.get("DOCINT_EMBEDDING_BACKEND", "none"),
                   Path(os.environ["DOCINT_EMBEDDING_MODEL_PATH"]) if os.environ.get("DOCINT_EMBEDDING_MODEL_PATH") else None,
                   float(os.environ.get("DOCINT_MIN_SIMILARITY", "0.35")))

    def principal_for_token(self, token: str) -> str | None:
        if not token.isascii() or len(token) > 256:
            return None
        match = None
        for principal, expected in self.keys.items():
            if secrets.compare_digest(token, expected):
                match = principal
        return match
