# Evidence-unit selection and held-out study — milestone 7

## Preregistered experiment

The prior measured experiment demonstrated that MiniLM hybrid improved
retrieval recall but a small instruction model copied multi-sentence passages
instead of selecting an exact source unit. This milestone introduces a
benchmark-only ID-selection adapter: the server enumerates individual
source sentence units and sends short request-local IDs to the model. The
model returns a strict JSON object containing only selected IDs or abstention;
the server reconstructs the quote proposal from the immutable evidence
snapshot and passes it through the existing strict source-unit gate. No model
text is returned. Unknown IDs, duplicate IDs, extra fields, malformed JSON,
empty answers and more than three selected units reject the whole proposal.

ID membership does not establish semantic relevance or entailment; a model
can return an irrelevant but exact sentence. The original API remains
unchanged. This is not a prompt-injection-proof or production release.

### Frozen dataset and procedure

Separate, implementer-authored synthetic document/question sets, frozen before
inference with SHA-256 values in `unit_benchmark.py`:
- Development: 7 documents, 8 questions (6 positive, 2 negative).
- Held-out: 12 documents, 16 questions (12 positive, 4 negative), including
  paraphrases, multi-sentence/multi-document answers, distractors and
  unanswerable keyword overlap.
- No overlapping document IDs, exact document text or questions. They are
  separate test families, **not independently human-labeled**. Gold labels are
  visible to scoring only; no labels, titles, original citation IDs or
  model-generated prose are passed through the ID-selection adapter.
- Fixed retrieval across all arms: pretrained MiniLM, hybrid RRF, top-k 3,
  cosine threshold 0.35. Preserve the old quote prompt and 256-token output
  budget for the matched quote control. The ID contract uses a frozen prompt
  and 96-token output budget, greedy decoding, float32 and CPU only. No retries,
  output repair, model fine-tuning or threshold optimization. Development and
  held-out execute without changing the configuration after seeing results.
- Models: pinned [SmolLM2-360M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct)
  and [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct),
  published Apache-2.0 model cards; use local safetensors, verified weight hashes,
  pinned revisions and config/tokenizer hashes (Qwen non-weight files also
  verified against Git blob IDs on initial acquisition).
- Four arms: deterministic lexical top-one sentence-ID overlap (no-model
  selection control; retrieval is still MiniLM hybrid), SmolLM2 original quote
  (held-out matched control), SmolLM2 ID, Qwen ID. This isolates the effect of
  the ID contract for SmolLM2 on the same held-out corpus and compares candidate
  models under the same ID contract. The controls differ in prompt and token
  budget as stated; no Qwen quote arm, no full factorial.
- Record evidence availability, exact gold-unit answer match, answer rate,
  gold precision/recall, abstention, erroneous answers on negatives,
  verification rejection, provider errors, exact-source citation integrity,
  latency and model provenance. Test quality is descriptive on very small
  sample sizes; no confidence claim about production use.

### Provisional laboratory acceptance criteria (not production accreditation)

On the held-out split, a candidate must meet **all**:
- At least 80% exact gold-unit match among positives.
- At least 75% correct abstention among negatives.
- Zero returned answers on negative queries.
- At least one returned claim and 100% citation-ID and exact-source-unit
  verification among returned claims.
- Zero provider errors.

Verification rejection is not successful abstention. Zero returned claims
means citation accuracy is undefined. Do not lower criteria after results;
even meeting these targets would only justify a larger independent study.

## Reproduce

Use the pinned Linux/Python CPU environment from the
[prior model experiment](document-intelligence-model-experiment.md).

```bash
PYTHONPATH=. python scripts/fetch_docint_models.py --kind unit-experiment --model-dir .docint-models
for arm in lexical-unit smol-quote smol-unit qwen-unit; do
  HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  python -m document_intelligence.unit_benchmark --arm "$arm" \
    --model-dir .docint-models --output-dir .docint-model-experiment --threads 4
done
```

Only public model artifacts and fictional documents are used; no API keys or
external inference. Offline settings are not an independently verified
network sandbox. The experiment workflow uploads synthetic reports only.

## Results

See [measured experiment results](document-intelligence-unit-selection-results.md)
for the completed evaluation and error analysis. No candidate met all
preregistered criteria.
