"""Nonproduction-only smoke checks against the documented local Compose service."""

import argparse
import http.client
import json
from pathlib import Path
import re
import time


def request(port, path, *, token=None, method="GET", body=None):
    headers = {}
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        return (
            response.status,
            response.read(),
            dict((k.lower(), v) for k, v in response.getheaders()),
        )
    finally:
        conn.close()


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def json_request(port, path, *, token=None, method="GET", body=None, expected=200):
    status, content, headers = request(port, path, token=token, method=method, body=body)
    check(status == expected, "Unexpected HTTP status in smoke check: " + str(status))
    check(
        re.fullmatch(r"[a-f0-9]{32}", headers.get("x-request-id", "")) is not None,
        "Missing request ID",
    )
    check(headers.get("cache-control") == "no-store", "Missing no-store")
    return json.loads(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keys-file", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18000)
    parser.add_argument("--phase", choices=("initial", "verify"), required=True)
    args = parser.parse_args()
    keys = json.loads(args.keys_file.read_text())
    alice, bob = keys["smoke-alice"], keys["smoke-bob"]
    port = args.port
    deadline = time.monotonic() + 45
    while True:
        try:
            status, _, _ = request(port, "/health")
            if status == 200:
                break
        except OSError:
            pass
        if time.monotonic() >= deadline:
            raise RuntimeError("Local service did not become healthy")
        time.sleep(1)
    check(
        json_request(port, "/ready", token=alice)["status"] == "ready", "Database readiness failed"
    )
    check(request(port, "/")[0] == 200, "Workspace shell unavailable")
    check(request(port, "/workspace-assets/workspace.js")[0] == 200, "Workspace asset unavailable")
    check(request(port, "/v1/documents")[0] == 401, "Unauthenticated request accepted")
    capabilities = json_request(port, "/v1/capabilities", token=alice)
    check(
        capabilities["retrieval_modes"] == ["lexical", "vector", "hybrid"],
        "Configured hashing modes unavailable",
    )
    check(capabilities["model_answer_configured"] is False, "Unexpected learned model enabled")
    marker = "Synthetic rotor service manual"
    if args.phase == "initial":
        check(
            not json_request(port, "/v1/documents", token=alice)["documents"],
            "Initial smoke database is not empty",
        )
        json_request(
            port,
            "/v1/documents",
            token=alice,
            method="POST",
            body={"title": marker, "text": "The rotor service interval is six months."},
            expected=201,
        )
    docs = json_request(port, "/v1/documents", token=alice)["documents"]
    check(
        len(docs) == 1 and docs[0]["title"] == marker, "Persistent document missing or duplicated"
    )
    results = json_request(
        port,
        "/v1/query",
        token=alice,
        method="POST",
        body={"question": "rotor service interval", "retrieval_mode": "hybrid", "top_k": 3},
    )
    check(
        results["evidence"][0]["doc_id"] == docs[0]["id"],
        "Citation did not resolve to persistent document",
    )
    check(
        results["evidence"][0]["text"] == "The rotor service interval is six months.",
        "Citation content changed",
    )
    check(
        not json_request(port, "/v1/documents", token=bob)["documents"],
        "Cross-principal document leak",
    )
    other = json_request(
        port, "/v1/query", token=bob, method="POST", body={"question": "rotor service interval"}
    )
    check(not other["evidence"], "Cross-principal evidence leak")
    metrics = json_request(port, "/v1/operations", token=alice)
    check(metrics["scope"] == "current_principal_process_lifetime", "Unexpected telemetry scope")
    check(metrics["route_counts"].get("query", 0) >= 1, "Telemetry missing completed query")
    check("token" not in json.dumps(metrics), "Unexpected telemetry field")
    print(
        "Container smoke phase "
        + args.phase
        + ": health, readiness, web assets, authorization, citation, isolation, metrics and persistence verified."
    )


if __name__ == "__main__":
    main()
