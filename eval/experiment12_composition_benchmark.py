"""Oracle evidence diagnostic; not end-to-end answer accuracy."""
from eval.experiment12_corpus import generate
from eval.experiment11_verify import verify_answer

def run(nli):
    data=generate()
    docs={d["document_id"]:d for d in data["documents"]}
    rows=[]
    for q in data["questions"]:
        if q["category"] not in ("multi_evidence","cross_document"): continue
        gold=q["acceptable_gold_evidence_sets"][0]
        claims=[dict(text=s["text"],doc_id=s["document_id"]) for s in gold]
        passages=[dict(text=d["text"],doc_id=d["document_id"]) for d in docs.values()]
        result=verify_answer(q["question"],passages,dict(state="ANSWERED",claims=claims),nli)
        rows.append(dict(question_id=q["question_id"],category=q["category"],state=result["state"]))
    return dict(status="synthetic_oracle_composition_diagnostic",benchmark_approved=False,rows=rows,accepted=sum(r["state"]=="ANSWERED" for r in rows),total=len(rows))
