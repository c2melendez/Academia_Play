"""A malformed field in multi-part exponential or logarithmic work stays unscored."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_exp_log_checks import verify
from mm110_m9_assess import ALL_INDEX
from test_mm110_m9_route import Store, answer, values


CASES = {
    "m9-f61-t-5": ("(0,inf)|@@@", "1/3,12,-9", "(0,inf)|(-9,inf)", "1/3,12,-9"),
    "m9-f61-t-2": ("R|(-3,inf)", "decrece|@@@|-1", "R|(-3,inf)", "decrece|-3|-1"),
    "m9-f64-t-3": ("31-x|26-x", "@@@", "31-x|26-x", "(-inf,26)"),
    "m9-f64-t-4": ("1:x-31;1:37-x;-3:x-29", "@@@", "1:x-31;1:37-x;-3:x-29", "(31,37)"),
}


class CompoundFormat(unittest.TestCase):
    def test_exact_and_invalid_fields_in_construction_and_log_laws(self):
        for ident, (bad_step, bad_answer, wrong_step, wrong_answer) in CASES.items():
            with self.subTest(ident=ident):
                item = ALL_INDEX[ident]
                args = (item["operation"], item["stimulus"])
                self.assertEqual("VERIFIED", verify(*args, *item["expected"]).status)
                self.assertEqual("EXP_LOG_MISMATCH", verify(*args, wrong_step, wrong_answer).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(*args, bad_step, bad_answer).reason)

    def test_route_keeps_the_same_transfer_open(self):
        for family, ident in (("F61", "m9-f61-t-5"), ("F64", "m9-f64-t-3")):
            with self.subTest(ident=ident), TemporaryDirectory() as tmp:
                db = Path(tmp) / "course.sqlite"
                store = Store(db, family)
                for _ in range(4):
                    self.assertTrue(answer(store, "learner", store.start("learner"))["accepted"])
                a = store.start("learner")
                self.assertEqual(ident, a["id"])
                self.assertEqual("T", a["stage"])
                before = store.progress("learner")
                step, solution, reason = values(a)
                bad_step, bad_answer, _, _ = CASES[ident]
                self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                    "learner", a["attempt_id"], bad_answer, reason, bad_step
                ))
                reopened = Store(db, family)
                self.assertEqual(before, reopened.progress("learner"))
                self.assertEqual(a, reopened.start("learner"))
                self.assertTrue(reopened.submit("learner", a["attempt_id"], solution, reason, step)["eligible_evidence"])
