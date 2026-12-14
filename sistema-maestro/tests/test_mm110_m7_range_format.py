"""Keep F44 notation errors separate from vertex and range errors."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_mm110_m7_route import ALL_INDEX, Store, answer, values
from mm110_polygraph_checks import verify


class QuadraticRangeFormat(unittest.TestCase):
    def test_syntax_errors_do_not_depend_on_the_claimed_vertex(self):
        cases = (
            ("m7-f44-c1-1", "-2*x^2+8*x-5", "2,3|2|@@@"),
            ("m7-f44-c2-3", "0,0", "[0,@@@]"),
            ("m7-f44-t-1", "4,8", "[5,@@@]"),
        )
        for item_id, wrong, malformed in cases:
            item = ALL_INDEX[item_id]
            operation, stimulus = item["operation"], item["stimulus"]
            step, solution = item["expected"]
            with self.subTest(id=item_id):
                self.assertEqual("VERIFIED", verify(operation, stimulus, step, solution).status)
                self.assertEqual("POLY_GRAPH_MISMATCH", verify(operation, stimulus, wrong, solution).reason)
                for first in (step, wrong):
                    self.assertEqual("INVALID_FORMAT_OR_DOMAIN",
                                     verify(operation, stimulus, first, malformed).reason)
        item = ALL_INDEX["m7-f44-c1-1"]
        self.assertEqual("INVALID_FORMAT_OR_DOMAIN",
                         verify(item["operation"], item["stimulus"], "@@@^2", item["expected"][1]).reason)

    def test_format_retry_preserves_independent_interval_attempt_in_sqlite(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "range.sqlite"
            store = Store(db, "F44")
            for _ in range(3):
                self.assertTrue(answer(store, "u", store.start("u"))["accepted"])
            for item_id in ("m7-f44-c2-1", "m7-f44-c2-2"):
                previous = store.start("u")
                self.assertEqual(item_id, previous["id"])
                step, solution, reason = values(previous)
                self.assertFalse(store.submit("u", previous["attempt_id"], solution, (reason + 1) % 3, step)["accepted"])
            a = store.start("u")
            self.assertEqual("m7-f44-c2-3", a["id"])
            step, solution, reason = values(a)
            prior = store.progress("u")
            self.assertEqual({"status": "INVALID_INPUT"},
                             store.submit("u", a["attempt_id"], "[0,@@@]", reason, "0,0"))
            store = Store(db, "F44")
            self.assertEqual(prior, store.progress("u"))
            self.assertEqual(a, store.start("u"))
            self.assertTrue(store.submit("u", a["attempt_id"], solution, reason, step)["eligible_evidence"])
            self.assertEqual("T", store.progress("u")["stage"])
