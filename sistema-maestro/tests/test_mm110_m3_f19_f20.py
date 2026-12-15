"""Radical and absolute equations: original-domain completeness and boundaries."""
import sys,tempfile,unittest
from pathlib import Path
from collections import Counter
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m3_f14 import Store,POOLS,ALL_INDEX,assess
FIXTURES={
"m3-f20-t-5":["7x-18;7x-18","18/7",0],
"m3-f20-t-4":["imposible","vacio",0],
"m3-f19-t-4":["x^2-121|-11;11","vacio",0],
"m3-f19-c1-5":["x^2+5|vacio","vacio",1],
"m3-f19-c1-6":["2x^2+2|vacio","vacio",2],
"m3-f19-c2-5":["-x^2+4x-4|2","2",0],
"m3-f19-c2-6":["-x^2+6x-9|3","3",1],
"m3-f20-c1-5":["x/2-5;x/2-1","2;10",2],
"m3-f20-c1-6":["(3x-9)/2;(3x+11)/2","3;-11/3",0],
"m3-f19-a":["2x-24|12","12",0],
"m3-f19-b":["-x^2+5x+6|-1;6","6",1],
"m3-f19-c1-1":["3x-9|3","3",2],
"m3-f19-c1-2":["-2x-2|-1","-1",0],
"m3-f19-c1-3":["x^2-25|-5;5","-5;5",1],
"m3-f19-c1-4":["x^2-4|-2;2","-2;2",2],
"m3-f19-c2-1":["-x^2+7x+8|-1;8","8",0],
"m3-f19-c2-2":["-x^2+2x+15|-3;5","5",1],
"m3-f19-c2-3":["x+1|-1","vacio",2],
"m3-f19-c2-4":["4x-8|2","vacio",0],
"m3-f19-t-3":["-x^2+9x+10|-1;10","10",0],
"m3-f19-t-1":["-x^2-7x-12|-4;-3","-4;-3",1],
"m3-f19-t-2":["-x^2+8x-15|3;5","3;5",2],
"m3-f19-e-1":["-x^2+4x+5|-1;5","5",0],
"m3-f19-e-2":["3x-24|8","vacio",1],
"m3-f19-e-3":["x^2-25|-5;5","-5;5",2],
"m3-f20-a":["x-7;x+1","-1;7",0],
"m3-f20-b":["2x-14;2x+2","-1;7",1],
"m3-f20-c1-1":["x+2;x+8","-8;-2",2],
"m3-f20-c1-2":["x-11;x-7","7;11",0],
"m3-f20-c1-3":["3x-6;3x+18","-6;2",1],
"m3-f20-c1-4":["-2x+2;-2x+14","1;7",2],
"m3-f20-c2-1":["4x-12;4x-12","3",0],
"m3-f20-c2-6":["6x-11;6x-11","11/6",0],
"m3-f20-c2-2":["5x+15;5x+15","-3",1],
"m3-f20-c2-5":["11x+55;11x+55","-5",1],
"m3-f20-c2-3":["imposible","vacio",2],
"m3-f20-c2-4":["imposible","vacio",0],
"m3-f20-t-3":["5x-21;5x-13","13/5;21/5",0],
"m3-f20-t-1":["2x-13;2x-7","7/2;13/2",1],
"m3-f20-t-2":["4x+6;4x+10","-5/2;-3/2",2],
"m3-f20-e-1":["5x-25;5x+5","-1;5",0],
"m3-f20-e-2":["7x+14;7x+14","-2",1],
"m3-f20-e-3":["imposible","vacio",2],
"m3-f20-e-4":["imposible","vacio",2]
}
def respond(s,u,a):
    p,q,k=FIXTURES[a["id"]]
    return s.submit(u,a["attempt_id"],p,q,a["choices"].index(ALL_INDEX[a["id"]]["choices"][k]))
class RadicalAbsoluteTests(unittest.TestCase):
    def test_f19_f20_transfer_must_calculate_unassisted(self):
        forbidden={
            "m3-f19-t-4":("ninguno satisface","raíz principal 5, no −5"),
            "m3-f20-t-2":("1/2 respecto","−2±1/2"),
            "m3-f20-t-3":("17/5","13/5","21/5"),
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
    def test_f20_transfer_does_not_precompute_scaled_distance(self):
        item=ALL_INDEX["m3-f20-t-1"]
        self.assertEqual(1,item["correct_reason"])
        self.assertNotIn("3/2"," ".join(item["choices"]))
        self.assertIn("3/2",item["feedback"])
        p,q,k=FIXTURES[item["id"]]
        self.assertTrue(assess(item["id"],p,q,k)["accepted"])
        self.assertFalse(assess(item["id"],p,q,0)["accepted"])
    def test_p153_distinct_reasoning_and_recovery(self):
        original="sqrt(x^2-96)=-5"
        proof="x^2-121|-11;11"
        solution="vacio"
        for p,z,want in ((proof,solution,"VERIFIED"),("x^2-121|11",solution,"REJECTED"),(proof,"-11;11","REJECTED")):
            self.assertEqual(want,verify_isolated("radical_equation",original,p,z).status)
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"diverse.sqlite"
            s=Store(db,"F19")
            for _ in range(4):
                self.assertTrue(respond(s,"u",s.start("u"))["accepted"])
            for ident,wrong in zip(["m3-f19-t-3","m3-f19-t-1","m3-f19-t-2"],["-1;10","-3","5"]):
                a=s.start("u");self.assertEqual(ident,a["id"])
                i=ALL_INDEX[ident];p=i["expected"][0]
                k=a["choices"].index(i["choices"][i["correct_reason"]])
                bad=s.submit("u",a["attempt_id"],p,wrong,k)
                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                self.assertEqual("IN_PROGRESS",s.progress("u")["status"])
            s=Store(db,"F19");a=s.start("u");self.assertEqual("m3-f19-t-4",a["id"])
            self.assertEqual(a,s.start("u"))
            self.assertFalse({"expected","model","correct_reason","feedback"}&set(a))
            k=a["choices"].index(ALL_INDEX[a["id"]]["choices"][0])
            result=s.submit("u",a["attempt_id"],proof,solution,k)
            self.assertTrue(result["accepted"]);self.assertTrue(result["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_P153_DIVERSE_RECOVERY "+"F19",flush=True)
    def test_all_variants(self):
        self.assertEqual(set(FIXTURES),{i["id"] for f in ("F19","F20") for i in POOLS[f]})
        self.assertEqual(len({i["expression"] for i in ALL_INDEX.values()}),len(ALL_INDEX))
        for f,n in (("F19",7),("F20",6)):
            counts=Counter(i["subskill"] for i in POOLS[f] if i["subskill"] and not i.get("retired_from_new_attempts"))
            self.assertEqual(len(counts),n)
            self.assertEqual(set(counts.values()),{2,3} if f=="F19" else {2,3})
        for ident,(p,q,k) in FIXTURES.items():
            with self.subTest(ident=ident):
                self.assertTrue(assess(ident,p,q,k)["accepted"])
                self.assertFalse(assess(ident,p,q,(k+1)%3)["accepted"])
                self.assertFalse(assess(ident,p,"999",k)["accepted"])
    def test_adversarial(self):
        cases=[
          ("radical_equation",("sqrt(3x+10)=x","-x^2+3x+10|-2;5","5"),"VERIFIED"),
          ("radical_equation",("sqrt(3x+10)=x","-x^2+3x+10|5","5"),"REJECTED"),
          ("radical_equation",("sqrt(3x+10)=x","-x^2+3x+10|-2;5","-2;5"),"REJECTED"),
          ("radical_equation",("sqrt(3x+10)=x","x^2+3x+10|-2;5","5"),"REJECTED"),
          ("radical_equation",("sqrt(x+3)=-2","x-1|1","vacío"),"VERIFIED"),
          ("radical_equation",("sqrt(x+3)=-2","x-1|1","1"),"REJECTED"),
          ("radical_equation",("sqrt(x^2)=x","0|vacío","vacío"),"INCONCLUSIVE"),
          ("radical_equation",("sqrt(x+1)=x","-x^2+x+1|vacío","vacío"),"INCONCLUSIVE"),
          ("radical_equation",("sqrt(x^2+1)=0","x^2+1|vacío","vacío"),"VERIFIED"),
          ("radical_equation",("sqrt(2x-6)=x-3","-x^2+8x-15|3;5","5"),"REJECTED"),
          ("absolute_equation",("abs(2x-6)=8","2x+2;2x-14","7;-1"),"VERIFIED"),
          ("absolute_equation",("abs(2x-6)=8","2x+2;2x-14","7"),"REJECTED"),
          ("absolute_equation",("abs(2x-6)=8","2x-14;2x-14","7;-1"),"REJECTED"),
          ("absolute_equation",("abs(x+2)=-1","imposible","vacío"),"VERIFIED"),
          ("absolute_equation",("abs(x+2)=-1","x+3;x+1","vacío"),"REJECTED"),
          ("absolute_equation",("abs(x+2)=0","x+2;x+2","-2;-2"),"VERIFIED"),
          ("absolute_equation",("abs(x^2)=4","x^2-4;x^2+4","-2;2"),"INCONCLUSIVE"),
          ("absolute_equation",("abs(2)=2","0;4","vacío"),"INCONCLUSIVE")]
        for op,args,status in cases:
            with self.subTest(op=op,args=args):
                self.assertEqual(verify_isolated(op,*args).status,status)
    def test_routes_and_exams(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"s.sqlite"
            for f in ("F19","F20"):
                s=Store(path,f)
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
                self.assertTrue(s.finish_exam("u",a["attempt_id"])["accepted"])
            self.assertEqual(Store(path,"F18").progress("u")["completed"],0)
