"""Keep a malformed preimage editable when another field is mathematically wrong."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m8_assess import ALL_INDEX, assess
from test_mm110_m8_route import Store, answer, values


class PhysicalRecoveryFormat(unittest.TestCase):
    def test_continuous_and_discrete_models_parse_all_claims(self):
        cases=(
            ("m8-f59-t-3","0|[12,30]|m|m2","[2,2]"),
            ("m8-f59-t-4","0|[7,37]|s|m","[3,3]"),
            ("m8-f59-c2-3","0|3,7,11|piezas|L","1"),
            ("m8-f59-c2-4","0|2,8,14|piezas|L","2"),
        )
        for ident,wrong_model,wrong_output in cases:
            with self.subTest(ident=ident):
                item=ALL_INDEX[ident]
                proof,solution=item["expected"]
                reason=item["correct_reason"]
                self.assertTrue(assess(ident,solution,reason,proof)["accepted"])
                self.assertEqual({"status":"INVALID_INPUT"},assess(ident,"@@@",reason,wrong_model))
                error=assess(ident,wrong_output,reason,wrong_model)
                self.assertEqual("ASSESSED",error["status"])
                self.assertFalse(error["accepted"])

    def test_contextual_transfer_stays_open_through_sqlite_reopen(self):
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"f59.sqlite"
            store=Store(db,"F59")
            for _ in range(4):
                self.assertTrue(answer(store,"u",store.start("u"))["accepted"])
            a=store.start("u")
            self.assertEqual("m8-f59-t-3",a["id"])
            p,z,k=values(a)
            before=store.progress("u")
            self.assertEqual({"status":"INVALID_INPUT"},store.submit(
                "u",a["attempt_id"],"@@@",k,"0|[12,30]|m|m2"
            ))
            reopened=Store(db,"F59")
            self.assertEqual(before,reopened.progress("u"))
            self.assertEqual(a,reopened.start("u"))
            self.assertTrue(reopened.submit("u",a["attempt_id"],z,k,p)["eligible_evidence"])
