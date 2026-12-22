import secrets
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from document_intelligence.api import create_app
from document_intelligence.settings import Settings


class BrokenEmbedding:
    def encode(self, texts):
        raise TimeoutError("private embedding diagnostic")


class BrokenGeneration:
    def propose(self, question, evidence):
        raise TimeoutError("private generation diagnostic")


class RecoveryTests(unittest.TestCase):
    def client(self, **kwargs):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        token = secrets.token_urlsafe(32)
        app = create_app(
            Settings(Path(directory), {"alpha": token}, max_inflight=1, max_principal_inflight=1),
            **kwargs,
        )
        client = self.enterContext(TestClient(app, headers={"Authorization": "Bearer " + token}))
        client.post(
            "/v1/documents",
            json={"title": "Control", "text": "The Cedar site requires inspection."},
        ).raise_for_status()
        return client

    def assert_recovered(self, client):
        r = client.post(
            "/v1/query", json={"question": "Cedar inspection", "retrieval_mode": "lexical"}
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["evidence"])

    def test_embedding_failure(self):
        client = self.client(provider=BrokenEmbedding())
        r = client.post(
            "/v1/query", json={"question": "Cedar inspection", "retrieval_mode": "vector"}
        )
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("private embedding diagnostic", r.text)
        self.assert_recovered(client)

    def test_generation_failure(self):
        client = self.client(generator=BrokenGeneration())
        r = client.post(
            "/v1/answer", json={"question": "Cedar inspection", "retrieval_mode": "lexical"}
        )
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("private generation diagnostic", r.text)
        self.assert_recovered(client)

    def test_malformed_request_recovery(self):
        client = self.client()
        r = client.post("/v1/query", content="{", headers={"Content-Type": "application/json"})
        self.assertEqual(r.status_code, 422)
        self.assert_recovered(client)
