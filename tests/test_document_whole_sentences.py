import json
import random
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from document_intelligence.api import create_app
from document_intelligence.generation import quote_units
from document_intelligence.ingest import (
    MAX_QUOTE_CHARS,
    Section,
    chunk_sections,
    extract_file,
    extract_text,
)
from document_intelligence.settings import Settings
from document_intelligence.store import DocumentStore

WARNING = (
    "It is false that contractors may enter the high voltage room without an "
    "escort from the engineering department."
)


def quotable(sections):
    return {unit for chunk in chunk_sections(sections) for unit in quote_units(chunk.text)}


class WholeSentenceTests(unittest.TestCase):
    def test_no_document_offset_cuts_a_sentence(self):
        for offset in range(1, 1000):
            text = f"{'w' * offset}. {WARNING} " + "Closing remarks follow now. " * 40
            units = set(quote_units(text))
            with self.subTest(offset=offset):
                self.assertEqual(quotable(extract_text(text)), units)

    def test_random_documents_keep_every_quotable_sentence(self):
        source = random.Random(5)
        for _ in range(300):
            text = " ".join(
                " ".join("x" * source.randint(1, 12) for _ in range(source.randint(1, 260)))
                + source.choice(".!?")
                for _ in range(source.randint(1, 12))
            )
            chunks = list(chunk_sections([Section("text", text)]))
            self.assertEqual(
                {u for c in chunks for u in quote_units(c.text)}, set(quote_units(text))
            )
            self.assertLessEqual(set(text.split()), {w for c in chunks for w in c.text.split()})

    def test_pieces_of_an_overlong_sentence_are_searchable_but_not_quotable(self):
        for text in ("word " * 2000 + "end.", "x" * 5000):
            chunks = list(chunk_sections(extract_text(text)))
            self.assertGreater(len(chunks), 1)
            for chunk in chunks:
                self.assertTrue(MAX_QUOTE_CHARS < len(chunk.text) <= 2 * (MAX_QUOTE_CHARS + 1))
                self.assertEqual(quote_units(chunk.text), ())

    def test_wrapped_lines_are_one_sentence(self):
        wrapped = (
            "Site rules\nIt is false that contractors may enter the high\nvoltage room without an "
            "escort from the\nengineering department.\n- Wear gloves\n- Carry a badge\n\nVisitors sign in."
        )
        expected = {"Site rules", WARNING, "- Wear gloves", "- Carry a badge", "Visitors sign in."}
        for ending in ("\n", "\r\n"):
            text = wrapped.replace("\n", ending)
            with self.subTest(ending=ending):
                self.assertEqual(quotable(extract_text(text)), expected)
                self.assertEqual(quotable(extract_file("rules.txt", text.encode())), expected)


class FailureLogTests(unittest.TestCase):
    def test_unexpected_errors_log_their_type_without_content(self):
        with TemporaryDirectory() as directory:
            app = create_app(Settings(Path(directory), {"alice": "a" * 40}))
            with (
                TestClient(app) as client,
                patch.object(DocumentStore, "list", side_effect=OSError("PRIVATE")),
                self.assertLogs("docint.errors", level="ERROR") as logs,
            ):
                response = client.get(
                    "/v1/documents", headers={"Authorization": "Bearer " + "a" * 40}
                )
        self.assertEqual(
            (response.status_code, response.json()), (500, {"detail": "Internal service error"})
        )
        entry = json.loads(logs.records[0].getMessage())
        self.assertEqual((entry["error"], entry["route"]), ("OSError", "documents"))
        self.assertEqual(entry["request_id"], response.headers["x-request-id"])
        self.assertNotIn("PRIVATE", logs.output[0])
        self.assertNotIn("alice", logs.output[0])


if __name__ == "__main__":
    unittest.main()
