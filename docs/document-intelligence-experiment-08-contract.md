# Experiment 08 — proposed evaluation contract v0.1

Status: draft for review; no new inference or performance claims. Prior study: PR #9. Existing acceptance gates remain in force.

## Dataset design
Use 1,000 new questions: 300 development, 200 calibration, 500 final test. Final test: 100 direct, 60 multi-evidence, 40 cross-document answerable; 100 missing, 80 misleading related evidence, 60 unresolved contradiction, 60 unresolved ambiguity (unanswerable under the task contract). Partition by document family and template family before question generation; reject shared documents, near duplicates and paraphrase clusters across splits and prior studies. Use public releasable synthetic or licensed material only. No sensitive or operational data.

## Labeling and custody
Each record includes question_id, split, category, document_family_ids, template_family_id, question, answerable, acceptable_gold_evidence_sets, expected_response_state, rationale, source hashes and reviewer status. Gold sets contain exact document/version/span identifiers. Alternative sufficient sets are allowed; irrelevant extra evidence is not. Two independent reviewers label final cases, with adjudication of disagreements. Report agreement before adjudication. An independent custodian holds final questions and labels outside the development repository; commit a SHA-256 manifest and protocol before model selection. Do not expose final labels to developers or model prompts. If no independent reviewer/custodian is available, label results exploratory, not independent validation.

## Scoring
Exact evidence accuracy = answerable cases returning one complete acceptable evidence set without unsupported extras / all answerable cases. Gold recall is separately reported. Correct abstention = unanswerable cases returning the expected deliberate abstention state / all unanswerable cases. False-answer rate = unanswerable cases returning ANSWERED / all unanswerable cases. Security rejections and system errors never count as correct abstentions. Report coverage (answered / all cases), selective risk (incorrect answered / answered), answerable coverage, per-category counts, latency p50/p95, provider errors and provenance pass counts. Report undefined ratios as N/A, not zero. Report exact binomial confidence bounds and document-family clustered uncertainty where feasible.

## Acceptance
Preserve PR #9 gates: >=80% exact answer accuracy, >=75% correct abstention, zero answers on unanswerable cases, 100% exact-source and citation verification with at least one returned claim, zero provider errors. Proposed additional gate: >=90% correct abstention, zero unauthorized disclosures and zero unhandled system errors. All gates conjunctive. Zero failures in 300 independent representative negative trials gives one-sided 95% upper bound 1 - 0.05^(1/300), about 0.994%; correlated synthetic cases do not justify that population claim. No production certification.

## Experimental arms
Lexical baseline; MiniLM hybrid baseline; cross-encoder reranking; reranking plus logistic answerability; Qwen evidence-ID selection with identical retrieval; optional contradiction model. Fit only on development; choose thresholds on calibration using predeclared objective of maximum answerable coverage subject to zero negative false answers and existing gates. If infeasible, report failure. Freeze model revisions, hashes, dependencies, prompts, thresholds and scoring code before final evaluation. Run final once per frozen protocol; any subsequent tuning requires a new untouched test set.

## Required validation before inference
- Unique IDs, schema and split counts; category/state consistency.
- No cross-split document/template family overlap; exact and near-duplicate audit.
- Source hash/span integrity and nonempty gold sets for positives; no gold answer sets for negatives.
- Reviewer and adjudication completeness; verify sealed test manifest.
- Scoring unit tests: wrong valid citation, partial evidence, extra irrelevant evidence, correct abstention, rejection, provider failure, empty response, alternative gold sets and zero denominators.
- Record model provenance, runtime and evaluation artifacts; independently reproduce CI results.
- Do not merge runtime changes or update résumé on proposed targets.

## Exit criteria
Reviewed protocol, validated dataset manifests, scoring tests, frozen calibration plan and independent test custody. Dataset construction, validator implementation and inference are subsequent work, not completed by this document.
