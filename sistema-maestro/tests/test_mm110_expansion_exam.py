"""Independent exam witnesses; exact kernel, no pre-finish feedback."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_expansion_exam import BANK,INDEX,Store
from mm110_expansion_route import BANK as ROUTE,parse,FAMILIES
from mm110_expansion_foundations import CASES
from mm110_expansion_oracle import verify
ANS=json.loads("{\"P19-C1-E-1\":[\"13/10-11i/10\"],\"P19-C2-E-1\":[\"1,1/3,-6,1;1,-1/3,-6,1\"],\"P19-C3-E-1\":[\"-3,0,0,1;-1,3,-1,1;-1,-3,-1,1\"],\"P19-S1-E-1\":[\"5,4\"],\"P19-S2-E-1\":[\"4,0,0;-1,1,0;-1,0,1\"],\"P19-S3-E-1\":[\"-3/2,3/2;2,5\"],\"P19-S4-E-1\":[\"1,0,2,>=;-1,1,-1,>=;-2,1,3,<\",\"no acotado\"]}")
class ExpansionExamTests(unittest.TestCase):
    def test_independent_exact_originals(self):
        self.assertEqual(set(ANS),set(INDEX))
        self.assertEqual(tuple(i["family"] for i in BANK),FAMILIES)
        self.assertFalse(set(INDEX)&{i["id"] for i in ROUTE})
        self.assertFalse({i["prompt"] for i in BANK}&{i["prompt"] for i in (*ROUTE,*CASES)})
        route_checks={json.dumps([op,s],sort_keys=True) for i in ROUTE for op,s in i["checks"]}
        self.assertFalse(route_checks&{json.dumps([op,s],sort_keys=True) for i in BANK for op,s in i["checks"]})
        for i in BANK:
            self.assertEqual(len(ANS[i["id"]]),len(i["checks"]))
            for (op,s),field,value in zip(i["checks"],i["fields"],ANS[i["id"]]):
                self.assertEqual(("VERIFIED","EXACT_EQUIVALENCE"),verify(op,s,parse(value,field["format"])),i["id"])
    def test_delayed_review_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"db.sqlite";s=Store(p)
            self.assertFalse(s.status("u",False)["available"])
            with self.assertRaises(ValueError):s.start("u",False)
            e=s.start("u",True);key=e["exam_id"]
            self.assertEqual(e,Store(p).active("u"))
            with self.assertRaises(ValueError):s.finish("u",key)
            for n,i in enumerate(BANK):
                a=e["current"];self.assertEqual(i["id"],a["id"])
                self.assertFalse({"checks","reason","feedback","accepted"}&set(a))
                values=ANS[i["id"]];reason=i["reason"]
                with self.assertRaises(ValueError):s.submit("other",key,i["id"],values,reason)
                if n==0:
                    with patch("mm110_expansion_exam.verify",return_value=("INCONCLUSIVE","WORKER_FAILURE")):
                        self.assertEqual("INCONCLUSIVE",s.submit("u",key,i["id"],values,reason)["status"])
                    self.assertEqual(e,s.active("u"))
                    self.assertEqual("FORMAT",s.submit("u",key,i["id"],["bad"],reason)["status"])
                    self.assertEqual(e,s.active("u"))
                if n==3:reason=(reason+1)%3
                result=s.submit("u",key,i["id"],values,reason)
                self.assertEqual({"status","exam"},set(result));self.assertEqual("RECORDED",result["status"])
                self.assertEqual(result,s.submit("u",key,i["id"],values,reason))
                with self.assertRaises(ValueError):s.submit("u",key,i["id"],values,(reason+1)%3)
                e=result["exam"]
                self.assertIsNone(s.status("u",True)["review"])
            self.assertTrue(e["ready_to_finish"]);self.assertIsNone(e["current"])
            review=s.finish("u",key);self.assertEqual((6,7),(review["score"],review["maximum"]))
            self.assertTrue(all(not r["eligible_evidence"] for r in review["reviews"]))
            self.assertEqual(review,Store(p).finish("u",key));self.assertIsNone(s.active("u"))
            self.assertIsNone(s.status("other",False)["review"])
            with self.assertRaises(ValueError):s.start("u",True)
            print("MM110_P197_EXAM independent seven items; no pre-finish feedback; no mastery; replay and isolation",flush=True)
