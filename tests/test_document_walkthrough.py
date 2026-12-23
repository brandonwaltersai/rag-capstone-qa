"""The documented walkthrough runs against the real service and fails when a control is missing."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from scripts import docint_walkthrough as walkthrough


class WalkthroughTests(unittest.TestCase):
    def test_every_step_holds_and_no_token_is_printed(self):
        tokens = ["alice-" + "a" * 32, "bob-" + "b" * 32]
        output = io.StringIO()
        with (
            patch.object(walkthrough.secrets, "token_urlsafe", side_effect=tokens),
            redirect_stdout(output),
        ):
            walkthrough.main()
        text = output.getvalue()
        self.assertIn("All 8 steps passed", text)
        for token in tokens:
            self.assertNotIn(token, text)

    def test_a_shared_store_is_reported_as_a_failure(self):
        # Give both users the same identity: isolation must no longer hold.
        with (
            walkthrough.running_service() as (port, alice, _),
            redirect_stdout(io.StringIO()),
            self.assertRaisesRegex(RuntimeError, "Bob"),
        ):
            walkthrough.walk(port, alice, alice)


if __name__ == "__main__":
    unittest.main()
