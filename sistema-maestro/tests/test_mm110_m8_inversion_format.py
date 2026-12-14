"""Keep notation mistakes distinct from wrong inverses and wrong branches."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m8_route import Store, answer, values


class InversionFormat(TestCase):
    def test_malformed_domain_is_checked_before_mathematical_disagreement(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f57.sqlite", "F57")
            cases = (
                ("m8-f57-t-4", "1,0,0,1", "2,5,1,-3|@@@", "2,5,1,-3|(-5/2,14)"),
                ("m8-f57-t-2", "1,2,3", "-|3|2|1|@@@", "+|3|2|1|[2,11]"),
            )
            for item_id, step, malformed, wrong in cases:
                with self.subTest(item_id=item_id):
                    item = store.index[item_id]
                    p, z = item["expected"]
                    key = item["correct_reason"]
                    self.assertEqual({"status": "INVALID_INPUT"}, store.grade(item_id, malformed, key, step))
                    negative = store.grade(item_id, wrong, key, p)
                    self.assertEqual("ASSESSED", negative["status"])
                    self.assertFalse(negative["accepted"])
                    self.assertTrue(store.grade(item_id, z, key, p)["accepted"])

    def test_invalid_range_keeps_the_last_quadratic_variant(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "f57.sqlite"
            store = Store(path, "F57")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for ident, wrong in (("m8-f57-t-3", "2,7,0,5|[-17/2,13/2]"),
                                 ("m8-f57-t-4", "2,5,1,-3|(-5/2,14)")):
                current = store.start("student")
                self.assertEqual(ident, current["id"])
                p, _, k = values(current)
                self.assertFalse(store.submit("student", current["attempt_id"], wrong, k, p)["eligible_evidence"])
            current = store.start("student")
            self.assertEqual("m8-f57-t-2", current["id"])
            _, _, k = values(current)
            before = store.progress("student")
            for malformed in ("-|3|2|1|@@@", "@@@|3|2|1|[2,11]"):
                self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                    "student", current["attempt_id"], malformed, k, "1,2,3"))
            fresh = Store(path, "F57")
            self.assertEqual(before, fresh.progress("student"))
            self.assertEqual(current, fresh.start("student"))
            self.assertTrue(answer(fresh, "student", current)["eligible_evidence"])

    def test_quadratic_branch_symbol_is_not_an_opposite_branch(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f57.sqlite", "F57")
            item_id = "m8-f57-t-2"
            item = store.index[item_id]
            step, solution = item["expected"]
            reason = item["correct_reason"]
            for claim in (step, "1,2,3"):
                bad = store.grade(item_id, "@@@|3|2|1|[2,11]", reason, claim)
                self.assertEqual({"status": "INVALID_INPUT"}, bad)
            wrong = store.grade(item_id, "+|3|2|1|[2,11]", reason, step)
            self.assertEqual("ASSESSED", wrong["status"])
            self.assertFalse(wrong["accepted"])
            self.assertTrue(store.grade(item_id, solution, reason, step)["accepted"])
