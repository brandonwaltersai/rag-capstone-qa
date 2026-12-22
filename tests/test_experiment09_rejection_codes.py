import unittest

from eval.experiment11_selection import select


class RejectionCodeTests(unittest.TestCase):
    def test_codes(self):
        p = [
            dict(
                citation_id="a",
                text="Records are retained.",
                doc_id="d",
                title="Policy",
                location="1",
            )
        ]
        for raw, reason in [
            ("not json", "json_parse"),
            ('{"status":"answer","ids":["E9"]}', "unknown_id"),
            ('{"status":"answer","ids":["E1","E1"]}', "duplicate_id"),
            ('{"status":"answer","ids":[]}', "selection_count"),
            ('{"status":"answer","ids":[1]}', "id_type"),
            ('{"status":"answer","ids":[],"extra":1}', "response_schema"),
        ]:
            with self.subTest(raw=raw):
                result = select("q", p, lambda q, u: raw)
                self.assertEqual(result["state"], "SECURITY_REJECTION")
                self.assertEqual(result["reason"], reason)
