# Pinned CPU model experiment — milestone 6

**Scope:** public pretrained weights and the existing fictional corpus only.
This is a reference experiment, not production model validation, an Ollama
performance test, an independent evaluation, or an accredited deployment.

## Experimental design

- Frozen retrieval fixture (12 one-passage fictional documents, 14 positive and
  4 unanswerable questions): `cdb49a19e420a0c77f409ad479f14a6eb2151d3739e9ee52954fb0acddd863ca`.
- Frozen gold answer labels: `d43e8c0e45fccfdf833277a23d06d17e020977d551c2fbcba96b894dd6266814`.
- Same top-k = 3, cosine threshold = 0.35, lexical tokenizer, RRF offset = 60,
  scorer and gold labels as the earlier benchmark. No threshold search.
- Public [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41)
  and [SmolLM2-360M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct/tree/a10cc1512eabd3dde888204e902eca88bddb4951),
  both Apache-2.0 per their model cards. The manifest pins their repository
  revisions and weight SHA-256/byte lengths; the expected individual config
  and tokenizer SHA-256 values were recorded from acquisition at those
  revisions. The acquisition step downloads only the named public files,
  including safetensors instead of pickle-format weights.
- Inference loads local files on CPU only, without custom remote code;
  Hugging Face offline flags and telemetry opt-out are set before package import.
  These settings are not an OS-enforced network isolation guarantee.
- The generation experiment uses the existing source-unit verification
  function and prompt with stable short request-scoped evidence aliases
  (E1, E2, E3), not random runtime identifiers. This choice avoids UUID
  variability and does not expose gold document labels. It is a benchmark-only
  Transformers adapter, not a deployed API backend. Greedy decoding, float32,
  2048 input-token budget and 256 output-token budget, with incomplete output
  rejected. No JSON grammar constraint, post-hoc correction or retry.
- Dependency versions and model file hashes are recorded in the JSON reports;
  the version-pinned experiment requirements are not a hash-locked supply
  chain or vulnerability attestation.

## Measured retrieval on 2026-12-18

Actual inference on Linux x86_64 CPU, Python 3.12.16, PyTorch 2.6.0+cpu,
Transformers 4.53.3, Sentence Transformers 5.0.0, four CPU threads.
Latency is mean wall-clock retrieval time across 18 questions, not production
throughput; embeddings are recomputed for each request and model load is
excluded. MiniLM load was approximately 3.54 s; process peak RSS at the end of
retrieval was approximately 472.6 MiB (Linux ru_maxrss, includes libraries).
This is one run, not a distribution of repeated measurements.

| Mode | Precision@3 | Recall@3 | MRR@3 | Hit@3 | Negative retrieval | Mean ms |
|---|---:|---:|---:|---:|---:|---:|
| BM25 lexical | 30.95% | 78.57% | 0.7857 | 78.57% | 2/4 | 0.501 |
| Hashing vector | 23.81% | 64.29% | 0.6429 | 64.29% | 0/4 | 4.814 |
| Hashing hybrid | 30.95% | 78.57% | 0.7857 | 78.57% | 2/4 | 5.313 |
| MiniLM vector | 28.57% | 82.14% | 0.8571 | 85.71% | 1/4 | 39.862 |
| MiniLM hybrid | 35.71% | 92.86% | 0.8214 | 92.86% | 2/4 | 39.779 |

The learned hybrid improves macro recall by 14.29 percentage points over both
lexical and hashing hybrid; it recovers Q11 and Q13 but still misses Q12
(the finished clay / kiln paraphrase). Both hybrid modes return candidates for
Q16 and Q17, which are unanswerable. This is a retrieval behavior, not a
hallucination or answer-rate measurement. MiniLM vector alone has higher
reciprocal rank but lower full evidence retrieval and misses Q09/Q10/Q12 in
whole or part. No tuning on these examples is justified as held-out validation.

[Per-question retrieval results and provenance](../eval/document_intelligence/model-results/2026-12-18/learned-retrieval.json).

## Measured model-assisted answer selection on 2026-12-18

The real SmolLM2 model ran both lexical and MiniLM-hybrid evaluation arms.
All 18 questions per arm were scored. The application-level generator was
called 16 times per arm (the two no-evidence queries bypassed inference),
with zero provider failures and zero incomplete generations.

| Metric | Lexical + SmolLM2 | MiniLM hybrid + SmolLM2 |
|---|---:|---:|
| Complete gold evidence present (positive queries) | 11/14 (78.57%) | 13/14 (92.86%) |
| Accepted positive answers | 0/14 | 0/14 |
| Exact answer match | 0/14 | 0/14 |
| Verification rejections | 16/18 | 16/18 |
| Correct negative abstentions | 2/4 | 2/4 |
| Returned answers on negative questions | 0/4 | 0/4 |
| Citation-ID validity among returned claims | N/A (0 claims) | N/A (0 claims) |
| Exact source-unit rate among returned claims | N/A (0 claims) | N/A (0 claims) |
| Provider errors | 0 | 0 |
| Mean end-to-end query time | 5.025 s | 4.538 s |

The result is **not a viable answer-selection model under this contract**.
There was no model-produced successful abstention in either arm; the two
correct negative abstentions were caused by empty retrieval, while the
keyword-overlap negatives were verification rejections, not abstentions.
The near-5-second mean includes retrieval and generation, with no sampling
or retries; the observed difference between arms is not a latency conclusion.
Generator load was approximately 0.79 s, with process peak RSS approximately
2.49 GiB during the combined experiment. A higher-performing retriever did
not fix the answer model's interface failure.

After the measured run, a separate Q01 diagnostic using the same model,
lexical evidence and prompt returned one claim containing BOTH consecutive
sentences from the evidence passage. The gate requires a single exact
sentence/line unit and rejected it. This identifies one concrete failure
mechanism, not the reason for all 32 rejections. The exploratory diagnostic
did not alter the benchmark, prompt, scoring or report. Do not weaken the
gate or portray zero returned claims as perfect citation accuracy.

- [Lexical answer results](../eval/document_intelligence/model-results/2026-12-18/learned-answer-lexical.json)
- [Learned hybrid answer results](../eval/document_intelligence/model-results/2026-12-18/learned-answer-hybrid.json)

**Decision:** Retain MiniLM hybrid as a candidate for a larger held-out
retrieval study. Do not promote SmolLM2 to the application backend. Evaluate
a separately designed, sentence-unit ID selection contract with a larger
instruction model on a fresh development set, then freeze the configuration
and evaluate on an independently reviewed held-out set. Preserve the strict
server-side provenance gate.

## Reproduce

On a trusted Linux x86_64 host with enough disk and RAM, use an isolated
Python 3.12 environment. The acquisition step needs network access; the
inference step needs only the downloaded files. No access tokens are needed.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.6.0'
python -m pip install -r requirements-document-intelligence-experiment.txt
python -m pip check
PYTHONPATH=. python scripts/fetch_docint_models.py --model-dir .docint-models
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
python -m document_intelligence.learned_benchmark \
  --model-dir .docint-models --output-dir .docint-model-experiment --threads 4
```

Use `--phase retrieval` or `--phase answer` to run only the relevant phase.
The dedicated GitHub workflow runs a bounded CPU experiment and uploads only
synthetic JSON results. Model weights, credentials and real documents are not
committed. Different CPU/runtime versions can alter latency and model output;
the dependency and provenance metadata make variance auditable. A provider
failure exits nonzero; poor quality is reported rather than treated as an
infrastructure failure.

## Residual limitations

A tiny, implementer-labeled fixture is vulnerable to optimism and cannot
establish population performance. Next: separately authored held-out questions,
more realistic document lengths, repeated trials, comparison against a larger
instruct model, and relevance/abstention calibration followed by frozen
evaluation. The deployed application has not changed to use these learned
weights. An exact citation or source quote is not proof of semantic entailment
or a correct response to the query.
