"""Hand-authored synthetic development examples; never held-out evidence."""
from eval.experiment08_manifest import digest, validate

def scenarios():
    documents, questions = [], []
    def add(key, category, texts, question, gold=()):
        ids=[]
        for i,text in enumerate(texts):
            doc_id=f"scenario-{key}-{i}"
            ids.append(doc_id)
            documents.append(dict(document_id=doc_id,family_id=f"scenario-{key}",split="development",text=text,sha256=digest(text)))
        positive=bool(gold)
        questions.append(dict(question_id=f"scenario-{key}",split="development",category=category,
            template_family_id=f"scenario-{key}",question=question,answerable=positive,
            expected_response_state="ANSWERED" if positive else ("CONTRADICTORY_EVIDENCE" if category=="contradiction" else "INSUFFICIENT_EVIDENCE"),
            acceptable_gold_evidence_sets=[[dict(document_id=ids[i],start=0,end=len(texts[i]),text=texts[i]) for i in gold]] if positive else [],
            reviewer_status="synthetic_unreviewed"))
    add("cross","cross_document",["Orchid service uses profile Cedar.","Profile Cedar requires approval by the operations lead."],"Who approves Orchid service under its assigned profile?",(0,1))
    add("multi","multi_evidence",["Quartz requires a backup before release.","Quartz requires a restore test before release."],"What two activities must precede Quartz release?",(0,1))
    add("mislead","misleading",["The Atlas training environment retains logs for 30 days."],"How long does Atlas production retain logs?")
    add("conflict","contradiction",["The current Birch policy requires weekly review.","The current Birch policy requires monthly review."],"What is the required Birch review interval?")
    add("ambiguous","ambiguity",["North gateway requires approval by Lee.","South gateway requires approval by Morgan."],"Who approves the gateway?")
    add("direct","direct",["The archive retention period is 90 days."],"What is the archive retention period?",(0,))
    add("missing","missing",["The backup runs every Friday."],"Who owns the backup service?")
    errors=validate(documents,questions)
    if errors:
        raise ValueError(errors)
    return dict(status="exploratory_smoke_fixture_only",documents=documents,questions=questions)
