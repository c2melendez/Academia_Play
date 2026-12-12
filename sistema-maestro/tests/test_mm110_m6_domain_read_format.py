"""A malformed result keeps the domain and graph attempt open."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_function_checks import verify
from mm110_m6_assess import ALL_INDEX
from test_mm110_m6_route import Store, answer, values


CASES = (
    ("m6-f38-t-3", "3,6"),
    ("m6-f38-t-1", "R"),
    ("m6-f38-t-2", "0"),
    ("m6-f39-t-3", "R"),
    ("m6-f39-t-4", "R"),
)


class DomainReadFormat(unittest.TestCase):
    def test_grammar_is_checked_before_the_domain_or_graph(self):
        for ident, wrong in CASES:
            with self.subTest(case=ident):
                item = ALL_INDEX[ident]
                step, solution = item["expected"]
                op, stimulus = item["operation"], item["stimulus"]
                self.assertEqual("VERIFIED", verify(op, stimulus, step, solution).status)
                conceptual = verify(op, stimulus, wrong, solution)
                self.assertEqual("REJECTED", conceptual.status)
                self.assertNotEqual("INVALID_FORMAT_OR_DOMAIN", conceptual.reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(op, stimulus, wrong, "@@@").reason)

    def test_active_transfer_survives_reopening_sqlite(self):
        for family, wrong in (("F38", "3,6"), ("F39", "R")):
            with self.subTest(family=family), TemporaryDirectory() as tmp:
                db = Path(tmp) / "domain.sqlite"
                store = Store(db, family)
                for _ in range(4):
                    self.assertTrue(answer(store, "learner", store.start("learner"))["accepted"])
                a = store.start("learner")
                self.assertEqual(f"m6-{family.lower()}-t-3", a["id"])
                step, solution, reason = values(a)
                prior = store.progress("learner")
                self.assertEqual({"status": "INVALID_INPUT"}, store.submit("learner", a["attempt_id"], "@@@", reason, wrong))
                store = Store(db, family)
                self.assertEqual(prior, store.progress("learner"))
                self.assertEqual(a, store.start("learner"))
                self.assertTrue(store.submit("learner", a["attempt_id"], solution, reason, step)["eligible_evidence"])
