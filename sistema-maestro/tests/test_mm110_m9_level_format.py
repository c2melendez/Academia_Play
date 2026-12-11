"""Exact F65 response grammar, recoverable independently of the mathematics."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m9_route import Store, answer, values
from mm110_exp_log_checks import verify


class ExponentialLevelFormat(TestCase):
    def test_exact_level_classifies_grammar_before_mathematics(self):
        cases = (
            ("3|-7,-2,1,-189", "27", "-1", "1"),
            ("3|1,2,0,7", "7", "7|9", "9|7"),
            ("e|1,2,-1,5", "5", "(ln(5)--1)/2", "(ln(5)-1)/2"),
            ("e|1,2,1,1", "1", "-1/2", "R"),
            ("5|2,0,1,10", "5", "R", "vacio"),
            ("2|1,1,0,-1", "-1", "vacio", "1"),
        )
        for stimulus, step, correct, wrong in cases:
            with self.subTest(stimulus=stimulus):
                self.assertEqual("EXACT_EXP_LOG", verify("exp_level", stimulus, step, correct).reason)
                self.assertEqual("EXP_LOG_MISMATCH", verify("exp_level", stimulus, step, wrong).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify("exp_level", stimulus, step, "@@@").reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify("exp_level", stimulus, "0", "@@@").reason)

    def test_textual_level_preserves_attempt_until_a_conceptual_response(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "mm110.sqlite"
            store = Store(path, "F65")
            learner = "learner"
            for _ in range(4):
                self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
            active = store.start(learner)
            self.assertEqual("m9-f65-t-3", active["id"])
            step, _, reason = values(active)
            before = store.progress(learner)
            outcome = store.submit(learner, active["attempt_id"], "@@@", reason, step)
            self.assertEqual({"status": "INVALID_INPUT"}, outcome)
            store = Store(path, "F65")
            self.assertEqual(active, store.start(learner))
            self.assertEqual(before, store.progress(learner))
            wrong = store.submit(learner, active["attempt_id"], "1", reason, step)
            self.assertEqual("ASSESSED", wrong["status"])
            self.assertFalse(wrong["eligible_evidence"])
            next_case = Store(path, "F65").start(learner)
            self.assertEqual("m9-f65-t-5", next_case["id"])
            self.assertFalse({"expected", "stimulus", "correct_reason", "feedback", "exp_log_spec"} & next_case.keys())
            self.assertTrue(answer(store, learner, next_case)["eligible_evidence"])
