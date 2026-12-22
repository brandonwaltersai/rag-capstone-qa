# Local deployment hardening and recovery — milestone 5

**Scope:** a single trusted development/reference host, public or synthetic
documents, not a public service or an accredited environment. This milestone
adds bounded request handling, corpus quotas, sanitized operational telemetry,
file-based credential loading, a restrictive Compose configuration, and a
consistent single-principal backup utility. It does not add enterprise
authentication, encryption, semantic entailment, or parser sandboxing.

## Request and storage budgets

| Control | Default | Behavior |
|---|---:|---|
| Actual request body | 2 MiB + 64 KiB | Pre-authenticate protected routes; validate one decimal Content-Length and count actual ASGI bytes before parsing. Reject missing/ambiguous framing, mismatch or excess. |
| Body-read deadline | 15 seconds | Total deadline across body events; HTTP 408 if exceeded. |
| In-flight requests / process | 16 | Nonblocking rejection with 429 and Retry-After when exhausted. |
| In-flight per configured principal | 4 | Separate per-principal concurrency budget; unrelated principals can use their own slots within the global cap. |
| Documents / principal | 100 | Atomic transaction rejects new inserts at quota with HTTP 409. |
| Indexed passages / principal | 2048 | Same transactional quota, separate from vector/hybrid search's existing 256-passage cap. |

Set `DOCINT_MAX_INFLIGHT`, `DOCINT_MAX_PRINCIPAL_INFLIGHT`,
`DOCINT_BODY_TIMEOUT`, `DOCINT_MAX_DOCUMENTS`, or `DOCINT_MAX_PASSAGES`
at process startup if the host's measured resource budget justifies it.
A lowered quota does not delete existing records; it rejects new writes until
within limits. Deleting a document releases logical capacity, not necessarily
disk space. The Compose profile uses one worker: process-local counters are not
distributed or cross-replica limits.

Actual ASGI bytes are checked before JSON or multipart parsing. This still
does not bound every buffer in an HTTP server, operating system or proxy, nor
provide a malicious document sandbox. A parser can consume its allotted CPU
and memory; keep trusted input only. There is no request-per-minute or
distributed throttling, no slow-header protection claim, and no disk
filesystem quota. Backups, SQLite free pages, and logs require host monitoring.

## Operational telemetry

Every HTTP response from the application middleware carries a random
`X-Request-ID` and no-store cache policy. Authenticated `GET /v1/operations`
returns completed-request counts, HTTP status-class counts, fixed route
categories and mean request duration **for the current principal and
process lifetime only**. Counts reset on restart; the in-progress metrics
request is not included in its own snapshot. No question, document content,
filename, bearer token, client IP, document ID or raw URL is included.
These durations are whole-request measurements, not model-only inference
latency, and are not an SLA.

Unexpected errors and local model failures are always logged to `docint.errors`
with the error type, source file and line. Error messages are left out because
they can contain document text.

Optional `DOCINT_AUDIT_LOG=1` emits a sanitized request-completion JSON line
for the host operator (request ID, allowlisted route category, status and
duration). Disabled by default. This is operational metadata, not a
tamper-resistant audit trail. It can still reveal traffic patterns. Configure
access restrictions and retention, and do not enable Uvicorn access logs or
debug body logging around real data. Dependency/server diagnostics and a
separate inference server are outside the telemetry guarantee.

## Local Compose deployment checkpoint

Use a trusted **local** Linux Docker Engine/Compose host. First check the
actual context, versions, and resource availability:

```bash
docker context show
docker version
docker compose version
df -h
```

Do not run the following commands against a production or remote context.
Use a current supported Docker release; published loopback ports on Engine
versions older than 28.0.0 have a documented same-L2 reachability caveat.
Even on newer releases, verify host firewall and network reachability
independently. Do not disable Docker firewall management.

### Prepare credentials without placing values in Compose environment

The service accepts exactly one of `DOCINT_API_KEYS` (legacy development
environment JSON) or `DOCINT_API_KEYS_FILE` (private JSON file, up to 64 KiB,
1–128 configured principals). Tokens are never bundled into the image.
The Compose configuration mounts a file at `/run/secrets/docint_keys`.
Local Compose file secrets are not an encrypted secret manager.

On a standard rootful Linux development host, create a new private
credential file if no configured file exists. Preserve existing files; the
command refuses to overwrite.

```bash
mkdir -m 700 .docint-secrets
python - <<'PY'
import json, os, secrets
p = ".docint-secrets/api-keys.json"
fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump({"local-user": secrets.token_urlsafe(32)}, f)
PY
sudo chgrp 10001 .docint-secrets/api-keys.json
chmod 0640 .docint-secrets/api-keys.json
export DOCINT_KEYS_FILE="$PWD/.docint-secrets/api-keys.json"
```

The image runs as UID/GID 10001; the bind-mounted source must be readable by
that mapped identity. Rootless Docker/user namespaces/macOS/Windows require
host-specific permission checks. Never make a real secret world-readable.
Retrieve the token privately on your trusted device to authorize the
browser; never paste it into chat, logs, source, shell command arguments,
screenshots, or a public service. Restart the service to apply credential
changes. A previously accepted in-flight request is not instantly revoked.

### Validate and start a local reference release

Use a commit-specific local image tag and stable project identity. The
default build still has ranged package requirements and a mutable base
image tag; locally record the actual built image ID, and pin reviewed base
digests/dependency hashes before a formal release.

```bash
export DOCINT_IMAGE="docint-reference:$(git rev-parse --short=12 HEAD)"
docker compose -p docint-local -f compose.document-intelligence.yml config --quiet
docker compose -p docint-local -f compose.document-intelligence.yml up -d --build
docker compose -p docint-local -f compose.document-intelligence.yml ps
docker image inspect "$DOCINT_IMAGE" --format '{{.Id}}'
curl --fail --silent http://127.0.0.1:8000/health
```

Check authenticated /ready and the browser workspace at
http://127.0.0.1:8000/, then verify ingest, search, source citations and
deletion using synthetic documents only. Health is process liveness, not
database or learned-model readiness. Docker restart policy does not
automatically repair every unhealthy container.

The Compose profile connects the backend only to an internal network,
with no direct host port publication. An unprivileged NGINX ingress service
joins that network and a dedicated bridge, forwards only to the fixed backend
service, and publishes its port on host loopback. The earlier internal-only
direct-publication approach failed host reachability on the CI Docker engine;
the separate local ingress preserves the backend's private-network topology.
Both services configure non-root UIDs, read-only root filesystems, bounded
tmpfs, dropped capabilities, no-new-privileges, memory/CPU/process limits and
bounded JSON-file logging. The edge receives HTTP credentials and document
requests in transit but has no data-volume or key-file mount. Access logs
are disabled and proxy body/header timeouts and size limits are configured.
Proxy-generated errors may not have an application request ID; proxy
diagnostics are outside the application's telemetry guarantee.
Network configuration is defense in depth, not a demonstrated egress policy:
the ingress bridge has external connectivity, and the edge must be trusted.
The configurable unprivileged NGINX image tag must be reviewed and pinned by
digest for a formal release; CI records both image IDs.
No learned embedding model or Ollama service is included in this profile.
Use the documented host-based optional provider configuration for model
experiments, with separately verified offline inference and egress control.
Do not broaden the port binding to publish this development app.

### Backup and validate recovery separately

The operator-only backup command uses SQLite's backup API and checks
integrity; it writes a new private file with the same hashed principal
database name. It does not copy original upload binaries or securely erase
deleted content. Backups contain plaintext indexed text and metadata.
A live filesystem copy alone is not the recommended backup method.

For a host-based development process:

```bash
python -m document_intelligence.backup \
  --data-dir .docint-data --principal local-user \
  --output-dir .docint-backups/snapshot-001
```

For the Compose process, use a private backup subdirectory on the data
volume, record the returned hash/size, then export it to a protected separate
backup location under the operator's control:

```bash
docker compose -p docint-local -f compose.document-intelligence.yml exec -T docint \
  python -m document_intelligence.backup --data-dir /data \
  --principal local-user --output-dir /data/backups/snapshot-001
```

A snapshot on the same volume cannot survive loss of that volume.
Independently protect and verify any exported copy, with suitable encryption
and retention. The helper refuses an existing destination, a shared-mode
directory or the live database directory. For an isolated recovery test,
point a separate, trusted local instance with the same configured principal
name at a copy of the private snapshot directory; verify list and known
queries against synthetic data. Never restore over a live database without
a recovery plan and separate authorization.

### Rollback checkpoint

Keep the previous compatible release image ID/tag and configuration before
replacing an instance. Verify schema compatibility against an isolated
backup (this milestone adds no SQL schema migration). Recreate the same
Compose project with the prior compatible image and `--no-build`, preserving
the named data volume. Do not delete volumes or substitute a data restore
for release rollback. Ordinary replacement can interrupt requests.
The prior-image rollback has not been executed on a user's host.

## Automated validation

```bash
python -m unittest discover -s tests -p 'test_document*.py' -v
python -m unittest discover -s tests -p 'test_scoring.py' -v
```

The dedicated container workflow attempts to build and start the Compose
release on an ephemeral GitHub runner with single-use random credentials and
synthetic documents. It checks the configured security settings and actual
runtime UID, service readiness, authenticated workspace and API, citations,
principal isolation, telemetry, a separate backup recovery query, and
persistence after container recreation. Browser and existing scoring
workflows remain in place. The test does not deploy on a user's device or
prove internet-facing security, model performance, disaster recovery or
independently validated egress controls.

## Threat model and residual priorities

| Threat | Control in this milestone | Remaining boundary |
|---|---|---|
| Unauthenticated large/malformed requests | Early auth, request framing and actual byte/deadline checks | Reverse-proxy/HTTP limits and slow-header/connection protection |
| Concurrent resource exhaustion | Per-process/per-principal concurrency, container limits | Rate limits, distributed admission, CPU-isolated parsers, measured budgets |
| Unbounded corpus | Atomic logical document/passage quotas | Disk quota, retention, backup size and free-page management |
| Secret disclosure | Private mounted file, sanitized metadata, no access log in image | Enterprise identity, secret manager, token rotation, TLS |
| Cross-principal data access | App-level distinct stores, authenticated operations | OS-level isolation and independent security review |
| Host or parser compromise | Non-root/read-only-root profile and capability reduction | Sandboxed parsers, encryption, network policy, host hardening |
| Data loss | SQLite online backup and isolated recovery query | Off-host encrypted backups, scheduling, tested disaster recovery and rollback |

Real learned embedding/LLM evaluation remains a separate checkpoint.
Use the [answer evaluation guide](document-intelligence-generation.md) and
[retrieval benchmark](document-intelligence-retrieval.md) on a trusted model
host; do not invent model score improvements or rely on the exact-source gate
as a semantic entailment measurement.

## Documentation references

- [Docker port publication and loopback caveat](https://docs.docker.com/engine/network/port-publishing/)
- [Compose networks](https://docs.docker.com/reference/compose-file/networks/)
- [Compose file-backed secrets](https://docs.docker.com/compose/how-tos/use-secrets/)
- [NGINX unprivileged container image](https://github.com/nginx/docker-nginx-unprivileged)
