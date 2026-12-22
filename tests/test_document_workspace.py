import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from document_intelligence.api import create_app
from document_intelligence.benchmark import run
from document_intelligence.retrieval import HashingEncoder
from document_intelligence.settings import Settings

FIXTURE = Path(__file__).resolve().parents[1] / "eval/document_intelligence/fixtures.json"
AUTH = {"Authorization": "Bearer " + "a" * 40}


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.settings = Settings(Path(self.tmp.name), {"alice": "a" * 40})
        self.client = TestClient(create_app(self.settings))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def test_shell_csp_no_external_assets_and_cache(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Document Intelligence", response.text)
        csp = response.headers["content-security-policy"]
        for rule in (
            "default-src 'none'",
            "script-src 'self'",
            "connect-src 'self'",
            "frame-ancestors 'none'",
        ):
            self.assertIn(rule, csp)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertNotIn("unsafe-inline", csp)
        self.assertNotIn("http://", response.text)
        self.assertNotIn("https://", response.text)

    def test_assets_are_allowlisted(self):
        for asset, mime in (("workspace.js", "text/javascript"), ("workspace.css", "text/css")):
            response = self.client.get("/workspace-assets/" + asset)
            self.assertEqual(response.status_code, 200)
            self.assertIn(mime, response.headers["content-type"])
            self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        for path in ("benchmark-summary.json", "index.html", "settings.py", "unknown"):
            self.assertEqual(self.client.get("/workspace-assets/" + path).status_code, 404)

    def test_authenticated_capabilities_without_models(self):
        self.assertEqual(self.client.get("/v1/capabilities").status_code, 401)
        caps = self.client.get("/v1/capabilities", headers=AUTH).json()
        self.assertEqual(caps["retrieval_modes"], ["lexical"])
        self.assertFalse(caps["model_answer_configured"])

    def test_capabilities_reflect_configured_providers(self):
        with TestClient(
            create_app(self.settings, provider=HashingEncoder(), generator=object())
        ) as client:
            caps = client.get("/v1/capabilities", headers=AUTH).json()
            self.assertEqual(caps["retrieval_modes"], ["lexical", "vector", "hybrid"])
            self.assertTrue(caps["model_answer_configured"])

    def test_frozen_benchmark_matches_reproducible_metrics(self):
        self.assertEqual(self.client.get("/v1/evaluation").status_code, 401)
        self.client.post(
            "/v1/documents", headers=AUTH, json={"title": "PRIVATE TITLE", "text": "PRIVATE TEXT"}
        )
        response = self.client.get("/v1/evaluation", headers=AUTH)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("PRIVATE", response.text)
        summary = response.json()
        fresh = run(FIXTURE, HashingEncoder())
        self.assertEqual(summary["fixture_sha256"], fresh["fixture_sha256"])
        self.assertEqual(summary["document_count"], 12)
        for mode, metrics in summary["results"].items():
            for metric, value in metrics.items():
                self.assertAlmostEqual(value, fresh["results"][mode][metric])
        self.assertEqual(summary["answer_evaluation"]["status"], "not_run_on_learned_model")


if __name__ == "__main__":
    unittest.main()
