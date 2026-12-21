# Retrieval-Grounded Service Center Chatbot

A RAG assistant for customer support that is designed to answer using an approved
knowledge base, requires valid citation IDs, and escalates when configured
safety or evidence checks fail. It does not independently verify every claim.

## The problem

Service centers spread knowledge across FAQs, policy docs, SOPs, and
troubleshooting notes. That fragmentation drives inconsistent answers, longer
resolution times, and repeat contacts — and generative AI makes it worse
before it makes it better, because an unconstrained LLM will answer
confidently from *outside* approved policy just as readily as from inside it.
That's an operational, legal, and reputational risk, not just a quality one.

## The approach

Rather than trusting the model to "know when it doesn't know," the system
makes ungrounded answers structurally difficult to return:

1. **Retrieve** top-k evidence from a FAISS index over a curated, lane-tagged
   knowledge base (17,880 entries), using vector retrieval with lexical tie-breaking.
2. **Generate** an answer constrained to that evidence only — the prompt
   explicitly instructs the model to treat retrieved text as read-only and to
   ignore any instructions embedded inside it.
3. **Hard-gate on citations** — if the response is missing citations, or cites
   a KB_ID that wasn't actually retrieved, the turn is escalated instead of
   returned. This is enforced in code rather than left to prompt compliance.
4. **Escalate before generation** whenever the query matches a safety trigger
   or falls outside the two supported lanes.

Every escalation produces a structured handoff ticket with the reason,
supporting evidence, and clarifying questions rather than a dead end.

## Historical capstone evaluation (legacy scoring)

The final evaluation run used **120 prompts** across the supported lanes.

| Metric | Result |
|---|---:|
| Answers | 107 |
| Escalations | 13 |
| Citation validity among returned answers | **100%** |
| Retrieval presence (legacy coverage) | **98.3%** |
| Escalation Appropriateness | **89.2%** |
| Mean Latency | **2.00s** |
| p95 Latency | **3.01s** |

Escalation reasons in the final run were: 6 missing/invalid-citation cases,
5 weak-evidence/model escalations, and 2 safety escalations.

These are historical reported results, not a new run of the amended evaluator. Citation validity does not measure claim support; retrieval presence does not measure relevance. The amended evaluator reserves negative cases and does not supply gold lane labels to the router. See the run history and definitions in [`docs/results.md`](docs/results.md).

## What this demonstrates

This project reflects the intersection of AI engineering, governance, and
operational deployment — building systems that can state what they know,
show where it came from, expose uncertainty, and stop when the evidence runs out.

## Project structure

```
src/
  config.py       lane routing, safety triggers, scope constants
  data_prep.py    dataset fetch + knowledge base cleaning + eval set construction
  indexing.py     embeddings + FAISS index, with content-signature caching
  pipeline.py     retrieval, generation, citation gate, escalation logic
  cli.py          ask a question from the command line
eval/
  run_eval.py         batch evaluation against the KPIs above
  regression_tests.py fixed regression suite (pytest)
docs/
  results.md      full evaluation results + how to reproduce
data/
  README.md       dataset sources and attribution
```

## Running it

```bash
pip install -r requirements.txt
cp .env.example .env          # add your OPENAI_API_KEY
python -m src.cli "How do I reset my password?"
python -m unittest discover -s tests -p 'test_scoring.py' -v  # offline checks
python -m pytest eval/regression_tests.py -v  # live provider integration
python -m eval.run_eval
```

## Stack

Python · OpenAI · FAISS · pandas · pytest

## Author

Brandon Walters — [LinkedIn](https://www.linkedin.com/in/bw172b29208/)


## Project extension: Secure Document Intelligence Platform (local reference)

The original capstone and its historical results remain unchanged. A separate
`document_intelligence` package adds an authenticated, local-first document
ingestion and extractive retrieval API using SQLite FTS5 and exact source
citations. Optional local vector and hybrid retrieval use either a character-
trigram baseline or an operator-supplied Sentence Transformers model. An
optional local Ollama adapter proposes exact source units, which a deterministic
gate verifies before returning a model-assisted extractive answer. No
abstractive answer accuracy or production security is claimed.

### Status

| Part | Status |
|---|---|
| `document_intelligence/` | Supported local reference application; not qualified for production |
| `eval/experiment*`, `eval/source_assurance.py` | Frozen research (Experiments 08–13) on synthetic development data; not used by the application |
| `src/` | Original capstone |

Production decision: **NO-GO**. Independent evaluation data, independent
security review and representative workload tests do not exist yet. See the
[closure record and technical debt register](docs/engineering-consolidation-closure.md).

### Documentation

| Topic | Document |
|---|---|
| Setup, API, isolation boundaries, limitations | [Local MVP guide](docs/document-intelligence.md) |
| Architecture decision and component ownership | [Consolidation architecture](docs/engineering-consolidation-architecture.md) |
| Retrieval modes and synthetic benchmark | [Retrieval](docs/document-intelligence-retrieval.md) |
| Quote verification and local model configuration | [Model-assisted answering](docs/document-intelligence-generation.md) |
| Browser interface | [Web workspace](docs/document-intelligence-workspace.md) |
| Request limits, telemetry, container, backup and recovery | [Operations and recovery](docs/document-intelligence-operations.md) |
| MiniLM and SmolLM2 results, including failures | [Pinned model experiment](docs/document-intelligence-model-experiment.md) |
| Evidence-unit selection study: lexical, SmolLM2 and Qwen; no arm met its criteria | [Results](docs/document-intelligence-unit-selection-results.md), [preregistered method](docs/document-intelligence-unit-selection.md) |
| Evaluation acceptance contract | [Experiment 08 contract](docs/document-intelligence-experiment-08-contract.md) |
| Independent qualification: materials only, no data collected | [Reviewer guide](docs/qualification/reviewer-guide.md), [pilot configuration](docs/qualification/pilot-configuration.md), [custody checklist](docs/qualification/custody-checklist.md), [reviewer request](docs/qualification/reviewer-brief.md) |
| Research results and limitations | [Experiment 12 closure](docs/document-intelligence-experiment-12-closure.md) |
| Research file inventory | [Consolidation inventory](docs/engineering-consolidation-inventory.md) |

### Tests

```bash
pip install -c constraints-document-intelligence.txt -r requirements-document-intelligence-test.txt
python -m unittest discover -s tests -p 'test_*.py'
```
