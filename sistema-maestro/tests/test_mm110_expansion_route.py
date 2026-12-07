"""Persistent expansion routes: original independent answers, boundary and retries."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_expansion_route import Store,BANK,INDEX
from mm110_course_http import Course

ANS={
"P19-C1-A-1":["6+2i","11+10i","2-3i"],
"P19-C1-B-1":["1/2+5i/2"],
"P19-C1-C1-1":["-22-7i"],"P19-C1-C1-2":["12-5i"],
"P19-C1-C2-1":["11/13-23i/13"],"P19-C1-C2-2":["-13/17+18i/17"],
"P19-C1-T-1":["5i"],"P19-C1-T-2":["2+3i"],
"P19-C2-A-1":["2,2,-1,1;2,-2,-1,1"],
"P19-C2-B-1":["-1,2,-1,1;-1,-2,-1,1"],
"P19-C2-C1-1":["1,1,-6,1;1,-1,-6,1"],
"P19-C2-C1-2":["-1,1/2,-10,1;-1,-1/2,-10,1"],
"P19-C2-C2-1":["2,0,0,2","2,0,0,1;3,0,0,1"],
"P19-C2-C2-2":["-3,0,0,2","3,0,0,1;5,0,0,1"],
"P19-C2-T-1":["2,-12,20"],"P19-C2-T-2":["3,12,24"]}
class ExpansionRouteTests(unittest.TestCase):
    def test_all_originals_and_private_payload(self):
        from mm110_expansion_route import parse
        from mm110_expansion_oracle import verify
        self.assertEqual(set(ANS),set(INDEX))
        for item in BANK:
            with self.subTest(item=item["id"]):
                self.assertEqual(len(item["fields"]),len(ANS[item["id"]]))
                for (op,s),field,value in zip(item["checks"],item["fields"],ANS[item["id"]]):
                    self.assertEqual(("VERIFIED","EXACT_EQUIVALENCE"),verify(op,s,parse(value,field["format"])))
    def test_persistent_stages_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db.sqlite";s=Store(path);u="u"
            with self.assertRaises(ValueError):s.start(u,"P19-C1",False)
            for f in ("P19-C1","P19-C2"):
                for stage in ("A","B","C1","C2","T"):
                    a=s.start(u,f,True);self.assertEqual(stage,a["stage"])
                    self.assertFalse({"checks","reason","feedback"}&set(a))
                    self.assertEqual(a,Store(path).active(u))
                    self.assertEqual(a,s.start(u,f,True))
                    with self.assertRaises(ValueError):s.submit("other",a["attempt_id"],ANS[a["id"]],INDEX[a["id"]]["reason"])
                    reason=INDEX[a["id"]]["reason"]
                    if stage=="A":
                        r=s.submit(u,a["attempt_id"],ANS[a["id"]],(reason+1)%3)
                        self.assertTrue(r["retry_same"]);self.assertFalse(r["eligible_evidence"])
                    if stage=="C1":
                        with patch("mm110_expansion_route.verify",return_value=("INCONCLUSIVE","UNSUPPORTED_OR_LIMIT")):
                            self.assertEqual("INCONCLUSIVE",s.submit(u,a["attempt_id"],ANS[a["id"]],reason)["status"])
                        self.assertEqual(a,s.active(u))
                        r=s.submit(u,a["attempt_id"],ANS[a["id"]],(reason+1)%3)
                        self.assertFalse(r["eligible_evidence"])
                        first=a["id"];a=s.start(u,f,True)
                        self.assertNotEqual(first,a["id"]);reason=INDEX[a["id"]]["reason"]
                    r=s.submit(u,a["attempt_id"],ANS[a["id"]],reason)
                    self.assertTrue(r["accepted"],r)
                    self.assertEqual(stage in ("C1","C2","T"),r["eligible_evidence"])
                    self.assertEqual(r,s.submit(u,a["attempt_id"],ANS[a["id"]],reason))
                    with self.assertRaises(ValueError):s.submit(u,a["attempt_id"],ANS[a["id"]],(reason+1)%3)
                self.assertTrue(Store(path).progress(u,f)["completed"])
                self.assertEqual(3,s.progress(u,f)["autonomous_evidence"])
            self.assertFalse(s.progress("other","P19-C1")["completed"])
            print("MM110_P195_ROUTE two persistent five-stage routes; no assisted credit; unique retry; replay and isolation",flush=True)
    def test_real_prerequisite_readiness(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Course(Path(tmp)/"db.sqlite");u="local"
            self.assertEqual(["F01","F12","F13","F16"],c.expansion_readiness(u,"P19-C1"))
            self.assertEqual(["F15","F16","P19-C1"],c.expansion_readiness(u,"P19-C2"))
            # Native HTTP integrated test establishes actual prerequisites separately.
            self.assertIsNone(c.active_module(u))
