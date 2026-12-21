"""Audit supplied embeddings; no model download or calibrated threshold implied."""
import math
from itertools import combinations

def audit_embeddings(records, vectors, *, id_key, threshold):
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be in (0,1]")
    if len(records) != len(vectors):
        raise ValueError("record/vector count mismatch")
    normalized = []
    dimension = len(vectors[0]) if len(vectors) else 0
    for vector in vectors:
        if len(vector) != dimension or not dimension:
            raise ValueError("invalid vector dimension")
        values = [float(v) for v in vector]
        norm = math.hypot(*values)
        if not math.isfinite(norm) or not norm:
            raise ValueError("nonfinite or zero embedding")
        normalized.append([v/norm for v in values])
    findings = []
    for i,j in combinations(range(len(records)),2):
        a,b = records[i],records[j]
        if a["split"] == b["split"]:
            continue
        similarity = max(-1.0,min(1.0,math.fsum(x*y for x,y in zip(normalized[i],normalized[j]))))
        if similarity >= threshold:
            findings.append(dict(left=a[id_key],right=b[id_key],similarity=similarity))
    return findings
