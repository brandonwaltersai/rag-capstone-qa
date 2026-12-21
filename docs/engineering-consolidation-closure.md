# Consolidation closure and release decision

Decision: production NO-GO; research baseline preserved; consolidation code checkpoint passed; documentation-only closure. Do not expand experiments to satisfy closure.

## Evidence and canonical references
- Frozen research: 36117ab547543516245b57e4962664a8f7b16e00, archive/experiments-08-13-frozen.
- Inventory: engineering-consolidation-inventory.md (106 research additions).
- Architecture and ownership: engineering-consolidation-architecture.md.
- Evaluation acceptance: document-intelligence-experiment-08-contract.md.
- Research results and limitations: document-intelligence-experiment-12-closure.md.
- Application security and operations: document-intelligence.md and document-intelligence-operations.md.
- Verified 127 tests and two response digest parity tests: run 50899741130 job 157116864723.
- Failed report compatibility checkpoint: run 50900237554 job 157118554658, missing metrics.total in lexical and hybrid subtests. Corrected in a0d5c6d; verified by run 50900745064 job 157120301639: 42 + 88 = 130 tests passed, both frozen digest tests passed, all three source assurance tests passed, learned job skipped.
- Operational baseline: run 50895495609 job 157102288240, 400 normal requests successful, 48 intentional HTTP 429 rejections among 100 overload requests. In-process single-document workload, not production capacity.
- Recovery: run 50895924335 job 157103782748, controlled provider exceptions and malformed requests; not actual stalled-provider deadline qualification.

## Boundaries
Research decision orchestration and source_assurance.resolve_spans are not production policy. Source map is built from authenticated ingestion in the benchmark. Digest and unique span checks do not establish semantic correctness, external authenticity or authorization of arbitrary supplied maps. Existing application uses principal-scoped storage and exact quote verification. Do not import eval into application. Prompt screening and isolation remain experimental.

Retrieval reports retain total, system_error and security_rejection; gold retrieval recall is separate. Legacy candidate metrics are historical diagnostics, not answer accuracy. Timing includes final span resolution; answer endpoint timing excludes preliminary diagnostic retrieval. Decision reasons are final policy reasons; source-span rejection is counted separately.

## Finite gates
1. Consolidation closure (PASS at a0d5c6d): offline CI passes 130 tests, both frozen response digests match, learned job skipped on PR, no unintended application changes. If failure, fix only demonstrated regression and rerun. No new research required.
2. Demonstration candidate: clean installation and documented limitations, approved review of existing application; do not advertise experimental research as supported behavior.
3. Production: independent benchmark custody and review, predefined acceptance contract satisfied, representative security and operational workloads, authorized source assurance integration, explicit approval. Currently NO-GO.

No merge or deployment authorized by this document. Preserve archive and draft PRs. After gate 1, stop consolidation expansion and rebalance portfolio; independent qualification is a separate bounded initiative.
