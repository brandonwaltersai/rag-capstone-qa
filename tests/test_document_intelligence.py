import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from document_intelligence.api import create_app
from document_intelligence.ingest import Section, chunk_sections
from document_intelligence.settings import MAX_UPLOAD_BYTES, Settings

ALICE = {"Authorization": "Bearer " + "a" * 40}
BOB = {"Authorization": "Bearer " + "b" * 40}


class DocumentIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.settings = Settings(Path(self.tmp.name), {"alice": "a" * 40, "bob": "b" * 40})
        self.client = TestClient(create_app(self.settings))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def add(self, headers=ALICE, text="The solar array uses a 48 volt inverter."):
        result = self.client.post(
            "/v1/documents", json={"title": "Synthetic manual", "text": text}, headers=headers
        )
        self.assertEqual(result.status_code, 201, result.text)
        return result.json()

    def search(self, query, headers=ALICE):
        result = self.client.post("/v1/query", json={"question": query}, headers=headers)
        self.assertEqual(result.status_code, 200, result.text)
        return result.json()

    def test_authentication_required(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/v1/documents").status_code, 401)
        self.assertEqual(self.client.post("/v1/query", json={"question": "solar"}).status_code, 401)
        self.assertEqual(
            self.client.get("/ready", headers={"Authorization": "Bearer denied"}).status_code, 401
        )

    def test_citation_contains_exact_text(self):
        doc = self.add()
        result = self.search("inverter")
        self.assertEqual(result["status"], "evidence_found")
        self.assertFalse(result["generated"])
        self.assertIsNone(result["answer"])
        item = result["evidence"][0]
        self.assertEqual(item["doc_id"], doc["id"])
        self.assertEqual(item["citation_id"], doc["id"] + ":1")
        self.assertEqual(item["text"], "The solar array uses a 48 volt inverter.")

    def test_cross_principal_isolation_and_deletion(self):
        doc = self.add()
        self.add(BOB, "The botanical garden opens at noon.")
        self.assertEqual(self.search("inverter", BOB)["status"], "insufficient_evidence")
        self.assertEqual(self.search("botanical", ALICE)["status"], "insufficient_evidence")
        self.assertEqual(
            self.client.delete("/v1/documents/" + doc["id"], headers=BOB).status_code, 404
        )
        self.assertEqual(
            self.client.delete("/v1/documents/" + doc["id"], headers=ALICE).status_code, 204
        )
        self.assertEqual(self.search("inverter")["evidence"], [])
        self.assertEqual(len(self.client.get("/v1/documents", headers=BOB).json()["documents"]), 1)

    def test_no_evidence_and_invalid_query(self):
        self.add()
        self.assertEqual(self.search("trapezoid")["evidence"], [])
        result = self.client.post("/v1/query", json={"question": "  "}, headers=ALICE)
        self.assertEqual(result.status_code, 422)
        self.assertNotIn("input", result.json())

    def test_fts_syntax_not_executed(self):
        self.add()
        self.assertEqual(self.search('NOT "*" NEAR(unknown)')["evidence"], [])
        self.assertEqual(len(self.search('"inverter" OR nope')["evidence"]), 1)

    def test_upload_text(self):
        result = self.client.post(
            "/v1/documents/upload",
            files={"file": ("manual.md", b"Battery maintenance schedule.")},
            headers=ALICE,
        )
        self.assertEqual(result.status_code, 201, result.text)
        self.assertIn("Battery maintenance", self.search("battery")["evidence"][0]["text"])

    def test_upload_docx_paragraph(self):
        doc = Document()
        doc.add_paragraph("A synthetic heliostat calibration guide.")
        buf = BytesIO()
        doc.save(buf)
        result = self.client.post(
            "/v1/documents/upload", files={"file": ("manual.docx", buf.getvalue())}, headers=ALICE
        )
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(self.search("heliostat")["evidence"][0]["location"], "paragraph 1")

    def test_pdf_text_with_page_citation(self):
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        writer = PdfWriter()
        page = writer.add_blank_page(300, 300)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 20 200 Td (Synthetic rotor inspection.) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(stream)
        buf = BytesIO()
        writer.write(buf)
        result = self.client.post(
            "/v1/documents/upload", files={"file": ("manual.pdf", buf.getvalue())}, headers=ALICE
        )
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(self.search("rotor")["evidence"][0]["location"], "page 1")

    def test_pdf_blank_page_fails_without_ocr(self):
        writer = PdfWriter()
        writer.add_blank_page(100, 100)
        buf = BytesIO()
        writer.write(buf)
        result = self.client.post(
            "/v1/documents/upload", files={"file": ("blank.pdf", buf.getvalue())}, headers=ALICE
        )
        self.assertEqual(result.status_code, 422)

    def test_upload_limits_and_unsupported_format(self):
        for name, data in [
            ("archive.exe", b"abc"),
            ("bad.txt", b"\xff"),
            ("big.txt", b"x" * (MAX_UPLOAD_BYTES + 1)),
        ]:
            result = self.client.post(
                "/v1/documents/upload", files={"file": (name, data)}, headers=ALICE
            )
            self.assertIn(result.status_code, {413, 422})

    def test_docx_expansion_limit(self):
        buf = BytesIO()
        from zipfile import ZIP_DEFLATED

        with ZipFile(buf, "w", ZIP_DEFLATED) as z:
            z.writestr("word/document.xml", "x" * (21 * 1024 * 1024))
        result = self.client.post(
            "/v1/documents/upload", files={"file": ("huge.docx", buf.getvalue())}, headers=ALICE
        )
        self.assertEqual(result.status_code, 422)
        self.assertIn("expansion", result.json()["detail"])

    def test_persistence_across_app_restart(self):
        self.add()
        with TestClient(create_app(self.settings)) as other:
            response = other.post("/v1/query", json={"question": "inverter"}, headers=ALICE)
            self.assertEqual(len(response.json()["evidence"]), 1)

    def test_chunking_preserves_source_and_bounded_size(self):
        chunks = list(
            chunk_sections(
                [Section("page 2", "One short sentence. " * 100)], max_chars=200, overlap=30
            )
        )
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(c.location == "page 2" and len(c.text) <= 200 for c in chunks))

    def test_token_configuration_fail_closed(self):
        with self.assertRaises(ValueError):
            Settings(Path(self.tmp.name), {"alice": "short"})
        with self.assertRaises(ValueError):
            Settings(Path(self.tmp.name), {"alice": "x" * 40, "bob": "x" * 40})


if __name__ == "__main__":
    unittest.main()
