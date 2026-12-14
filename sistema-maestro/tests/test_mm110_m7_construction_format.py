"""Classify notation separately from the construction of a new graph."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_m7_assess import ALL_INDEX
from mm110_polygraph_checks import verify
from test_mm110_m7_route import Store, answer, values, enter_original_f44_transfer_recovery


CASES = (
    ("F44", "m7-f44-t-5", "3,2,16"),
    ("F47", "m7-f47-t-6", "2,-3,2,5,1"),
    ("F50", "m7-f50-t-6", "2,-4,3,2"),
)


class ConstructionFormat(unittest.TestCase):
    def test_format_does_not_depend_on_a_correct_graph(self):
        for family, ident, wrong in CASES:
            item = ALL_INDEX[ident]
            step, correct = item["expected"]
            invalid = step.rsplit("|", 1)[0] + "|@@@"
            with self.subTest(family=family):
                self.assertEqual("VERIFIED", verify(item["operation"], item["stimulus"], step, correct).status)
                self.assertEqual("POLY_GRAPH_MISMATCH", verify(item["operation"], item["stimulus"], step, wrong).reason)
                for graph in (correct, wrong):
                    self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(item["operation"], item["stimulus"], invalid, graph).reason)

    def test_invalid_notation_keeps_autonomous_attempt_in_sqlite(self):
        for family, ident, wrong in CASES:
            with self.subTest(family=family), TemporaryDirectory() as tmp:
                database = Path(tmp) / "construction.sqlite"
                store = Store(database, family)
                for _ in range(4):
                    self.assertTrue(answer(store, "learner", store.start("learner"))["accepted"])
                if family=="F44":
                    enter_original_f44_transfer_recovery(store,"learner")
                active = store.start("learner")
                self.assertEqual(ident, active["id"])
                self.assertEqual("T", active["stage"])
                self.assertFalse({"expected","feedback","correct_reason"} & active.keys())
                step, correct, reason = values(active)
                prior = store.progress("learner")
                invalid = step.rsplit("|", 1)[0] + "|@@@"
                self.assertEqual({"status":"INVALID_INPUT"}, store.submit("learner", active["attempt_id"], wrong, reason, invalid))
                reopened = Store(database, family)
                self.assertEqual(prior, reopened.progress("learner"))
                self.assertEqual(active, reopened.start("learner"))
                self.assertTrue(reopened.submit("learner", active["attempt_id"], correct, reason, step)["eligible_evidence"])
