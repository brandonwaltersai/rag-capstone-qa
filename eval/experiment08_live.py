"""Run development cases against a fresh in-process authenticated API."""
import argparse
import json
import secrets
import tempfile
import time
from pathlib import Path
from fastapi.testclient import TestClient
from document_intelligence.api import create_app
from document_intelligence.ingest import chunk_sections, extract_text
from document_intelligence.retrieval import MAX_VECTOR_PASSAGES
from document_intelligence.settings import Settings
from eval.experiment08_scenarios import scenarios
from eval.experiment08_pipeline import inspect_manifest
from eval.experiment08_runner import evaluate

def run(*, mode="lexical", answer=False, backend="none", model_path=None, model=None, data=None, top_k=3, ranker=None, selection_k=3, proposer=None, adaptive_budget=False, semantic_nli=None, conflict_classification=False, quarantine=False, completeness_guard=False, sentence_isolation=False):
    if sentence_isolation and (not quarantine or proposer is None or answer): raise ValueError('Sentence isolation requires quarantine and selection')
    if completeness_guard and (not quarantine or proposer is None or answer): raise ValueError('Completeness guard requires quarantine and selection')
    # Reject options that would be reported as active without taking effect.
    if quarantine and answer: raise ValueError('Quarantine does not filter the answer endpoint')
    if proposer is None and (conflict_classification or semantic_nli is not None): raise ValueError('Conflict classification and semantic veto require selection')
    if adaptive_budget and ranker is None: raise ValueError('Adaptive budget requires a ranker')
    data=scenarios() if data is None else data
    # Raise corpus budgets only as far as the data needs, and report them.
    document_count=len(data["documents"])
    passage_count=sum(1 for d in data["documents"] for _ in chunk_sections(extract_text(d["text"])))
    if mode!="lexical" and passage_count>MAX_VECTOR_PASSAGES:
        raise ValueError(f"{mode} retrieval supports at most {MAX_VECTOR_PASSAGES} passages; this corpus has {passage_count}")
    max_documents=max(Settings.max_documents,document_count)
    max_passages=max(Settings.max_passages,passage_count)
    responses, timings, retrieval_hits = {}, [], []
    category_hits={}
    rejection_reasons={}
    quarantined_passages=0
    if proposer is not None and answer: raise ValueError('Choose one answer adapter')
    if ranker is not None and answer: raise ValueError('Reranking adapter is retrieval-only')
    token=secrets.token_urlsafe(32)
    with tempfile.TemporaryDirectory() as directory:
        config=Settings(Path(directory),{"benchmark":token},embedding_backend=backend,
            max_documents=max_documents,max_passages=max_passages,
            embedding_model_path=model_path,generation_backend="ollama" if model else "none",generation_model=model)
        with TestClient(create_app(config),headers={"Authorization":"Bearer "+token}) as client:
            lookup={}
            for doc in data["documents"]:
                r=client.post("/v1/documents",json={"title":doc["document_id"],"text":doc["text"]})
                r.raise_for_status()
                lookup[r.json()["id"]]=doc
            for q in data["questions"]:
                query={"question":q["question"],"retrieval_mode":mode,"top_k":top_k}
                start=time.perf_counter()
                retrieval=client.post("/v1/query",json=query)
                body=retrieval.json() if retrieval.status_code==200 else {}
                full_passages=list(body.get("evidence",[]))
                blocked=0
                if quarantine:
                    from eval.experiment10_injection import suspicious
                    if sentence_isolation:
                        from eval.experiment12_isolation import isolate
                        clean,blocked=isolate(full_passages)
                    else:
                        clean=[p for p in full_passages if not suspicious(p["text"])]
                        blocked=len(full_passages)-len(clean)
                    quarantined_passages+=blocked
                    full_passages=clean
                    body["evidence"]=clean
                if ranker is not None and body.get("evidence"):
                    from eval.experiment09_rerank import rerank
                    if adaptive_budget:
                        from eval.experiment11_adaptive import adaptive
                        body["evidence"]=adaptive(q["question"],body["evidence"],ranker)
                    else:
                        body["evidence"]=[x["passage"] for x in rerank(q["question"],body["evidence"],ranker,limit=selection_k)]
                if q["answerable"]:
                    passages=body.get("evidence",[])
                    retrieval_hits.append(any(all(any(lookup.get(p.get("doc_id"),{}).get("document_id")==s["document_id"] and s["text"] in p["text"] for p in passages) for s in group) for group in q["acceptable_gold_evidence_sets"]))
                    category_hits.setdefault(q["category"],[]).append(retrieval_hits[-1])
                if answer:
                    start=time.perf_counter()
                    r=client.post("/v1/answer",json=query)
                else:
                    r=retrieval
                if proposer is not None and retrieval.status_code==200:
                    from eval.experiment12_decision import decide
                    chosen,reason=decide(q["question"],body.get("evidence",[]),full_passages,proposer,blocked=blocked,sentence_isolation=sentence_isolation,conflict_classification=conflict_classification,completeness_guard=completeness_guard,semantic_nli=semantic_nli)
                    if reason:
                        rejection_reasons[reason]=rejection_reasons.get(reason,0)+1
                    body={"status":{"ANSWERED":"answer","INSUFFICIENT_EVIDENCE":"insufficient_evidence","SECURITY_REJECTION":"verification_failed","SYSTEM_ERROR":"system_error","CONTRADICTORY_EVIDENCE":"contradictory_evidence"}[chosen["state"]],"claims":chosen["claims"]}
                state="SYSTEM_ERROR"
                spans=[]
                if r.status_code==200:
                    body=r.json() if answer else body
                    status=body["status"]
                    if status in ("answer","evidence_found"):
                        state="ANSWERED"
                        try:
                            from eval.source_assurance import resolve_spans
                            spans=resolve_spans(body["claims" if answer or proposer is not None else "evidence"],lookup)
                        except (KeyError,ValueError,TypeError):
                            state,spans="SECURITY_REJECTION",[]
                            rejection_reasons["source_span_rejected"]=rejection_reasons.get("source_span_rejected",0)+1
                    elif status=="insufficient_evidence":
                        state="INSUFFICIENT_EVIDENCE"
                    elif status=="contradictory_evidence":
                        state="CONTRADICTORY_EVIDENCE"
                    elif status=="verification_failed":
                        state="SECURITY_REJECTION"
                responses[q["question_id"]]=dict(state=state,evidence=spans)
                timings.append((time.perf_counter()-start)*1000)
    report=evaluate(data,responses)
    report.update(corpus=dict(documents=document_count,passages=passage_count,max_documents=max_documents,max_passages=max_passages),sentence_isolation=sentence_isolation,completeness_guard=completeness_guard,quarantine=quarantine,quarantined_passages=quarantined_passages,conflict_classification=conflict_classification,rejection_reasons=rejection_reasons,semantic_veto=semantic_nli is not None,adaptive_budget=adaptive_budget,negative_deliberate_nonanswers=sum(not q["answerable"] and responses[q["question_id"]]["state"] in ("INSUFFICIENT_EVIDENCE","CONTRADICTORY_EVIDENCE") for q in data["questions"]),evidence_id_selection=proposer is not None,category_recall={k:{"hits":sum(v),"total":len(v)} for k,v in category_hits.items()},reranked=ranker is not None,selection_k=selection_k if ranker is not None and not adaptive_budget else None,top_k=top_k,mode=mode,answer_endpoint=answer,embedding_backend=backend,model=model,
                  mean_latency_ms=sum(timings)/len(timings),responses=responses,
                  gold_retrieval_hits=sum(retrieval_hits),gold_retrieval_total=len(retrieval_hits),
                  gold_retrieval_rate=sum(retrieval_hits)/len(retrieval_hits) if retrieval_hits else None)
    report["evaluation_kind"]="answer" if answer or proposer is not None else "retrieval_only"
    if report["evaluation_kind"]=="retrieval_only":
        report["legacy_candidate_metrics"]=report["metrics"]
        report["metrics"]={"total":report["legacy_candidate_metrics"]["total"],"system_error":report["legacy_candidate_metrics"]["system_error"],"security_rejection":report["legacy_candidate_metrics"]["security_rejection"]}
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=["lexical","hybrid","vector"],default="lexical")
    p.add_argument("--backend",choices=["none","hashing","sentence-transformers"],default="none")
    p.add_argument("--model-path",type=Path)
    p.add_argument("--model")
    p.add_argument("--answer",action="store_true")
    source=p.add_mutually_exclusive_group()
    source.add_argument("--expanded",action="store_true")
    source.add_argument("--manifest",type=Path,help="evaluate this manifest file instead of a built-in corpus")
    p.add_argument("--selector",choices=["deterministic"],help="select answer sentences from retrieved evidence")
    p.add_argument("--summary-only",action="store_true",help="omit per-question responses, which contain test material")
    p.add_argument("--top-k",type=int,choices=range(1,11),default=3)
    args=p.parse_args()
    data=proposer=None
    if args.expanded:
        from eval.experiment11_corpus import generate
        data=generate()
    if args.selector:
        from eval.experiment12_deterministic import propose as proposer
    try:
        if args.manifest:
            data=json.loads(args.manifest.read_text(encoding="utf-8"))
            errors=inspect_manifest(data)["errors"]
            if errors: raise ValueError("invalid manifest: "+"; ".join(errors))
        report=run(mode=args.mode,answer=args.answer,backend=args.backend,model_path=args.model_path,model=args.model,data=data,top_k=args.top_k,proposer=proposer)
    except (OSError,ValueError) as error:
        p.error(str(error))
    report["selector"]=args.selector
    if args.summary_only: del report["responses"]
    print(json.dumps(report,indent=2))
    return 1 if report["metrics"]["system_error"] else 0

if __name__=="__main__":
    raise SystemExit(main())
