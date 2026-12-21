# Consolidation architecture decision

Status: proposed integration architecture; research freeze implemented. No production qualification.

## Decision
Retain the existing FastAPI modular monolith, principal-scoped SQLite FTS5 store, optional local retrieval and existing operational admission controls. Do not reorganize the entire application or add infrastructure without a demonstrated need.

## Component ownership and overlap
| Responsibility | Existing research candidates | Disposition |
|---|---|---|
| Dataset integrity | experiment08_manifest, schema, leakage, semantic, pipeline; experiment11_qualification | One manifest validation boundary; keep independent review external |
| Evaluation | experiment08_scoring, metrics, runner, statistics | Retain separate pure scoring and aggregation; do not duplicate |
| Retrieval | experiment09_rerank, experiment11_adaptive | Optional ranker; adaptive policy remains research |
| Selection | experiment11_selection, experiment11_qwen, experiment12_choice, experiment12_deterministic, experiment12_interpret | Single selector interface; deterministic and expanded grammar are narrow research controls; Qwen and bounded choice not promoted |
| Semantic assurance | experiment09_gate, pipeline, semantic; experiment10_context, discovery, constraints, hybrid; experiment11_verify, composition; experiment12_conflict | One orchestration boundary; no promotion of template-derived semantic decisions |
| Security | experiment10_injection, experiment12_isolation, completeness; experiment09_provenance | Separate untrusted content handling from immutable source verification; quarantine is not proof of safety |
| Operational | experiment13_operational, concurrent | Preserve distinct sequential and concurrency workloads; shared summary function |
| Integration harness | experiment08_live | Extract policy from benchmark runner only after parity tests; do not import eval into application |

## Minimal supported interface
Existing retrieval API remains unchanged. A future optional evidence assurance interface accepts authenticated source candidates and a question, returns a typed decision with exact source references and a reason. Distinguish ANSWERED, INSUFFICIENT_EVIDENCE, CONTRADICTORY_EVIDENCE, SECURITY_REJECTION, SYSTEM_ERROR. No answer may be released without immutable source verification and principal authorization. Unsupported patterns abstain. Candidate selection is not semantic proof.

Keep research on frozen commit 36117ab547543516245b57e4962664a8f7b16e00. No bulk file moves or deletion during initial consolidation. Do not promote learned models based on CI success. Existing experiment runner conflates retrieval candidates with answers in retrieval-only metrics; report retrieval separately from answer quality. Record rejection reasons after final verification, and include provenance work in end-to-end timing before promoting a benchmark.

## Integration sequence and gates
1. Freeze and inventory (implemented).
2. Establish CI separation: offline tests on PR, full learned research on explicit dispatch; preserve scripts and model pins.
3. Extract one small, pure boundary at a time, preserving old behavior and adding parity tests. No eval imports in supported application.
4. Integrate behind opt-in configuration only after source identity, offsets, authorization and failure handling are validated.
5. Freeze independent benchmark before evaluating; use existing Experiment 08 acceptance contract. No claim of generalization from synthetic fixtures.
6. Review representative operational and security workloads; require explicit approval before release or main merge.

## Non-goals
No new models, microservices, Kubernetes, wholesale rewrite, production deployment or resume changes. Historical research remains reproducible from the frozen commit.
