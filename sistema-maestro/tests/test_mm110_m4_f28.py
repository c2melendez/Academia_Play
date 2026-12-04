"""F28 original bank, independent outcome fixtures and local persistence."""
import sys,tempfile,unittest,json
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m4_f22 import Store,POOLS,ALL_INDEX,assess

# Independently solved feasible sets; never read from bank expected values.
FIXTURES={
  "a": "0:8",
  "b": "0:4",
  "c1-1": "0:9",
  "c1-2": "0:6",
  "c1-5": "0:13",
  "c1-3": "4:9",
  "c1-4": "6:9",
  "c2-1": "[0,5]",
  "c2-2": "(7/2,10]",
  "c2-3": "[47/4,49/4]",
  "c2-4": "(25/3,29/3)",
  "t-3":"7:9",
  "t-1": "0:2;7:10",
  "t-2": "[5/2,13/2)",
  "e-1": "0:8",
  "e-4": "0:10",
  "e-2": "[24/5,26/5]",
  "e-3": "5:6"
}
def answer(a):
    i=ALL_INDEX[a["id"]]
    return i["model"],FIXTURES[a["id"].removeprefix("m4-f28-")],a["choices"].index(i["choices"][i["correct_reason"]])
def respond(s,a):
    p,q,k=answer(a)
    return s.submit("u",a["attempt_id"],q,k,p)
class ContextBank(unittest.TestCase):
    def test_bank(self):
        self.assertEqual({"m4-f28-"+k for k in FIXTURES},{i["id"] for i in POOLS["F28"]})
        self.assertEqual(set(Counter(i["subskill"] for i in POOLS["F28"] if i["subskill"] and not i.get("retired_from_new_attempts")).values()),{2,3})
        for i in POOLS["F28"]:
            q=FIXTURES[i["id"].removeprefix("m4-f28-")]
            with self.subTest(id=i["id"]):
                result=assess(i["id"],q,0,i["model"])
                self.assertEqual(result.get("status"),"ASSESSED",result)
                self.assertTrue(result["accepted"],result)
                self.assertFalse(assess(i["id"],q,1,i["model"])["accepted"])
                wrong=json.loads(i["model"]);wrong["unit"]="incorrecta"
                self.assertFalse(assess(i["id"],q,0,json.dumps(wrong))["accepted"])
                self.assertFalse(assess(i["id"],"999:999" if wrong["kind"]=="integer" else "[999,999]",0,i["model"])["accepted"])
    def test_local_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"local.sqlite";s=Store(p,"F28")
            for _ in range(5):
                a=s.start("u")
                for key in ("model","expected","correct_reason"):self.assertNotIn(key,a)
                s=Store(p,"F28");self.assertEqual(a,s.start("u"))
                self.assertTrue(respond(s,a)["accepted"])
            self.assertEqual(s.progress("u")["mastery"],"MASTERED")
            self.assertEqual(Store(p,"F27").progress("u")["completed"],0)
            while s.progress("u")["coverage"]["available"]:
                r=respond(s,s.start("u","coverage"))
                self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("u")["coverage"]["missing"],[])
            a=s.start("u","exam")
            self.assertEqual(respond(s,a),{"status":"RECORDED"})
            self.assertTrue(Store(p,"F28").finish_exam("u",a["attempt_id"])["accepted"])
