"""In-process concurrent retrieval diagnostic; no network or model inference."""
import json
from collections import Counter
import resource
import secrets
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from pathlib import Path
from fastapi.testclient import TestClient
from document_intelligence.api import create_app
from document_intelligence.settings import Settings
from eval.experiment13_operational import summarize

def run(workers=4, iterations=100, *, principal_limit=4):
    if type(principal_limit) is not int or not 1<=principal_limit<=16:
        raise ValueError('invalid principal limit')
    if type(workers) is not int or not 1<=workers<=16:
        raise ValueError("invalid workers")
    if type(iterations) is not int or not workers<=iterations<=1000:
        raise ValueError("invalid iterations")
    token=secrets.token_urlsafe(32)
    headers={"Authorization":"Bearer "+token}
    expected="The Cedar site requires inspection."
    query={"question":"What does the Cedar site require?","retrieval_mode":"lexical","top_k":3}
    with tempfile.TemporaryDirectory() as directory:
        app=create_app(Settings(Path(directory),{"benchmark":token},max_principal_inflight=principal_limit))
        with TestClient(app,headers=headers) as client:
            client.post("/v1/documents",json={"title":"Concurrent control","text":expected}).raise_for_status()
            client.post("/v1/query",json=query).raise_for_status()
            barrier=Barrier(workers,timeout=30)
            def worker(index):
                barrier.wait()
                samples=[]
                errors=Counter()
                for _ in range(iterations//workers+int(index<iterations%workers)):
                    start=time.perf_counter()
                    try:
                        r=client.post("/v1/query",json=query)
                        if r.status_code!=200:
                            errors[f"http_{r.status_code}"]+=1
                        elif not any(expected in p["text"] for p in r.json().get("evidence",[])):
                            errors["missing_evidence"]+=1
                    except Exception as exc:
                        errors[type(exc).__name__]+=1
                    samples.append((time.perf_counter()-start)*1000)
                return samples,errors
            cpu=time.process_time()
            start=time.perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                results=list(pool.map(worker,range(workers)))
            elapsed=time.perf_counter()-start
            cpu_seconds=time.process_time()-cpu
    samples=[x for values,_ in results for x in values]
    return dict(status="development_concurrent_diagnostic",workers=workers,principal_limit=principal_limit,latency=summarize(samples),errors=sum(sum(e.values()) for _,e in results),error_categories=dict(sum((e for _,e in results),Counter())),throughput_requests_per_second=len(samples)/elapsed,cpu_seconds=cpu_seconds,process_peak_rss_raw=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_loaded=False)

if __name__=="__main__":
    reports=[run(w) for w in (1,2,4)]
    overload=run(8)
    expanded=run(8,principal_limit=8)
    reports.extend([overload,expanded])
    print(json.dumps(reports))
    raise SystemExit(any(r["errors"] for r in reports[:3]+[expanded]) or any(k!="http_429" for k in overload["error_categories"]))
