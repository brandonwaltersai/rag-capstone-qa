import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from document_intelligence.api import create_app
from document_intelligence.benchmark import run, score_case
from document_intelligence.ingest import Section
from document_intelligence.retrieval import (
    MAX_VECTOR_PASSAGES,
    HashingEncoder,
    LocalSentenceEncoder,
    RetrievalUnavailable,
    reciprocal_rank_fusion,
    vector_rank,
)
from document_intelligence.settings import Settings
from document_intelligence.store import DocumentStore

ALICE = {"Authorization": "Bearer " + "a" * 40}
BOB = {"Authorization": "Bearer " + "b" * 40}
FIXTURE = Path(__file__).resolve().parents[1] / "eval/document_intelligence/fixtures.json"


class TrackingEncoder:
    """Deterministic test double; its outputs are not semantic quality evidence."""

    name = "test-double"

    def __init__(self):
        self.calls = []

    def encode(self, texts):
        self.calls.append(list(texts))
        return [
            [1.0, 0.0]
            if any(token in text.lower() for token in ("bicycle", "bike"))
            else [0.0, 1.0]
            for text in texts
        ]


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.settings = Settings(Path(self.tmp.name), {"alice": "a" * 40, "bob": "b" * 40})
        self.encoder = TrackingEncoder()
        self.client = TestClient(create_app(self.settings, provider=self.encoder))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def add(self, title, text, headers=ALICE):
        response = self.client.post(
            "/v1/documents", headers=headers, json={"title": title, "text": text}
        )
        self.assertEqual(response.status_code, 201)
        return response.json()

    def query(self, mode, text="bike", headers=ALICE):
        return self.client.post(
            "/v1/query",
            headers=headers,
            json={"question": text, "retrieval_mode": mode, "top_k": 3},
        )

    def test_vector_and_hybrid_return_exact_citations(self):
        doc = self.add("Workshop", "The bicycle workshop loans tools.")
        self.assertEqual(self.query("lexical").json()["evidence"], [])
        for mode in ("vector", "hybrid"):
            result = self.query(mode).json()
            self.assertEqual(result["retrieval_mode"], mode)
            self.assertEqual(result["evidence"][0]["citation_id"], doc["id"] + ":1")
            self.assertEqual(result["evidence"][0]["text"], "The bicycle workshop loans tools.")
            self.assertIsNone(result["answer"])
            self.assertFalse(result["generated"])

    def test_cross_principal_encoder_input_and_deletion(self):
        doc = self.add("Alice", "The bicycle belongs to Alice.")
        self.add("Bob", "Bob's bicycle is separate.", BOB)
        for mode in ("vector", "hybrid"):
            result = self.query(mode).json()
            self.assertEqual([e["title"] for e in result["evidence"]], ["Alice"])
            self.assertTrue(all("Bob" not in text for text in self.encoder.calls[-1]))
        self.assertEqual(
            self.client.delete("/v1/documents/" + doc["id"], headers=ALICE).status_code, 204
        )
        self.assertEqual(self.query("vector").json()["evidence"], [])
        self.assertEqual(self.query("hybrid", headers=BOB).json()["evidence"][0]["title"], "Bob")

    def test_unconfigured_backend_does_not_silently_fallback(self):
        self.add("Manual", "Bicycle repairs.")
        with TestClient(create_app(self.settings)) as client:
            for mode in ("vector", "hybrid"):
                response = client.post(
                    "/v1/query", headers=ALICE, json={"question": "bicycle", "retrieval_mode": mode}
                )
                self.assertEqual(response.status_code, 503)
            self.assertEqual(
                client.post("/v1/query", headers=ALICE, json={"question": "bicycle"}).status_code,
                200,
            )

    def test_provider_error_returns_generic_failure(self):
        self.add("Manual", "Bicycle repairs.")
        with patch.object(self.encoder, "encode", side_effect=RuntimeError("private text")):
            response = self.query("hybrid", "bicycle")
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("private text", response.text)

    def test_vector_path_requires_auth(self):
        response = self.query("vector", headers={})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.encoder.calls, [])

    def test_invalid_retrieval_mode(self):
        self.assertEqual(self.query("arbitrary").status_code, 422)

    def test_no_candidate_score_above_threshold(self):
        self.add("Manual", "Telescope calibration.")
        self.assertEqual(self.query("vector").json()["evidence"], [])

    def test_passage_limit_is_fail_closed_not_truncation(self):
        store = DocumentStore(Path(self.tmp.name), "alice")
        store.add(
            "Large",
            "synthetic",
            [Section(str(i), "bicycle") for i in range(MAX_VECTOR_PASSAGES + 1)],
        )
        self.assertEqual(self.query("hybrid", "bicycle").status_code, 503)
        self.assertEqual(self.encoder.calls, [])
        self.assertEqual(self.query("lexical", "bicycle").status_code, 200)

    def test_malformed_embeddings_fail_closed(self):
        passages = [{"citation_id": "x", "title": "x", "text": "bike"}]
        for output in (
            [[1, 0]],
            [[1, 0], [1]],
            [[1, 0], [float("nan"), 1]],
            [[1] * 4097, [1] * 4097],
        ):
            with self.subTest(output_type=len(output)):
                with self.assertRaises(RetrievalUnavailable):
                    vector_rank("bike", passages, SimpleNamespace(encode=lambda _: output), 0.35)

    def test_fusion_deduplicates_and_promotes_agreement(self):
        a, b, c = ({"citation_id": i, "title": i} for i in "abc")
        self.assertEqual(reciprocal_rank_fusion([a, b], [c, b], 3), [b, a, c])

    def test_real_hashing_baseline(self):
        with TestClient(
            create_app(
                Settings(Path(self.tmp.name), self.settings.keys, embedding_backend="hashing")
            )
        ) as client:
            self.add("Manual", "Rotor inspection.")
            result = client.post(
                "/v1/query",
                headers=ALICE,
                json={"question": "rotors inspection", "retrieval_mode": "vector"},
            )
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json()["evidence"][0]["title"], "Manual")

    def test_local_model_constructor_requests_offline_trusted_behavior(self):
        constructor = Mock()
        package = SimpleNamespace(SentenceTransformer=constructor)
        with patch.dict(sys.modules, {"sentence_transformers": package}):
            LocalSentenceEncoder(Path(self.tmp.name))
        constructor.assert_called_once_with(
            str(Path(self.tmp.name).resolve()),
            device="cpu",
            local_files_only=True,
            trust_remote_code=False,
        )

    def test_scoring_positive_negative_and_rank(self):
        self.assertEqual(
            score_case(["wrong", "gold"], ["gold", "other"], 3),
            {"precision_at_k": 1 / 3, "recall_at_k": 0.5, "reciprocal_rank": 0.5, "hit": True},
        )
        self.assertEqual(score_case([], [], 3), {"negative_retrieval": False})
        self.assertEqual(score_case(["wrong"], [], 3), {"negative_retrieval": True})

    def test_benchmark_reproducible_without_model_download(self):
        report = run(FIXTURE, HashingEncoder())
        again = run(FIXTURE, HashingEncoder())
        self.assertEqual((report["positive_count"], report["negative_count"]), (14, 4))
        self.assertEqual(report["fixture_sha256"], again["fixture_sha256"])
        for mode, result in report["results"].items():
            self.assertEqual(
                [c["ranked"] for c in result["cases"]],
                [c["ranked"] for c in again["results"][mode]["cases"]],
            )
            self.assertTrue(0 <= result["recall_at_k"] <= 1)

    def test_invalid_vector_config(self):
        for kwargs in (
            {"embedding_backend": "invalid"},
            {"embedding_backend": "sentence-transformers"},
            {"min_similarity": float("nan")},
            {"min_similarity": 0},
        ):
            with self.assertRaises(ValueError):
                Settings(Path(self.tmp.name), self.settings.keys, **kwargs)


if __name__ == "__main__":
    unittest.main()
