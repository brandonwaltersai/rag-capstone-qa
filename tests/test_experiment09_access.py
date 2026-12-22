import secrets
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from document_intelligence.api import create_app
from document_intelligence.settings import Settings


class AccessTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        a, b = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        self.a = {"Authorization": "Bearer " + a}
        self.b = {"Authorization": "Bearer " + b}
        self.client = self.enterContext(
            TestClient(create_app(Settings(Path(self.directory.name), {"alpha": a, "beta": b})))
        )

    def test_missing_and_invalid_credentials(self):
        for headers in ({}, {"Authorization": "Bearer " + secrets.token_urlsafe(32)}):
            for path in ("/v1/documents", "/v1/capabilities", "/v1/operations", "/ready"):
                self.assertEqual(self.client.get(path, headers=headers).status_code, 401)
            self.assertEqual(
                self.client.post(
                    "/v1/query", headers=headers, json={"question": "Cedar"}
                ).status_code,
                401,
            )
            self.assertEqual(
                self.client.post(
                    "/v1/documents",
                    headers=headers,
                    json={"title": "Denied", "text": "Denied content"},
                ).status_code,
                401,
            )

    def test_cross_principal_isolation(self):
        r = self.client.post(
            "/v1/documents",
            headers=self.a,
            json={"title": "Private control", "text": "Cedar confidential inspection record."},
        )
        self.assertEqual(r.status_code, 201)
        doc = r.json()["id"]
        self.assertEqual(self.client.get("/v1/documents", headers=self.b).json()["documents"], [])
        q = {"question": "Cedar confidential inspection record"}
        self.assertEqual(
            self.client.post("/v1/query", headers=self.b, json=q).json()["evidence"], []
        )
        self.assertEqual(
            self.client.delete("/v1/documents/" + doc, headers=self.b).status_code, 404
        )
        self.assertTrue(self.client.post("/v1/query", headers=self.a, json=q).json()["evidence"])
        self.assertEqual(
            self.client.delete("/v1/documents/" + doc, headers=self.a).status_code, 204
        )
