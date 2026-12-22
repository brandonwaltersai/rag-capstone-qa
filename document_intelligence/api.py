"""Local API factory: authenticated document ingestion and cited extractive retrieval."""

from pathlib import PurePath
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator

from .generation import (
    GenerationProvider,
    GenerationUnavailable,
    answer_question,
    make_generation_provider,
)
from .ingest import InvalidDocument, extract_file, extract_text
from .operations import OperationalMiddleware, OperationalState
from .retrieval import EmbeddingProvider, RetrievalUnavailable, make_provider
from .settings import MAX_TEXT_CHARS, MAX_UPLOAD_BYTES, Settings
from .store import DocumentStore, QuotaExceeded
from .web import benchmark_summary, workspace_asset, workspace_page


class TextDocument(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        value = value.strip()
        if not value or any(ord(c) < 32 for c in value):
            raise ValueError("Title must be printable and nonempty")
        return value


class SearchRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1_000)
    top_k: int = Field(default=5, ge=1, le=10)
    retrieval_mode: Literal["lexical", "vector", "hybrid"] = "lexical"

    @field_validator("question")
    @classmethod
    def clean_question(cls, value):
        if not value.strip():
            raise ValueError("Question must not be blank")
        return value.strip()


def create_app(
    settings: Settings | None = None,
    *,
    provider: EmbeddingProvider | None = None,
    generator: GenerationProvider | None = None,
) -> FastAPI:
    config = settings or Settings.from_env()
    if provider is None:
        provider = make_provider(config.embedding_backend, config.embedding_model_path)
    if generator is None:
        generator = make_generation_provider(
            config.generation_backend,
            config.generation_model,
            config.generation_port,
            config.generation_timeout,
        )
    app = FastAPI(
        title="Document Intelligence — Local Reference",
        version="0.5.0",
        docs_url="/docs",
        redoc_url=None,
    )
    bearer = HTTPBearer(auto_error=False)
    operational = OperationalState(config)
    app.add_middleware(OperationalMiddleware, settings=config, state=operational)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Default validation output may echo document text; return a generic error.
        return JSONResponse(status_code=422, content={"detail": "Invalid request fields"})

    def authenticated(
        request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)
    ):
        principal = getattr(request.state, "docint_principal", None) if credentials else None
        if principal is None:
            raise HTTPException(
                401, "Authentication required", headers={"WWW-Authenticate": "Bearer"}
            )
        return principal

    def get_store(principal: str = Depends(authenticated)):
        return DocumentStore(config.data_dir, principal, config.max_documents, config.max_passages)

    @app.get("/", include_in_schema=False)
    def workspace():
        return workspace_page()

    @app.get("/workspace-assets/{name}", include_in_schema=False)
    def asset(name: str):
        return workspace_asset(name)

    @app.get("/v1/capabilities")
    def capabilities(principal: str = Depends(authenticated)):
        return {
            "retrieval_modes": ["lexical", "vector", "hybrid"]
            if provider is not None
            else ["lexical"],
            "model_answer_configured": generator is not None,
            "limits": {
                "upload_bytes": MAX_UPLOAD_BYTES,
                "top_k": 10,
                "text_chars": MAX_TEXT_CHARS,
                "documents": config.max_documents,
                "indexed_passages": config.max_passages,
            },
        }

    @app.get("/v1/evaluation")
    def evaluation(principal: str = Depends(authenticated)):
        # Frozen synthetic report only; never runs evaluation over the user's corpus.
        return benchmark_summary()

    @app.get("/v1/operations")
    def operations(principal: str = Depends(authenticated)):
        return operational.snapshot(principal)

    @app.get("/health")
    def health():
        return {"status": "ok", "mode": "local-extractive"}

    @app.get("/ready")
    def ready(store: DocumentStore = Depends(get_store)):
        with store.connection() as conn:
            conn.execute("SELECT count(*) FROM docs").fetchone()
        return {"status": "ready"}

    @app.post("/v1/documents", status_code=201)
    def add_text(doc: TextDocument, store: DocumentStore = Depends(get_store)):
        try:
            return store.add(doc.title, "text", extract_text(doc.text))
        except QuotaExceeded:
            raise HTTPException(409, "Document or indexed-passage budget exceeded") from None
        except InvalidDocument as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/v1/documents/upload", status_code=201)
    def upload(file: Annotated[UploadFile, File()], store: DocumentStore = Depends(get_store)):
        try:
            data = file.file.read(MAX_UPLOAD_BYTES + 1)
        finally:
            file.file.close()
        # The supplied filename is display metadata only, not a filesystem path.
        title = PurePath((file.filename or "document").replace("\\", "/")).name
        try:
            sections = extract_file(title, data)
            safe_title = "".join(c for c in title if c.isprintable())[:200] or "document"
            return store.add(safe_title, PurePath(title).suffix.lower().lstrip("."), sections)
        except QuotaExceeded:
            raise HTTPException(409, "Document or indexed-passage budget exceeded") from None
        except InvalidDocument as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/v1/documents")
    def list_docs(
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0),
        store: DocumentStore = Depends(get_store),
    ):
        return {"documents": store.list(limit, offset)}

    @app.delete("/v1/documents/{doc_id}", status_code=204)
    def delete(doc_id: str, store: DocumentStore = Depends(get_store)):
        if not store.delete(doc_id):
            raise HTTPException(404, "Document not found")

    @app.post("/v1/query")
    def query(request: SearchRequest, store: DocumentStore = Depends(get_store)):
        try:
            evidence = store.search(
                request.question,
                request.top_k,
                request.retrieval_mode,
                provider,
                config.min_similarity,
            )
        except RetrievalUnavailable:
            raise HTTPException(503, "Requested retrieval mode unavailable") from None
        # Only quote indexed text. No remote inference; no semantic entailment claim.
        return {
            "status": "evidence_found" if evidence else "insufficient_evidence",
            "mode": "extractive",
            "retrieval_mode": request.retrieval_mode,
            "evidence": evidence,
            "answer": None,
            "generated": False,
        }

    @app.post("/v1/answer")
    def answer(request: SearchRequest, store: DocumentStore = Depends(get_store)):
        if generator is None:
            raise HTTPException(503, "Local generation unavailable")
        try:
            evidence = store.search(
                request.question,
                request.top_k,
                request.retrieval_mode,
                provider,
                config.min_similarity,
            )
        except RetrievalUnavailable:
            raise HTTPException(503, "Requested retrieval mode unavailable") from None
        try:
            result = answer_question(request.question, evidence, generator)
        except GenerationUnavailable:
            raise HTTPException(503, "Local generation unavailable") from None
        return {**result, "retrieval_mode": request.retrieval_mode}

    return app
