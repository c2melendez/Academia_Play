"""F35 distinguishes notation from judgments about a model's domain."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m5_route import Store, answer, values


class LinearContextFormat(TestCase):
    def test_malformed_fields_do_not_depend_on_the_stated_domain(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f35.sqlite", "F35")
            outside, inside = "m5-f35-t-3", "m5-f35-t-1"
            cases = (
                (outside, "0,1|2,9|min|L", "@@@", "INVALID_INPUT", False),
                (outside, "0,1|2,@@@|min|L", "fuera", "INVALID_INPUT", False),
                (outside, "-9/2,89/2|2,9|min|L", "-1/2", "ASSESSED", False),
                (outside, "-9/2,89/2|2,9|min|L", "fuera", "ASSESSED", True),
                (inside, "0,12|0,7|min|L", "fuera", "ASSESSED", False),
                (inside, "0,12|0,7|min|L", "12", "ASSESSED", True),
            )
            for ident, p, z, status, accepted in cases:
                with self.subTest(ident=ident, p=p, z=z):
                    k = store.index[ident]["correct_reason"]
                    result = store.grade(ident, z, k, p)
                    self.assertEqual(status, result["status"])
                    self.assertIs(accepted, result.get("accepted", False))

    def test_format_error_in_prediction_preserves_the_last_transfer(self):
        with TemporaryDirectory() as temporary:
            db = Path(temporary) / "f35.sqlite"
            store = Store(db, "F35")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for ident, wrong in (("m5-f35-t-3", "-1/2"), ("m5-f35-t-1", "10")):
                current = store.start("student")
                self.assertEqual(ident, current["id"])
                p, _, k = values(current)
                self.assertFalse(store.submit("student", current["attempt_id"], wrong, k, p)["eligible_evidence"])
            current = store.start("student")
            self.assertEqual("m5-f35-t-2", current["id"])
            _, _, k = values(current)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", current["attempt_id"], "@@@", k, "2,2|1,5|h|km"))
            fresh = Store(db, "F35")
            self.assertEqual(before, fresh.progress("student"))
            self.assertEqual(current, fresh.start("student"))
            self.assertTrue(answer(fresh, "student", current)["eligible_evidence"])
