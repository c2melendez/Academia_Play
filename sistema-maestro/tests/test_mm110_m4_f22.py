"""Independent expected answers, isolated oracle and persisted F22 route."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m4_f22 import Store,INDEX,assess
from mm110_polynomial_worker import verify_isolated

ANSWERS=dict(zip(("a","b","c1-1","c1-2","c1-3","c1-4","c2-1","c2-2","c2-3","c2-4","t-1","t-2","e-1","e-2","e-3"),("[3,3]","(-inf,2) union (2,inf)","[-3,4)","(1/2,7/3]","[1,1]","vacio","[-4,7]","(-inf,-1) union (-1,6]","(-inf,-2] union (6,inf)","(-inf,5) union (5,inf)","(4,12]","[-8,-3] union (2,9)","vacio","(3/2,inf)","[1,4) union (4,10]")))
ANSWERS["t-3"] = "[5/2,5/2]"
ANSWERS["t-4"] = "(-inf,-7/3) union (-7/3,inf)"
def answer(a):
    i=INDEX[a["id"]]
    return ANSWERS[a["id"].removeprefix("m4-f22-")],a["choices"].index(i["choices"][i["correct_reason"]])

class F22Tests(unittest.TestCase):
    def test_transfer_singleton_must_be_determined_by_learner(self):
        item=INDEX["m4-f22-t-3"]
        self.assertEqual(0,item["correct_reason"])
        preview=" ".join(item["choices"])
        for leak in ("único extremo compartido","pertenece a ambos","conjunto unitario"):
            self.assertNotIn(leak,preview)
        self.assertIn("conjunto unitario",item["feedback"])
        self.assertTrue(assess(item["id"],"[5/2,5/2]",0)["accepted"])
        self.assertFalse(assess(item["id"],"vacio",0)["accepted"])
        self.assertFalse(assess(item["id"],"[5/2,5/2]",1)["accepted"])
    def test_bank(self):
        self.assertEqual(set(INDEX),{"m4-f22-"+k for k in ANSWERS})
        for ident,i in INDEX.items():
            with self.subTest(ident=ident):
                a=ANSWERS[ident.removeprefix("m4-f22-")]
                self.assertTrue(assess(ident,a,i["correct_reason"])["accepted"])
                self.assertFalse(assess(ident,a,(i["correct_reason"]+1)%3)["accepted"])
                self.assertFalse(assess(ident,"[999,999]",i["correct_reason"])["accepted"])
    def test_worker(self):
        self.assertEqual(verify_isolated("interval_set","intersection","[0,1]","[1,2]","[1,1]").status,"VERIFIED")
        self.assertEqual(verify_isolated("interval_set","union","(-inf,1)","(1,inf)","R").status,"REJECTED")
        self.assertNotEqual(verify_isolated("interval_set","union","[0,1]","[1,2]",42).status,"VERIFIED")
    def test_p158_union_hole_recovery(self):
        self.assertEqual("VERIFIED",verify_isolated("interval_set","union","(-inf,-7/3)","(-7/3,inf)","(-inf,-7/3) union (-7/3,inf)").status)
        self.assertEqual("REJECTED",verify_isolated("interval_set","union","(-inf,-7/3)","(-7/3,inf)","R").status)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"union.sqlite";s=Store(path)
            for _ in range(4):
                item=s.start("u");q,k=answer(item)
                self.assertTrue(s.submit("u",item["attempt_id"],q,k)["accepted"])
            for suffix in ("3","1","2"):
                item=s.start("u");self.assertEqual("m4-f22-t-"+suffix,item["id"])
                q,k=answer(item)
                wrong=item["choices"].index(INDEX[item["id"]]["choices"][1])
                self.assertFalse(s.submit("u",item["attempt_id"],q,wrong)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path);item=s.start("u");self.assertEqual("m4-f22-t-4",item["id"])
            self.assertNotIn("expected",item)
            q,k=answer(item)
            self.assertTrue(s.submit("u",item["attempt_id"],q,k)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            print("MM110_P158_UNION_HOLE F22",flush=True)
    def test_route_and_exam(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"db.sqlite"
            s=Store(p)
            for n in range(5):
                a=s.start("learner")
                self.assertNotIn("expected",a)
                s=Store(p)
                self.assertEqual(s.start("learner"),a)
                sol,reason=answer(a)
                r=s.submit("learner",a["attempt_id"],sol,reason)
                self.assertTrue(r["accepted"])
                self.assertEqual(r["eligible_evidence"],n>=2)
            self.assertEqual(s.progress("learner")["mastery"],"MASTERED")
            while s.progress("learner")["coverage"]["available"]:
                coverage=s.progress("learner")["coverage"]
                target=next(x for x in reversed(coverage["missing"]) if x not in coverage["exhausted"])
                a=s.start("learner","coverage",skill=target)
                self.assertEqual(target,s.index[a["id"]]["subskill"])
                r=s.submit("learner",a["attempt_id"],*answer(a))
                self.assertTrue(r["coverage_evidence"])
                self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("learner")["coverage"]["missing"],[])
            a=s.start("learner","exam")
            self.assertEqual(s.submit("learner",a["attempt_id"],*answer(a)),{"status":"RECORDED"})
            s=Store(p)
            self.assertTrue(s.active("learner")["recorded"])
            r=s.finish_exam("learner",a["attempt_id"])
            self.assertTrue(r["accepted"])
            self.assertFalse(r["eligible_evidence"])
