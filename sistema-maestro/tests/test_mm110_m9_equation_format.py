"""F66 keeps equation syntax separate from original-domain admissibility."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m9_route import Store, answer, values


class LogEquationFormat(TestCase):
    def test_format_errors_do_not_depend_on_a_wrong_domain(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f66.sqlite", "F66")
            item_id = "m9-f66-t-7"
            key = store.index[item_id]["correct_reason"]
            valid = "(36,inf)|3/4*x-23|92/3"
            for step, result in (("R|@@@|92/3", "vacio"),
                                 ("R|3/4*x-23|@@@", "vacio"),
                                 ("R|3/4*x-23|92/3", "@@@")):
                with self.subTest(step=step, result=result):
                    self.assertEqual({"status": "INVALID_INPUT"}, store.grade(item_id, result, key, step))
            wrong = store.grade(item_id, "92/3", key, valid)
            self.assertEqual("ASSESSED", wrong["status"])
            self.assertFalse(wrong["accepted"])
            self.assertTrue(store.grade(item_id, "vacio", key, valid)["accepted"])

    def test_same_attempt_survives_reopening_the_database_after_invalid_text(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "f66.sqlite"
            store = Store(path, "F66")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            first = store.start("student")
            self.assertEqual("m9-f66-t-5", first["id"])
            step, _, k = values(first)
            self.assertFalse(store.submit("student", first["attempt_id"], "7,14", k, step)["eligible_evidence"])
            current = store.start("student")
            self.assertEqual("m9-f66-t-7", current["id"])
            self.assertNotEqual(first["attempt_id"], current["attempt_id"])
            _, _, k = values(current)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", current["attempt_id"], "@@@", k, "R|3/4*x-23|92/3"))
            fresh = Store(path, "F66")
            self.assertEqual(before, fresh.progress("student"))
            self.assertEqual(current, fresh.start("student"))
            self.assertTrue(answer(fresh, "student", current)["eligible_evidence"])
