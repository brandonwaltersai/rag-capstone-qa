# Evaluation results and measurement contract

The original capstone and public portfolio documentation report two historical
120-prompt evaluations. Preserve both sets of reported figures; their exact
run identifiers and artifacts have not been independently matched. Do not
treat them as a verified before/after comparison or replace cleared résumé metrics.

| Legacy metric | Earlier documented result | Final capstone / README result |
|---|---:|---:|
| Citation validity among answers (formerly grounded answer rate) | 100% | 100% |
| Retrieval presence (formerly retrieval coverage) | 96.7% | 98.3% |
| Outcome/reason agreement (formerly escalation appropriateness) | 88.3% | 89.2% |
| Mean latency | 1.95 s | 2.00 s |
| p95 latency | 3.17 s | 3.01 s |

The final report records 107 answers and 13 escalations. Neither historical
result establishes claim-level entailment or ground-truth answer correctness.

## Version 2 evaluation contract

- Citation validity: returned answers with nonempty cited IDs entirely within retrieved IDs.
- Retrieval presence: expected-answer prompts receiving at least one retrieved item, irrespective of relevance.
- Gold retrieval hit rate: expected-answer prompts with at least one labeled relevant ID retrieved, only among gold-labeled prompts. Null if none are labeled.
- Answer correctness and evidence entailment: unmeasured until independent labels/claim-level assessment are available.
- Outcome/reason accuracy: exact outcome and, for expected escalations with defined reasons, exact reason match.
- Escalation recall: actual escalations among expected escalations; unexpected escalation rate uses expected answers as denominator.

The evaluator reserves every expected escalation case before distributing the
remaining budget across lanes, uses no gold lane hints in inference, and records
selected prompt IDs, dataset hashes, model configuration, and metrics under a
unique run directory. Historical metrics are not directly comparable to this
protocol. No version 2 live benchmark is claimed here.

## Reproduction

Run the network-free scoring tests:

```bash
python -m unittest discover -s tests -p 'test_scoring.py' -v
```

For live integration testing, install requirements and configure an API key.
The evaluator builds missing knowledge-base and prompt caches from the public
datasets; live calls may incur provider charges.

```bash
python -m eval.run_eval --max-rows 120 --seed 42
python -m pytest eval/regression_tests.py -v
```

Use gold evidence IDs in the optional comma-separated `expected_kb_ids`
column for labeled retrieval assessment. Keep outcome labels separate from
inference inputs. Review dataset provenance and the evaluation artifact manifest
before publishing any newly measured results.
