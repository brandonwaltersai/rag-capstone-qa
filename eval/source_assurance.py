"""Map claims to unique spans in the authenticated benchmark's source map."""
from eval.experiment08_manifest import digest

def resolve_spans(items, lookup):
    spans=[]
    for item in items:
        doc=lookup[item["doc_id"]]
        if digest(doc["text"])!=doc["sha256"]:
            raise ValueError("source digest mismatch")
        text=item["text"]
        a=doc["text"].index(text)
        if not text or doc["text"].find(text,a+1)!=-1:
            raise ValueError("ambiguous source span")
        spans.append(dict(document_id=doc["document_id"],start=a,end=a+len(text),text=text))
    return spans
