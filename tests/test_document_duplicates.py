import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from document_intelligence.ingest import extract_text
from document_intelligence.store import DocumentStore


class DuplicateDocumentTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.store = DocumentStore(self.root, "alice")

    def add(self, title, text, store=None):
        return (store or self.store).add(title, "text", extract_text(text))

    def test_copy_is_added_and_names_the_existing_document(self):
        text = "One short sentence. " * 100
        self.assertIsNone(self.add("Original", text)["duplicate_of"])
        self.assertEqual(self.add("Copy", text)["duplicate_of"], "Original")
        self.assertEqual(len(self.store.list(10, 0)), 2)

    def test_different_text_is_not_a_copy(self):
        self.add("Original", "One short sentence. " * 100)
        self.assertIsNone(
            self.add("Edited", "One short sentence. " * 99 + "Changed.")["duplicate_of"]
        )
        self.assertIsNone(self.add("Part", "One short sentence.")["duplicate_of"])

    def test_deleted_documents_and_other_principals_are_not_reported(self):
        original = self.add("Original", "Same text.")
        self.assertIsNone(
            self.add("Bob", "Same text.", DocumentStore(self.root, "bob"))["duplicate_of"]
        )
        self.store.delete(original["id"])
        self.assertIsNone(self.add("Again", "Same text.")["duplicate_of"])


if __name__ == "__main__":
    unittest.main()
