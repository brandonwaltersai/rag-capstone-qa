# Planned pilot configuration

Status: planned, not run. Recorded before any reviewer questions exist. The pilot is exploratory and cannot qualify the system.

## What is tested
The same 50 reviewer questions are run twice, changing only the last step:

| Arm | Retrieval | Answer step | Question it answers |
|---|---|---|---|
| A. Retrieval | MiniLM hybrid | None | Was all the required evidence found? |
| B. Selector | MiniLM hybrid | Deterministic selector | Was exactly the right evidence returned, or correctly declined? |

Arm B runs in the evaluation runner. The application does not include the selector.

## Fixed settings

| Setting | Value |
|---|---|
| Retrieval mode | `hybrid` (SQLite FTS5 and vector search, combined by reciprocal rank) |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` |
| Passages per question | 10 |
| Minimum similarity | 0.35 (application default) |
| Selector | `eval/experiment12_deterministic.py` |
| Quarantine, conflict classification, reranking, semantic checks | Off |
| Dependencies | `torch==2.6.0` (CPU), `requirements-document-intelligence-experiment.txt`, `jsonschema==4.23.0`, Python 3.12 |
| Data size | 50 to 100 documents, at most 256 passages |

With 10 passages returned per question, a small document set would make arm A look perfect because almost everything is returned. The minimum of 50 documents avoids that.

## Commands
Linux x86-64, from the project folder in a clean Python 3.12 environment. The first block needs internet access; the second does not.

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.6.0'
python -m pip install -r requirements-document-intelligence-experiment.txt jsonschema==4.23.0
PYTHONPATH=. python scripts/fetch_docint_models.py --kind embedding --model-dir .docint-models
```

```bash
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python -m eval.experiment08_live --manifest pilot.json --mode hybrid \
  --backend sentence-transformers --model-path .docint-models/embedding \
  --top-k 10 --summary-only > arm-a.json
python -m eval.experiment08_live --manifest pilot.json --mode hybrid \
  --backend sentence-transformers --model-path .docint-models/embedding \
  --top-k 10 --selector deterministic --summary-only > arm-b.json
```

## What will be reported
- **Arm A:** `gold_retrieval_hits` out of the 20 answerable questions, and `category_recall`. No pass mark is set. This arm says nothing about declining.
- **Arm B:** exact answers out of 20, false answers and correct abstentions out of 30, security rejections and system errors. These are compared with the [contract's acceptance rules](../document-intelligence-experiment-08-contract.md) for information only. The selector has no contradiction result with these settings, so the 6 contradiction questions cannot score as correct and the most it can reach is 24 of 30.
- `gold_retrieval_hits` and `manifest_sha256` must be the same in both reports. If they differ, the run is invalid.

## Expected result
The selector is expected to decline most questions, because it only recognizes a few fixed wordings. Abstentions could therefore look good while exact answers are close to zero. **Always report the two together.**

## How the result will be used

| Arm A finds the evidence | Arm B answers exactly | Work on next |
|---|---|---|
| Rarely | Rarely | Retrieval |
| Usually | Rarely | Answer selection |
| Usually | Usually | Prepare the final test |

"Rarely" and "usually" are judgments, not thresholds; 20 questions are too few for more.

## Before the run
Record the manifest SHA-256 and code commit in the [custody checklist](custody-checklist.md). Changing any setting above after the questions have been seen needs a new record that says what changed and why.
