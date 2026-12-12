"""F56 should parse all fields before recording a conceptual disagreement."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from test_mm110_m8_route import Store, answer, values


class InverseFormat(TestCase):
    def test_malformed_values_are_distinct_from_wrong_inverse_values(self):
        with TemporaryDirectory() as temporary:
            store = Store(Path(temporary) / "f56.sqlite", "F56")
            cases = (
                ("m8-f56-c2-1", "R", "@@@", "R", "R"),
                ("m8-f56-c2-3", "1,2", "@@@", "1,2", "1"),
                ("m8-f56-t-5", "R|@@@", "0,0,0,0,closed,closed", "R|R", "0,0,0,0,closed,closed"),
            )
            for item_id, step, result, wrong_step, wrong_result in cases:
                with self.subTest(item_id=item_id):
                    i = store.index[item_id]
                    p, z = i["expected"]
                    k = i["correct_reason"]
                    self.assertEqual({"status": "INVALID_INPUT"}, store.grade(item_id, result, k, step))
                    negative = store.grade(item_id, wrong_result, k, wrong_step)
                    self.assertEqual("ASSESSED", negative["status"])
                    self.assertFalse(negative["accepted"])
                    self.assertTrue(store.grade(item_id, z, k, p)["accepted"])

    def test_invalid_segment_endpoint_keeps_the_last_autonomous_reflection(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "f56.sqlite"
            store = Store(path, "F56")
            for _ in range(4):
                self.assertTrue(answer(store, "student", store.start("student"))["accepted"])
            for item_id in ("m8-f56-t-5", "m8-f56-t-3"):
                current = store.start("student")
                self.assertEqual(item_id, current["id"])
                p, _, k = values(current)
                self.assertFalse(store.submit("student", current["attempt_id"],
                                              "0,0,0,0,closed,closed", k, p)["eligible_evidence"])
            current = store.start("student")
            self.assertEqual("m8-f56-t-4", current["id"])
            _, _, k = values(current)
            before = store.progress("student")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit(
                "student", current["attempt_id"], "0,0,0,0,closed,@@@", k, "R|R"))
            fresh = Store(path, "F56")
            self.assertEqual(before, fresh.progress("student"))
            self.assertEqual(current, fresh.start("student"))
            self.assertTrue(answer(fresh, "student", current)["eligible_evidence"])
