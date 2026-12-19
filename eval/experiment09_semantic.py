"""Local NLI scoring for explicit hypotheses, not automatic question entailment."""
from pathlib import Path
from math import isfinite

class LocalNLI:
    def __init__(self,path):
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        path=str(Path(path).resolve(strict=True))
        self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
        self.model=AutoModelForSequenceClassification.from_pretrained(path,local_files_only=True,trust_remote_code=False).eval()
        labels={str(v).lower():int(k) for k,v in self.model.config.id2label.items()}
        if set(labels)!={"entailment","neutral","contradiction"} or set(labels.values())!={0,1,2}:
            raise ValueError("Explicit three-way NLI labels required")
        self.labels=labels

    def score(self,premise,hypothesis):
        import torch
        if any(not isinstance(x,str) or not x.strip() or len(x)>16000 for x in (premise,hypothesis)):
            raise ValueError("Invalid NLI input")
        inputs=self.tokenizer(premise,hypothesis,return_tensors="pt",truncation=False)
        limit=min(512,getattr(self.model.config,"max_position_embeddings",512))
        if inputs["input_ids"].shape[-1]>limit:
            raise ValueError("NLI token budget exceeded")
        with torch.inference_mode():
            values=self.model(**inputs).logits.softmax(dim=-1)[0].tolist()
        return validate_scores({k:values[i] for k,i in self.labels.items()})

def validate_scores(scores):
    if set(scores)!={"entailment","neutral","contradiction"}:
        raise ValueError("Invalid NLI labels")
    if any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in scores.values()) or abs(sum(scores.values())-1)>1e-5:
        raise ValueError("Invalid NLI probabilities")
    return dict(scores)
