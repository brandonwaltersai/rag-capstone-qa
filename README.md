# Document Intelligence Platform

Ask questions about your own documents and get back exact quotes with their
source, or "insufficient evidence" when nothing matches. It runs
locally, keeps each user's documents separate, and never returns text a model
wrote itself.

**Status:** local reference application. Not approved for production: it has
not been independently tested. [What is still missing](#status)

## How it works

```mermaid
flowchart LR
  A[Authenticated request] --> B[Request limits]
  B --> C[User's own document store]
  C --> D[Lexical, vector or hybrid search]
  D --> E[Exact passages with citations]
  D -.optional.-> F[Local model proposes sentences]
  F --> G{Exact match<br/>in the source?}
  G -->|yes| H[Quoted answer]
  G -->|no| I[Rejected]
```

- **The model can only point, not write.** An optional local model proposes
  sentences. Code checks that each one is a complete, exact sentence from the
  retrieved passages before anything is returned.
- **Users are isolated.** Each has a separate SQLite database and search index.
- **Load is bounded.** Upload sizes, request times, and concurrent requests per
  user and overall are limited.
- **It is one FastAPI service**, with no external model API or extra
  infrastructure required.

An exact quote proves where text came from. It does not prove that the text
answers the question, which is what most of the evaluation work is about. The
default search matches shared words, so even "the" can produce a result.

## What the evaluation found

All results below use small synthetic test sets written within this project.
They guide development and do not show how the system performs on real questions.

| Question | Result |
|---|---|
| Does learned retrieval help? | Yes, on 14 answerable questions: MiniLM hybrid search raised recall from 78.57% to 92.86% over lexical search ([details](docs/document-intelligence-model-experiment.md)) |
| Can a small local model choose the evidence? | Not reliably. Qwen2.5-0.5B matched 8 of 12 answers exactly, but also answered all 4 questions it should have declined ([details](docs/document-intelligence-unit-selection-results.md)) |
| Do simple rules do better? | Only on the wording they were built for: 12 of 12 exact, with no false answers ([details](docs/engineering-consolidation-closure.md)). They declined all 3 answerable questions in seven differently worded examples ([test run](https://github.com/brandonwaltersai/rag-capstone-qa/actions/runs/50913236683)) |

No tested model met the acceptance criteria, and the rules have not been tested
on independent questions. Model-assisted answering is therefore off by default,
and the rules are not part of the application. The next step is a
[50-question pilot written by independent reviewers](docs/qualification/pilot-configuration.md),
with its settings fixed before any questions exist.

## Run it locally

Requires Git and Python 3.12. These commands are for macOS and Linux; the setup
guide has [Windows commands](docs/document-intelligence.md#windows).

**Install once:**

```bash
git clone https://github.com/brandonwaltersai/rag-capstone-qa.git
cd rag-capstone-qa
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements/app.txt
```

**Start it**, from inside the `rag-capstone-qa` folder:

```bash
TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export DOCINT_API_KEYS="{\"local-user\": \"$TOKEN\"}"
export DOCINT_DATA_DIR=.docint-data
echo "Your token: $TOKEN"
.venv/bin/python -m uvicorn document_intelligence.api:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Open `http://127.0.0.1:8000/`, paste the token and select **Connect**. Press
Ctrl+C in the terminal to stop. Each start creates a new token; your documents
are kept.

If something goes wrong, see [common setup problems](docs/document-intelligence.md#common-setup-problems).
The [setup guide](docs/document-intelligence.md) also covers the API and known
limitations.

To see retrieval and access controls working, run the
[walkthrough](docs/walkthrough.md). It uses temporary users and synthetic text:

```bash
.venv/bin/python -m scripts.docint_walkthrough
```

To run the tests:

```bash
.venv/bin/python -m pip install -r requirements/dev.txt
.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
```

Before committing, format and check the code. The same checks run on every pull
request:

```bash
.venv/bin/ruff format .
.venv/bin/ruff check .
```

## Status

| Part | Status |
|---|---|
| `document_intelligence/` | Supported local reference application; not qualified for production |
| `eval/experiment*`, `eval/source_assurance.py` | Frozen research (Experiments 08–13) on synthetic development data; not used by the application |
| `src/` | Original capstone |

Production decision: **NO-GO**. Independent evaluation data, independent
security review and representative workload tests do not exist yet. See the
[closure record and technical debt register](docs/engineering-consolidation-closure.md).

## Documentation

| Topic | Document |
|---|---|
| Eight-step demonstration of retrieval and access controls | [Walkthrough](docs/walkthrough.md) |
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

## Original capstone: Retrieval-Grounded Service Center Chatbot

The project began as this capstone. Its code is in `src/`, and its historical results are unchanged.

A RAG assistant for customer support that is designed to answer using an approved
knowledge base, requires valid citation IDs, and escalates when configured
safety or evidence checks fail. It does not independently verify every claim.

### The problem

Service centers spread knowledge across FAQs, policy docs, SOPs, and
troubleshooting notes. That fragmentation drives inconsistent answers, longer
resolution times, and repeat contacts — and generative AI makes it worse
before it makes it better, because an unconstrained LLM will answer
confidently from *outside* approved policy just as readily as from inside it.
That's an operational, legal, and reputational risk, not just a quality one.

### The approach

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

### Historical capstone evaluation (legacy scoring)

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

### What this demonstrates

This project reflects the intersection of AI engineering, governance, and
operational deployment — building systems that can state what they know,
show where it came from, expose uncertainty, and stop when the evidence runs out.

### Project structure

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

### Running it

```bash
pip install -r requirements.txt
cp .env.example .env          # add your OPENAI_API_KEY
python -m src.cli "How do I reset my password?"
python -m unittest discover -s tests -p 'test_scoring.py' -v  # offline checks
python -m pytest eval/regression_tests.py -v  # live provider integration
python -m eval.run_eval
```

### Stack

Python · OpenAI · FAISS · pandas · pytest

## Author

Brandon Walters — [LinkedIn](https://www.linkedin.com/in/bw172b29208/)
