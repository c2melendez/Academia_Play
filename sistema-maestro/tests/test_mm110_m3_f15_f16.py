"""Exact quadratic root sets, evidence and method checks."""
import sys,tempfile,unittest
from pathlib import Path
from collections import Counter
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m3_f14 import Store,POOLS,ALL_INDEX,assess
FIXTURES={
"m3-f15-t-4":["3x+2;2x-5","-2/3;5/2",0],
"m3-f16-t-4":["5/2;3","-5/2-sqrt(3);-5/2+sqrt(3)",0],
"m3-f15-a":["x-4;x+4","-4;4",0],
"m3-f15-b":["-2;25","-3;7",1],
"m3-f15-c1-1":["x+7;x-5","-7;5",2],
"m3-f15-c1-2":["x-4;x-5","4;5",0],
"m3-f15-c1-3":["2x-5;x+3","5/2;-3",1],
"m3-f15-c1-4":["3x-1;x-4","1/3;4",2],
"m3-f15-c2-1":["6;49","-13;1",0],
"m3-f15-c2-2":["-9;4","7;11",1],
"m3-f15-t-3":["-13;36","7;19",0],
"m3-f15-t-1":["-8;0","8",2],
"m3-f15-t-2":["x+11;x+11","-11",0],
"m3-f15-e-1":["x-9;x+6","9;-6",1],
"m3-f15-e-2":["4;81","-13;5",2],
"m3-f15-e-3":["5x-10;x-2","2",0],
"m3-f16-a":["3;16","-7;1",0],
"m3-f16-b":["-4;9","1;7",1],
"m3-f16-c1-1":["5;18","-5-3*sqrt(2);-5+3*sqrt(2)",2],
"m3-f16-c1-2":["-6;5","6-sqrt(5);6+sqrt(5)",0],
"m3-f16-c1-3":["3;4","-5;-1",1],
"m3-f16-c1-4":["-3;2","3-sqrt(2);3+sqrt(2)",2],
"m3-f16-c2-1":["2;-4;-1;24","1-sqrt(6)/2;1+sqrt(6)/2",0],
"m3-f16-c2-2":["1;4;-3;28","-2-sqrt(7);-2+sqrt(7)",1],
"m3-f16-c2-3":["9;12;4;0","-2/3",2],
"m3-f16-c2-4":["4;-28;49;0","7/2",0],
"m3-f16-t-3":["1;3;-11;53","(-3-sqrt(53))/2;(-3+sqrt(53))/2",0],
"m3-f16-t-1":["2;3;7;-47","vacio",1],
"m3-f16-t-2":["1;-2;10;-36","vacio",2],
"m3-f16-e-1":["-7;8","7-2*sqrt(2);7+2*sqrt(2)",0],
"m3-f16-e-2":["3;2;-2;28","(-1-sqrt(7))/3;(-1+sqrt(7))/3",1],
"m3-f16-e-3":["5;2;3;-56","vacio",2]
}
def respond(s,u,a):
    p,q,k=FIXTURES[a["id"]]
    return s.submit(u,a["attempt_id"],p,q,a["choices"].index(ALL_INDEX[a["id"]]["choices"][k]))
class QuadraticTests(unittest.TestCase):
    def test_f16_transfer_no_root_classification_before_work(self):
        forbidden={
            "m3-f16-t-1":("D<0 impide","D=−47","conjunto vacío"),
            "m3-f16-t-2":("(x−1)^2+9","D=−36","estrictamente positivo para todo real"),
        }
        for ident,leaks in forbidden.items():
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual("T",item["stage"])
                preview=" ".join(item["choices"])
                for leaked in leaks:
                    self.assertNotIn(leaked,preview)
                p,q,k=FIXTURES[ident]
                self.assertEqual(k,item["correct_reason"])
                self.assertTrue(assess(ident,p,q,k)["accepted"])
                self.assertFalse(assess(ident,p,q,(k+1)%3)["accepted"])
                self.assertFalse(assess(ident,p,"999",k)["accepted"])
    def test_f16_transfer_does_not_precompute_discriminant(self):
        double=ALL_INDEX["m3-f15-t-2"]
        self.assertEqual(0,double["correct_reason"])
        self.assertNotIn("x=11"," ".join(double["choices"]))
        p0,q0,k0=FIXTURES["m3-f15-t-2"]
        self.assertTrue(assess("m3-f15-t-2",p0,q0,k0)["accepted"])
        item=ALL_INDEX["m3-f16-t-3"]
        self.assertEqual(0,item["correct_reason"])
        self.assertNotIn("53"," ".join(item["choices"]))
        p,q,k=FIXTURES["m3-f16-t-3"]
        self.assertTrue(assess("m3-f16-t-3",p,q,k)["accepted"])
        self.assertFalse(assess("m3-f16-t-3",p,q,1)["accepted"])
    def test_all_variants(self):
        self.assertEqual(set(FIXTURES),{i["id"] for f in ("F15","F16") for i in POOLS[f]})
        self.assertEqual(len({i["expression"] for i in ALL_INDEX.values()}),len(ALL_INDEX))
        for f in ("F15","F16"):
            self.assertEqual(set(Counter(i["subskill"] for i in POOLS[f] if i["subskill"]).values()),{2,3} if f=="F15" else {2,3})
        for ident,(p,q,k) in FIXTURES.items():
            with self.subTest(ident=ident):
                self.assertTrue(assess(ident,p,q,k)["accepted"])
                self.assertFalse(assess(ident,p,q,(k+1)%3)["accepted"])
                self.assertFalse(assess(ident,p,"999",k)["accepted"])
    def test_adversarial(self):
        cases=[
          ("x^2-9=0","factor","x+3;x-3","3;-3","VERIFIED"),
          ("x^2-9=0","factor","x-3;x+3","3","REJECTED"),
          ("x^2-9=0","factor","x-3;x-3","3;-3","REJECTED"),
          ("x^2-9=0","factor","1;x^2-9","3;-3","REJECTED"),
          ("(x-3)^2=0","square","-3;0","3;3","VERIFIED"),
          ("x^2+1=0","formula","1;0;1;-4","vacío","VERIFIED"),
          ("x^2+1=0","formula","1;0;1;4","vacío","REJECTED"),
          ("2x^2-4x-1=0","formula","2;-4;-1;24","(2+sqrt(6))/2;(2-sqrt(6))/2","VERIFIED"),
          ("2x^2-4x-1=0","formula","2;-4;-1;24","1;2","REJECTED"),
          ("2x^2-4x-1=0","square","-1;3/2","1-sqrt(6)/2;1+sqrt(6)/2","VERIFIED"),
          ("2x^2-4x-1=0","square","1;3/2","1-sqrt(6)/2;1+sqrt(6)/2","REJECTED"),
          ("x^3=1","formula","1;0;0;0","1","INCONCLUSIVE"),
          ("x^2-9=0","factor","x-3;x+3","3.0;-3","REJECTED"),
          ("x^2-9=0","factor","x-3;x+3","__import__('os')","REJECTED")]
        for orig,method,p,q,status in cases:
            with self.subTest(orig=orig,p=p,q=q):
                self.assertEqual(verify_isolated("quadratic",orig,method,p,q).status,status)
    def test_routes_and_exams(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"s.sqlite"
            for f in ("F15","F16"):
                s=Store(path,f)
                self.assertEqual(s.progress("u")["completed"],0)
                for _ in range(5):
                    a=s.start("u")
                    self.assertEqual(a,Store(path,f).active("u"))
                    self.assertNotIn("expected",a)
                    self.assertTrue(respond(s,"u",a)["accepted"])
                self.assertEqual(s.progress("u")["mastery"],"MASTERED")
                while s.progress("u")["coverage"]["available"]:
                    a=s.start("u","coverage")
                    r=respond(s,"u",a)
                    self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
                self.assertEqual(s.progress("u")["coverage"]["missing"],[])
                a=s.start("u","exam")
                with patch("mm110_m3_f14.assess",side_effect=AssertionError("early oracle")):
                    self.assertEqual(respond(s,"u",a),{"status":"RECORDED"})
                r=s.finish_exam("u",a["attempt_id"])
                self.assertTrue(r["accepted"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(Store(path).progress("u")["completed"],0)
