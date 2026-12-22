import json
import unittest

from eval.experiment12_interpret import propose


class InterpretTests(unittest.TestCase):
    def ids(self, q, *texts):
        return json.loads(propose(q, [dict(id=str(i), text=t) for i, t in enumerate(texts)]))["ids"]

    def test_ownership(self):
        q = "Who is responsible for managing the Cedar site?"
        self.assertEqual(self.ids(q, "The duty lead oversees the Cedar site."), ["0"])
        self.assertEqual(
            self.ids(
                q,
                "The duty lead oversees the Cedar site.",
                "The site manager oversees the Cedar site.",
            ),
            [],
        )
        self.assertEqual(self.ids(q, "The Cedar site is not managed by the duty lead."), [])

    def test_numeric(self):
        q = "How long are audit records retained at the Cedar site?"
        self.assertEqual(self.ids(q, "The Cedar site retains audit records for 90 days."), ["0"])
        self.assertEqual(
            self.ids(q, "The training copy of the Cedar site retains audit records for 90 days."),
            [],
        )
        self.assertEqual(
            self.ids(
                q,
                "The Cedar site retains audit records for 90 days.",
                "The Cedar site retains audit records for 30 days.",
            ),
            [],
        )

    def test_composition(self):
        q = "What must happen before launch at the Cedar site?"
        a = "Before launch, the Cedar site requires inspection."
        b = "A signed checklist is mandatory before launch at the Cedar site."
        self.assertEqual(self.ids(q, a, b), ["0", "1"])
        self.assertEqual(self.ids(q, a), [])

    def test_dependency(self):
        q = "How frequently should the Cedar site be reviewed?"
        a = "The Cedar site adopts the inland protocol."
        b = "The inland protocol mandates quarterly review."
        self.assertEqual(self.ids(q, a, b), ["0", "1"])
        self.assertEqual(self.ids(q, a, b, "The inland protocol mandates daily review."), [])
