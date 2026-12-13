"""Unreadable function evaluations do not consume a retry."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m6_assess import ALL_INDEX, assess
from test_mm110_m6_route import Store, answer, values


class EvaluationFormat(unittest.TestCase):
    def test_all_fields_distinguish_notation_from_wrong_evaluation(self):
        cases=(
            ("m6-f37-t-3","R","[2,2]"),
            ("m6-f37-t-1","R","[0,0]"),
            ("m6-f37-t-2","0,0,0","0"),
            ("m6-f37-t-4","0","0"),
            ("m6-f43-t-1","[0,5]|h|L","fuera"),
            ("m6-f43-c2-5","0,2|piezas|L","0"),
            ("m6-f43-c2-6","1,3|piezas|L","fuera"),
        )
        for ident,wrong_proof,wrong_solution in cases:
            with self.subTest(ident=ident):
                item=ALL_INDEX[ident]
                proof,solution=item["expected"]
                reason=item["correct_reason"]
                self.assertTrue(assess(ident,solution,reason,proof)["accepted"])
                self.assertEqual({"status":"INVALID_INPUT"},assess(ident,"@@@",reason,wrong_proof))
                wrong=assess(ident,wrong_solution,reason,wrong_proof)
                self.assertEqual("ASSESSED",wrong["status"])
                self.assertFalse(wrong["accepted"])

    def test_preimage_format_error_keeps_the_same_attempt_in_sqlite(self):
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"m6.sqlite"
            store=Store(db,"F37")
            for _ in range(4):
                self.assertTrue(answer(store,"u",store.start("u"))["accepted"])
            a=store.start("u")
            self.assertEqual("m6-f37-t-3",a["id"])
            p,z,k=values(a)
            before=store.progress("u")
            self.assertEqual({"status":"INVALID_INPUT"},store.submit("u",a["attempt_id"],"@@@",k,"R"))
            reopened=Store(db,"F37")
            self.assertEqual(before,reopened.progress("u"))
            self.assertEqual(a,reopened.start("u"))
            self.assertTrue(reopened.submit("u",a["attempt_id"],z,k,p)["eligible_evidence"])
