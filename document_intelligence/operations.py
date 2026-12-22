"""Single-process request budgets and sanitized, principal-scoped telemetry.

These are local reference controls, not a reverse proxy, distributed rate
limiter, or production audit system.
"""

import asyncio
import json
import logging
from collections import Counter
from threading import Lock
from time import monotonic
from uuid import uuid4

from starlette.responses import JSONResponse

from .diagnostics import log_failure
from .settings import MAX_REQUEST_BYTES

LOGGER = logging.getLogger("docint.operations")
KNOWN_PATHS = {
    "/": "workspace",
    "/health": "health",
    "/ready": "ready",
    "/docs": "docs",
    "/openapi.json": "docs",
    "/v1/capabilities": "capabilities",
    "/v1/evaluation": "evaluation",
    "/v1/operations": "operations",
    "/v1/documents": "documents",
    "/v1/documents/upload": "upload",
    "/v1/query": "query",
    "/v1/answer": "answer",
}


def route_label(path: str) -> str:
    if path in KNOWN_PATHS:
        return KNOWN_PATHS[path]
    if path.startswith("/workspace-assets/"):
        return "asset"
    if path.startswith("/v1/documents/"):
        return "document"
    return "other"


class OperationalState:
    """Fixed-cardinality counters and in-flight budgets, keyed only by configured principals."""

    def __init__(self, settings):
        self.settings = settings
        self._lock = Lock()
        self._active = 0
        self._principal_active = dict.fromkeys(settings.keys, 0)
        self._requests = {principal: Counter() for principal in settings.keys}
        self._duration = dict.fromkeys(settings.keys, 0.0)
        self._routes = {principal: Counter() for principal in settings.keys}

    def enter(self, principal):
        with self._lock:
            if self._active >= self.settings.max_inflight:
                return False
            if (
                principal is not None
                and self._principal_active[principal] >= self.settings.max_principal_inflight
            ):
                return False
            self._active += 1
            if principal is not None:
                self._principal_active[principal] += 1
            return True

    def leave(self, principal):
        with self._lock:
            self._active -= 1
            if principal is not None:
                self._principal_active[principal] -= 1

    def record(self, principal, route, status, duration_ms):
        # Unauthorized or unauthenticated traffic is never attributed to a user.
        if principal is None:
            return
        with self._lock:
            self._requests[principal][str(status // 100) + "xx"] += 1
            self._routes[principal][route] += 1
            self._duration[principal] += duration_ms

    def snapshot(self, principal):
        with self._lock:
            counts = dict(self._requests[principal])
            completed = sum(counts.values())
            return {
                "scope": "current_principal_process_lifetime",
                "completed_requests": completed,
                "status_classes": counts,
                "route_counts": dict(self._routes[principal]),
                "mean_duration_ms": round(self._duration[principal] / completed, 3)
                if completed
                else None,
            }


def _header_values(scope, name):
    return [value for key, value in scope.get("headers", []) if key.lower() == name]


def _principal(scope, settings):
    headers = _header_values(scope, b"authorization")
    if len(headers) != 1 or len(headers[0]) > 264:
        return None
    scheme, _, token = headers[0].partition(b" ")
    if scheme.lower() != b"bearer":
        return None
    try:
        return settings.principal_for_token(token.decode("ascii"))
    except UnicodeError:
        return None


class OperationalMiddleware:
    def __init__(self, app, settings, state):
        self.app, self.settings, self.state = app, settings, state

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        request_id = uuid4().hex
        started = monotonic()
        status = 500
        response_started = False
        entered = False
        principal = None
        path = scope.get("path", "")
        label = route_label(path)

        async def send_wrapped(message):
            nonlocal status, response_started
            if message["type"] == "http.response.start":
                status = message["status"]
                response_started = True
                headers = [
                    (k, v)
                    for k, v in message.get("headers", [])
                    if k.lower() not in {b"cache-control", b"x-request-id"}
                ]
                headers.extend(
                    [(b"cache-control", b"no-store"), (b"x-request-id", request_id.encode("ascii"))]
                )
                message = {**message, "headers": headers}
            await send(message)

        async def reject(code, detail, headers=None):
            await JSONResponse({"detail": detail}, status_code=code, headers=headers)(
                scope, receive, send_wrapped
            )

        try:
            # Fail closed before parsing potentially expensive JSON or multipart bodies.
            if path == "/ready" or path.startswith("/v1/"):
                principal = _principal(scope, self.settings)
                if principal is None:
                    await reject(401, "Authentication required", {"WWW-Authenticate": "Bearer"})
                    return
                scope.setdefault("state", {})["docint_principal"] = principal
            entered = self.state.enter(principal)
            if not entered:
                await reject(429, "Request concurrency limit reached", {"Retry-After": "1"})
                return

            next_receive = receive
            if scope.get("method") in {"POST", "PUT", "PATCH"}:
                values = _header_values(scope, b"content-length")
                if not values:
                    await reject(411, "Content-Length required")
                    return
                if (
                    len(values) != 1
                    or not 1 <= len(values[0]) <= 12
                    or not values[0].isdigit()
                    or _header_values(scope, b"transfer-encoding")
                ):
                    await reject(400, "Invalid request framing")
                    return
                length = int(values[0])
                if length > MAX_REQUEST_BYTES:
                    await reject(413, "Request too large")
                    return
                # Count actual ASGI bytes before FastAPI or its multipart parser sees them.
                # The deadline bounds the whole upload read, not each individual chunk.
                deadline = monotonic() + self.settings.body_timeout_seconds
                body = bytearray()
                while True:
                    remaining = deadline - monotonic()
                    if remaining <= 0:
                        await reject(408, "Request body timeout")
                        return
                    try:
                        event = await asyncio.wait_for(receive(), timeout=remaining)
                    except TimeoutError:
                        await reject(408, "Request body timeout")
                        return
                    if event["type"] == "http.disconnect":
                        status = 499
                        return
                    if event["type"] != "http.request":
                        await reject(400, "Invalid request framing")
                        return
                    chunk = event.get("body", b"")
                    if len(body) + len(chunk) > MAX_REQUEST_BYTES:
                        await reject(413, "Request too large")
                        return
                    if len(body) + len(chunk) > length:
                        await reject(400, "Request length mismatch")
                        return
                    body.extend(chunk)
                    if not event.get("more_body", False):
                        break
                if len(body) != length:
                    await reject(400, "Request length mismatch")
                    return
                replayed = False

                async def replay():
                    nonlocal replayed
                    if not replayed:
                        replayed = True
                        return {"type": "http.request", "body": bytes(body), "more_body": False}
                    return await receive()

                next_receive = replay

            await self.app(scope, next_receive, send_wrapped)
        except Exception as error:
            # Never echo exception content, raw paths, request headers or model output.
            log_failure("request", error, request_id=request_id, route=label)
            if response_started:
                raise RuntimeError("Response interrupted") from None
            await reject(500, "Internal service error")
        finally:
            if entered:
                self.state.leave(principal)
            duration = (monotonic() - started) * 1000
            self.state.record(principal, label, status, duration)
            if self.settings.audit_log:
                # Request IDs and bounded route categories only; host operator logs are
                # optional, aggregate traffic metadata, not forensic audit evidence.
                LOGGER.warning(
                    "%s",
                    json.dumps(
                        {
                            "event": "request_completed",
                            "request_id": request_id,
                            "route": label,
                            "status": status,
                            "duration_ms": round(duration, 3),
                        },
                        separators=(",", ":"),
                    ),
                )
