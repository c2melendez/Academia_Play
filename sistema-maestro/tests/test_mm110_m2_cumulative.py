"""Balanced cumulative M2 exam: no oracle before finish, no evidence or reuse."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m2_f08 import Store,POOLS,ALL_INDEX,assess
from test_mm110_m2_f12_f13 import solve

def complete(store,learner):
    for f in POOLS:
        for _ in range(5):
            assert solve(store,learner,store.start(learner,f))["accepted"]

# Independent answer fixtures reused from family-specific verification suites.
from test_mm110_m2_f09 import E08,FIXTURES as F09
from test_mm110_m2_f10_f11 import FIXTURES as F10_F11
from test_mm110_m2_f12_f13 import FIXTURES as F12_F13

def answer_for(a):
    i=a["id"];f=a["family"]
    if f=="F08":ex=E08[i];p=q=lcd=None;key=0
    elif f=="F09":p,q,ex=F09[i];lcd=None;key=0
    elif f in ("F10","F11"):p,q,ex,lcd,key=F10_F11[i]
    else:p,q,key=F12_F13[i];ex=[];lcd=None
    result={"exclusions":ex,"reason":a["choices"].index(ALL_INDEX[i]["choices"][key])}
    if f!="F08":result.update(numerator=p,denominator=q)
    if f=="F10":result["lcd"]=lcd
    return result

class CumulativeM2Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"m2.sqlite"
        self.s=Store(self.path)
    def test_balanced_exam_deferred_oracle_and_persistence(self):
        self.assertFalse(self.s.cumulative_status("u")["route_ready"])
        with self.assertRaises(ValueError):self.s.cumulative_start("u")
        complete(self.s,"u")
        before={f:self.s.progress("u",f) for f in POOLS}
        view=self.s.cumulative_start("u")
        key=view["exam_id"]
        self.assertEqual(view,self.s.cumulative_start("u"))
        self.assertEqual(view,Store(self.path).cumulative_active("u"))
        self.assertIsNone(self.s.cumulative_active("other"))
        with self.assertRaises(ValueError):self.s.cumulative_finish("u",key)
        families=set();used=set()
        with patch("mm110_m2_f08.assess",side_effect=AssertionError("oracle invoked before finish")):
            for n in range(6):
                a=view["question"];families.add(a["family"]);used.add(a["id"])
                self.assertNotIn("expected",a)
                self.assertNotIn("oracle_args",a)
                self.assertNotIn("correct_reason",a)
                self.assertNotIn("feedback",a)
                answer=answer_for(a)
                with self.assertRaises(ValueError):self.s.cumulative_submit("u",key,a["attempt_id"],{"skip":1})
                with self.assertRaises(ValueError):self.s.cumulative_submit("other",key,a["attempt_id"],answer)
                with self.assertRaises(ValueError):self.s.start_tutor("u","F08","A")
                with self.assertRaises(ValueError):self.s.start("u","F08",True)
                with self.assertRaises(ValueError):self.s.progress("u","F08")
                with self.assertRaises(ValueError):self.s.exam_available("u","F08")
                with self.assertRaises(ValueError):self.s.finish_exam("u",a["attempt_id"])
                with self.assertRaises(ValueError):self.s.submit("u",a["attempt_id"],[],0)
                view=self.s.cumulative_submit("u",key,a["attempt_id"],answer)
                self.assertEqual(n+1,view["recorded"])
                self.assertNotIn("score",view)
                self.assertNotIn("review",view)
                self.assertEqual(view,self.s.cumulative_submit("u",key,a["attempt_id"],answer))
                with self.assertRaises(ValueError):self.s.cumulative_submit("u",key,a["attempt_id"],{"skip":True})
            self.assertEqual(set(POOLS),families)
            self.assertEqual("READY_TO_FINISH",view["status"])
            self.assertIsNone(view["question"])
        done=self.s.cumulative_finish("u",key)
        self.assertEqual(done["review"]["score"],6)
        self.assertEqual(done["review"]["score_upper_bound"],6)
        self.assertTrue(all(not r["eligible_evidence"] for r in done["review"]["reviews"]))
        self.assertEqual(done,Store(self.path).cumulative_finish("u",key))
        self.assertEqual(before,{f:self.s.progress("u",f) for f in POOLS})
        self.assertEqual(self.s.cumulative_status("u")["balanced_remaining"],2)
        for f in POOLS:
            a=self.s.start("u",f,True)
            self.assertNotIn(a["id"],used)
            self.assertEqual(self.s.submit("u",a["attempt_id"],**answer_for(a)),{"status":"RECORDED"})
            self.s.finish_exam("u",a["attempt_id"])
        view=self.s.cumulative_start("u")
        for _ in range(6):
            a=view["question"]
            self.assertNotIn(a["id"],used)
            view=self.s.cumulative_submit("u",view["exam_id"],a["attempt_id"],{"skip":True})
        done=self.s.cumulative_finish("u",view["exam_id"])
        self.assertEqual(done["review"]["score"],0)
        self.assertTrue(all(r["outcome"]=="SKIPPED" for r in done["review"]["reviews"]))
        self.assertEqual(self.s.cumulative_status("u")["balanced_remaining"],0)
        with self.assertRaises(ValueError):self.s.cumulative_start("u")
    def test_inconclusive_invalid_and_incorrect_are_distinct(self):
        complete(self.s,"u")
        v=self.s.cumulative_start("u")
        for _ in range(6):
            a=v["question"];answer=answer_for(a)
            if a["family"]=="F09":answer["numerator"]="x^99"
            elif a["family"]=="F13":answer["denominator"]="0"
            elif a["family"]=="F08":answer["reason"]=(answer["reason"]+1)%3
            v=self.s.cumulative_submit("u",v["exam_id"],a["attempt_id"],answer)
        r=self.s.cumulative_finish("u",v["exam_id"])["review"]
        by={x["family"]:x["outcome"] for x in r["reviews"]}
        self.assertEqual(by["F09"],"INCONCLUSIVE")
        self.assertEqual(by["F13"],"INVALID_INPUT")
        self.assertEqual(by["F08"],"INCORRECT")
        self.assertEqual((r["score"],r["score_upper_bound"],r["inconclusive"]),(3,4,1))
