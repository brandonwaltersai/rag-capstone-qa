# Local retrieval and evaluation — milestone 2

> **Milestone 6 update (2026-12-18):** The original validation status below
> describes the earlier milestone. See the [pinned CPU model experiment](document-intelligence-model-experiment.md)
> for actual MiniLM retrieval measurements and SmolLM2 answer-selection results.
> The runtime API and its Ollama adapter remain unchanged.

This extends the local extractive API, not the historical RAG capstone.
All three retrieval modes return exact indexed excerpts, never generated
answers. Retrieved evidence is not proof that a question is answerable.

## Retrieval architecture

| Mode | Ranking | Availability |
|---|---|---|
| Lexical | SQLite FTS5 BM25 | Default; no model required |
| Vector | Cosine similarity over local embeddings | Opt-in |
| Hybrid | Reciprocal rank fusion (offset 60) of lexical and thresholded vector lists | Opt-in |

The vector provider is either a deterministic 2,048-dimensional character
trigram hashing baseline (not learned semantic retrieval), or a local
Sentence Transformers model. A single principal's database snapshot supplies
both lists; embeddings are recomputed in memory and not persisted or cached
between requests. Vector/hybrid search rejects corpora exceeding 256 passages
instead of silently ranking a partial corpus. Requests with an unavailable
provider fail with HTTP 503, not a silent lexical fallback. Lexical search
remains available when vector search exceeds the cap.

Default cosine threshold: 0.35 (uncalibrated; not a probability). Hybrid
includes lexical matches even if the vector threshold rejects them. The
threshold does not guarantee relevance or answerability; see negative results.

## Run locally

Follow the [local MVP setup](document-intelligence.md). To exercise the
dependency-free vector baseline, set this before launching the application:

```bash
export DOCINT_EMBEDDING_BACKEND=hashing
export DOCINT_MIN_SIMILARITY=0.35
```

To use a learned embedding model locally, install the optional requirements and
point to a trusted, already-downloaded Sentence Transformers model directory.
Verify its license, origin and version first. The application requests CPU
inference, local files only, and no remote custom code. These settings are not
an operating-system network sandbox; enforce egress restrictions separately
for a secure deployment. Only load trusted models and public/synthetic data.

```bash
pip install -r requirements-document-intelligence-semantic.txt
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export DOCINT_EMBEDDING_BACKEND=sentence-transformers
export DOCINT_EMBEDDING_MODEL_PATH=/path/to/trusted/local/model
export DOCINT_MIN_SIMILARITY=0.35
```

The default Docker image contains the lexical/hashing implementation, not the
optional deep learning dependency or model weights. A learned-model container
requires a separate validated build and read-only local model mount.

Query with the existing authenticated endpoint:

```bash
curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  --data '{"question":"rotor maintenance","top_k":3,"retrieval_mode":"hybrid"}' \
  http://127.0.0.1:8000/v1/query
```

Omitting `retrieval_mode` preserves the existing lexical behavior.

## Synthetic retrieval benchmark

The fixture contains 12 one-passage fictional documents and 18 separately
labeled questions: 14 positive questions (including multi-document and
paraphrase queries) and 4 unanswerable queries (including two sharing
keywords with the corpus). Labels were authored before this run, by the same
implementer, not adjudicated by an independent reviewer. The ranking code does
not see relevant-document labels. Every mode uses the same documents, queries,
top-k, and relevance labels; no generation or citation-entailment metric is
implied.

Run the benchmark from the repository root:

```bash
python -m document_intelligence.benchmark --output retrieval-benchmark.json
python -m document_intelligence.benchmark --backend sentence-transformers \
  --model-path "$DOCINT_EMBEDDING_MODEL_PATH" --model-id "verified-model-version-or-digest" \
  --output learned-retrieval-benchmark.json
```

The second command requires the optional package and a local model; the
operator-supplied model ID is recorded but not independently verified.
The JSON output includes the fixture SHA-256, settings, per-query rankings,
labels, scores and measured wall-clock latency. CI exercises the hashing
baseline and publishes the synthetic benchmark as a workflow artifact.

Metric definitions (macro averages over positive questions):
- Precision@k = relevant retrieved passages / k (unfilled positions count as misses).
- Recall@k = relevant retrieved passages / all labeled relevant passages.
- MRR@k = reciprocal rank of the first relevant passage; zero if none.
- Hit rate@k = fraction with at least one relevant passage.
- Negative retrieval rate = fraction of unanswerable questions returning any
  passage; this is not a false-answer rate because there is no generation.

### Measured initial run

Fixture SHA-256: `cdb49a19e420a0c77f409ad479f14a6eb2151d3739e9ee52954fb0acddd863ca`.
Python 3.12; k=3; cosine threshold 0.35; hashing-char3-2048-v1.

| Mode | Precision@3 | Recall@3 | MRR@3 | Hit rate@3 | Negative retrieval |
|---|---:|---:|---:|---:|---:|
| Lexical | 30.95% | 78.57% | 0.7857 | 78.57% | 2/4 |
| Hashing vector | 23.81% | 64.29% | 0.6429 | 64.29% | 0/4 |
| Hybrid (hashing + BM25) | 30.95% | 78.57% | 0.7857 | 78.57% | 2/4 |

Hybrid ranking did not improve these metrics over BM25. The vector-only mode
returned no candidates for all four negatives, but also had lower recall
and missed the four designated paraphrase-style questions (Q11–Q14). Hybrid
still returned evidence for two unanswerable keyword-overlap queries. No
threshold optimization was performed after the run. This tiny synthetic
fixture is a development diagnostic, not independent or production evidence.
No learned-model result is available: the model package and weights were not
present in the development environment. The local-model constructor contract
is mock-tested only.

## Validation and remaining limits

```bash
python -m unittest discover -s tests -p 'test_document*.py' -v
python -m unittest discover -s tests -p 'test_scoring.py' -v
```

Tests cover exact source citations, principal-specific encoder inputs,
deletion, authentication, disabled-provider behavior, malformed vectors,
bounded corpus handling, fusion deduplication, the hashing baseline and metric
calculation. These checks do not establish production security. Model
truncation, concurrency, resource isolation, persistent vector indexing,
and calibration with a held-out set remain follow-on work. The optional
[model-assisted answer endpoint](document-intelligence-generation.md) verifies
exact source selection, not semantic entailment. Keep the service on a trusted local development host.
