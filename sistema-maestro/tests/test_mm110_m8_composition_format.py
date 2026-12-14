"""Keep F53 syntax separate from the mathematical decision."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m8_route import Store, answer, values


class NumericCompositionFormat(TestCase):
    def test_wrong_intermediate_pair_does_not_hide_malformed_composition(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "f52.sqlite"
            store = Store(path, "F52")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            table = store.start("student")
            self.assertEqual("m8-f52-t-3", table["id"])
            step, _, reason = values(table)
            self.assertFalse(store.submit("student", table["attempt_id"], "4,0", reason, step)["accepted"])
            active = store.start("student")
            self.assertEqual("m8-f52-t-1", active["id"])
            before = store.progress("student")
            _, _, reason = values(active)
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", active["attempt_id"], "25,@@@", reason, "0,0",
            ))
            reopened = Store(path, "F52")
            self.assertEqual(before, reopened.progress("student"))
            self.assertEqual(active, reopened.start("student"))
            index = reopened.index[active["id"]]["correct_reason"]
            wrong = reopened.grade(active["id"], "25,15", index, "0,0")
            self.assertEqual("ASSESSED", wrong["status"])
            self.assertFalse(wrong["accepted"])
            self.assertTrue(answer(reopened, "student", active)["eligible_evidence"])


class PolynomialCompositionFormat(TestCase):
    def test_malformed_result_takes_precedence_over_a_bad_calculation(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f53.sqlite", "F53")
            cases = (
                ("m8-f53-a-1", "x", "@@@", "x"),
                ("m8-f53-t-3", "x|x|R|(1,4]", "(3*x-2)^2+5|@@@", "x|(1,4]"),
                ("m8-f53-t-3", "x^2+5|3*x-2|R|[1,4]", "x|@@@", "x|[1,4]"),
            )
            for item_id, wrong_step, malformed, wrong in cases:
                with self.subTest(item_id=item_id, wrong_step=wrong_step):
                    item = store.index[item_id]
                    p, z = item["expected"]
                    key = item["correct_reason"]
                    self.assertEqual({"status": "INVALID_INPUT"},
                                     store.grade(item_id, malformed, key, wrong_step))
                    negative = store.grade(item_id, wrong, key, wrong_step)
                    self.assertEqual("ASSESSED", negative["status"])
                    self.assertFalse(negative["accepted"])
                    self.assertTrue(store.grade(item_id, z, key, p)["accepted"])

    def test_reopen_last_autonomous_decomposition_on_malformed_domain(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "f53.sqlite"
            store = Store(path, "F53")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for previous in ("m8-f53-t-3", "m8-f53-t-1"):
                a = store.start("student")
                self.assertEqual(previous, a["id"])
                p, _, k = values(a)
                bad = "x|[1,4]" if previous.endswith("-3") else "x"
                self.assertFalse(store.submit("student", a["attempt_id"], bad, k, p)["eligible_evidence"])
            a = store.start("student")
            self.assertEqual("m8-f53-t-4", a["id"])
            before = store.progress("student")
            _, _, k = values(a)
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", a["attempt_id"], "x|@@@", k, "x|x|R|[-1,1) union (3,5]"))
            fresh = Store(path, "F53")
            self.assertEqual(before, fresh.progress("student"))
            self.assertEqual(a, fresh.start("student"))
            self.assertTrue(answer(fresh, "student", a)["eligible_evidence"])
