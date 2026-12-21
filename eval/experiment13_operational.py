"""Local in-process operational diagnostic, not a production load test."""
import json
import math
import platform
import resource
import secrets
import tempfile
import time
from pathlib import Path
from fastapi.testclient import TestClient
from document_intelligence.api import create_app
from document_intelligence.settings import Settings

def summarize(samples):
    if not samples or any(not math.isfinite(x) or x<0 for x in samples):
        raise ValueError("invalid latency samples")
    ordered=sorted(samples)
    def percentile(p): return ordered[math.ceil(p*len(ordered))-1]
    return dict(count=len(ordered),mean_ms=sum(ordered)/len(ordered),p50_ms=percentile(.5),p95_ms=percentile(.95),p99_ms=percentile(.99),max_ms=ordered[-1])

def run(iterations=100):
    if type(iterations) is not int or not 1<=iterations<=1000:
        raise ValueError("iterations out of bounds")
    token=secrets.token_urlsafe(32)
    samples=[]
    errors=0
    with tempfile.TemporaryDirectory() as directory:
        start=time.perf_counter()
        app=create_app(Settings(Path(directory),{"benchmark":token}))
        with TestClient(app,headers={"Authorization":"Bearer "+token}) as client:
            startup_ms=(time.perf_counter()-start)*1000
            r=client.post("/v1/documents",json={"title":"Operational control","text":"The Cedar site requires inspection."})
            r.raise_for_status()
            query={"question":"What does the Cedar site require?","retrieval_mode":"lexical","top_k":3}
            warm=client.post("/v1/query",json=query)
            warm.raise_for_status()
            cpu=time.process_time()
            wall=time.perf_counter()
            for _ in range(iterations):
                start=time.perf_counter()
                r=client.post("/v1/query",json=query)
                samples.append((time.perf_counter()-start)*1000)
                if r.status_code!=200 or not any("The Cedar site requires inspection." in p["text"] for p in r.json().get("evidence",[])):
                    errors+=1
            elapsed=time.perf_counter()-wall
            cpu_seconds=time.process_time()-cpu
    return dict(status="development_operational_diagnostic",python=platform.python_version(),platform=platform.platform(),startup_ms=startup_ms,latency=summarize(samples),errors=errors,throughput_requests_per_second=iterations/elapsed,cpu_seconds=cpu_seconds,process_peak_rss_raw=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,peak_rss_unit="KiB" if platform.system()=="Linux" else "platform-dependent",concurrency=1,model_loaded=False)

if __name__=="__main__":
    report=run()
    print(json.dumps(report))
    raise SystemExit(bool(report["errors"]))
