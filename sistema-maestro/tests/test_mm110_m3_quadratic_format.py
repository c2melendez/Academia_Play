"""Keep syntax separate from the proof and roots across all quadratic methods."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m3_f14 import assess
from test_mm110_m3_cumulative import Store, values
from test_mm110_m3_f15_f16 import FIXTURES


class QuadraticFormat(unittest.TestCase):
    def test_different_quadratic_methods_check_both_fields(self):
        cases=(
            ("m3-f15-t-4","3x+2;@@@","(3x+2);(2x-6)"),
            ("m3-f15-t-3","-13;@@@","-13;25"),
            ("m3-f16-t-3","1;3;-11;@@@","1;3;-11;49"),
        )
        for ident,malformed,wrong in cases:
            with self.subTest(ident=ident):
                proof,roots,reason=FIXTURES[ident]
                self.assertTrue(assess(ident,proof,roots,reason)["accepted"])
                self.assertEqual({"status":"INVALID_INPUT"},assess(ident,malformed,"999",reason))
                result=assess(ident,wrong,"999",reason)
                self.assertEqual("ASSESSED",result["status"])
                self.assertFalse(result["accepted"])

    def test_sqlite_retry_keeps_the_unassisted_variant(self):
        for family,bad in (("F15","-13;@@@"),("F16","1;3;-11;@@@")):
            with self.subTest(family=family),TemporaryDirectory() as tmp:
                db=Path(tmp)/"m3.sqlite"
                store=Store(db,family)
                for _ in range(4):
                    a=store.start("u")
                    self.assertTrue(store.submit("u",a["attempt_id"],*values(a))["accepted"])
                a=store.start("u")
                self.assertEqual(f"m3-{family.lower()}-t-3",a["id"])
                p,z,reason=values(a)
                before=store.progress("u")
                self.assertEqual({"status":"INVALID_INPUT"},store.submit("u",a["attempt_id"],bad,"999",reason))
                reopened=Store(db,family)
                self.assertEqual(before,reopened.progress("u"))
                self.assertEqual(a,reopened.start("u"))
                self.assertTrue(reopened.submit("u",a["attempt_id"],p,z,reason)["eligible_evidence"])
