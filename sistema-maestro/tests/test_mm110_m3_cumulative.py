"""Atomic balanced exam, shared exposure and deferred assessment."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m3_f14 import Store,POOLS,ALL_INDEX
from mm110_m3_cumulative import Cumulative
from test_mm110_m3_f14 import FIXTURES as A
from test_mm110_m3_f15_f16 import FIXTURES as B
from test_mm110_m3_f17_f18 import FIXTURES as C
from test_mm110_m3_f19_f20 import FIXTURES as D
from test_mm110_m3_f21 import FIXTURES as E
FIXTURES={**A,**B,**C,**D,**E}
def values(a):
    p,q,k=FIXTURES[a["id"]]
    return p,q,a["choices"].index(ALL_INDEX[a["id"]]["choices"][k])
def complete(stores,u):
    for s in stores.values():
        for _ in range(5):
            a=s.start(u);assert s.submit(u,a["attempt_id"],*values(a))["accepted"]
class CumulativeTests(unittest.TestCase):
    def test_atomic_shared_exposure_and_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"s.sqlite";stores={f:Store(path,f) for f in POOLS};c=Cumulative(stores)
            with self.assertRaises(ValueError):c.start("u")
            complete(stores,"u")
            a=stores["F14"].start("u","exam");first=a["id"]
            stores["F14"].submit("u",a["attempt_id"],*values(a));stores["F14"].finish_exam("u",a["attempt_id"])
            self.assertEqual(c.status("u")["balanced_remaining"],2)
            used={first}
            for _ in range(2):
                e=c.start("u");key=e["exam_id"]
                self.assertEqual(Cumulative({f:Store(path,f) for f in POOLS}).active("u"),e)
                self.assertEqual(e,c.start("u"))
                with self.assertRaises(ValueError):c.finish("u",key)
                with self.assertRaises(ValueError):stores["F14"].start("u","exam")
                families=set()
                with patch("mm110_m3_cumulative.assess",side_effect=AssertionError("early oracle")):
                    while not e["ready_to_finish"]:
                        a=e["current"];families.add(a["family"])
                        self.assertNotIn(a["id"],used);used.add(a["id"])
                        self.assertNotIn("expected",a)
                        r=c.submit("u",key,a["attempt_id"],*values(a))
                        self.assertEqual(r,c.submit("u",key,a["attempt_id"],*values(a)))
                        with self.assertRaises(ValueError):c.submit("u",key,a["attempt_id"],"wrong","999",0)
                        with self.assertRaises(ValueError):c.submit("u",key,"foreign",*values(a))
                        self.assertEqual(set(r),{"status","exam"})
                        e=r["exam"]
                self.assertEqual(families,set(POOLS))
                r=c.finish("u",key);self.assertEqual(r["score"],8);self.assertEqual(r,c.finish("u",key))
                self.assertTrue(all(not x["eligible_evidence"] for x in r["reviews"]))
            self.assertEqual(c.status("u")["balanced_remaining"],0)
            self.assertEqual(c.status("u")["last_review_id"],key)
            self.assertEqual(c.finish("u",key)["score"],8)
            with self.assertRaises(ValueError):c.start("u")
            self.assertEqual(stores["F15"].progress("u")["exam_available"],1)
            self.assertTrue(all(s.progress("u")["mastery"]=="MASTERED" for s in stores.values()))
            self.assertIsNone(c.active("other"))
            with self.assertRaises(KeyError):c.finish("other",key)
            # Failed balanced allocation has not consumed the residual E item.
            a=stores["F15"].start("u","exam");self.assertNotIn(a["id"],used)
            stores["F15"].submit("u",a["attempt_id"],*values(a))
            self.assertTrue(stores["F15"].finish_exam("u",a["attempt_id"])["accepted"])

    def test_contextual_transfer_block_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"context-block.sqlite"
            wrong={14:"1",15:"19",16:"(-3+sqrt(53))/2",17:"7",18:"sqrt(11)",19:"-1;10",20:"21/5",21:"-15;7"}
            for n in range(14,22):
                family="F"+str(n)
                with self.subTest(family=family):
                    s=Store(path,family)
                    for _ in range(4):
                        a=s.start("u");self.assertTrue(s.submit("u",a["attempt_id"],*values(a))["accepted"])
                    a=s.start("u");self.assertEqual("m3-f"+str(n)+"-t-3",a["id"])
                    self.assertFalse({"expected","spec","feedback","correct_reason"}&set(a))
                    p,z,k=values(a)
                    result=s.submit("u",a["attempt_id"],p,wrong[n],k)
                    self.assertEqual("ASSESSED",result["status"]);self.assertFalse(result["accepted"]);self.assertFalse(result["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                    s=Store(path,family);b=s.start("u");self.assertEqual("m3-f"+str(n)+"-t-1",b["id"])
                    self.assertTrue(s.submit("u",b["attempt_id"],*values(b))["eligible_evidence"])
                    self.assertEqual("MASTERED",s.progress("u")["mastery"])
                    self.assertEqual("A",s.progress("other")["stage"])
