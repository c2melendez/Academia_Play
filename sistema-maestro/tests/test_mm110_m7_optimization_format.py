"""F51 distinguishes the notation of an optimum from its admissibility."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m7_route import Store, answer, values


class OptimizationFormat(TestCase):
    def test_optimization_notation_is_checked_before_mathematics(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f51.sqlite", "F51")
            rows = (
                ("m7-f51-t-3", "(8+5*x)/x|4,6,12,21|piezas|L/pieza", "21,@@@", "INVALID_INPUT", False),
                ("m7-f51-t-4", "0|@@@|m|m2", "13,117", "INVALID_INPUT", False),
                ("m7-f51-b-1", "-x^2+8*x|[0,3)|m|m2", "@@@", "INVALID_INPUT", False),
                ("m7-f51-b-1", "-x^2+8*x|[0,3)|m|m2", "3,15", "ASSESSED", False),
                ("m7-f51-b-1", "-x^2+8*x|[0,3)|m|m2", "ninguno", "ASSESSED", True),
                ("m7-f51-t-4", "-x^2+22*x|[3,9) union [13,17]|m|m2", "ninguno", "ASSESSED", False),
                ("m7-f51-t-4", "-x^2+22*x|[3,9) union [13,17]|m|m2", "13,117", "ASSESSED", True),
            )
            for ident, p, z, status, accepted in rows:
                with self.subTest(ident=ident, p=p, z=z):
                    k = store.index[ident]["correct_reason"]
                    result = store.grade(ident, z, k, p)
                    self.assertEqual(status, result["status"])
                    self.assertIs(accepted, result.get("accepted", False))

    def test_a_bad_interval_format_keeps_the_last_disconnected_domain_case(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "f51.sqlite"
            store = Store(path, "F51")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for ident, wrong in (("m7-f51-t-3", "12,12"), ("m7-f51-t-1", "7,49")):
                current = store.start("student")
                self.assertEqual(ident, current["id"])
                p, _, reason = values(current)
                self.assertFalse(store.submit("student", current["attempt_id"], wrong, reason, p)["eligible_evidence"])
            current = store.start("student")
            self.assertEqual("m7-f51-t-4", current["id"])
            _, _, reason = values(current)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", current["attempt_id"], "13,117", reason, "0|@@@|m|m2"))
            reopened = Store(path, "F51")
            self.assertEqual(before, reopened.progress("student"))
            self.assertEqual(current, reopened.start("student"))
            self.assertTrue(answer(reopened, "student", current)["eligible_evidence"])
