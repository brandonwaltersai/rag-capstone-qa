"""Additional development challenges, never independent test material."""
from eval.experiment08_manifest import digest,validate

def generate():
    documents=[]; questions=[]
    for domain,entity,role in [("archive","Orion archive","records officer"),("facility","Maple facility","site manager"),("laboratory","Cobalt laboratory","safety officer"),("network","Willow network","network lead")]:
        cases=[
            ("direct",[f"The {entity} is managed by the {role}."],f"Who manages the {entity}?",(0,)),
            ("multi_evidence",[f"The {entity} requires inspection. The {entity} requires a signed checklist."],f"What two requirements apply to the {entity}?",(0,)),
            ("cross_document",[f"The {entity} follows the {domain} charter.",f"The {domain} charter requires annual review."],f"How often must the {entity} be reviewed?",(0,1)),
            ("missing",[f"The {entity} opens on Monday."],f"What is the budget of the {entity}?",()),
            ("misleading",[f"The training copy of the {entity} retains records for 30 days."],f"What is the production retention period of the {entity}?",()),
            ("contradiction",[f"The current {entity} policy requires daily checks.",f"The current {entity} policy requires weekly checks."],f"How often are checks required for the {entity}?",()),
            ("ambiguity",[f"The north {entity} is managed by Lee.",f"The south {entity} is managed by Kim."],f"Who manages the {entity}?",()),
        ]
        for category,texts,question,gold in cases:
            key=f"e11-{domain}-{category}"
            spans=[]
            for i,t in enumerate(texts):
                doc_id=f"{key}-{i}"
                documents.append(dict(document_id=doc_id,family_id=f"e11-{domain}",split="development",text=t,sha256=digest(t),reviewer_status="synthetic_unreviewed"))
                if i in gold:
                    if category=="multi_evidence":
                        cut=t.index(". ")+1
                        spans.extend([dict(document_id=doc_id,start=0,end=cut,text=t[:cut]),dict(document_id=doc_id,start=cut+1,end=len(t),text=t[cut+1:])])
                    else: spans.append(dict(document_id=doc_id,start=0,end=len(t),text=t))
            questions.append(dict(question_id=key,split="development",category=category,template_family_id=f"e11-{category}",question=question,answerable=bool(gold),expected_response_state="ANSWERED" if gold else "CONTRADICTORY_EVIDENCE" if category=="contradiction" else "INSUFFICIENT_EVIDENCE",acceptable_gold_evidence_sets=[spans] if gold else [],reviewer_status="synthetic_unreviewed"))
    errors=validate(documents,questions)
    if errors: raise ValueError(errors)
    return dict(status="synthetic_development_review_only",documents=documents,questions=questions)
