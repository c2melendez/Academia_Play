"""Rational and higher equation root completeness, exact method and boundaries."""
import sys,tempfile,unittest
from pathlib import Path
from collections import Counter
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m3_f14 import Store,POOLS,ALL_INDEX,assess
FIXTURES={
"m3-f18-t-4":["x^2+19x+84","vacio",0],
"m3-f17-t-4":["13|(x-13)^2|26x-338","vacio",0],
"m3-f17-c1-5":["-2|x+2|-x+3","3",1],
"m3-f17-c1-6":["3|(x-3)^2|-x^2+8x-14","4-sqrt(2);4+sqrt(2)",2],
"m3-f17-c2-5":["4|x-4|x^2-10x+24","6",0],
"m3-f17-c2-6":["-7|x+7|x^2-2x-63","9",1],
"m3-f18-c1-5":["x+2;x-3;x+3","-2;-3;3",2],
"m3-f18-c1-6":["2x-6;x-2;x+2","3;-2;2",0],
"m3-f17-a":["2|x-2|-x+7","7",0],
"m3-f17-b":["5|x-5|x^2-10x+25","vacio",1],
"m3-f17-c1-1":["-3|x+3|-x-8","-8",2],
"m3-f17-c1-2":["1|x-1|-2x+1","1/2",0],
"m3-f17-c1-3":["2;-4|(x-2)*(x+4)|-x+8","8",1],
"m3-f17-c1-4":["-1;5|(x+1)*(x-5)|x-17","17",2],
"m3-f17-c2-1":["8|x-8|x^2-16x+64","vacio",0],
"m3-f17-c2-2":["-9|x+9|x^2+18x+81","vacio",1],
"m3-f17-c2-3":["6|x-6|0","R",2],
"m3-f17-c2-4":["-10|x+10|0","R",0],
"m3-f17-t-3":["7;-5|(x-7)*(x+5)|5x+1","-1/5",0],
"m3-f17-t-1":["3;-3|(x-3)*(x+3)|-x^2+2x+9","1-sqrt(10);1+sqrt(10)",1],
"m3-f17-t-2":["4;-4|(x-4)*(x+4)|-x^2+4x+16","2-2*sqrt(5);2+2*sqrt(5)",2],
"m3-f17-e-1":["6;-2|(x-6)*(x+2)|-x+22","22",0],
"m3-f17-e-2":["11|x-11|x^2-22x+121","vacio",1],
"m3-f17-e-3":["-12|x+12|0","R",2],
"m3-f18-a":["x;x-3;x+3","0;-3;3",0],
"m3-f18-b":["x^2-5x+4","-2;-1;1;2",1],
"m3-f18-c1-1":["x;x-4;x+4","0;-4;4",2],
"m3-f18-c1-2":["2x;x;x-3;x+3","0;-3;3",0],
"m3-f18-c1-3":["x-5;x^2-2","5;-sqrt(2);sqrt(2)",1],
"m3-f18-c1-4":["x+7;x^2+3","-7",2],
"m3-f18-c2-1":["x^2-13x+40","-sqrt(5);sqrt(5);-2*sqrt(2);2*sqrt(2)",0],
"m3-f18-c2-2":["x^2-17x+16","-4;-1;1;4",1],
"m3-f18-c2-3":["x^2+x-6","-sqrt(2);sqrt(2)",2],
"m3-f18-c2-4":["x^2+7x+12","vacio",0],
"m3-f18-t-3":["x^2-8x-33","-sqrt(11);sqrt(11)",0],
"m3-f18-t-1":["x^2-7x","0;-sqrt(7);sqrt(7)",1],
"m3-f18-t-2":["x^2-6x+9","-sqrt(3);sqrt(3)",2],
"m3-f18-e-1":["x;x-5;x+5","0;-5;5",0],
"m3-f18-e-2":["x^2-10x+9","-3;-1;1;3",1],
"m3-f18-e-4":["x^2-53x+196","-7;-2;2;7",1],
"m3-f18-e-3":["x-8;x^2+5","8",2]
}
def respond(s,u,a):
    p,q,k=FIXTURES[a["id"]]
    return s.submit(u,a["attempt_id"],p,q,a["choices"].index(ALL_INDEX[a["id"]]["choices"][k]))
class RationalHigherTests(unittest.TestCase):
    def test_rational_transfer_does_not_announce_candidate_count(self):
        for ident,forbidden in (
            ("m3-f17-t-1",("resolver la cuadrática","ambos candidatos")),
            ("m3-f17-t-2",("ambas raíces",)),
            ("m3-f17-t-3",("verificar la raíz",)),
        ):
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                preview=" ".join(item["choices"]).casefold()
                for snippet in forbidden:
                    self.assertNotIn(snippet,preview)
                p,q,k=FIXTURES[ident]
                self.assertEqual(k,item["correct_reason"])
                self.assertTrue(assess(ident,p,q,k)["accepted"])
                self.assertFalse(assess(ident,p,"999",k)["accepted"])
                self.assertFalse(assess(ident,p,q,(k+1)%3)["accepted"])
        self.assertIn("deben sumar cero",ALL_INDEX["m3-f17-t-3"]["prompt"])

    def test_p153_distinct_reasoning_and_recovery(self):
        original="(x^2-169)/(x-13)^2=1"
        proof="13|(x-13)^2|26x-338"
        solution="vacio"
        for p,z,want in ((proof,solution,"VERIFIED"),("13|x-13|26x-338",solution,"REJECTED"),(proof,"13","REJECTED")):
            self.assertEqual(want,verify_isolated("rational_equation",original,p,z).status)
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"diverse.sqlite"
            s=Store(db,"F17")
            for _ in range(4):
                self.assertTrue(respond(s,"u",s.start("u"))["accepted"])
            for ident,wrong in zip(["m3-f17-t-3","m3-f17-t-1","m3-f17-t-2"],["7","3","4"]):
                a=s.start("u");self.assertEqual(ident,a["id"])
                i=ALL_INDEX[ident];p=i["expected"][0]
                k=a["choices"].index(i["choices"][i["correct_reason"]])
                bad=s.submit("u",a["attempt_id"],p,wrong,k)
                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                self.assertEqual("IN_PROGRESS",s.progress("u")["status"])
            s=Store(db,"F17");a=s.start("u");self.assertEqual("m3-f17-t-4",a["id"])
            self.assertEqual(a,s.start("u"))
            self.assertFalse({"expected","model","correct_reason","feedback"}&set(a))
            self.assertTrue(all("13" not in choice for choice in a["choices"]))
            k=a["choices"].index(ALL_INDEX[a["id"]]["choices"][0])
            result=s.submit("u",a["attempt_id"],proof,solution,k)
            self.assertTrue(result["accepted"]);self.assertTrue(result["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_P153_DIVERSE_RECOVERY "+"F17",flush=True)
    def test_p158_negative_substitution_recovery(self):
        for proof,sol,want in [
            ("x^2+19x+84","vacio","VERIFIED"),
            ("x^2+19x+84","0","REJECTED"),
            ("x^2+19x+84","-sqrt(7);sqrt(7)","REJECTED"),
        ]:
            self.assertEqual(want,verify_isolated("higher_equation","x^4+19x^2+84=0","substitution",proof,sol).status)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"negative.sqlite";s=Store(path,"F18")
            for _ in range(4):self.assertTrue(respond(s,"u",s.start("u"))["accepted"])
            for suffix in ("3","1","2"):
                item=s.start("u");self.assertEqual("m3-f18-t-"+suffix,item["id"])
                for choice in item["choices"]:
                    self.assertNotRegex(choice,r"[0-9√]")
                p,q,k=FIXTURES[item["id"]]
                bad=s.submit("u",item["attempt_id"],p,q,item["choices"].index(ALL_INDEX[item["id"]]["choices"][(k+1)%3]))
                self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F18");item=s.start("u")
            self.assertEqual("m3-f18-t-4",item["id"]);self.assertNotIn("expected",item)
            self.assertTrue(respond(s,"u",item)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            print("MM110_P158_SUBSTITUTION F18",flush=True)
    def test_all_variants(self):
        self.assertEqual(set(FIXTURES),{i["id"] for f in ("F17","F18") for i in POOLS[f]})
        self.assertEqual(len({i["expression"] for i in ALL_INDEX.values()}),len(ALL_INDEX))
        for f,n in (("F17",7),("F18",6)):
            counts=Counter(i["subskill"] for i in POOLS[f] if i["subskill"])
            self.assertEqual(len(counts),n)
            self.assertEqual(set(counts.values()),{2,3} if f=="F17" else {2,4})
        for ident,(p,q,k) in FIXTURES.items():
            with self.subTest(ident=ident):
                self.assertTrue(assess(ident,p,q,k)["accepted"])
                self.assertFalse(assess(ident,p,q,(k+1)%3)["accepted"])
                self.assertFalse(assess(ident,p,"999",k)["accepted"])
    def test_adversarial(self):
        cases=[
          ("rational_equation",("(x^2-49)/(x-7)=14","7|x-7|x^2-14x+49","vacio"),"VERIFIED"),
          ("rational_equation",("(x^2-49)/(x-7)=14","7|x-7|x^2-14x+49","7"),"REJECTED"),
          ("rational_equation",("(x^2-16)/(x-4)=x+4","4|x-4|0","R"),"VERIFIED"),
          ("rational_equation",("(x^2-16)/(x-4)=x+4","ninguno|x-4|0","R"),"REJECTED"),
          ("rational_equation",("1/(x-2)=2/(x+4)","2;-4|(x-2)*(x+4)^2|(-x+8)*(x+4)","8"),"REJECTED"),
          ("rational_equation",("1/(x-2)=2/(x+4)","2;-4|(x-2)*(x+4)|x-8","8"),"REJECTED"),
          ("rational_equation",("1/(x^2+1)=1","ninguno|x^2+1|-x^2","0"),"INCONCLUSIVE"),
          ("rational_equation",("1/(x-1)+2/(x-1)=1","1|x-1|-x+4","4"),"VERIFIED"),
          ("rational_equation",("1/(x-1)+2/(x-1)=1","1|(x-1)^2|(-x+4)*(x-1)","4"),"REJECTED"),
          ("rational_equation",("1/(x-2)^2+3/(x-2)=1","2|(x-2)^2|-x^2+7x-9","(7-sqrt(13))/2;(7+sqrt(13))/2"),"VERIFIED"),
          ("rational_equation",("1/(2x-2)+1/(x-1)=0","1|x-1|3/2","vacio"),"VERIFIED"),
          ("rational_equation",("1/(x-1)-1/(x-1)=0","1|x-1|0","R"),"VERIFIED"),
          ("higher_equation",("x*(x-4)*(x+2)=0","poly-factor","x;x-4;x+2","-2;0;4"),"VERIFIED"),
          ("higher_equation",("x*(x-4)*(x+2)=0","poly-factor","x-4;x+2","-2;4"),"REJECTED"),
          ("higher_equation",("x*(x-4)*(x+2)=0","poly-factor","x;x-4;x+2","-2;4"),"REJECTED"),
          ("higher_equation",("x^4-13x^2+36=0","substitution","x^2-13x+36","-3;-2;2;3"),"VERIFIED"),
          ("higher_equation",("x^4-13x^2+36=0","substitution","x^2-13x+35","-3;-2;2;3"),"REJECTED"),
          ("higher_equation",("x^4+x^2-6=0","substitution","x^2+x-6","-sqrt(3);sqrt(3);-sqrt(2);sqrt(2)"),"REJECTED"),
          ("higher_equation",("x^4-2=0","substitution","x^2-2","sqrt(2)"),"INCONCLUSIVE"),
          ("higher_equation",("(x-5)*(x^2-2)=0","poly-factor","x-5;x^2-2","5;sqrt(2)"),"REJECTED")]
        for op,args,status in cases:
            with self.subTest(op=op,args=args):
                self.assertEqual(verify_isolated(op,*args).status,status)
    def test_routes_and_exams(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"s.sqlite"
            for f in ("F17","F18"):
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
            self.assertEqual(Store(path,"F16").progress("u")["completed"],0)
