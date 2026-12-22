# Document Intelligence Platform: local reference

**Scope:** a personal development/reference application for synthetic, public,
or explicitly authorized local documents. It is separate from the original
capstone and does not reuse or alter its historical evaluation claims. By default no model API, embedding provider, or network service is needed to
retrieve documents. Optional local vector and hybrid modes are described in
[the retrieval guide](document-intelligence-retrieval.md). Optional model-assisted
extractive answering is described in [the answering guide](document-intelligence-generation.md).

## Architecture

```mermaid
flowchart TD
  A[Authenticated local client] --> B[FastAPI input validation]
  B --> C[TXT / MD / DOCX / PDF extraction]
  C --> D[Source-preserving chunking]
  D --> E[Per-principal SQLite FTS5 database]
  B --> F[Bounded lexical query]
  F --> E
  E --> G[Exact source excerpts and citation IDs]
  G --> H[Evidence found or insufficient evidence]
```

Each configured principal has a distinct database and lexical index. An
authenticated principal cannot list, search, or delete another principal's
documents through the API. The API returns exact extracted text and source
location, not a model-written answer. Retrieval presence is not a guarantee
of relevance, claim entailment, or factual correctness.

## Local launch

Requires Python 3.12 and SQLite with FTS5, which the python.org installers
include. Run these from the repository root. The application listens on this
computer only. Install once:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements/app.txt
```

Start it, creating a new local token each time:

```bash
TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export DOCINT_API_KEYS="{\"local-user\": \"$TOKEN\"}"
export DOCINT_DATA_DIR=.docint-data
echo "Your token: $TOKEN"
.venv/bin/python -m uvicorn document_intelligence.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Open `http://127.0.0.1:8000/` for the [web workspace](document-intelligence-workspace.md),
or open `http://127.0.0.1:8000/docs` and use the Authorize button with the token. Do not commit tokens or document data. In another
terminal, securely supply the same development token (shown below as
`$TOKEN`).

```bash
curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  --data '{"title":"Synthetic manual","text":"The solar array uses a 48 volt inverter."}' \
  http://127.0.0.1:8000/v1/documents

curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  --data '{"question":"inverter","top_k":3}' \
  http://127.0.0.1:8000/v1/query
```

To upload a locally held file, use the interactive API docs or:
```bash
curl -s -H "Authorization: Bearer $TOKEN" -F 'file=@synthetic-manual.txt' \
  http://127.0.0.1:8000/v1/documents/upload
```

### Windows

In PowerShell, from the repository root. Install once:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements/app.txt
```

Start it:

```powershell
$token = .venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(32))"
$env:DOCINT_API_KEYS = '{"local-user": "' + $token + '"}'
$env:DOCINT_DATA_DIR = ".docint-data"
echo "Your token: $token"
.venv\Scripts\python -m uvicorn document_intelligence.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

The Windows commands have not been tested yet.

### Common setup problems

| Message | What to do |
|---|---|
| `command not found: python3.12` | Install [Python 3.12.10](https://www.python.org/downloads/release/python-31210/), the last 3.12 release with installers. On a Mac, if the message stays, use `/usr/local/bin/python3.12` |
| `address already in use` | Another program, or another copy of this one, is using the port. Change `--port 8000` to `--port 8010` and open `http://127.0.0.1:8010/` |
| `no such file or directory: .venv/bin/python` | You are in the wrong folder, or the install step did not finish. Go to the repository root and install again |
| `No module named uvicorn` | Run the `pip install` command again |
| `no such file or directory`, followed by a whole command with `\` before each space | The text was changed on its way into the terminal, for example by dragging it. Use copy and paste instead |
| The page rejects the token | Use the token from the most recent start, without quotes or spaces |

Run `git clone` only once. Running it again inside the project folder creates a
copy within a copy.

### Updating dependencies

`requirements/*.in` list the supported version ranges. The matching `.txt` files
fix exact versions and SHA-256 hashes, and pip rejects any file that does not
match: `app.txt` is the application, and `dev.txt` adds the test and browser
tools. After changing a `.in` file, run this inside `requirements/`, adding
`--upgrade` to take newer versions:

```bash
for name in app dev; do
  uv pip compile --python-version 3.12 --universal --generate-hashes --no-annotate $name.in -o $name.txt
done
```

The container images are pinned by digest in `Dockerfile.document-intelligence`
and `compose.document-intelligence.yml`. Dependabot is configured to propose
updates to these packages and images monthly; each needs review and passing tests.
A hash shows that a file is unchanged, not that it is safe. The learned-model
requirements are deliberately left out, to keep the
[pilot configuration](qualification/pilot-configuration.md) fixed.

## Endpoints

| Method | Endpoint | Behavior |
|---|---|---|
| GET | / | Browser workspace shell, no document data |
| GET | /v1/capabilities | Configured retrieval and answer modes |
| GET | /v1/evaluation | Frozen synthetic benchmark summary |
| GET | /v1/operations | Current-principal, process-lifetime operational metrics |
| GET | /health | Process liveness, no document information |
| GET | /ready | Authenticated database readiness |
| POST | /v1/documents | Ingest JSON text |
| POST | /v1/documents/upload | Ingest UTF-8 TXT/MD, text PDF, DOCX body paragraphs |
| GET | /v1/documents | List own documents with pagination |
| POST | /v1/query | Return own exact excerpts and citation identifiers; lexical by default |
| POST | /v1/answer | Opt-in model-assisted source-unit selection, or abstention/rejection |
| DELETE | /v1/documents/{doc_id} | Remove own indexed document |

Limits: 2 MiB file upload, 200,000 extracted characters, 100 PDF pages, up to
10 retrieved excerpts. PDF OCR, DOCX tables and images are not implemented.
Document IDs and source locations refer to extracted text, not original file
bytes. The original upload bytes are not intentionally persisted.

## Container build (local-only)

Prefer the hardened [Compose and recovery guide](document-intelligence-operations.md) for the current local profile. The direct development command below is a minimal legacy configuration, not the hardened profile.

```bash
docker build -f Dockerfile.document-intelligence -t document-intelligence .
docker volume create docint-local
docker run --rm -p 127.0.0.1:8000:8000 \
  -e DOCINT_API_KEYS -v docint-local:/data document-intelligence
```

The environment variable must be set in the invoking shell. The image uses
a non-root user; mounted host directories must permit that user to write.
Container execution requires Docker and is not implied by passing API tests.

## Security boundary and known limitations

- Static bearer tokens are development credentials, not enterprise identity.
  Keep them out of source, logs, and screenshots; use a secure secret manager
  and rotate them for a deployed service.
- Principal-specific files and authenticated operations provide application
  isolation, not an OS-level sandbox. A compromised server process or host
  account may read every local database.
- Database files store text in plaintext. Deletion removes indexed records
  but does not guarantee secure erasure from storage or backups.
- Content type, size and archive preflight checks provide basic bounds but are
  not malware detection or a resource-isolated parser. Only use trusted local
  documents; PDF processing can consume significant CPU/memory. The
  [request-budget controls](document-intelligence-operations.md) validate actual
  ASGI body size/deadline before parsing, but do not replace proxy limits.
- No rate limiting, TLS, external identity provider, encrypted database,
  audit trail or retention policy in this milestone. Learned embeddings and
  model-assisted answering are optional. Real models have only been
  [run on small synthetic fixtures](document-intelligence-model-experiment.md),
  and no answer model met the contract. Do not expose the service publicly or process sensitive data.
- The default endpoint does not call an LLM. The optional answer endpoint
  passes same-principal evidence to the configured loopback inference service;
  the operator must ensure that service is trusted and offline. Source text
  is treated as data and may contain misleading or adversarial statements.

## Validation

```bash
python -m unittest discover -s tests -p 'test_document*.py' -v
python -m unittest discover -s tests -p 'test_scoring.py' -v
```

Tests use synthetic content, including tiny generated PDF and DOCX files, and
check identity isolation, citation provenance, persistence, deletion, missing
evidence, format limits and authentication. These tests do not establish
production security or measure document-answer correctness.

## Next milestone

Optional vector/hybrid retrieval and a synthetic relevance benchmark are
described in [the retrieval guide](document-intelligence-retrieval.md).
The remaining milestones are:

1. Evaluate retrieval on an independently reviewed held-out corpus; calibrate
   evidence thresholds without using the test set. MiniLM has only been
   [measured on the synthetic benchmark](document-intelligence-model-experiment.md).
2. Qualify an answer selector for the [answer endpoint](document-intelligence-generation.md)
   on independent data, with a calibrated semantic relevance/entailment gate.
3. Use the [local operations profile](document-intelligence-operations.md) for
   bounded requests, telemetry, container checks and backups. Production identity,
   resource-isolated parsing, deployment controls and independent review remain.
