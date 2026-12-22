"""Bounded extractors and source-preserving chunking for local trusted files."""

import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePath
from zipfile import BadZipFile, ZipFile

from .settings import MAX_PDF_PAGES, MAX_TEXT_CHARS, MAX_UPLOAD_BYTES

# Longest sentence that may be quoted. Pieces of longer sentences are kept above
# this length so that they can be searched but never pass as whole sentences.
MAX_QUOTE_CHARS = 900
_BOUNDARY = re.compile(r"(?<=[.!?])\s+|\n+")
_GAP = re.compile(r"(?<=\S)\s+(?=\S)")
_LIST_ITEM = re.compile(r"\s*(?:[-*+]\s|[\u2022\u25aa\u25e6#>|]|\(?(?:\d{1,3}|[A-Za-z])[.)]\s)")
_MIN_WRAPPED_LINE = 40


class InvalidDocument(ValueError):
    """Unsupported, malformed or oversized input."""


@dataclass(frozen=True)
class Section:
    location: str
    text: str


def join_wrapped_lines(text: str) -> str:
    """Replace line breaks inside a sentence with a space.

    PDF text and hard-wrapped files break lines mid-sentence, and a line break
    otherwise ends a quotable unit. Headings, lists and paragraphs keep theirs.
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    joined = [lines[0]]
    previous = lines[0].strip()
    for line in lines[1:]:
        current = line.strip()
        wrapped = (
            previous
            and current
            and previous[-1] not in ".!?:"
            and not _LIST_ITEM.match(line)
            and (current[0].islower() or len(previous) >= _MIN_WRAPPED_LINE)
        )
        joined.append((" " if wrapped else "\n") + line)
        previous = current
    return "".join(joined)


def _validate(sections: list[Section]) -> list[Section]:
    total = 0
    clean = []
    for section in sections:
        text = join_wrapped_lines(section.text).strip()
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
        raise InvalidDocument("Unsupported file type; use a TXT, MD, PDF or DOCX file")
    except InvalidDocument:
        raise
    except (UnicodeError, BadZipFile):
        raise InvalidDocument("Invalid or unsupported document encoding") from None
    except Exception:
        # Parser details and input content must not be returned to callers.
        raise InvalidDocument("Document could not be parsed") from None


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """Start and end of each sentence or line, without surrounding whitespace."""
    edges = [0]
    for match in _BOUNDARY.finditer(text):
        edges.extend(match.span())
    edges.append(len(text))
    spans = []
    for start, end in zip(edges[::2], edges[1::2], strict=True):
        unit = text[start:end]
        if unit.strip():
            spans.append((start + len(unit) - len(unit.lstrip()), start + len(unit.rstrip())))
    return spans


def _split_long_sentence(text: str, minimum: int):
    """Split at spaces into pieces that are all longer than ``minimum``."""
    while len(text) > 2 * (minimum + 1):
        gap = _GAP.search(text, minimum + 1)
        end, start = gap.span() if gap and gap.start() <= 2 * minimum else (minimum + 2,) * 2
        if len(text) - start <= minimum:
            break
        yield text[:end]
        text = text[start:]
    yield text


def chunk_sections(sections: list[Section], max_chars=MAX_QUOTE_CHARS, overlap=120):
    """Split long sections between sentences, repeating up to ``overlap`` characters.

    Every chunk holds whole sentences, or one piece of a sentence too long to quote.
    """
    if not 0 <= overlap < max_chars:
        raise ValueError("Require 0 <= overlap < max_chars")
    for section in sections:
        text = section.text
        pending: list[tuple[int, int]] = []
        for start, end in sentence_spans(text):
            if pending and end - pending[0][0] > max_chars:
                yield Section(section.location, text[pending[0][0] : pending[-1][1]])
                # Repeat trailing sentences for context when they fit.
                pending = [
                    span
                    for span in pending
                    if pending[-1][1] - span[0] <= overlap and end - span[0] <= max_chars
                ]
            if end - start > max_chars:
                for piece in _split_long_sentence(text[start:end], max(max_chars, MAX_QUOTE_CHARS)):
                    yield Section(section.location, piece)
                pending = []
            else:
                pending.append((start, end))
        if pending:
            yield Section(section.location, text[pending[0][0] : pending[-1][1]])
