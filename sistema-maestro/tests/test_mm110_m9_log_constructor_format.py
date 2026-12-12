"""Evaluate F63 domain, range, and graph field syntax independently of their values."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m9_route import Store, answer, values


class LogConstructorFormat(TestCase):
    def test_late_malformed_fields_are_recoverable(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f63.sqlite", "F63")
            cases = (
                ("m9-f63-a-1", "R|R", "crece|2|@@@", "crece|2|4"),
                ("m9-f63-t-5", "R|@@@", "4,-9,-1,6,7", "4,-9,-1,6,8"),
                ("m9-f63-t-1", "x", "@@@", "[-2,2]"),
            )
            for ident, p, z, wrong in cases:
                with self.subTest(ident=ident):
                    i = store.index[ident]
                    step, result = i["expected"]
                    k = i["correct_reason"]
                    self.assertEqual({"status": "INVALID_INPUT"}, store.grade(ident, z, k, p))
                    negative = store.grade(ident, wrong, k, step)
                    self.assertEqual("ASSESSED", negative["status"])
                    self.assertFalse(negative["accepted"])
                    self.assertTrue(store.grade(ident, result, k, step)["accepted"])

    def test_range_syntax_does_not_consume_last_construction(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "f63.sqlite"
            store = Store(path, "F63")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for ident in ("m9-f63-t-5", "m9-f63-t-3"):
                a = store.start("student")
                self.assertEqual(ident, a["id"])
                p, _, k = values(a)
                wrong = store.submit("student", a["attempt_id"], "2,1,1,0,0", k, p)
                self.assertEqual("ASSESSED", wrong["status"])
                self.assertFalse(wrong["eligible_evidence"])
            a = store.start("student")
            self.assertEqual("m9-f63-t-4", a["id"])
            _, z, k = values(a)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit("student", a["attempt_id"], z, k, "R|@@@"))
            fresh = Store(path, "F63")
            self.assertEqual(before, fresh.progress("student"))
            self.assertEqual(a, fresh.start("student"))
            self.assertTrue(answer(fresh, "student", a)["eligible_evidence"])
