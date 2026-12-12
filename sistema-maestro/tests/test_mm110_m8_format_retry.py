"""F58 syntax recovery without changing algebra or domain decisions."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m8_route import Store, answer, values
from mm110_composition_checks import verify


class InverseFormatRetry(TestCase):
    def test_branch_and_identity_grammar_precedes_math(self):
        cases = (
            ("verify_branch", "1,0,0|[-2,0]|+|[0,4]", "x-h>=0", "rama", "x-h<=0", "si"),
            ("verify_inverse", "3,-4,0,1|1,4,0,3|R|[0,inf)",
             "3,0,0,3|3,0,0,3", "dominio", "3,0,0,3|3,1,0,3", "si"),
        )
        for op, stimulus, step, decision, wrong_step, wrong_decision in cases:
            with self.subTest(op=op):
                self.assertEqual("EXACT_COMPOSITION", verify(op, stimulus, step, decision).reason)
                self.assertEqual("COMPOSITION_MISMATCH", verify(op, stimulus, wrong_step, decision).reason)
                self.assertEqual("COMPOSITION_MISMATCH", verify(op, stimulus, step, wrong_decision).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(op, stimulus, "@@@", decision).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(op, stimulus, step, "@@@").reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(op, stimulus, wrong_step, "@@@").reason)

    def test_both_compositions_parse_even_if_the_first_identity_is_wrong(self):
        stimulus = "3,-4,0,1|1,4,0,3|R|[0,inf)"
        self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(
            "verify_inverse", stimulus, "3,1,0,3|@@@", "dominio",
        ).reason)
        self.assertEqual("COMPOSITION_MISMATCH", verify(
            "verify_inverse", stimulus, "3,1,0,3|3,0,0,3", "dominio",
        ).reason)

    def test_format_recovery_preserves_f58_transfer_on_reopen(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "mm110.sqlite"
            store = Store(path, "F58")
            learner = "learner"
            for _ in range(4):
                self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
            first = store.start(learner)
            self.assertEqual("m8-f58-t-3", first["id"])
            step, decision, reason = values(first)
            before = store.progress(learner)
            for candidate_step, candidate_decision in (("@@@", decision), (step, "@@@")):
                self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                    learner, first["attempt_id"], candidate_decision, reason, candidate_step,
                ))
                store = Store(path, "F58")
                self.assertEqual(before, store.progress(learner))
                self.assertEqual(first, store.start(learner))
            wrong = store.submit(learner, first["attempt_id"], "si", reason, step)
            self.assertEqual("ASSESSED", wrong["status"])
            self.assertFalse(wrong["eligible_evidence"])
            store = Store(path, "F58")
            next_case = store.start(learner)
            self.assertEqual("m8-f58-t-5", next_case["id"])
            self.assertNotEqual(first["expression"], next_case["expression"])
            self.assertFalse({"expected", "stimulus", "feedback", "correct_reason"} & next_case.keys())
            self.assertTrue(answer(store, learner, next_case)["eligible_evidence"])
