"""Preserve exact recovery for a malformed response on numeric transfers."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_exp_log_checks import verify
from mm110_m9_assess import ALL_INDEX
from test_mm110_m9_route import Store, answer, values


CASES = (
    ("F60", "m9-f60-t-3", "1|10", "geometrica|@@@", "geometrica|102"),
    ("F67", "m9-f67-t-3", "1,2", "@@@", "2544"),
    ("F67", "m9-f67-t-1", "11,1,1|[0,8]|h|g", "@@@", "0"),
    ("F67", "m9-f67-t-4", "151,1/2,5|(837/100,9]|h|g", "8.3", "fuera"),
)


class NumericFormat(unittest.TestCase):
    def test_exact_answers_and_conceptual_errors_keep_their_classification(self):
        for family, ident, wrong_step, broken, wrong_solution in CASES:
            with self.subTest(case=ident):
                item = ALL_INDEX[ident]
                step, solution = item["expected"]
                op, stimulus = item["operation"], item["stimulus"]
                self.assertEqual("VERIFIED", verify(op, stimulus, step, solution).status)
                self.assertEqual("EXP_LOG_MISMATCH", verify(op, stimulus, step, wrong_solution).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(op, stimulus, wrong_step, broken).reason)

    def test_sqlite_attempt_survives_malformed_response(self):
        for family, ident, wrong_step, broken, _ in CASES:
            with self.subTest(case=ident), TemporaryDirectory() as tmp:
                database = Path(tmp) / "numeric.sqlite"
                store = Store(database, family)
                for _ in range(4):
                    self.assertTrue(answer(store, "learner", store.start("learner"))["accepted"])
                active = store.start("learner")
                prior_cases = {
                    "m9-f67-t-1": (("m9-f67-t-3", "2544"),),
                    "m9-f67-t-4": (("m9-f67-t-3", "2544"), ("m9-f67-t-1", "0")),
                }
                for prior, wrong_output in prior_cases.get(ident, ()):
                    self.assertEqual(prior, active["id"])
                    step, _, reason = values(active)
                    self.assertFalse(store.submit("learner", active["attempt_id"], wrong_output, reason, step)["accepted"])
                    active = store.start("learner")
                self.assertEqual(ident, active["id"])
                self.assertEqual("T", active["stage"])
                step, solution, reason = values(active)
                previous = store.progress("learner")
                self.assertEqual({"status": "INVALID_INPUT"}, store.submit("learner", active["attempt_id"], broken, reason, wrong_step))
                store = Store(database, family)
                self.assertEqual(previous, store.progress("learner"))
                self.assertEqual(active, store.start("learner"))
                self.assertTrue(store.submit("learner", active["attempt_id"], solution, reason, step)["eligible_evidence"])

    def test_f67_checks_model_output_before_comparing_the_claimed_parameters(self):
        for ident, step, wrong_result in (
            ("m9-f67-c1-1", "6,3,2|[0,10]|h|g", "130"),
            ("m9-f67-c2-9", "21,2,3|0,3,6,9|h|g", "40"),
            ("m9-f67-c2-10", "13,1,2|0,2,4,6|h|g", "0,2"),
            ("m9-f67-c2-11", "5/4", "1/4"),
        ):
            with self.subTest(item=ident):
                item = ALL_INDEX[ident]
                operation, stimulus = item["operation"], item["stimulus"]
                exact_step, exact_result = item["expected"]
                self.assertEqual("VERIFIED", verify(operation, stimulus, exact_step, exact_result).status)
                self.assertEqual("EXP_LOG_MISMATCH", verify(operation, stimulus, step, wrong_result).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(operation, stimulus, step, "@@@").reason)
