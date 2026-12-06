"""Balanced M4 exam with shared exposure, atomic reservation and independent answers."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m4_f22 import Store,POOLS,ALL_INDEX
from mm110_m4_cumulative import Cumulative
from test_mm110_m4_f22 import answer as f22
from test_mm110_m4_f23 import FIXTURES as f23
from test_mm110_m4_f24 import answer as f24
from test_mm110_m4_f25 import answer as f25
from test_mm110_m4_f26 import answer as f26
from test_mm110_m4_f27 import answer as f27
from test_mm110_m4_f28 import answer as f28

def values(a):
    f=a["id"].split("-")[1]
    if f=="f22":
        q,k=f22(a);return "",q,k
    if f=="f23":
        p,q=f23[a["id"].removeprefix("m4-f23-")]
        i=ALL_INDEX[a["id"]]
        return p,q,a["choices"].index(i["choices"][i["correct_reason"]])
    return {"f24":f24,"f25":f25,"f26":f26,"f27":f27,"f28":f28}[f](a)

def native_submit(s,u,a):
    p,q,k=values(a)
    return s.submit(u,a["attempt_id"],q,k,None if s.family=="F22" else p)

def complete(stores,u):
    for s in stores.values():
        for _ in range(5):
            a=s.start(u)
            result=native_submit(s,u,a)
            assert result.get("accepted"),result

class M4CumulativeTests(unittest.TestCase):
    def test_shared_exposure_recovery_and_no_early_grading(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"s.sqlite";stores={f:Store(path,f) for f in POOLS};c=Cumulative(stores)
            with self.assertRaises(ValueError):c.start("u")
            complete(stores,"u")
            a=stores["F22"].start("u","exam");first=a["id"]
            native_submit(stores["F22"],"u",a);stores["F22"].finish_exam("u",a["attempt_id"])
            self.assertEqual(c.status("u")["balanced_remaining"],2)
            used={first}
            for _ in range(2):
                e=c.start("u");key=e["exam_id"]
                self.assertEqual(Cumulative({f:Store(path,f) for f in POOLS}).active("u"),e)
                self.assertEqual(e,c.start("u"))
                with self.assertRaises(ValueError):c.finish("u",key)
                with self.assertRaises(ValueError):stores["F22"].start("u","exam")
                families=set()
                with patch("mm110_m4_cumulative.assess",side_effect=AssertionError("early oracle")):
                    while not e["ready_to_finish"]:
                        a=e["current"];families.add(a["family"])
                        self.assertNotIn(a["id"],used);used.add(a["id"])
                        for field in ("expected","model","correct_reason","feedback"):self.assertNotIn(field,a)
                        if a["family"]=="F22":
                            with self.assertRaises(ValueError):c.submit("u",key,a["attempt_id"],"unexpected","R",0)
                        r=c.submit("u",key,a["attempt_id"],*values(a))
                        self.assertEqual(r,c.submit("u",key,a["attempt_id"],*values(a)))
                        with self.assertRaises(ValueError):c.submit("u",key,a["attempt_id"],"wrong","999",0)
                        with self.assertRaises(ValueError):c.submit("u",key,"foreign",*values(a))
                        self.assertEqual(set(r),{"status","exam"});e=r["exam"]
                self.assertEqual(families,set(POOLS))
                review=c.finish("u",key)
                self.assertEqual(review["score"],7,review)
                self.assertEqual(review,c.finish("u",key))
                self.assertTrue(all(not v["eligible_evidence"] for v in review["reviews"]))
            self.assertEqual(c.status("u")["balanced_remaining"],0)
            with self.assertRaises(ValueError):c.start("u")
            self.assertEqual(stores["F23"].progress("u")["exam_available"],1)
            a=stores["F23"].start("u","exam");self.assertNotIn(a["id"],used)
            native_submit(stores["F23"],"u",a)
            self.assertTrue(stores["F23"].finish_exam("u",a["attempt_id"])["accepted"])
            self.assertTrue(all(s.progress("u")["mastery"]=="MASTERED" for s in stores.values()))
            self.assertIsNone(c.active("other"))
            with self.assertRaises(KeyError):c.finish("other",key)
    def test_inconclusive_is_not_incorrect_or_mastery(self):
        with tempfile.TemporaryDirectory() as tmp:
            stores={f:Store(Path(tmp)/"db.sqlite",f) for f in POOLS}
            c=Cumulative(stores);complete(stores,"u")
            e=c.start("u");key=e["exam_id"]
            while not e["ready_to_finish"]:
                a=e["current"];e=c.submit("u",key,a["attempt_id"],*values(a))["exam"]
            from mm110_m4_f22 import assess
            def uncertain(ident,*args):
                return {"status":"RETRY"} if ident.startswith("m4-f28-") else assess(ident,*args)
            with patch("mm110_m4_cumulative.assess",side_effect=uncertain):
                v=c.finish("u",key)
            self.assertIsNone(v["score"])
            self.assertEqual((v["verified_correct"],v["inconclusive"]),(6,1))
            self.assertTrue(all(not x["eligible_evidence"] for x in v["reviews"]))

    def test_contextual_transfer_block_recovery(self):
        import json
        from mm110_m4_f22 import assess
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"context-block.sqlite"
            wrong={22:"vacio",23:"[23/8,inf)",24:"[6,25/4]",25:"(-inf,-4]",26:"[-11,inf)",27:"[3,13/2]",28:"6:9"}
            model=json.dumps({"constraints":["4x>=27","3x<29"],"connective":"AND","domain":"[0,14]","kind":"integer","unit":"cajas"})
            for n in range(22,29):
                family="F"+str(n)
                with self.subTest(family=family):
                    s=Store(path,family)
                    for _ in range(4):
                        a=s.start("u");self.assertTrue(native_submit(s,"u",a)["accepted"])
                    a=s.start("u");self.assertEqual("m4-f"+str(n)+"-t-3",a["id"])
                    self.assertFalse({"expected","model","feedback","correct_reason"}&set(a))
                    p,z,k=values(a)
                    if n==28:
                        self.assertTrue(assess(a["id"],"7:9",0,model)["accepted"])
                        for change in ({"connective":"OR"},{"domain":"[0,15]"},{"kind":"real"},{"unit":"piezas"},{"constraints":["4x>27","3x<29"]}):
                            v=json.loads(model);v.update(change)
                            self.assertFalse(assess(a["id"],"7:9",0,json.dumps(v)).get("accepted",False))
                        p=model
                    result=s.submit("u",a["attempt_id"],wrong[n],k,None if n==22 else p)
                    self.assertEqual("ASSESSED",result["status"]);self.assertFalse(result["accepted"]);self.assertFalse(result["eligible_evidence"])
                    self.assertEqual("T",s.progress("u")["stage"])
                    s=Store(path,family);b=s.start("u");self.assertEqual("m4-f"+str(n)+"-t-1",b["id"])
                    self.assertTrue(native_submit(s,"u",b)["eligible_evidence"])
                    self.assertEqual("MASTERED",s.progress("u")["mastery"])
                    self.assertEqual("A",s.progress("other")["stage"])
