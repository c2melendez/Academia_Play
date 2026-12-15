"""Wrong mathematics in one field cannot consume an unreadable response."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m7_assess import ALL_INDEX, assess
from test_mm110_m7_route import Store, answer, values


class RootsSignFormat(unittest.TestCase):
    def test_root_and_intermediate_value_decisions_distinguish_notation(self):
        for ident, wrong_step in (("m7-f46-t-4", "0"), ("m7-f47-c2-3", "0,0")):
            with self.subTest(ident=ident):
                item = ALL_INDEX[ident]
                step, result = item["expected"]
                reason = item["correct_reason"]
                self.assertTrue(assess(ident, result, reason, step)["accepted"])
                decision = assess(ident, "si" if result == "no" else "no", reason, step)
                self.assertEqual("ASSESSED", decision["status"])
                self.assertFalse(decision["accepted"])
                for before in (step, wrong_step):
                    self.assertEqual({"status": "INVALID_INPUT"}, assess(ident, "s/noo", reason, before))

    def test_residue_decision_typo_preserves_the_fallback(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "residue.sqlite"
            store = Store(db, "F46")
            for _ in range(4):
                self.assertTrue(answer(store, "u", store.start("u"))["accepted"])
            a = store.start("u")
            self.assertEqual("m7-f46-t-3", a["id"])
            p, _, reason = values(a)
            self.assertFalse(store.submit("u", a["attempt_id"], "0,3/2", reason, p)["accepted"])
            recovery = store.start("u")
            self.assertEqual("m7-f46-t-4", recovery["id"])
            _, _, reason = values(recovery)
            progress = store.progress("u")
            self.assertEqual({"status": "INVALID_INPUT"},
                             store.submit("u", recovery["attempt_id"], "s/noo", reason, "0"))
            fresh = Store(db, "F46")
            self.assertEqual(progress, fresh.progress("u"))
            self.assertEqual(recovery, fresh.start("u"))
            self.assertTrue(answer(fresh, "u", recovery)["eligible_evidence"])

    def test_independent_checking_of_roots_multiplicity_and_sign_fields(self):
        cases=(
            ("m7-f44-t-2","0","@@@","2"),
            ("m7-f46-t-3","0","@@@","0"),
            ("m7-f46-t-2","x^2","@@@","0:1"),
            ("m7-f47-t-2","-3:2","R|@@@","R|vacio"),
            ("m7-f50-t-1","R","R|@@@","R|vacio"),
        )
        for ident,wrong_step,invalid,wrong_solution in cases:
            with self.subTest(ident=ident):
                item=ALL_INDEX[ident]
                p,z=item["expected"]
                reason=item["correct_reason"]
                self.assertTrue(assess(ident,z,reason,p)["accepted"])
                self.assertEqual({"status":"INVALID_INPUT"},assess(ident,invalid,reason,wrong_step))
                self.assertEqual({"status":"INVALID_INPUT"},assess(ident,invalid,reason,p))
                result=assess(ident,wrong_solution,reason,wrong_step)
                self.assertEqual("ASSESSED",result["status"])
                self.assertFalse(result["accepted"])

    def test_root_candidate_attempt_survives_reopen(self):
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"roots.sqlite"
            store=Store(db,"F46")
            for _ in range(4):
                self.assertTrue(answer(store,"u",store.start("u"))["accepted"])
            attempt=store.start("u")
            self.assertEqual("m7-f46-t-3",attempt["id"])
            before=store.progress("u")
            p,z,reason=values(attempt)
            self.assertEqual({"status":"INVALID_INPUT"},store.submit("u",attempt["attempt_id"],"@@@",reason,"0"))
            reopened=Store(db,"F46")
            self.assertEqual(before,reopened.progress("u"))
            self.assertEqual(attempt,reopened.start("u"))
            self.assertTrue(reopened.submit("u",attempt["attempt_id"],z,reason,p)["eligible_evidence"])
