# Experiment 11 — independent evaluation preparation

Status: not qualified. The existing 500 smoke questions and new 28 development questions are synthetic, unreviewed and not independent. Do not concatenate them into an approved corpus.

Target: 300 development, 200 calibration, 500 test. Test: 100 direct, 60 multi-evidence, 40 cross-document, 100 missing, 80 misleading, 60 contradiction, 60 ambiguity.

Independent reviewer: inspect source realism, answerability, alternative gold spans, contradictions, scope and temporal qualifiers; record disagreements and adjudication. Review identities and attestations outside the manifest; self-declared reviewer_status is not authentication.

Independent custodian: maintain final test documents and labels outside the engineering branch and developer access; record manifest SHA-256 and freeze date. Run structural and lexical preflight and separately review semantic similarity and shared template lineage. Freeze model revisions, thresholds, code commit and environment before test execution. Do not expose test labels or tune on final results. Any post-test remediation requires a new independent test set.

Report exact gold accuracy, deliberate abstention, false answers, security rejections, system errors, coverage, selective risk, latency and provenance. Candidate eligibility is not answer accuracy. Require existing acceptance gates; report uncertainty and subgroup counts.

Known limitations: synthetic generators share templates; the new corpus is development-only and is not a replacement for independent human review. Qualification preflight never grants benchmark approval. No independent custodian or reviewer has been assigned.
