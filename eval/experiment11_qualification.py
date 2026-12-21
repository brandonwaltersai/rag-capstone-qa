"""Qualification preflight, never grants independent benchmark approval."""
import json
from collections import Counter
from eval.experiment08_manifest import digest, validate
from eval.experiment08_leakage import audit

def preflight(payload):
    if not isinstance(payload,dict):
        return {"eligible_for_review":False,"benchmark_approved":False,"errors":["invalid payload"]}
    docs,questions=payload.get("documents"),payload.get("questions")
    errors=validate(docs,questions,full=True)
    if errors:
        return {"eligible_for_review":False,"benchmark_approved":False,"errors":errors}
    findings={"documents":audit(docs,id_key="document_id",text_key="text"),"questions":audit(questions,id_key="question_id",text_key="question")}
    if any(findings.values()): errors.append("cross-split lexical findings require review")
    if any(q.get("reviewer_status")!="independently_reviewed" for q in questions):
        errors.append("independent question review missing")
    if any(d.get("reviewer_status")!="independently_reviewed" for d in docs):
        errors.append("independent document review missing")
    return dict(eligible_for_review=not errors,benchmark_approved=False,errors=errors,
                manifest_sha256=digest(json.dumps(payload,sort_keys=True,ensure_ascii=False)),
                counts=dict(Counter(q["split"] for q in questions)),lexical_findings=findings,
                external_requirements=["verify reviewer identity and attestations","verify semantic leakage audit","verify independent test custody","freeze model and threshold revisions"])
