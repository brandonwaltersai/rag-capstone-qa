import unicodedata
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from document_intelligence.ingest import Section
from document_intelligence.store import DocumentStore


class UnicodeSearchTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.store = DocumentStore(Path(self.directory.name), "alice")

    def found(self, text, query):
        self.store.add("doc", "text", [Section("text", text)])
        return text in [row["text"] for row in self.store.search(query, 10)]

    def test_words_are_found_as_written(self):
        for text, query in (
            ("Die Straße ist gesperrt.", "Straße"),
            ("The \ufb01replace is closed.", "\ufb01replace"),
            ("Depot in \u0130stanbul.", "\u0130stanbul"),
            ("Η ΟΔΟΣ έκλεισε.", "οδος"),
        ):
            with self.subTest(query=query):
                self.assertTrue(self.found(text, query))

    def test_composed_and_decomposed_accents_match(self):
        self.assertTrue(self.found("Send the r\u00e9sum\u00e9s today.", "re\u0301sume\u0301s"))

    def test_composed_and_decomposed_text_match_in_both_directions(self):
        for word in ("\ud55c\uad6d\uc5b4", "r\u00e9sum\u00e9s", "ti\u1ebfng"):
            for stored in ("NFC", "NFD"):
                for typed in ("NFC", "NFD"):
                    with self.subTest(word=word, stored=stored, typed=typed):
                        text = f"{stored} {typed} {unicodedata.normalize(stored, word)}"
                        self.assertTrue(self.found(text, unicodedata.normalize(typed, word)))

    def test_both_spellings_in_one_query_are_searched(self):
        self.store.add("a", "text", [Section("text", "Straße")])
        self.store.add("b", "text", [Section("text", "Strasse")])
        self.assertEqual(len(self.store.search("Strasse Straße", 10)), 2)

    def test_repeated_words_do_not_use_up_the_term_limit(self):
        self.assertTrue(self.found("inverter", "The the THE " * 10 + "inverter"))


if __name__ == "__main__":
    unittest.main()
