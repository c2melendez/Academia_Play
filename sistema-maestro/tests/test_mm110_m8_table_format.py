"""The four table lookups are parsed before evaluating either composition."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m8_route import Store, answer, values
from mm110_composition_checks import verify


class TableCompositionFormat(TestCase):
    def test_table_domain_does_not_determine_whether_text_has_valid_format(self):
        source = "2,7;7,11;11,4|2,11;11,9;4,2|2"
        cases = (
            ("11,7", "4,fuera", "EXACT_COMPOSITION"),
            ("11,7", "4,0", "COMPOSITION_MISMATCH"),
            ("11,7", "fuera,fuera", "COMPOSITION_MISMATCH"),
            ("11,7", "4,@@@", "INVALID_FORMAT_OR_DOMAIN"),
            ("9,7", "4,@@@", "INVALID_FORMAT_OR_DOMAIN"),
            ("11,7,0", "4,fuera", "INVALID_FORMAT_OR_DOMAIN"),
        )
        for step, decision, expected in cases:
            with self.subTest(step=step, decision=decision):
                self.assertEqual(expected, verify("table_chain", source, step, decision).reason)

    def test_malformed_second_result_reopens_the_same_autonomous_attempt(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "table-retry.sqlite"
            store = Store(path, "F52")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            active = store.start("student")
            self.assertEqual("m8-f52-t-3", active["id"])
            step, _, reason = values(active)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", active["attempt_id"], "4,@@@", reason, step,
            ))
            store = Store(path, "F52")
            self.assertEqual(before, store.progress("student"))
            self.assertEqual(active, store.start("student"))
            wrong = store.submit("student", active["attempt_id"], "4,0", reason, step)
            self.assertEqual("ASSESSED", wrong["status"])
            self.assertFalse(wrong["eligible_evidence"])
            replacement = store.start("student")
            self.assertNotEqual(active["id"], replacement["id"])
            self.assertFalse({"expected", "stimulus", "feedback", "correct_reason"} & replacement.keys())
            self.assertTrue(answer(store, "student", replacement)["eligible_evidence"])
