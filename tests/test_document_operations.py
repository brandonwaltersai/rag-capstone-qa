import asyncio
import hashlib
import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from starlette.responses import JSONResponse

from document_intelligence.api import create_app
from document_intelligence.backup import backup
from document_intelligence.ingest import Section
from document_intelligence.operations import OperationalMiddleware, OperationalState
from document_intelligence.settings import MAX_REQUEST_BYTES, Settings
from document_intelligence.store import DocumentStore, QuotaExceeded

ALICE = {"Authorization": "Bearer " + "a" * 40}
BOB = {"Authorization": "Bearer " + "b" * 40}
KEYS = {"alice": "a" * 40, "bob": "b" * 40}


class OperationalApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_secret_file_and_conflict(self):
        path = self.root / "keys.json"
        path.write_text(json.dumps(KEYS))
        with patch.dict(os.environ, {"DOCINT_API_KEYS_FILE": str(path)}, clear=True):
            self.assertEqual(Settings.from_env().keys, KEYS)
        with patch.dict(
            os.environ,
            {"DOCINT_API_KEYS_FILE": str(path), "DOCINT_API_KEYS": json.dumps(KEYS)},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                Settings.from_env()
        path.write_text('{"alice":"a","alice":"b"}')
        with patch.dict(os.environ, {"DOCINT_API_KEYS_FILE": str(path)}, clear=True):
            with self.assertRaises(ValueError):
                Settings.from_env()
        path.write_bytes(b"x" * (64 * 1024 + 1))
        with patch.dict(os.environ, {"DOCINT_API_KEYS_FILE": str(path)}, clear=True):
            with self.assertRaises(ValueError):
                Settings.from_env()

    def test_quota_and_deletion_release_with_isolation(self):
        settings = Settings(self.root, KEYS, max_documents=1, max_passages=3)
        with TestClient(create_app(settings)) as client:

            def add(headers):
                return client.post(
                    "/v1/documents",
                    headers=headers,
                    json={"title": "Manual", "text": "Rotor maintenance."},
                )

            first = add(ALICE)
            self.assertEqual(first.status_code, 201)
            self.assertEqual(add(ALICE).status_code, 409)
            self.assertEqual(add(BOB).status_code, 201)
            self.assertEqual(
                client.delete("/v1/documents/" + first.json()["id"], headers=ALICE).status_code, 204
            )
            self.assertEqual(add(ALICE).status_code, 201)

    def test_passage_quota_atomic_under_concurrent_writes(self):
        store = DocumentStore(self.root, "alice", max_documents=100, max_passages=2)

        def add(i):
            try:
                store.add(str(i), "text", [Section("one", "synthetic"), Section("two", "test")])
                return True
            except QuotaExceeded:
                return False

        with ThreadPoolExecutor(max_workers=4) as pool:
            accepted = list(pool.map(add, range(8)))
        self.assertEqual(sum(accepted), 1)
        self.assertEqual(len(store.list(100, 0)), 1)
        with store.connection() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM passages").fetchone()[0], 2)

    def test_per_principal_metrics_and_sanitized_logs(self):
        settings = Settings(self.root, KEYS, audit_log=True)
        with (
            TestClient(create_app(settings)) as client,
            self.assertLogs("docint.operations", level="WARNING") as logs,
        ):
            self.assertEqual(client.get("/v1/operations").status_code, 401)
            response = client.post(
                "/v1/documents",
                headers=ALICE,
                json={"title": "PRIVATE TITLE", "text": "PRIVATE TEXT"},
            )
            self.assertEqual(response.status_code, 201)
            self.assertRegex(response.headers["x-request-id"], r"^[a-f0-9]{32}$")
            self.assertEqual(response.headers["cache-control"], "no-store")
            client.post(
                "/v1/query?private=secret", headers=ALICE, json={"question": "PRIVATE TEXT"}
            )
            bob = client.get("/v1/operations", headers=BOB).json()
            alice = client.get("/v1/operations", headers=ALICE).json()
            self.assertEqual(bob["completed_requests"], 0)
            self.assertEqual(alice["route_counts"], {"documents": 1, "query": 1})
            self.assertEqual(alice["status_classes"], {"2xx": 2})
            self.assertEqual(alice["scope"], "current_principal_process_lifetime")
        joined = "\n".join(logs.output)
        for prohibited in ("PRIVATE", "secret", "alice", KEYS["alice"], response.json()["id"]):
            self.assertNotIn(prohibited, joined)
        self.assertIn('"route":"query"', joined)

    def test_consistent_backup_recovery_and_no_overwrite(self):
        data = self.root / "data"
        store = DocumentStore(data, "alice")
        doc = store.add("Synthetic manual", "text", [Section("text", "Rotor maintenance.")])
        output = self.root / "isolated-snapshot"
        result = backup(data, "alice", output)
        destination = output / result["backup_file"]
        self.assertEqual(result["sha256"], hashlib.sha256(destination.read_bytes()).hexdigest())
        self.assertEqual(destination.stat().st_mode & 0o777, 0o600)
        self.assertEqual(result["integrity_check"], "ok")
        with self.assertRaises(FileExistsError):
            backup(data, "alice", output)
        with self.assertRaises(ValueError):
            backup(data, "alice", data)
        store.delete(doc["id"])
        recovered = DocumentStore(output, "alice")
        self.assertEqual(recovered.search("Rotor", 3)[0]["text"], "Rotor maintenance.")
        self.assertEqual(store.search("Rotor", 3), [])

    def test_backup_rejects_public_directory_and_missing_source(self):
        data = self.root / "data"
        DocumentStore(data, "alice")
        public = self.root / "public"
        public.mkdir(mode=0o755)
        with self.assertRaises(ValueError):
            backup(data, "alice", public)
        with self.assertRaises(ValueError):
            backup(data, "missing", self.root / "private")
        self.assertFalse((self.root / "private").exists())


def scope(path="/v1/query", method="POST", principal="alice", extra=()):
    headers = [(b"authorization", ("Bearer " + KEYS[principal]).encode())] if principal else []
    return {"type": "http", "method": method, "path": path, "headers": headers + list(extra)}


async def invoke(middleware, request_scope, messages=(), receive_hook=None):
    iterable = iter(messages)
    results = []

    async def receive():
        if receive_hook:
            return await receive_hook()
        return next(iterable, {"type": "http.disconnect"})

    async def send(message):
        results.append(message)

    await middleware(request_scope, receive, send)
    return results


class RawAsgiTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.settings = Settings(Path(self.tmp.name), KEYS, body_timeout_seconds=0.1)
        self.state = OperationalState(self.settings)
        self.called = []

        async def app(scope, receive, send):
            event = await receive()
            self.called.append(event.get("body", b""))
            await JSONResponse({"status": "ok"})(scope, receive, send)

        self.middleware = OperationalMiddleware(app, self.settings, self.state)

    def tearDown(self):
        self.tmp.cleanup()

    def result(self, messages):
        return messages[0]["status"], dict(messages[0]["headers"])

    async def test_authenticated_before_body_consumption(self):
        async def receive():
            self.fail("Unauthorized body was consumed")

        result = await invoke(self.middleware, scope(principal=None), receive_hook=receive)
        self.assertEqual(self.result(result)[0], 401)
        self.assertEqual(self.called, [])

    async def test_actual_body_count_and_replay(self):
        request = scope(extra=[(b"content-length", b"4")])
        result = await invoke(
            self.middleware,
            request,
            [
                {"type": "http.request", "body": b"ab", "more_body": True},
                {"type": "http.request", "body": b"cd", "more_body": False},
            ],
        )
        status, headers = self.result(result)
        self.assertEqual(status, 200)
        self.assertEqual(self.called, [b"abcd"])
        self.assertEqual(headers[b"cache-control"], b"no-store")
        self.assertIn(b"x-request-id", headers)

    async def test_declared_length_mismatch_and_oversized_actual_bytes(self):
        for header, body, expected in [
            ("2", b"abc", 400),
            ("4", b"abc", 400),
            ("1", b"x" * (MAX_REQUEST_BYTES + 1), 413),
        ]:
            request = scope(extra=[(b"content-length", header.encode())])
            response = await invoke(
                self.middleware, request, [{"type": "http.request", "body": body}]
            )
            self.assertEqual(self.result(response)[0], expected)
        self.assertEqual(self.called, [])

    async def test_bad_framing_headers(self):
        cases = [
            ([], 411),
            ([(b"content-length", b"+1")], 400),
            ([(b"content-length", b"1"), (b"content-length", b"1")], 400),
            ([(b"content-length", b"1"), (b"transfer-encoding", b"chunked")], 400),
            ([(b"content-length", str(MAX_REQUEST_BYTES + 1).encode())], 413),
        ]
        for headers, expected in cases:
            response = await invoke(self.middleware, scope(extra=headers))
            self.assertEqual(self.result(response)[0], expected)
        self.assertEqual(self.called, [])

    async def test_body_deadline_and_slot_released(self):
        async def slow():
            await asyncio.sleep(0.3)
            return {"type": "http.request", "body": b"x"}

        request = scope(extra=[(b"content-length", b"1")])
        result = await invoke(self.middleware, request, receive_hook=slow)
        self.assertEqual(self.result(result)[0], 408)
        result = await invoke(self.middleware, request, [{"type": "http.request", "body": b"x"}])
        self.assertEqual(self.result(result)[0], 200)

    async def test_client_disconnect_does_not_consume_slot(self):
        request = scope(extra=[(b"content-length", b"1")])
        self.assertEqual(await invoke(self.middleware, request, [{"type": "http.disconnect"}]), [])
        result = await invoke(self.middleware, request, [{"type": "http.request", "body": b"x"}])
        self.assertEqual(self.result(result)[0], 200)

    async def test_concurrency_rejection_principal_and_global(self):
        config = Settings(Path(self.tmp.name), KEYS, max_inflight=2, max_principal_inflight=1)
        state = OperationalState(config)
        entered = {"alice": asyncio.Event(), "bob": asyncio.Event()}
        release = asyncio.Event()

        async def blocking(scope, receive, send):
            entered[scope["state"]["docint_principal"]].set()
            await release.wait()
            await JSONResponse({"ok": True})(scope, receive, send)

        middleware = OperationalMiddleware(blocking, config, state)
        alice = asyncio.create_task(invoke(middleware, scope(path="/v1/query", method="GET")))
        await entered["alice"].wait()
        denied = await invoke(middleware, scope(path="/v1/query", method="GET"))
        self.assertEqual(self.result(denied)[0], 429)
        self.assertEqual(self.result(denied)[1][b"retry-after"], b"1")
        bob = asyncio.create_task(
            invoke(middleware, scope(path="/v1/query", method="GET", principal="bob"))
        )
        await entered["bob"].wait()
        denied_global = await invoke(
            middleware, scope(path="/health", method="GET", principal=None)
        )
        self.assertEqual(self.result(denied_global)[0], 429)
        release.set()
        self.assertEqual(self.result(await alice)[0], 200)
        self.assertEqual(self.result(await bob)[0], 200)
        self.assertEqual(
            self.result(await invoke(middleware, scope(path="/v1/query", method="GET")))[0], 200
        )

    async def test_unhandled_error_is_sanitized(self):
        async def broken(scope, receive, send):
            raise RuntimeError("PRIVATE EXCEPTION CONTENT")

        middleware = OperationalMiddleware(broken, self.settings, self.state)
        response = await invoke(middleware, scope(method="GET"))
        self.assertEqual(self.result(response)[0], 500)
        self.assertNotIn(b"PRIVATE", response[1]["body"])


if __name__ == "__main__":
    unittest.main()
