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

## Independent verification, 2026-12-21

Executed locally (Python 3.12.3, 2 CPU) against b9d3bf27aadc79e868a7c88c3d8af658ce293ad2 and frozen 36117ab547543516245b57e4962664a8f7b16e00. Not a GitHub Actions run. Learned models were not executed.

- Regression: frozen 42 + 83 = 125 passed; consolidated 42 + 88 = 130 passed. Application 74 and scoring 4 passed on both.
- Refactor parity: 800 configurations (4 corpora, 4 proposers, all valid flag combinations, 5 NLI stub settings) produced identical response digests, metrics and rejection reasons. The new source_span_rejected counter is excluded from the comparison.
- Fault injection: seven controls disabled one at a time; the 130 tests caught six. Disabling the semantic veto in experiment12_decision passed every test. SemanticVetoTests closes that gap.
- Overload: 44 of 100 requests received HTTP 429 at 8 workers and principal limit 4 (historical run: 48). The count is timing-dependent; do not treat 48 as an expected value.

### Learned-model table reconciliation
Counts below are confirmed against the logs of two learned-model jobs: 157094231012 (commit fdbb2ba) and 157103782914 (frozen commit 36117ab). Counts, rejection reasons and response digests are identical in both jobs for all nine selection arms. The artifact archives were not downloaded and expire on 2027-03-21, so the figures and digests are kept in `eval/document_intelligence/model-results/2026-12-21/learned-selection-runs.json`.

Mean latency for the Qwen arms was about 1.6 to 1.7 times higher in the second job with identical output. Treat CI latency as indicative only.

| Arm (28 questions) | Exact | False answers | Correct abstention | Remainder |
|---|---:|---:|---:|---|
| Qwen full | 0 | 0 | 0 | 28 security rejections |
| Qwen fixed | 5 | 16 | 0 | 7 answerable questions answered inexactly |
| Qwen adaptive | 7 | 4 | 0 | 17 security rejections |
| Qwen adaptive + semantic | 7 | 0 | 4 | 17 security rejections |
| Bounded + semantic | 0 | 0 | 12 | 16 non-answers in a state that does not match the label |
| Deterministic + semantic | 12 | 0 | 12 | 4 contradictions returned as insufficient evidence |
| Qwen full + semantic | 0 | 0 | 0 | 28 security rejections |
| Bounded fixed | 0 | 9 | 0 | 14 security rejections, 5 answerable questions answered inexactly |
| Bounded full | 0 | 16 | 0 | 12 answerable questions answered inexactly |

Zero false answers in the Qwen full arm reflects rejected output, not discrimination. The deterministic 12/16 is reproduced offline without any NLI model; enabling conflict_classification gives 16/16. That arm therefore shows no measured benefit from semantic verification.

## Technical debt register

| ID | Validated finding | Status |
|---|---|---|
| TD-01 Integration gap | document_intelligence is identical to main. The existing GenerationProvider interface already accepts the deterministic selector: a scratch adapter returned 12/12 exact through unmodified /v1/answer, and a second principal received no evidence. Missing in the API: a contradiction state, source offsets, quarantine | Open; no new interface needed for selection |
| TD-02 Benchmark overfitting | Selector, composition check, conflict classifier and corpora share the same sentence templates | Open; needs independent data |
| TD-03 Semantic correctness | composition and verify_answer use the selector's grammar, so they are not independent verification | Open |
| TD-04 Fragmentation | Two lineages, see engineering-consolidation-inventory.md | Mapped; no deletion |
| TD-05 CI cost | Learned job is opt-in. experiment09-models.yml is removed: it could not be dispatched from outside main and duplicated the pinned smoke test in experiment08.yml. Browser and container jobs run on pull requests only when relevant files change | Reduced |
| TD-06 PR size | PR 10 is 106 files, 2,915 lines; PR 11 is stacked on it | Open; owner decision |
| TD-07 Injection generalization | Pattern-based detector; challenge set scores 0/7 correct abstentions, seven security rejections | Open |
| TD-08 Reproducibility | Ranges allowed drift (fastapi 0.168.3 to 0.168.4 between 2026-12-18 and 2026-12-21), and jsonschema was installed only inside a workflow, so 13 test modules failed to import after a documented install. The test requirements file and two hashed lock files (requirements/app.txt, requirements/dev.txt) fix both; the lock files replace constraints-document-intelligence.txt, because pip rejects hashes in a constraints file when requirements are ranges. Both container images are pinned by digest | Reduced; Dependabot proposes monthly updates; the learned-model requirements have versions but no hashes; src/ capstone requirements still ranges |
| TD-09 Workload realism | One document, in-process, no network | Open |
| TD-10 Documentation | README describes the original capstone first; register kept here to avoid another file. README now states project status and indexes the documents; outdated statements about real-model runs corrected | Reduced |
| TD-11 CI coverage (new) | Pull requests not targeting main skipped the 74 application tests; source_assurance.py and application changes did not trigger experiment08.yml; the learned job could not be dispatched because the workflow is absent from main | Fixed; application, scoring and experiment jobs verified on 62a70c3 (runs 50903418828, 50903418804, 50903418826). The learned-model label path has not been exercised |
| TD-12 Runner option reporting (new) | experiment08_live.run accepted options that had no effect: with answer=True it reported quarantine while unfiltered passages reached the answer endpoint, and adaptive runs reported selection_k 3 with up to 11 units offered. No committed run used the ineffective combinations. Historical adaptive reports carry the wrong selection_k; their counts and digests are unaffected | Fixed: ineffective options raise ValueError, adaptive runs report no fixed size |
| TD-13 Unmerged prior study (new) | PR 9 (unit selection, held-out synthetic fixtures) defines acceptance gates used by the Experiment 08 contract. Its published counts and rates were recomputed from the committed case records, and all seven reports match CI run 50427909061 except for timing. No arm met the criteria | Closed: merged in 8e3cb5b |
| TD-14 Qualification blockers (new) | The runner now loads a manifest and raises the document budget when needed. Still open: vector and hybrid retrieval stop at 256 passages, the API has no contradiction state, and only the pilot configuration is chosen (qualification/pilot-configuration.md). See qualification/custody-checklist.md | Reduced |
| TD-15 Sentence splitting (new) | quote_units ends a sentence at abbreviations such as "a.m. on" or "Dr. Lee", so those sentences cannot be returned whole | Open |

Browser and container workflows now run for any pull request that changes relevant files.
