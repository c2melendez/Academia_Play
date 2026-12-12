"""F40 reads both location sets and endpoint values before evaluating."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m6_route import Store, answer, values


class ExtremaFormat(TestCase):
    def test_syntax_and_attainment_are_evaluated_separately(self):
        with TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "f40.sqlite", "F40")
            tests = (
                ("m6-f40-t-3", "9,0", "@@@", "INVALID_INPUT", False),
                ("m6-f40-t-4", "R;@@@", "1;ninguno", "INVALID_INPUT", False),
                ("m6-f40-t-4", "R;vacio", "1;@@@", "INVALID_INPUT", False),
                ("m6-f40-t-4", "[1,4];vacio", "ninguno;ninguno", "ASSESSED", False),
                ("m6-f40-t-4", "[1,4];vacio", "-3;12", "ASSESSED", False),
            )
            for ident, p, z, status, accepted in tests:
                with self.subTest(ident=ident, step=p, solution=z):
                    item = store.index[ident]
                    k = item["correct_reason"]
                    result = store.grade(ident, z, k, p)
                    self.assertEqual(status, result["status"])
                    self.assertIs(accepted, result.get("accepted", False))
                    self.assertTrue(store.grade(ident, item["expected"][1], k, item["expected"][0])["accepted"])

    def test_notation_failure_preserves_the_current_extrema_variant(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "f40.sqlite"
            store = Store(db, "F40")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            a = store.start("student")
            self.assertEqual("m6-f40-t-3", a["id"])
            p, _, k = values(a)
            self.assertFalse(store.submit("student", a["attempt_id"], "-1", k, p)["eligible_evidence"])
            a = store.start("student")
            self.assertEqual("m6-f40-t-4", a["id"])
            _, _, k = values(a)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", a["attempt_id"], "1;ninguno", k, "R;@@@"))
            restored = Store(db, "F40")
            self.assertEqual(before, restored.progress("student"))
            self.assertEqual(a, restored.start("student"))
            self.assertTrue(answer(restored, "student", a)["eligible_evidence"])
