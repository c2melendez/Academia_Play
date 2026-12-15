"""P15.9: independent exact witnesses and persisted transfer recovery."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m3_f14 import Store as M3, ALL_INDEX as I3, assess as assess3
from mm110_m4_f22 import Store as M4, ALL_INDEX as I4, assess as assess4
from test_mm110_m3_f15_f16 import FIXTURES as Q
from test_mm110_m3_f19_f20 import FIXTURES as A
from test_mm110_m3_f21 import FIXTURES as C
from test_mm110_m4_f23 import FIXTURES as L
from test_mm110_m4_f24 import FIXTURES as B
from test_mm110_m4_f25 import FIXTURES as S

class P159Tests(unittest.TestCase):
    def test_independent_witnesses_and_recovery(self):
        cases=[
            ("m3","F15",Q,"3x+2;2x-5","-2/3;5/2","x+2;x-5","5/2"),
            ("m3","F16",Q,"5/2;3","-5/2-sqrt(3);-5/2+sqrt(3)","5/2;13/4","-5/2+sqrt(3)"),
            ("m3","F20",A,"imposible","vacio","9x-17;9x-29","17/9;29/9"),
            ("m3","F21",C,"19+8x=46|unidades|entero>=0","vacio","19+8x=46|unidades|real>=0","27/8"),
            ("m4","F23",L,"-8<=2","R","-8>=2","vacio"),
            ("m4","F24",B,"(-inf,4];(3,inf)","R","(-inf,4];(-inf,3)","(3,4]"),
            ("m4","F25",S,"x^2+9;x-14;x-14","(-inf,14) union (14,inf)","x^2+9;x-14","R"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"transfer.sqlite"
            for mod,family,fixtures,proof,solution,bad_proof,bad_solution in cases:
                with self.subTest(family=family):
                    store,index=(M3,I3) if mod=="m3" else (M4,I4)
                    prefix=mod+"-"+family.lower()+"-"
                    ident=prefix+"t-4"
                    def grade(p,q,k):
                        return assess3(ident,p,q,k) if mod=="m3" else assess4(ident,q,k,p)
                    self.assertTrue(grade(proof,solution,0)["eligible_evidence"])
                    self.assertFalse(grade(bad_proof,solution,0).get("accepted",False))
                    self.assertFalse(grade(proof,bad_solution,0).get("accepted",False))
                    self.assertFalse(grade(proof,solution,1)["eligible_evidence"])
                    def submit(s,a,wrong=False):
                        i=a["id"]
                        if mod=="m3":
                            p,q,k=fixtures[i]
                        else:
                            p,q=fixtures[i.removeprefix(prefix)]
                            k=index[i]["correct_reason"]
                        reason=a["choices"].index(index[i]["choices"][(k+1)%3 if wrong else k])
                        return s.submit("u",a["attempt_id"],p,q,reason) if mod=="m3" else s.submit("u",a["attempt_id"],q,reason,p)
                    s=store(path,family)
                    for _ in range(4):
                        self.assertTrue(submit(s,s.start("u"))["accepted"])
                    retries=("t-3","t-1","t-5") if family=="F21" else ("t-3","t-1","t-2")
                    for suffix in retries:
                        a=s.start("u")
                        self.assertEqual(prefix+suffix,a["id"])
                        bad=submit(s,a,True)
                        self.assertFalse(bad["accepted"])
                        self.assertFalse(bad["eligible_evidence"])
                        self.assertEqual("T",s.progress("u")["stage"])
                        self.assertEqual("IN_PROGRESS",s.progress("u")["status"])
                    s=store(path,family);a=s.start("u")
                    self.assertEqual(ident,a["id"])
                    self.assertEqual(a,s.start("u"))
                    self.assertFalse({"expected","model","correct_reason","feedback"}&set(a))
                    self.assertTrue(submit(s,a)["eligible_evidence"])
                    self.assertEqual("COMPLETE",s.progress("u")["status"])
                    self.assertEqual("MASTERED",s.progress("u")["mastery"])
                    self.assertEqual("A",s.progress("other")["stage"])
                    print("MM110_P159_TRANSFER "+family,flush=True)

    def test_zero_distance_and_constant_contradiction_recovery(self):
        # Independently derived boundary cases; do not use authored expected keys.
        cases = (
            ("m3", "F20", A, "7x-18;7x-18", "18/7", "7x-18;7x-17", "18/7;19/7"),
            ("m4", "F23", L, "2>5", "vacio", "2<5", "R"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "boundary.sqlite"
            for mod, family, fixtures, proof, solution, bad_proof, bad_solution in cases:
                with self.subTest(family=family):
                    store, index = (M3, I3) if mod == "m3" else (M4, I4)
                    prefix = mod + "-" + family.lower() + "-"
                    ident = prefix + "t-5"
                    def grade(p, q, k):
                        return assess3(ident, p, q, k) if mod == "m3" else assess4(ident, q, k, p)
                    self.assertEqual([proof, solution], index[ident]["expected"])
                    self.assertTrue(grade(proof, solution, 0)["eligible_evidence"])
                    for p, q, k in ((bad_proof, solution, 0), (proof, bad_solution, 0), (proof, solution, 1)):
                        result = grade(p, q, k)
                        self.assertFalse(result.get("accepted", False))
                        self.assertFalse(result.get("eligible_evidence", False))
                    if mod == "m3":
                        from fractions import Fraction
                        x = Fraction(18, 7)
                        self.assertEqual(abs(7*x-18), 0)
                        self.assertNotEqual(abs(7*(x+1)-18), 0)
                    else:
                        for x in (-19, 0, 19):
                            self.assertEqual((19*x+2)-(19*x+5), -3)
                        self.assertFalse(2 > 5)
                    def submit(s, a, wrong=False):
                        i = a["id"]
                        if mod == "m3":
                            p, q, k = fixtures[i]
                        else:
                            p, q = fixtures[i.removeprefix(prefix)]
                            k = index[i]["correct_reason"]
                        reason = a["choices"].index(index[i]["choices"][(k+1)%3 if wrong else k])
                        return s.submit("u", a["attempt_id"], p, q, reason) if mod == "m3" else s.submit("u", a["attempt_id"], q, reason, p)
                    s = store(path, family)
                    for _ in range(4):
                        self.assertTrue(submit(s, s.start("u"))["accepted"])
                    for suffix in ("t-3", "t-1", "t-2", "t-4"):
                        a = s.start("u")
                        self.assertEqual(prefix + suffix, a["id"])
                        rejected = submit(s, a, True)
                        self.assertFalse(rejected["accepted"])
                        self.assertFalse(rejected["eligible_evidence"])
                        self.assertEqual("T", s.progress("u")["stage"])
                    a = s.start("u")
                    self.assertEqual(ident, a["id"])
                    self.assertFalse({"expected", "feedback", "correct_reason"} & set(a))
                    s = store(path, family)
                    self.assertEqual(a, s.start("u"))
                    self.assertTrue(submit(s, a)["eligible_evidence"])
                    self.assertEqual("COMPLETE", s.progress("u")["status"])
                    self.assertEqual("MASTERED", s.progress("u")["mastery"])
                    self.assertEqual("A", s.progress("other")["stage"])
                    print("MM110_P159_BOUNDARY_TRANSFER " + family, flush=True)
