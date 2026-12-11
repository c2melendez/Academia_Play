"""Verify F64 syntax without grading a response whose form is unresolved."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m9_route import Store, answer, values
from mm110_exp_log_checks import verify


class ChangeBaseFormat(TestCase):
    def test_syntax_is_independent_of_the_chosen_logarithmic_base(self):
        cases = (
            ("2/6|18/2|6/2", "-2/4", "EXACT_EXP_LOG"),
            ("1/3|9|3", "1/3|9", "EXACT_EXP_LOG"),
            ("1/3|9|3", "1/3|1", "EXP_LOG_MISMATCH"),
            ("1/3|9|2", "-1/2", "EXP_LOG_MISMATCH"),
            ("1/3|9|3", "1/2", "EXP_LOG_MISMATCH"),
            ("1/3|9|3", "@@@", "INVALID_FORMAT_OR_DOMAIN"),
            ("1/3|9|2", "@@@", "INVALID_FORMAT_OR_DOMAIN"),
            ("1/3|9", "-1/2", "INVALID_FORMAT_OR_DOMAIN"),
        )
        for step, decision, expected in cases:
            with self.subTest(step=step, decision=decision):
                self.assertEqual(expected, verify("change_base", "9|1/3|3", step, decision).reason)

    def test_invalid_text_does_not_exhaust_the_final_transfer(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "change-base.sqlite"
            store = Store(path, "F64")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for bad in ("(-inf,26) union (30,inf)", "(31,37]"):
                current = store.start("student")
                p, _, k = values(current)
                self.assertFalse(store.submit("student", current["attempt_id"], bad, k, p)["eligible_evidence"])
            active = store.start("student")
            self.assertEqual("m9-f64-t-2", active["id"])
            self.assertFalse({"expected", "stimulus", "feedback", "correct_reason", "exp_log_spec"} & active.keys())
            p, _, k = values(active)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", active["attempt_id"], "@@@", k, p,
            ))
            store = Store(path, "F64")
            self.assertEqual(before, store.progress("student"))
            self.assertEqual(active, store.start("student"))
            self.assertTrue(store.submit("student", active["attempt_id"], "-2/4", k,
                                         "2/6|18/2|6/2")["eligible_evidence"])
