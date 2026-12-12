"""The isolated reciprocal-domain transfer requires an independent pole check."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from test_mm110_m8_route import ALL_INDEX, Store, answer, values


class ReciprocalDomainWithoutClues(unittest.TestCase):
    def test_transfer_choices_do_not_reveal_the_pole(self):
        item = ALL_INDEX["m8-f54-t-4"]
        self.assertNotRegex(" ".join(item["choices"]), r"x\s*=\s*5")
        self.assertIn("g(8)=1/3", item["feedback"])

    def test_pole_and_isolated_point_decisions_survive_sqlite_reopening(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "f54.sqlite"
            store = Store(db, "F54")
            for _ in range(4):
                self.assertTrue(answer(store, "learner", store.start("learner"))["accepted"])
            for ident, wrong in (("m8-f54-t-3", "[5,6]"), ("m8-f54-t-1", "[-1,10]")):
                attempt = store.start("learner")
                self.assertEqual(ident, attempt["id"])
                step, _, reason = values(attempt)
                self.assertFalse(store.submit("learner", attempt["attempt_id"], wrong, reason, step)["accepted"])
            active = store.start("learner")
            self.assertEqual("m8-f54-t-4", active["id"])
            self.assertEqual("T", active["stage"])
            self.assertFalse({"expected", "stimulus", "correct_reason", "feedback"} & active.keys())
            step, result, reason = values(active)
            key = ALL_INDEX[active["id"]]["correct_reason"]
            self.assertFalse(store.grade(active["id"], "[1,3) union [5,5] union [8,8]", key, step)["accepted"])
            self.assertFalse(store.grade(active["id"], "[1,3)", key, step)["accepted"])
            store = Store(db, "F54")
            self.assertEqual(active, store.start("learner"))
            self.assertTrue(store.submit("learner", active["attempt_id"], result, reason, step)["eligible_evidence"])
