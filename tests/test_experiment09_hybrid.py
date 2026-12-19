import unittest
from eval.experiment10_hybrid import assess_hybrid
class HybridTests(unittest.TestCase):
    def test_veto(self):
        result=assess_hybrid("How many reviewers?","Exactly four reviewers must approve.",[{"citation_id":"a","text":"At least four reviewers must approve."}],None,None,{})
        self.assertEqual(result,{"state":"INSUFFICIENT_EVIDENCE","evidence":[]})
