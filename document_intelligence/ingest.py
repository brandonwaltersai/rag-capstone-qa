"""Bounded extractors and source-preserving chunking for local trusted files."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePath
from zipfile import ZipFile, BadZipFile
from .settings import MAX_UPLOAD_BYTES, MAX_TEXT_CHARS, MAX_PDF_PAGES

class InvalidDocument(ValueError):
    """Unsupported, malformed or oversized input."""

@dataclass(frozen=True)
class Section:
    location: str
    text: str

def _validate(sections: list[Section]) -> list[Section]:
    total = 0
    clean = []
    for section in sections:
        text = section.text.strip()
        if not text:
            continue
        if "\x00" in text:
            raise InvalidDocument("Document contains unsupported null characters")
        total += len(text)
        if total > MAX_TEXT_CHARS:
            raise InvalidDocument("Extracted text exceeds the character limit")
        clean.append(Section(section.location, text))
    if not clean:
        raise InvalidDocument("No extractable text; scanned PDFs require OCR")
    return clean

def extract_text(text: str) -> list[Section]:
    return _validate([Section("text", text)])

def extract_file(filename: str, data: bytes) -> list[Section]:
    if not data or len(data) > MAX_UPLOAD_BYTES:
        raise InvalidDocument("File is empty or exceeds the upload size limit")
    suffix = PurePath(filename).suffix.lower()
    try:
        if suffix in {".txt", ".md"}:
            return _validate([Section("text", data.decode("utf-8-sig"))])
        if suffix == ".pdf":
            if not data.startswith(b"%PDF-"):
                raise InvalidDocument("File does not have a valid PDF signature")
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise InvalidDocument("Encrypted PDFs are not supported")
            if len(reader.pages) > MAX_PDF_PAGES:
                raise InvalidDocument("PDF exceeds the page limit")
            sections = []
            total = 0
            for i, page in enumerate(reader.pages, 1):
                text = page.extract_text() or ""
                total += len(text)
                if total > MAX_TEXT_CHARS:
                    raise InvalidDocument("Extracted text exceeds the character limit")
                sections.append(Section(f"page {i}", text))
            return _validate(sections)
        if suffix == ".docx":
            # Preflight archive expansion before invoking the XML parser.
            with ZipFile(BytesIO(data)) as archive:
                members = archive.infolist()
                if len(members) > 1_000 or sum(m.file_size for m in members) > 20 * 1024 * 1024:
                    raise InvalidDocument("DOCX archive exceeds expansion limits")
                if "word/document.xml" not in archive.namelist():
                    raise InvalidDocument("File is not a Word document")
            from docx import Document
            doc = Document(BytesIO(data))
            sections = [Section(f"paragraph {i}", p.text) for i, p in enumerate(doc.paragraphs, 1)]
            # Paragraph body only in this milestone; tables and images are excluded.
            return _validate(sections)
        raise InvalidDocument("Supported formats: UTF-8 TXT, MD, PDF and DOCX")
    except InvalidDocument:
        raise
    except (UnicodeError, BadZipFile):
        raise InvalidDocument("Invalid or unsupported document encoding") from None
    except Exception:
        # Parser details and input content must not be returned to callers.
        raise InvalidDocument("Document could not be parsed") from None

def chunk_sections(sections: list[Section], max_chars=900, overlap=120):
    if not 0 <= overlap < max_chars:
        raise ValueError("Require 0 <= overlap < max_chars")
    for section in sections:
        start = 0
        while start < len(section.text):
            end = min(start + max_chars, len(section.text))
            if end < len(section.text):
                boundary = section.text.rfind(" ", start + max_chars // 2, end)
                if boundary > start:
                    end = boundary
            value = section.text[start:end].strip()
            if value:
                yield Section(section.location, value)
            if end == len(section.text):
                break
            start = max(start + 1, end - overlap)
