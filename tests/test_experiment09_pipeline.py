import unittest
from eval.experiment09_pipeline import assess

class Rank:
    def score(self,pairs): return [1.0]*len(pairs)
class NLI:
    def __init__(self,values): self.values=iter(values)
    def score(self,p,h): return next(self.values)

class PipelineTests(unittest.TestCase):
    def test_paths(self):
        support=dict(entailment=.9,neutral=.05,contradiction=.05)
        conflict=dict(entailment=.05,neutral=.05,contradiction=.9)
        neutral=dict(entailment=.05,neutral=.9,contradiction=.05)
        p=[dict(citation_id="a",text="source")]
        for values,state in [([support,support],"ELIGIBLE_FOR_SELECTION"),([support,conflict],"CONTRADICTORY_EVIDENCE"),([neutral,neutral],"INSUFFICIENT_EVIDENCE"),([],"SYSTEM_ERROR")]:
            with self.subTest(state=state):
                r=assess("question","hypothesis",p,Rank(),NLI(values),relevance_min=.5,sufficiency_min=.8,contradiction_min=.5,rank_threshold=0)
                self.assertEqual(r["state"],state)
                self.assertEqual(r["evidence"],p if state=="ELIGIBLE_FOR_SELECTION" else [])

    def test_filtered_conflict(self):
        class FilterRank:
            def score(self,pairs): return [1.0,-1.0]
        support=dict(entailment=.9,neutral=.05,contradiction=.05)
        conflict=dict(entailment=.05,neutral=.05,contradiction=.9)
        p=[dict(citation_id="a",text="support"),dict(citation_id="b",text="conflict")]
        r=assess("question","hypothesis",p,FilterRank(),NLI([support,support,conflict]),relevance_min=.5,sufficiency_min=.8,contradiction_min=.5,rank_threshold=0)
        self.assertEqual(r,{"state":"CONTRADICTORY_EVIDENCE","evidence":[]})
