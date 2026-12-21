# Document Intelligence web workspace — milestone 4

A same-origin browser application ships with the local FastAPI service.
No npm build, remote fonts, trackers, remote assets, or frontend CDN is
required. The original API and historical capstone remain unchanged.

## Launch on a trusted local host

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -c constraints-document-intelligence.txt -r requirements-document-intelligence.txt
export DOCINT_API_KEYS="$(python -c 'import json,secrets; print(json.dumps({"local-user": secrets.token_urlsafe(32)}))')"
export DOCINT_DATA_DIR=.docint-data
uvicorn document_intelligence.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Open http://127.0.0.1:8000/ in your browser and enter the configured local
user's bearer token. Obtain that token from the environment you configured;
do not commit it, use it in URLs, post it in screenshots, or share it publicly.
The existing OpenAPI documentation remains at /docs.

The application does not include a sample login or remote hosted demo.
It relies on the configured local principal and its own document store.

## Workspace views

- **Research**: session-only question/response history, retrieval mode
  (lexical/vector/hybrid), top-K selector, source search or model-assisted
  extraction, explicit abstention/rejection, source inspector with citation
  identifiers, titles, locations and literal source text. Each question is
  independent; this is not multi-turn model-memory or abstractive generation.
- **Documents**: paste source text, upload TXT/MD/text PDF/DOCX, paginate
  indexed document metadata, remove indexed documents with confirmation.
  Deletion also clears in-page research history to avoid stale excerpts.
- **Evaluation**: a frozen summary of the reproducible 12-document,
  18-question synthetic retrieval benchmark (k=3). The dashboard displays
  measured precision, recall, MRR, hit rate and negative retrieval rate using
  the character hashing baseline, not learned semantic results. It explicitly
  marks real model answer evaluation as not run. The dashboard does not
  evaluate uploaded documents or infer the quality of an arbitrary model.

By default, only lexical retrieval and source search are enabled.
Set `DOCINT_EMBEDDING_BACKEND=hashing` for the deterministic vector baseline
or follow the [retrieval guide](document-intelligence-retrieval.md) for a
trusted local learned model. Follow the
[answering guide](document-intelligence-generation.md) to configure an
already-running local Ollama service. Configured modes are enabled in the
interface, but configuration is not a runtime health or model-quality
guarantee. Unavailable providers produce explicit errors, with no silent
fallback.

## Application boundaries

The unauthenticated shell has no document data. All document, query,
answer, capability and evaluation APIs require the bearer token, using
the same authenticated API and principal-specific stores as before. The
token exists only in application JavaScript memory, not localStorage,
sessionStorage, cookies or URLs. Disconnect/reload clears session contents
and aborts in-flight requests; the browser ignores results from previous
sessions. Aborting a client request is not a promise that server work has
stopped. Browser extensions, devtools, host compromise, or request logging
on a separate inference service are outside this boundary.

Document text, titles and model responses are rendered as text, not HTML.
The workspace serves only allowlisted JS/CSS assets, declares a restrictive
Content Security Policy, denies framing, and disallows cross-origin
connections. Browser requests omit cookies, disable redirects and use
same-origin paths. No third-party assets or services are needed.
These measures are development guardrails, not a security accreditation.

The existing API restrictions and limitations still apply: trusted
public/synthetic or authorized documents only, plaintext local database,
static bearer tokens, no production identity, TLS, malware sandbox,
rate limiting, or enterprise retention. Do not expose the server publicly.
The container runs the same app and includes static assets. The
[local operations profile](document-intelligence-operations.md) adds a hardened
Compose configuration and container smoke workflow; learned-model integration
remains an independent validation checkpoint.

## Validation

```bash
python -m unittest discover -s tests -p 'test_document*.py' -v
python -m unittest discover -s tests -p 'test_scoring.py' -v
pip install -c constraints-document-intelligence.txt -r requirements-document-intelligence-browser.txt
python -m playwright install chromium
python -m unittest discover -s tests -p 'browser_document_workspace.py' -v
```

If using an already installed Chromium executable, set
`PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH` to its absolute path. The dedicated
GitHub Actions browser workflow installs Chromium and runs the Uvicorn-backed
smoke tests against a temporary synthetic database with a response double,
not a real learned model. It checks login, document addition and upload,
text-safe rendering, selection of sources, answer and rejection display,
retrieval modes, evaluation, deletion, principal switching, disconnect,
and mobile overflow. Synthetic screenshots are retained as workflow
artifacts for 14 days. No real user's documents, tokens or model outputs
are included in screenshots.

## Remaining work

Validate learned embeddings and real local model results on an independently
reviewed corpus, add calibrated semantic relevance/entailment, and implement
production identity, threat modeling, egress enforcement, audit, encrypted
storage, resource-isolated parsing, workload budgets, and deployment tests.
