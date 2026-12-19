"""Experimental relevance ranking; relevance is not answerability."""
from math import isfinite
from pathlib import Path

class LocalCrossEncoder:
    def __init__(self, path):
        path=Path(path).resolve(strict=True)
        if not path.is_dir():
            raise ValueError("Expected local model directory")
        from sentence_transformers import CrossEncoder
        self.model=CrossEncoder(str(path),device="cpu",local_files_only=True,trust_remote_code=False)
    def score(self, pairs):
        return self.model.predict(pairs,show_progress_bar=False).tolist()

def rerank(question, passages, scorer, *, limit=10, threshold=None):
    if not isinstance(question,str) or not question.strip() or len(question)>1000:
        raise ValueError("Invalid question")
    if type(limit) is not int or not 1<=limit<=10 or len(passages)>256:
        raise ValueError("Invalid candidate budget")
    if threshold is not None and not isfinite(threshold):
        raise ValueError("Invalid threshold")
    if not passages:
        return []
    ids=[p["citation_id"] for p in passages]
    if len(set(ids))!=len(ids):
        raise ValueError("Duplicate candidate IDs")
    scores=scorer.score([(question,p["text"]) for p in passages])
    if len(scores)!=len(passages) or any(type(s) not in (float,int) or not isfinite(s) for s in scores):
        raise ValueError("Invalid relevance scores")
    ranked=sorted(zip(scores,passages),key=lambda x:(-x[0],x[1]["citation_id"]))
    return [{"score":s,"passage":dict(p)} for s,p in ranked if threshold is None or s>=threshold][:limit]
