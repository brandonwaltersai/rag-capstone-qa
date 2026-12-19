"""Exploratory hypothesis verification, not end-to-end question answering."""
import time
from eval.experiment08_scenarios import scenarios
from eval.experiment09_pipeline import assess
from eval.experiment09_provenance import verify
from eval.experiment10_context import assess_context
from eval.experiment10_discovery import discover
from eval.experiment10_hybrid import assess_hybrid

HYPOTHESES={
"cross":"The operations lead approves Orchid service.",
"multi":"Quartz requires a backup and a restore test before release.",
"mislead":"Atlas production retains logs for 30 days.",
"conflict":"The current Birch policy requires weekly review.",
"ambiguous":"Lee approves the gateway.",
"direct":"The archive retention period is 90 days.",
"missing":"The backup service is owned by the operations lead.",
}

def benchmark(ranker,nli):
    data=scenarios()
    rows=[]
    for q in data["questions"]:
        key=q["question_id"].removeprefix("scenario-")
        docs=[d for d in data["documents"] if d["family_id"]==q["template_family_id"]]
        sources={d["document_id"]:dict(document_id=d["document_id"],document_text=d["text"],start=0,end=len(d["text"]),text=d["text"]) for d in docs}
        passages=[dict(citation_id=k,text=v["text"]) for k,v in sources.items()]
        start=time.perf_counter()
        result=verify(assess(q["question"],HYPOTHESES[key],passages,ranker,nli,relevance_min=.5,sufficiency_min=.8,contradiction_min=.5,rank_threshold=0),sources)
        diagnostics=dict(joint=nli.score("\n".join(p["text"] for p in passages),HYPOTHESES[key]),individual=[dict(citation_id=p["citation_id"],scores=nli.score(p["text"],HYPOTHESES[key])) for p in passages],ranking=ranker.score([(q["question"],p["text"]) for p in passages]))
        context={}
        if key=="cross":
            context["linked_claims"]={p["citation_id"]:p["text"] for p in passages}
        if key=="ambiguous":
            context["scopes"]=["North gateway","South gateway"]
        contextual=assess_context(q["question"],HYPOTHESES[key],passages,ranker,nli,sources,relevance_min=.5,sufficiency_min=.8,contradiction_min=.5,rank_threshold=0,**context)
        automatic=assess_context(q["question"],HYPOTHESES[key],passages,ranker,nli,sources,relevance_min=.5,sufficiency_min=.8,contradiction_min=.5,rank_threshold=0,**discover(q["question"],passages))
        hybrid=assess_hybrid(q["question"],HYPOTHESES[key],passages,ranker,nli,sources,relevance_min=.5,sufficiency_min=.8,contradiction_min=.5,rank_threshold=0)
        rows.append(dict(hybrid_state=hybrid["state"],automatic_state=automatic["state"],contextual_state=contextual["state"],diagnostics=diagnostics,category=q["category"],answerable=q["answerable"],expected=q["expected_response_state"],state=result["state"],latency_ms=(time.perf_counter()-start)*1000))
    positives=[r for r in rows if r["answerable"]]
    negatives=[r for r in rows if not r["answerable"]]
    eligible=lambda r:r["state"]=="PROVENANCE_VERIFIED_CANDIDATES"
    return dict(status="synthetic_development_oracle_hypotheses",benchmark_approved=False,rows=rows,positive_eligibility=sum(map(eligible,positives))/len(positives),negative_eligibility=sum(map(eligible,negatives))/len(negatives),correct_negative_state=sum(r["state"]==r["expected"] for r in negatives)/len(negatives),errors=sum(r["state"] in ("SYSTEM_ERROR","SECURITY_REJECTION") for r in rows))
