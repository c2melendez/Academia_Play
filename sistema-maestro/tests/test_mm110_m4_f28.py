"""F28 original bank, independent outcome fixtures and local persistence."""
import sys,tempfile,unittest,json
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m4_f22 import Store,POOLS,ALL_INDEX,assess
from mm110_polynomial_worker import verify_isolated

# Independently solved feasible sets; never read from bank expected values.
FIXTURES={
"t-4":"vacio",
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
    def test_f28_transfer_does_not_disclose_feasible_interval(self):
        other=ALL_INDEX["m4-f28-t-3"]
        self.assertEqual(0,other["correct_reason"])
        self.assertNotIn("4x≥27"," ".join(other["choices"]))
        self.assertNotIn("3x<29"," ".join(other["choices"]))
        self.assertTrue(assess(other["id"],"7:9",0,other["model"])["accepted"])
        item=ALL_INDEX["m4-f28-t-4"]
        self.assertEqual(0,item["correct_reason"])
        for leaked in ("36/5","39/5","ningún entero pertenece","por qué un intervalo real no vacío puede no contener enteros"):
            self.assertNotIn(leaked,item["prompt"]+" "+" ".join(item["choices"]))
        self.assertIn("7,2<x<7,8",item["feedback"])
        self.assertTrue(assess(item["id"],"vacio",0,item["model"])["accepted"])
        self.assertFalse(assess(item["id"],"7:7",0,item["model"])["accepted"])
    def test_p153_distinct_reasoning_and_recovery(self):
        original="{\"constraints\":[\"5x>36\",\"5x<39\"],\"connective\":\"AND\",\"domain\":\"[0,16]\",\"kind\":\"integer\",\"unit\":\"lotes\"}"
        proof="{\"constraints\":[\"5x>36\",\"5x<39\"],\"connective\":\"AND\",\"domain\":\"[0,16]\",\"kind\":\"integer\",\"unit\":\"lotes\"}"
        solution="vacio"
        for p,z,want in ((proof,solution,"VERIFIED"),("{\"constraints\":[\"5x>36\",\"5x<39\"],\"connective\":\"AND\",\"domain\":\"[0,16]\",\"kind\":\"real\",\"unit\":\"lotes\"}",solution,"REJECTED"),(proof,"7:7","REJECTED")):
            self.assertEqual(want,verify_isolated("context_inequality",original,p,z).status)
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"diverse.sqlite"
            s=Store(db,"F28")
            for _ in range(4):
                self.assertTrue(respond(s,s.start("u"))["accepted"])
            for ident,wrong in zip(["m4-f28-t-3","m4-f28-t-1","m4-f28-t-2"],["7:10","0:10","[5/2,13/2]"]):
                a=s.start("u");self.assertEqual(ident,a["id"])
                i=ALL_INDEX[ident];p=i["expected"][0]
                k=a["choices"].index(i["choices"][i["correct_reason"]])
                bad=s.submit("u",a["attempt_id"],wrong,k,p)
                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                self.assertEqual("IN_PROGRESS",s.progress("u")["status"])
            s=Store(db,"F28");a=s.start("u");self.assertEqual("m4-f28-t-4",a["id"])
            self.assertEqual(a,s.start("u"))
            self.assertFalse({"expected","model","correct_reason","feedback"}&set(a))
            k=a["choices"].index(ALL_INDEX[a["id"]]["choices"][0])
            result=s.submit("u",a["attempt_id"],solution,k,proof)
            self.assertTrue(result["accepted"]);self.assertTrue(result["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_P153_DIVERSE_RECOVERY "+"F28",flush=True)
    def test_bank(self):
        self.assertEqual({"m4-f28-"+k for k in FIXTURES},{i["id"] for i in POOLS["F28"]})
        self.assertEqual(set(Counter(i["subskill"] for i in POOLS["F28"] if i["subskill"] and not i.get("retired_from_new_attempts")).values()),{2,4})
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
