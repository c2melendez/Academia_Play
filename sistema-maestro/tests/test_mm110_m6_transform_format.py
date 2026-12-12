"""Read both F42 response fields before classifying a mathematical error."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m6_route import Store, answer, values


class TransformFormat(TestCase):
    def test_later_format_errors_are_independent_of_first_field_values(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f42.sqlite", "F42")
            cases = (
                ("m6-f42-a-1", "7", "6,@@@", "7,2"),
                ("m6-f42-c2-3", "[-4,-1]", "[1,@@@]", "[1,5]"),
                ("m6-f42-t-5", "[1,6]", "1,9,1,9,closed,@@@", "1,9,1,9,closed,closed"),
            )
            for item_id, wrong_step, malformed, wrong_result in cases:
                with self.subTest(item_id=item_id):
                    item = store.index[item_id]
                    step, result = item["expected"]
                    key = item["correct_reason"]
                    self.assertEqual({"status": "INVALID_INPUT"},
                                     store.grade(item_id, malformed, key, wrong_step))
                    wrong = store.grade(item_id, wrong_result, key, wrong_step)
                    self.assertEqual("ASSESSED", wrong["status"])
                    self.assertFalse(wrong["accepted"])
                    self.assertTrue(store.grade(item_id, result, key, step)["accepted"])

    def test_invalid_graph_keeps_the_last_autonomous_attempt(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "f42.sqlite"
            store = Store(path, "F42")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for expected in ("m6-f42-t-5", "m6-f42-t-3"):
                active = store.start("student")
                self.assertEqual(expected, active["id"])
                step, _, reason = values(active)
                bad = store.submit("student", active["attempt_id"], "0,0,0,0,closed,closed", reason, step)
                self.assertEqual("ASSESSED", bad["status"])
                self.assertFalse(bad["eligible_evidence"])
            active = store.start("student")
            self.assertEqual("m6-f42-t-4", active["id"])
            before = store.progress("student")
            _, _, reason = values(active)
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", active["attempt_id"], "1,3,1,3,closed,@@@", reason, "[-2,1]"))
            reopened = Store(path, "F42")
            self.assertEqual(before, reopened.progress("student"))
            self.assertEqual(active, reopened.start("student"))
            self.assertTrue(answer(reopened, "student", active)["eligible_evidence"])
