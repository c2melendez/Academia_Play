"""F45 distinguishes incomplete notation from a wrong mathematical claim."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_mm110_m7_route import ALL_INDEX, Store, answer, values
from mm110_polygraph_checks import verify


class DegreeFormat(unittest.TestCase):
    def test_exact_and_malformed_degree_extremes_and_constants(self):
        cases = (
            ("m7-f45-t-3", "7,-3", ("+-|@@@", "X-|1", "--|1|2"), ("++|1", "--|2")),
            ("m7-f45-t-4", "2", ("-@@@",), ("13/4",)),
        )
        for item_id, wrong_step, invalid_solutions, wrong_solutions in cases:
            item = ALL_INDEX[item_id]
            operation, stimulus = item["operation"], item["stimulus"]
            step, solution = item["expected"]
            with self.subTest(case=item_id):
                self.assertEqual("VERIFIED", verify(operation, stimulus, step, solution).status)
                self.assertEqual("POLY_GRAPH_MISMATCH", verify(operation, stimulus, wrong_step, solution).reason)
                for claim in wrong_solutions:
                    self.assertEqual("POLY_GRAPH_MISMATCH", verify(operation, stimulus, step, claim).reason)
                for claim in invalid_solutions:
                    for first in (step, wrong_step):
                        self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(operation, stimulus, first, claim).reason)
        item = ALL_INDEX["m7-f45-t-4"]
        self.assertEqual(
            "INVALID_FORMAT_OR_DOMAIN",
            verify(item["operation"], item["stimulus"], "¿grado?", "-13/4").reason,
        )

    def test_format_retry_preserves_both_autonomous_attempts_in_sqlite(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "degree.sqlite"
            store = Store(db, "F45")
            for _ in range(4):
                self.assertTrue(answer(store, "u", store.start("u"))["accepted"])
            for item_id, wrong_step, malformed in (
                ("m7-f45-t-3", "7,-3", "--|@@@"),
                ("m7-f45-t-4", "2", "-@@@"),
            ):
                a = store.start("u")
                self.assertEqual((item_id, "T"), (a["id"], a["stage"]))
                self.assertFalse({"expected", "correct_reason", "feedback", "graph_spec"} & set(a))
                step, solution, reason = values(a)
                before = store.progress("u")
                self.assertEqual({"status": "INVALID_INPUT"},
                                 store.submit("u", a["attempt_id"], malformed, reason, wrong_step))
                store = Store(db, "F45")
                self.assertEqual(before, store.progress("u"))
                self.assertEqual(a, store.start("u"))
                if item_id.endswith("-3"):
                    self.assertFalse(store.submit("u", a["attempt_id"], "++|1", reason, step)["accepted"])
                else:
                    self.assertTrue(store.submit("u", a["attempt_id"], solution, reason, step)["eligible_evidence"])
            self.assertEqual("MASTERED", store.progress("u")["mastery"])
