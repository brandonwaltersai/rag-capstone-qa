# Evidence-unit selection: actual CPU experiment results (2026-12-18)

[Preregistered method and criteria](document-intelligence-unit-selection.md)
were committed at
[37031fa1f064b004b75f05c35ac732fa8b76a00d](https://github.com/brandonwaltersai/rag-capstone-qa/commit/37031fa1f064b004b75f05c35ac732fa8b76a00d)
before inference. All seven experiment reports were produced with the unchanged
configuration on Linux x86_64, Python 3.12.16, CPU PyTorch 2.6.0, Transformers
4.53.3, Sentence Transformers 5.0.0, four CPU threads. No threshold/prompt
adjustments or tuning were made using either split. The recorded timing is
single-run mean query latency, not a throughput benchmark.

[CI run 50427909061](https://github.com/brandonwaltersai/rag-capstone-qa/actions/runs/50427909061)
repeated all seven reports with two threads. Every metric and selection count
matched except latency.

## Development (6 positive, 2 negative)

| Selection | Exact positive | Gold-unit recall | Correct negative abstention | Negative answers | Rejected | Provider errors |
|---|---:|---:|---:|---:|---:|---:|
| Lexical unit | 1/6 | 33.33% | 0/2 | 2/2 | 0/8 | 0 |
| SmolLM2 ID | 0/6 | 0.00% | 0/2 | 1/2 | 7/8 | 0 |
| Qwen ID | 2/6 | 75.00% | 0/2 | 2/2 | 0/8 | 0 |

## Held-out (12 positive, 4 negative)

All four arms retrieve complete gold evidence on 12/12 positive questions
using the identical learned MiniLM hybrid configuration.

| Metric | Lexical unit | SmolLM2 quote | SmolLM2 ID | Qwen ID |
|---|---:|---:|---:|---:|
| Exact positive answer | 6/12 (50.00%) | 0/12 | 0/12 | 8/12 (66.67%) |
| Gold-unit macro recall | 62.50% | 0.00% | 0.00% | 95.83% |
| Gold-unit macro precision | 75.00% | 0.00% | 0.00% | 87.50% |
| Positive answer rate | 12/12 | 0/12 | 0/12 | 12/12 |
| Correct negative abstention | 0/4 | 0/4 | 0/4 | 0/4 |
| Incorrect negative answers | 4/4 | 0/4 | 0/4 | 4/4 |
| Verification rejections | 0/16 | 16/16 | 16/16 | 0/16 |
| Returned claims | 16 | 0 | 0 | 25 |
| Valid citations / exact source units | 16/16 | N/A | N/A | 25/25 |
| Provider errors | 0 | 0 | 0 | 0 |
| Mean query latency (ms) | 57.672 | 5878.510 | 3899.275 | 2652.026 |
| Peak process RSS (GiB) | 0.463 | 2.422 | 2.424 | 3.191 |
| Preregistered acceptance | FAIL | FAIL | FAIL | FAIL |

SmolLM2 fails the quote and ID contracts on this corpus, even with complete
retrieval. It terminated all generated proposals without token-budget
truncation; the ID adapter rejected all 16 held-out proposals as invalid.
The ID prompt and output budget differ from the quote prompt and budget,
so latency differences are descriptive rather than controlled throughput
conclusions.

Qwen obeyed the ID schema on all 16 held-out and all 8 development queries.
It was the best tested selection arm by exact positive match and macro
gold-unit recall, but that is **not** a deployment recommendation.
Every negative received an answer, all exact source excerpts but none
responsive to the unanswerable query. Citation verification is provenance,
not semantic correctness. There were no successful model abstentions on
the held-out set, including SmolLM2, whose negative rejections must not
be counted as abstentions.

### Qwen error analysis

Of the four non-exact positive cases, three (T01, T03, T04) selected
the required source unit plus an unnecessary or unrelated unit. One (T09)
missed one of two required cross-document units. The four unanswerable
questions T13–T16 all received irrelevant, source-valid excerpts.
The model selected 14 of the 15 required gold units across positive
questions (macro recall 95.83%, micro recall 93.33%). Thus full retrieval,
high recall and perfect source provenance coexist with incomplete,
overinclusive or nonresponsive answers.

**Retain the deterministic provenance gate and investigate relevance and
abstention before deployment.** Next experiment: use a separately labeled
development set to design and calibrate a sentence relevance scorer and
answerability gate, and evaluate on a new, independently reviewed held-out
set. Include both multi-source completeness and near-match unanswerables;
report selective risk versus coverage, false-answer rate and the
runtime cost. Do not retroactively tune this held-out result.

## Measured reports

All JSON files retain per-question scores, returned source units,
fixture and prompt SHA-256, model repository revisions and per-file hashes,
package versions, timing, memory and per-criterion results:

- [Lexical development](../eval/document_intelligence/model-results/2026-12-18-unit-selection/lexical-unit-development.json)
- [Lexical held-out](../eval/document_intelligence/model-results/2026-12-18-unit-selection/lexical-unit-heldout.json)
- [SmolLM2 quote held-out](../eval/document_intelligence/model-results/2026-12-18-unit-selection/smol-quote-heldout.json)
- [SmolLM2 ID development](../eval/document_intelligence/model-results/2026-12-18-unit-selection/smol-unit-development.json)
- [SmolLM2 ID held-out](../eval/document_intelligence/model-results/2026-12-18-unit-selection/smol-unit-heldout.json)
- [Qwen ID development](../eval/document_intelligence/model-results/2026-12-18-unit-selection/qwen-unit-development.json)
- [Qwen ID held-out](../eval/document_intelligence/model-results/2026-12-18-unit-selection/qwen-unit-heldout.json)

The experiment is small and implementer-labeled, and includes a single run
per arm rather than repeated trials; no independent human review, system
accreditation, network isolation attestation or production model deployment
is claimed. The public runtime API is unchanged. Model weights are not
committed. No real personal or mission data were used.
