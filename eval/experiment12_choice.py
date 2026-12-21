import itertools
import json
class SetChoice:
    def __init__(self,propose): self.propose=propose
    def __call__(self,question,units):
        if len(units)>12: raise ValueError("Set choice budget exceeded")
        options={}
        for size in (1,2):
            for group in itertools.combinations(units,size):
                options[f"C{len(options)+1}"]=[u["id"] for u in group]
        raw=self.propose(question,units,options)
        if raw=="NONE": return json.dumps({"status":"abstain","ids":[]})
        if raw not in options: return json.dumps({"status":"invalid","ids":[]})
        return json.dumps({"status":"answer","ids":options[raw]})
