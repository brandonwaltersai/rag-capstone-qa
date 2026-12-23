# Walkthrough: supported retrieval and access controls

One command starts the real service on this computer with two temporary users,
checks eight behaviors over HTTP, and deletes everything it created. It needs no
model, network or existing data, and takes a few seconds.

After the [one-time install](../README.md#run-it-locally), from the repository
folder:

```bash
.venv/bin/python -m scripts.docint_walkthrough
```

It ends with `All 8 steps passed`, or stops at the first step that does not hold.

## What each step shows

| Step | Result | Where it is enforced |
|---|---|---|
| 1. Token required | No token or a wrong token gets 401 | `operations.py`, `settings.py` |
| 2. Exact quotes | The returned text equals the source, with a document and citation ID | `store.py` |
| 3. Search modes | Lexical misses "refueling" for "refuelling"; vector and hybrid find it | `store.py`, `retrieval.py` |
| 4. A match is not an answer | Lexical search returns the pump manual for "Who won the football match?" | see limits below |
| 5. Text in documents is data | An embedded instruction is quoted, not followed; `/v1/answer` is off (503) | `api.py` |
| 6. Users are isolated | Bob cannot list, find or delete Alice's documents | `store.py`: one database per user |
| 7. Limits | Document budget 409, oversized request 413, separate budgets per user | `store.py`, `operations.py` |
| 8. Deletion and metrics | Deleted text is no longer found; metrics contain counts and times only | `store.py`, `operations.py` |

The walkthrough allows 3 documents per user so step 7 is quick; the default is
100. It also turns on the `hashing` vector search, which is off by default.

## Limits to state when showing this

- **"Evidence found" means words or spelling matched, not that the question was
  answered.** Default lexical search matches any shared word, including "the".
  The browser workspace labels such results, but the API does not.
- **Vector search here compares spelling, not meaning.** `hashing` is a
  baseline. The learned model has only been
  [measured on small synthetic sets](document-intelligence-model-experiment.md).
- **Isolation is enforced by the application.** Anyone with access to the
  server process or its files can read every user's text, which is not
  encrypted.
- **Deletion removes a document from search.** It does not securely erase it from
  disk or backups.
- Step 5 shows that search does not act on instructions. It does not test a
  model's resistance to them.

This is a demonstration on synthetic text, not a security review or an accuracy
measurement. The production decision remains
[NO-GO](engineering-consolidation-closure.md).

## Explain it yourself

Try answering each question before opening the linked page.

1. Why can Bob not reach Alice's documents even if he knows a document ID?
   ([setup guide](document-intelligence.md#architecture))
2. What does an exact quote prove, and what does it not prove?
   ([README](../README.md#how-it-works))
3. Why does hybrid search return something for the football question when vector
   search alone does not? ([retrieval](document-intelligence-retrieval.md))
4. Why is model-assisted answering off by default?
   ([results](document-intelligence-unit-selection-results.md))
5. What is missing before this could be used in production?
   ([closure record](engineering-consolidation-closure.md))

## Evidence

Checked on 2026-12-22 at main commit `87832fc`, before this page was added:
a clean Python 3.12 install from `requirements/app.txt`, then all 252 tests with
`requirements/dev.txt`, passed locally on Linux. The five workflows on that commit
also passed on GitHub. `tests/test_document_walkthrough.py` runs the walkthrough
in CI, and checks that it fails when two users share a store.
