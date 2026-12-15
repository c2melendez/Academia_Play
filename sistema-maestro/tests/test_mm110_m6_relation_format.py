"""F36 preserves unaided attempts when decision labels are unreadable."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_mm110_m6_route import ALL_INDEX, Store, answer, values
from mm110_function_checks import verify


class RelationFormat(unittest.TestCase):
    def test_notation_and_concept_are_independent(self):
        for item_id, wrong_step in (
            ("m6-f36-t-3", "conflicto"),
            ("m6-f36-t-1", "ninguno"),
            ("m6-f36-t-2", "vacio"),
            ("m6-f36-c2-5", "0"),
        ):
            with self.subTest(id=item_id):
                item = ALL_INDEX[item_id]
                operation, stimulus = item["operation"], item["stimulus"]
                step, solution = item["expected"]
                opposite = "no" if solution == "si" else "si"
                self.assertEqual("VERIFIED", verify(operation, stimulus, step, solution).status)
                self.assertEqual("FUNCTION_MISMATCH", verify(operation, stimulus, step, opposite).reason)
                self.assertEqual("FUNCTION_MISMATCH", verify(operation, stimulus, wrong_step, solution).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(operation, stimulus, wrong_step, "ilegible").reason)
        graph = ALL_INDEX["m6-f36-t-3"]
        self.assertEqual("INVALID_FORMAT_OR_DOMAIN",
                         verify(graph["operation"], graph["stimulus"], "unico?", "no").reason)

    def test_unaided_attempt_and_progress_survive_reopening(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "relation.sqlite"
            store = Store(db, "F36")
            for _ in range(4):
                self.assertTrue(answer(store, "u", store.start("u"))["accepted"])
            for item_id, label, decision in (
                ("m6-f36-t-3", "conflicto", "ilegible"),
                ("m6-f36-t-1", "unico?", "si"),
            ):
                a = store.start("u")
                self.assertEqual((item_id, "T"), (a["id"], a["stage"]))
                self.assertFalse({"expected", "feedback", "correct_reason"} & set(a))
                step, solution, reason = values(a)
                before = store.progress("u")
                self.assertEqual({"status": "INVALID_INPUT"}, store.submit("u", a["attempt_id"], decision, reason, label))
                store = Store(db, "F36")
                self.assertEqual(before, store.progress("u"))
                self.assertEqual(a, store.start("u"))
                if item_id.endswith("-3"):
                    self.assertFalse(store.submit("u", a["attempt_id"], "no", reason, step)["accepted"])
                else:
                    self.assertTrue(store.submit("u", a["attempt_id"], solution, reason, step)["eligible_evidence"])
            self.assertEqual("MASTERED", store.progress("u")["mastery"])
