"""F54 checks how a domain is written before judging the preimage."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m8_route import Store, answer, values


class CompositionDomainFormat(TestCase):
    def test_malformed_result_is_recoverable_for_each_representation(self):
        with TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "f54.sqlite", "F54")
            cases = (
                ("m8-f54-a-1", "R"),
                ("m8-f54-b-1", "R"),
                ("m8-f54-t-3", "R"),
                ("m8-f54-t-4", "R"),
                ("m8-f54-c2-5", "101,102"),
            )
            for ident, wrong in cases:
                with self.subTest(ident=ident):
                    item = store.index[ident]
                    p, z = item["expected"]
                    k = item["correct_reason"]
                    self.assertEqual({"status": "INVALID_INPUT"}, store.grade(ident, "@@@", k, wrong))
                    bad = store.grade(ident, z, k, wrong)
                    self.assertEqual("ASSESSED", bad["status"])
                    self.assertFalse(bad["accepted"])
                    self.assertTrue(store.grade(ident, z, k, p)["accepted"])

    def test_keep_last_autonomous_reciprocal_case_after_invalid_syntax(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "f54.sqlite"
            store = Store(db, "F54")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for ident, wrong in (("m8-f54-t-3", "[5,6]"), ("m8-f54-t-1", "[-1,10]")):
                a = store.start("student")
                self.assertEqual(ident, a["id"])
                p, _, k = values(a)
                self.assertFalse(store.submit("student", a["attempt_id"], wrong, k, p)["eligible_evidence"])
            a = store.start("student")
            self.assertEqual("m8-f54-t-4", a["id"])
            _, _, k = values(a)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"},
                             store.submit("student", a["attempt_id"], "[1,3) union [8,@@@]", k, "R"))
            reopened = Store(db, "F54")
            self.assertEqual(before, reopened.progress("student"))
            self.assertEqual(a, reopened.start("student"))
            self.assertTrue(answer(reopened, "student", a)["eligible_evidence"])
