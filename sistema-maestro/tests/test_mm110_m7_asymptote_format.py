"""Preserve the F49 attempt when notation, rather than a pole, needs correction."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m7_route import Store, answer, values


class AsymptoteFormat(TestCase):
    def test_rational_structure_reads_holes_poles_zeros_and_cut(self):
        with TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "f48.sqlite", "F48")
            item = store.index["m7-f48-t-4"]
            p, z = item["expected"]
            k = item["correct_reason"]
            for malformed in ("0,@@@|-3|-6,9|fuera", "0,-18;4,-50/7|@@@|-6,9|fuera",
                              "0,-18;4,-50/7|-3|@@@|fuera", "0,-18;4,-50/7|-3|-6,9|@@@"):
                with self.subTest(malformed=malformed):
                    self.assertEqual({"status": "INVALID_INPUT"}, store.grade(item["id"], malformed, k, "R"))
            bad = store.grade(item["id"], "0,-18;4,-50/7|-3|-6,9|0", k, p)
            self.assertEqual("ASSESSED", bad["status"])
            self.assertFalse(bad["accepted"])
            self.assertTrue(store.grade(item["id"], z, k, p)["accepted"])

    def test_pole_notation_and_nonexistence_are_independent_of_other_claims(self):
        with TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "f49.sqlite", "F49")
            cases = (
                ("m7-f49-t-4", "0|0", "2|-5:??;2:++", "INVALID_INPUT", False),
                ("m7-f49-t-4", "0|@@@", "2|-5:+-;2:++", "INVALID_INPUT", False),
                ("m7-f49-t-1", "x^2+x+1|1", "@@@|1:-+", "INVALID_INPUT", False),
                ("m7-f49-t-4", "2|-24*x^3+240*x^2-480*x-168", "ninguna|-5:+-;2:++", "ASSESSED", False),
                ("m7-f49-t-1", "x^2+x+1|1", "x^2+x+1|1:-+", "ASSESSED", False),
            )
            for ident, p, z, status, accepted in cases:
                with self.subTest(ident=ident, step=p, answer=z):
                    item = store.index[ident]
                    k = item["correct_reason"]
                    result = store.grade(ident, z, k, p)
                    self.assertEqual(status, result["status"])
                    self.assertIs(accepted, result.get("accepted", False))
                    self.assertTrue(store.grade(ident, item["expected"][1], k, item["expected"][0])["accepted"])

    def test_same_mixed_poles_attempt_survives_reopening_sqlite(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "f49.sqlite"
            store = Store(db, "F49")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for ident, wrong in (("m7-f49-t-3", "3*x-13|-3:+-"), ("m7-f49-t-1", "x^2+x+1|1:-+")):
                current = store.start("student")
                self.assertEqual(ident, current["id"])
                p, _, k = values(current)
                self.assertFalse(store.submit("student", current["attempt_id"], wrong, k, p)["eligible_evidence"])
            current = store.start("student")
            self.assertEqual("m7-f49-t-4", current["id"])
            _, _, k = values(current)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", current["attempt_id"], "2|-5:??;2:++", k, "0|0"))
            fresh = Store(db, "F49")
            self.assertEqual(before, fresh.progress("student"))
            self.assertEqual(current, fresh.start("student"))
            self.assertTrue(answer(fresh, "student", current)["eligible_evidence"])
