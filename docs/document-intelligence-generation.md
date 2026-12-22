# Local model-assisted answering — milestone 3

> **Milestone 6 update (2026-12-18):** The original validation status below
> describes the earlier milestone. See the [pinned CPU model experiment](document-intelligence-model-experiment.md)
> for actual MiniLM retrieval measurements and SmolLM2 answer-selection results.
> The runtime API and its Ollama adapter remain unchanged.

The default extractive endpoint remains unchanged. The optional authenticated
`POST /v1/answer` path uses a local model to propose up to three **verbatim
source units** and independently checks every proposal before returning
anything. It does not expose unverified model prose, claim semantic entailment,
or guarantee that a source is correct.

## Architecture

```mermaid
flowchart TD
  A[Authenticated question] --> B[Principal-specific retrieval]
  B --> C{Evidence present?}
  C -->|No| D[Insufficient evidence]
  C -->|Yes| E[Local Ollama proposal]
  E --> F{Strict JSON and exact source-unit gate}
  F -->|Invalid| G[Reject entire proposal]
  F -->|Valid abstention| D
  F -->|Valid quoted units| H[Server-built extractive answer and provenance]
  E -->|Provider error| I[HTTP 503]
```

The model receives question, citation IDs and passage text from the same
principal's retrieved snapshot. Titles, other principals' documents and
credentials are not included in the model request. No external tools are
provided. Documents are marked untrusted, and a prompt is not relied upon
as the evidence gate. Retrieved text can still influence selection.

The gate parses a restrictive JSON contract with no extra keys, duplicate
keys, duplicate claims, or more than three claims. Every citation ID must
exist in that retrieval snapshot, and claim text must exactly match a
source sentence/line unit derived from the supplied passage. The server
constructs all output text and provenance from verified matches; one invalid
claim rejects the entire proposal. A model cannot invent a paraphrase simply
by attaching a valid citation.

Documents are divided between sentences, never inside one, so a matching unit
is not the tail of a longer sentence. A line break inside a sentence, as in PDF
text, is stored as a space. A sentence over 900 characters can be searched but
not quoted. Known gaps: a sentence that continues on the next PDF page, or
after an abbreviation such as "Dr.", is still treated as two, and so is a short
line followed by a capital letter. Documents added before this change keep
their old divisions until they are deleted and added again.

**Important:** exact source matching verifies provenance, not semantic
relevance, entailment, contextual completeness, or factual accuracy. A model
can select an irrelevant but valid sentence; punctuation/line splitting can
lose context. A test explicitly demonstrates this limitation. No generalized
hallucination-free or prompt-injection-proof claim is made. Abstractive
generation and independently validated entailment scoring remain later work.

## Configure the local provider

Install and launch the application using the
[local reference guide](document-intelligence.md). The model backend is
disabled by default. On the same trusted host, configure an already-running
Ollama service with a preinstalled, verified local model. Disable cloud
features on the service and enforce outbound network restrictions for both
processes. For example, if supported by your installed Ollama version,
set `OLLAMA_NO_CLOUD=1` in its service environment before launch. Verify
service and model configuration independently; a loopback HTTP address
alone does not prove that the downstream inference server operates offline.

```bash
export DOCINT_GENERATION_BACKEND=ollama
export DOCINT_GENERATION_MODEL=your-preinstalled-local-model
export DOCINT_GENERATION_PORT=11434
export DOCINT_GENERATION_TIMEOUT=60
uvicorn document_intelligence.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

The adapter sends a non-streaming JSON proposal request to the fixed numeric
loopback address `127.0.0.1`, with configurable port only, disables redirects
and environment proxy configuration, rejects known cloud-tagged model names,
requires a completed assistant reply without tool calls, and caps model
context and response sizes. It never issues model-download calls. A trusted
local inference service must be configured separately; the adapter cannot
attest whether that service forwards or logs data. No model weights or
credentials are bundled. The default Docker setup does not provide access to
a host Ollama service via its container loopback; use the host-based
development process for this milestone. No container networking workaround
or public inference endpoint is enabled.

## Request

```bash
curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  --data '{"question":"When does the bicycle workshop close?","top_k":3,"retrieval_mode":"lexical"}' \
  http://127.0.0.1:8000/v1/answer
```

| HTTP / status | Meaning |
|---|---|
| 200 / answer | Verified verbatim source units returned with citation IDs, document IDs, titles and locations |
| 200 / insufficient_evidence | Retrieval empty or model explicitly abstained |
| 200 / verification_failed | Entire model proposal rejected; no answer or partial claim returned |
| 503 | Retrieval or generation provider unavailable, disabled, or failed |

Successful model-assisted answers have `generated: false` because the actual
answer text consists exclusively of server-verified excerpts, not
model-written prose. `mode: "model-assisted-extractive"` identifies its
selection workflow. Corpus snapshots are request-scoped; a concurrent
deletion after retrieval is not a guarantee of immediate revocation from
already-running requests.

## Labeled answer benchmark

The fixture reuses the prior 12-document, 18-question synthetic corpus. The
separate `answer_labels.json` file freezes exact required source units for 14
positive questions (including two multi-source questions) and four negative
cases. The label file is bound to the retrieval corpus SHA-256. Labels were
written by the implementer, not independently adjudicated; they are available
only to the evaluator, not supplied to the model or retrieval ranking.

Run a real model against the labeled corpus with:

```bash
python -m document_intelligence.answer_benchmark \
  --model "$DOCINT_GENERATION_MODEL" \
  --model-id "verified-local-model-version-or-digest" \
  --mode lexical --k 3 --output answer-benchmark.json
```

For a learned hybrid retrieval experiment, additionally supply
`--mode hybrid --embedding-backend sentence-transformers
--embedding-model-path /path/to/trusted/model
--embedding-model-id verified-embedding-version`. Model identity fields are
operator supplied, not independently attested by the evaluator. Compare runs
on the same fixtures and k. The generated JSON records model identifiers,
fixture and label hashes, per-question retrieval, returned excerpts, status,
and latency. A run with any provider errors writes its report but exits
nonzero.

Metrics distinguish:
- Gold-evidence retrieval rate: positive questions with **all** required
  labeled source units present in retrieved passages.
- Exact answer match: positive questions returning exactly all required units
  and no additional units; conservative, not a general semantic grader.
- Gold-unit precision and recall: per-positive-question selection accuracy.
- Negative answer rate vs. correct abstention rate; provider errors and
  rejected proposals are counted separately, never successful abstentions.
- Citation-ID validity and exact-source-unit rate among returned claims;
  null if no claims are returned, not 100%.
- Mean request latency; not a throughput benchmark.

**Validation status:** the development environment has neither an Ollama
executable/model nor the learned embedding package/weights. The tests exercise
the adapter with a real loopback HTTP stub and mocked transport, plus
synthetic model-response doubles. No actual learned-model accuracy,
entailment, resource-performance or abstention results are claimed. The
benchmark CLI is ready to run on a trusted model host; CI intentionally does
not download weights or upload model-backed answer results.

## Next steps

1. Validate the learned retriever and local model on the frozen fixture and a
   separately reviewed held-out corpus. Do not tune on the test set.
2. Add calibrated relevance/entailment gates; retain source-exact mode as a
   conservative reference baseline.
3. Validate and harden the [browser interface](document-intelligence-workspace.md), deployment
   threat model, request/resource isolation, authentication integration, observability and retention policy.
