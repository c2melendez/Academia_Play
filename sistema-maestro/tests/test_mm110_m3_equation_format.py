"""Separate student notation from algebraic proof before scoring a transfer."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from test_mm110_m3_cumulative import ALL_INDEX, Store, values
from mm110_m3_f14 import assess


CASES = (
    ("F17", "7|(x-7)*(x+5)|5x+1", "-1/4"),
    ("F18", "x^2-8x-32", "sqrt(11)"),
    ("F19", "-x^2+9x+9|-1;10", "-1;10"),
    ("F20", "5x-20;5x-13", "13/5"),
    ("F21", "x*(x+8)=105|cm|real>0", "-15;7"),
)


class EquationFormat(unittest.TestCase):
    def test_exact_wrong_and_malformed_root_sets(self):
        for family, wrong_proof, wrong_answer in CASES:
            with self.subTest(family=family):
                ident = f"m3-{family.lower()}-t-3"
                item = ALL_INDEX[ident]
                step, solution = item["expected"]
                reason = item["correct_reason"]
                self.assertTrue(assess(ident, step, solution, reason)["accepted"])
                result = assess(ident, step, wrong_answer, reason)
                self.assertEqual("ASSESSED", result["status"])
                self.assertFalse(result["accepted"])
                self.assertEqual({"status": "INVALID_INPUT"}, assess(ident, wrong_proof, "@@@", reason))

    def test_sqlite_keeps_the_exact_transfer_open(self):
        for family, wrong_proof, _ in CASES:
            with self.subTest(family=family), TemporaryDirectory() as tmp:
                db = Path(tmp) / "equations.sqlite"
                store = Store(db, family)
                for _ in range(4):
                    a = store.start("learner")
                    self.assertTrue(store.submit("learner", a["attempt_id"], *values(a))["accepted"])
                a = store.start("learner")
                self.assertEqual(f"m3-{family.lower()}-t-3", a["id"])
                self.assertFalse({"expected", "spec", "feedback", "correct_reason"} & a.keys())
                before = store.progress("learner")
                step, solution, reason = values(a)
                self.assertEqual({"status": "INVALID_INPUT"}, store.submit("learner", a["attempt_id"], wrong_proof, "@@@", reason))
                store = Store(db, family)
                self.assertEqual(before, store.progress("learner"))
                self.assertEqual(a, store.start("learner"))
                self.assertTrue(store.submit("learner", a["attempt_id"], step, solution, reason)["eligible_evidence"])
