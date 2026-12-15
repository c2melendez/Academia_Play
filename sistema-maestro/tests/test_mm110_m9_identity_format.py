"""An unreadable decision must not consume the logarithm identity transfer."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_mm110_m9_route import ALL_INDEX, Store, answer, values
from mm110_exp_log_checks import verify


class IdentityFormat(unittest.TestCase):
    def test_exact_domain_and_decision_have_separate_format_checks(self):
        item = ALL_INDEX["m9-f62-t-2"]
        op, stimulus = item["operation"], item["stimulus"]
        step, solution = item["expected"]
        self.assertEqual("VERIFIED", verify(op, stimulus, step, solution).status)
        self.assertEqual("REJECTED", verify(op, stimulus, step, "no").status)
        self.assertNotEqual("INVALID_FORMAT_OR_DOMAIN", verify(op, stimulus, step, "no").reason)
        for first in (step, "R"):
            self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(op, stimulus, first, "ilegible").reason)

    def test_last_transfer_survives_invalid_decision_and_sqlite_reopening(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "log-identity.sqlite"
            store = Store(database, "F62")
            for _ in range(4):
                self.assertTrue(answer(store, "u", store.start("u"))["accepted"])
            for item_id in ("m9-f62-t-3", "m9-f62-t-4"):
                a = store.start("u")
                self.assertEqual(item_id, a["id"])
                step, solution, reason = values(a)
                self.assertFalse(store.submit("u", a["attempt_id"], solution, (reason + 1) % 3, step)["accepted"])
            a = store.start("u")
            self.assertEqual(("m9-f62-t-2", "T"), (a["id"], a["stage"]))
            self.assertFalse({"expected", "feedback", "correct_reason", "exp_log_spec"} & set(a))
            step, solution, reason = values(a)
            before = store.progress("u")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit("u", a["attempt_id"], "ilegible", reason, "R"))
            store = Store(database, "F62")
            self.assertEqual(before, store.progress("u"))
            self.assertEqual(a, store.start("u"))
            self.assertTrue(store.submit("u", a["attempt_id"], solution, reason, step)["eligible_evidence"])
