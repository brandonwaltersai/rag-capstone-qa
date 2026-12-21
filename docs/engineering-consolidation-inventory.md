# Engineering consolidation inventory

Frozen reference: `36117ab547543516245b57e4962664a8f7b16e00` on archive/experiments-08-13-frozen. Research expansion is suspended; no production promotion implied.

Scope: all 106 files added relative to main in the frozen research comparison (186 commits, 2,915 lines). Existing main files are outside this delta inventory.

Verified: 125 regression tests (run 50895924376, job 157103783595); operational recovery run 50895924335; learned-model historical run 50893134481. CI success is not model qualification. Learned job 157103782914 was pending at inventory time and later succeeded; see engineering-consolidation-closure.md.

## .github

| File | Added lines | Disposition |
|---|---:|---|
| `.github/workflows/experiment08.yml` | 206 | CI consolidation candidate |
| `.github/workflows/experiment09-models.yml` | 53 | Removed after the freeze; duplicated by the pinned learned job in experiment08.yml |
| `.github/workflows/experiment13.yml` | 45 | CI consolidation candidate |

## docs

| File | Added lines | Disposition |
|---|---:|---|
| `docs/document-intelligence-experiment-08-baselines.md` | 17 | Historical evidence |
| `docs/document-intelligence-experiment-08-contract.md` | 30 | Historical evidence |
| `docs/document-intelligence-experiment-10-security.md` | 21 | Historical evidence |
| `docs/document-intelligence-experiment-11-review.md` | 13 | Historical evidence |
| `docs/document-intelligence-experiment-11h-findings.md` | 3 | Historical evidence |
| `docs/document-intelligence-experiment-12-closure.md` | 26 | Historical evidence |
| `docs/document-intelligence-experiment-12d-results.md` | 13 | Historical evidence |
| `docs/document-intelligence-experiment-12i-results.md` | 14 | Historical evidence |

## eval

| File | Added lines | Disposition |
|---|---:|---|
| `eval/experiment08_generate.py` | 45 | Research; review for selective promotion |
| `eval/experiment08_leakage.py` | 19 | Research; review for selective promotion |
| `eval/experiment08_live.py` | 139 | Research; review for selective promotion |
| `eval/experiment08_manifest.py` | 99 | Research; review for selective promotion |
| `eval/experiment08_manifest.schema.json` | 149 | Research; review for selective promotion |
| `eval/experiment08_metrics.py` | 22 | Research; review for selective promotion |
| `eval/experiment08_pipeline.py` | 32 | Research; review for selective promotion |
| `eval/experiment08_runner.py` | 34 | Research; review for selective promotion |
| `eval/experiment08_scenarios.py` | 28 | Research; review for selective promotion |
| `eval/experiment08_scoring.py` | 22 | Research; review for selective promotion |
| `eval/experiment08_semantic.py` | 28 | Research; review for selective promotion |
| `eval/experiment08_statistics.py` | 9 | Research; review for selective promotion |
| `eval/experiment09_calibration.py` | 34 | Research; review for selective promotion |
| `eval/experiment09_gate.py` | 14 | Research; review for selective promotion |
| `eval/experiment09_pipeline.py` | 24 | Research; review for selective promotion |
| `eval/experiment09_provenance.py` | 27 | Research; review for selective promotion |
| `eval/experiment09_rerank.py` | 31 | Research; review for selective promotion |
| `eval/experiment09_semantic.py` | 33 | Research; review for selective promotion |
| `eval/experiment10_benchmark.py` | 43 | Research; review for selective promotion |
| `eval/experiment10_calibration_cases.py` | 23 | Research; review for selective promotion |
| `eval/experiment10_calibration_run.py` | 22 | Research; review for selective promotion |
| `eval/experiment10_constraints.py` | 40 | Research; review for selective promotion |
| `eval/experiment10_context.py` | 26 | Research; review for selective promotion |
| `eval/experiment10_discovery.py` | 25 | Research; review for selective promotion |
| `eval/experiment10_hybrid.py` | 24 | Research; review for selective promotion |
| `eval/experiment10_injection.py` | 19 | Research; review for selective promotion |
| `eval/experiment10_security.py` | 24 | Research; review for selective promotion |
| `eval/experiment11_adaptive.py` | 11 | Research; review for selective promotion |
| `eval/experiment11_composition.py` | 34 | Research; review for selective promotion |
| `eval/experiment11_corpus.py` | 30 | Research; review for selective promotion |
| `eval/experiment11_qualification.py` | 23 | Research; review for selective promotion |
| `eval/experiment11_qwen.py` | 28 | Research; review for selective promotion |
| `eval/experiment11_selection.py` | 39 | Research; review for selective promotion |
| `eval/experiment11_verify.py` | 34 | Research; review for selective promotion |
| `eval/experiment12_choice.py` | 14 | Research; review for selective promotion |
| `eval/experiment12_completeness.py` | 34 | Research; review for selective promotion |
| `eval/experiment12_composition_benchmark.py` | 16 | Research; review for selective promotion |
| `eval/experiment12_conflict.py` | 27 | Research; review for selective promotion |
| `eval/experiment12_corpus.py` | 27 | Research; review for selective promotion |
| `eval/experiment12_deterministic.py` | 27 | Research; review for selective promotion |
| `eval/experiment12_e2e.py` | 26 | Research; review for selective promotion |
| `eval/experiment12_generalization.py` | 29 | Research; review for selective promotion |
| `eval/experiment12_interpret.py` | 33 | Research; review for selective promotion |
| `eval/experiment12_isolation.py` | 18 | Research; review for selective promotion |
| `eval/experiment13_concurrent.py` | 64 | Research; review for selective promotion |
| `eval/experiment13_operational.py` | 52 | Research; review for selective promotion |

## tests

| File | Added lines | Disposition |
|---|---:|---|
| `tests/test_experiment08_generate.py` | 22 | Preserve regression evidence |
| `tests/test_experiment08_leakage.py` | 18 | Preserve regression evidence |
| `tests/test_experiment08_live.py` | 12 | Preserve regression evidence |
| `tests/test_experiment08_manifest.py` | 46 | Preserve regression evidence |
| `tests/test_experiment08_metrics.py` | 21 | Preserve regression evidence |
| `tests/test_experiment08_pipeline.py` | 16 | Preserve regression evidence |
| `tests/test_experiment08_runner.py` | 19 | Preserve regression evidence |
| `tests/test_experiment08_scenarios.py` | 22 | Preserve regression evidence |
| `tests/test_experiment08_schema.py` | 19 | Preserve regression evidence |
| `tests/test_experiment08_scoring.py` | 18 | Preserve regression evidence |
| `tests/test_experiment08_semantic.py` | 15 | Preserve regression evidence |
| `tests/test_experiment08_statistics.py` | 14 | Preserve regression evidence |
| `tests/test_experiment09_access.py` | 32 | Preserve regression evidence |
| `tests/test_experiment09_adaptive.py` | 12 | Preserve regression evidence |
| `tests/test_experiment09_adversarial.py` | 21 | Preserve regression evidence |
| `tests/test_experiment09_boundary.py` | 13 | Preserve regression evidence |
| `tests/test_experiment09_calibration.py` | 20 | Preserve regression evidence |
| `tests/test_experiment09_choice.py` | 12 | Preserve regression evidence |
| `tests/test_experiment09_completeness.py` | 14 | Preserve regression evidence |
| `tests/test_experiment09_composition.py` | 15 | Preserve regression evidence |
| `tests/test_experiment09_concurrent.py` | 27 | Preserve regression evidence |
| `tests/test_experiment09_conflict.py` | 13 | Preserve regression evidence |
| `tests/test_experiment09_constraints.py` | 15 | Preserve regression evidence |
| `tests/test_experiment09_context.py` | 13 | Preserve regression evidence |
| `tests/test_experiment09_corpus.py` | 18 | Preserve regression evidence |
| `tests/test_experiment09_corpus_v2.py` | 14 | Preserve regression evidence |
| `tests/test_experiment09_deterministic.py` | 11 | Preserve regression evidence |
| `tests/test_experiment09_e2e.py` | 12 | Preserve regression evidence |
| `tests/test_experiment09_expanded_live.py` | 12 | Preserve regression evidence |
| `tests/test_experiment09_gate.py` | 14 | Preserve regression evidence |
| `tests/test_experiment09_hardening.py` | 26 | Preserve regression evidence |
| `tests/test_experiment09_hybrid.py` | 11 | Preserve regression evidence |
| `tests/test_experiment09_injection.py` | 16 | Preserve regression evidence |
| `tests/test_experiment09_interpret.py` | 27 | Preserve regression evidence |
| `tests/test_experiment09_isolation.py` | 17 | Preserve regression evidence |
| `tests/test_experiment09_live_selection.py` | 16 | Preserve regression evidence |
| `tests/test_experiment09_operational.py` | 13 | Preserve regression evidence |
| `tests/test_experiment09_paraphrase.py` | 6 | Preserve regression evidence |
| `tests/test_experiment09_pipeline.py` | 29 | Preserve regression evidence |
| `tests/test_experiment09_provenance.py` | 10 | Preserve regression evidence |
| `tests/test_experiment09_qualification.py` | 13 | Preserve regression evidence |
| `tests/test_experiment09_quarantine.py` | 16 | Preserve regression evidence |
| `tests/test_experiment09_recovery.py` | 49 | Preserve regression evidence |
| `tests/test_experiment09_rejection_codes.py` | 10 | Preserve regression evidence |
| `tests/test_experiment09_rerank.py` | 21 | Preserve regression evidence |
| `tests/test_experiment09_security_boundaries.py` | 26 | Preserve regression evidence |
| `tests/test_experiment09_selection.py` | 12 | Preserve regression evidence |
| `tests/test_experiment09_semantic.py` | 10 | Preserve regression evidence |
| `tests/test_experiment09_verify_answer.py` | 15 | Preserve regression evidence |

## Execution lineages (static import analysis)

Of 47 experiment modules, including experiment12_decision and source_assurance:

- **Offline selection path, 30 modules.** Entry points experiment08_live, experiment08_generate, experiment08_pipeline, experiment12_e2e and experiment13_*. This is the canonical research path.
- **Learned job only, 14 modules.** experiment09_calibration, experiment09_gate, experiment09_pipeline, experiment09_provenance, experiment10_benchmark, experiment10_calibration_cases, experiment10_calibration_run, experiment10_context, experiment10_discovery, experiment10_hybrid, experiment10_security, experiment11_qwen, experiment12_choice, experiment12_composition_benchmark. The Experiment 09 and 10 modules here assess supplied hypotheses and do not feed the selection path. Historical; do not extend.
- **Exercised only by tests, 3 modules.** experiment08_semantic, experiment08_statistics, experiment11_qualification. Retain for independent qualification.

Overlap: exact-text provenance is checked in document_intelligence.generation.verify_proposal, experiment09_provenance.verify and source_assurance.resolve_spans. The application verifier is canonical for release decisions; resolve_spans adds document offsets for scoring; experiment09_provenance is historical. No supported application module imports eval.
