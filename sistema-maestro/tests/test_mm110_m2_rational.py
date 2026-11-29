"""Independent cases for approved M2 F08 first exact-oracle implementation."""
import hashlib
import json
import sys
import unicodedata
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_polynomial_worker import verify_isolated

class M2RevisionTests(unittest.TestCase):
    def test_approval_digest(self):
        folder=ROOT/"docs/mm110"
        record=json.loads((folder/"MM110_REVISION_M2_PROPUESTA.json").read_text(encoding="utf8"))
        text=(folder/"MM110_M2_DISENO_PROPUESTO.md").read_text(encoding="utf8")
        canonical=unicodedata.normalize("NFC",text).replace("\r\n","\n").replace("\r","\n").rstrip("\n")+"\n"
        digest=hashlib.sha256(canonical.encode("utf8")).hexdigest()
        self.assertEqual(digest,record["design_revision_id"])
        self.assertEqual(digest,record["approval"]["approved_revision_id"])
        self.assertEqual(record["approval_status"],"HUMAN_APPROVED")
        self.assertEqual(record["approval"]["command"],"APROBAR_DISEÑO "+digest)

class RationalTests(unittest.TestCase):
    def test_original_domain(self):
        for expr,excluded in [
            ("(x^2-36)/(x-6)",["6"]),
            ("1/((x-2)^2*(2x+3))",["-3/2","2"]),
            ("(x+4)/(x-3)/((x+4)/(x+2))",["-4","-2","3"]),
            ("(1+2/x)/(1-3/x)",["0","3"]),
            ("0/(x-9)",["9"]),
            ("(x/x)^0",["0"]),
            ("(x-2)/(x^2-4)",["-2","2"]),
            ("x^2+1",[]),
            ("1/(2x^2-5x+2)",["1/2","2"]),
            ("1/(x^3-4x)",["-2","0","2"]),
        ]:
            with self.subTest(expr=expr):
                self.assertEqual(verify_isolated("domain",expr,excluded).status,"VERIFIED")
                wrong=["999"] if not excluded else excluded[:-1]
                self.assertEqual(verify_isolated("domain",expr,wrong).reason,"DOMAIN_MISMATCH")
    def test_equivalence_and_holes(self):
        for args,status,reason in [
            (("(x^2-36)/(x-6)","x+6",["6"]),"VERIFIED","EXACT_RATIONAL_EQUIVALENCE"),
            (("(x^2-36)/(x-6)","x+6",[]),"REJECTED","DOMAIN_MISMATCH"),
            (("(x^2-36)/(x-6)","x+6",["6","7"]),"REJECTED","DOMAIN_MISMATCH"),
            (("x+6","(x^2-36)/(x-6)",[]),"REJECTED","DOMAIN_MISMATCH"),
            (("0/(x-9)","0",["9"]),"VERIFIED","EXACT_RATIONAL_EQUIVALENCE"),
            (("2/(x-4)-1/(x+1)","(x+6)/((x-4)*(x+1))",[]),"VERIFIED","EXACT_RATIONAL_EQUIVALENCE"),
            (("2/(x-4)-1/(x+1)","(x-6)/((x-4)*(x+1))",[]),"REJECTED","RATIONAL_IDENTITY"),
            (("(1+2/x)/(1-3/x)","(x+2)/(x-3)",["0"]),"VERIFIED","EXACT_RATIONAL_EQUIVALENCE"),
        ]:
            with self.subTest(args=args):
                verdict=verify_isolated("rational_equivalence",*args)
                self.assertEqual((verdict.status,verdict.reason),(status,reason))
    def test_fail_closed(self):
        for expr,excluded,status in [
            ("1/(x^2-2)",[],"INCONCLUSIVE"),
            ("1/(x^2+1)",[],"INCONCLUSIVE"),
            ("1/(x-x)",[],"REJECTED"),
            ("1/0",[],"REJECTED"),
            ("1/(x^17-1)",[],"INCONCLUSIVE"),
            ("__import__('os')",[],"REJECTED"),
            ("x",["x"],"REJECTED"),
            ("x",[1],"REJECTED"),
            ("x",["1/0"],"REJECTED"),
            ("x"*257,[],"INCONCLUSIVE"),
        ]:
            with self.subTest(expr=expr):
                self.assertEqual(verify_isolated("domain",expr,excluded).status,status)
