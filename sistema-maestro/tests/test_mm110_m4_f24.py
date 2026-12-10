"""F24 independent hand-computed branch and combined sets."""
import sys,tempfile,unittest
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m4_f22 import Store,POOLS,ALL_INDEX,assess
from mm110_polynomial_worker import verify_isolated

FIXTURES={
"t-4":("(-inf,4];(3,inf)","R"),
"a":("[-2,inf);(-inf,4)","[-2,4)"),
"b":("(-inf,-1);[3,inf)","(-inf,-1) union [3,inf)"),
"c1-1":("(-2,inf);(-inf,3]","(-2,3]"),
"c1-2":("(-inf,3];(-1,inf)","(-1,3]"),
"c1-5":("(-inf,1];(-3,inf)","(-3,1]"),
"c1-3":("[4,inf);(-inf,8]","[4,8]"),
"c1-4":("(-inf,4);[2,inf)","[2,4)"),
"c2-1":("(-inf,-2);[3,inf)","(-inf,-2) union [3,inf)"),
"c2-2":("(-inf,5];(5,inf)","R"),
"c2-3":("[6,inf);(-inf,6)","vacio"),
"c2-4":("(4,inf);(-inf,3]","vacio"),
"c2-5":("[5,inf);(-inf,5]","[5,5]"),
"c2-6":("[2,inf);(-inf,2]","[2,2]"),
"t-3":("[25/4,inf);(-inf,6)","vacio"),
  "t-1":("[3,inf);(-inf,8)","[3,8)"),
"t-2":("(-inf,-2];(4,inf)","(-inf,-2] union (4,inf)"),
"e-1":("(-2,inf);(-inf,5]","(-2,5]"),
"e-2":("(-inf,7);(7,inf)","(-inf,7) union (7,inf)"),
"e-3":("vacio;(-inf,4]","(-inf,4]")}
def answer(a):
    p,q=FIXTURES[a["id"].removeprefix("m4-f24-")]
    i=ALL_INDEX[a["id"]];k=a["choices"].index(i["choices"][i["correct_reason"]])
    return p,q,k
def respond(s,a):
    p,q,k=answer(a)
    return s.submit("u",a["attempt_id"],q,k,p)

class CompoundTests(unittest.TestCase):
    def test_bank(self):
        self.assertEqual({"m4-f24-"+k for k in FIXTURES},{i["id"] for i in POOLS["F24"]})
        self.assertEqual(set(Counter(i["subskill"] for i in POOLS["F24"] if i["subskill"] and not i.get("retired_from_new_attempts")).values()),{2,4})
        for i in POOLS["F24"]:
            ident=i["id"];p,q=FIXTURES[ident.removeprefix("m4-f24-")];k=i["correct_reason"]
            with self.subTest(ident=ident):
                if ident=="m4-f24-t-3":
                    for choice in i["choices"]:
                        self.assertNotRegex(choice,r"[0-9]|vacía")
                self.assertTrue(assess(ident,q,k,p)["accepted"])
                self.assertFalse(assess(ident,q,(k+1)%3,p)["accepted"])
                self.assertFalse(assess(ident,"[999,999]",k,p)["accepted"])
                self.assertFalse(assess(ident,q,k,"R;R")["accepted"])
    def test_branch_proof(self):
        for proof,solution,reason in [
            ("[1,inf);(-inf,3]","[1,3]","EXACT_COMPOUND_BRANCHES"),
            ("R;(-inf,3]","[1,3]","COMPOUND_LEFT_MISMATCH"),
            ("[1,inf);R","[1,3]","COMPOUND_RIGHT_MISMATCH"),
            ("[1,inf);(-inf,3]","(1,3]","INEQUALITY_SET_MISMATCH"),
            ("[1,inf)","[1,3]","INVALID_FORMAT_OR_DOMAIN")]:
            self.assertEqual(verify_isolated("compound_branches","x>=1","x<=3","AND",proof,solution).reason,reason)
    def test_local_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"local.sqlite";s=Store(p,"F24")
            for _ in range(5):
                a=s.start("u");self.assertNotIn("expected",a)
                s=Store(p,"F24");self.assertEqual(a,s.start("u"))
                self.assertTrue(respond(s,a)["accepted"])
            self.assertEqual(s.progress("u")["mastery"],"MASTERED")
            self.assertEqual(Store(p,"F23").progress("u")["completed"],0)
            while s.progress("u")["coverage"]["available"]:
                r=respond(s,s.start("u","coverage"))
                self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("u")["coverage"]["missing"],[])
            a=s.start("u","exam")
            self.assertEqual(respond(s,a),{"status":"RECORDED"})
            self.assertTrue(Store(p,"F24").finish_exam("u",a["attempt_id"])["accepted"])
