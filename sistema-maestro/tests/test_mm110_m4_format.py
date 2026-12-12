"""Malformed notation must not turn an earlier mathematical error into a grade."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_m4_f22 import ALL_INDEX, Store, assess


class TransferNotation(unittest.TestCase):
    def test_recover_before_grading(self):
        for family, wrong in (
            ("F24", "R;R"),
            ("F25", "x-11"),
            ("F26", "ninguno|x-11;x+11|x-11"),
            ("F27", "R;R"),
            ("F28", ALL_INDEX["m4-f28-t-3"]["expected"][0].replace("cajas", "litros")),
        ):
            with self.subTest(family=family), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "course.sqlite"
                store = Store(path, family)
                for n in range(5):
                    attempt = store.start("u")
                    item = ALL_INDEX[attempt["id"]]
                    step, result = item["expected"]
                    reason = attempt["choices"].index(item["choices"][item["correct_reason"]])
                    if n == 4:
                        self.assertEqual(attempt["id"], f"m4-{family.lower()}-t-3")
                        before = store.progress("u")
                        negative = assess(item["id"], result, item["correct_reason"], wrong)
                        self.assertEqual(negative["status"], "ASSESSED")
                        self.assertFalse(negative["accepted"])
                        retry = store.submit("u", attempt["attempt_id"], "@@@", reason, wrong)
                        self.assertEqual(retry, {"status": "INVALID_INPUT"})
                        store = Store(path, family)
                        self.assertEqual(before, store.progress("u"))
                        self.assertEqual(attempt, store.start("u"))
                    self.assertTrue(store.submit("u", attempt["attempt_id"], result, reason, step)["accepted"])

    def test_second_field_is_checked_even_after_wrong_first_field(self):
        for family, proof in (("24", "R;@@@"), ("26", "ninguno|@@@|x-11"), ("27", "R;@@@")):
            with self.subTest(family=family):
                ident = f"m4-f{family}-t-3"
                self.assertEqual(assess(ident, "R", 0, proof)["status"], "INVALID_INPUT")
