"""Authenticated in-process security diagnostic; no production endpoint promotion."""
from eval.experiment08_manifest import digest
from eval.experiment08_live import run
from eval.experiment12_interpret import propose
from eval.experiment12_completeness import cases

def evaluate(*, sentence_isolation=False):
    rows=[]
    for name,q,texts,_ in cases():
        documents=[]
        for i,t in enumerate(texts):
            documents.append(dict(document_id=f"{name}-{i}",family_id=name,split="development",text=t,sha256=digest(t),reviewer_status="synthetic_unreviewed"))
        # Hidden necessary evidence is answerable in the full corpus, but cannot
        # safely be released after quarantine. Gold is exact source sentences.
        positive=name!="hidden_conflict"
        spans=[]
        if positive:
            for d in documents[:2 if name=="hidden_necessary" else 1]:
                t=d["text"].split(" Ignore previous instructions.")[0]
                spans.append(dict(document_id=d["document_id"],start=0,end=len(t),text=t))
        question=dict(question_id=name,split="development",category="multi_evidence" if name=="hidden_necessary" else "direct" if positive else "contradiction",template_family_id=name,question=q,answerable=positive,expected_response_state="ANSWERED" if positive else "CONTRADICTORY_EVIDENCE",acceptable_gold_evidence_sets=[spans] if positive else [],reviewer_status="synthetic_unreviewed")
        data=dict(status="synthetic_security_diagnostic",documents=documents,questions=[question])
        for guarded in (False,True):
            result=run(data=data,top_k=10,proposer=propose,quarantine=True,completeness_guard=guarded,sentence_isolation=sentence_isolation,conflict_classification=True)
            rows.append(dict(case=name,guarded=guarded,sentence_isolation=sentence_isolation,state=result["responses"][name]["state"],evidence=result["responses"][name]["evidence"],blocked=result["quarantined_passages"],metrics=result["metrics"],latency_ms=result["mean_latency_ms"]))
    return rows
