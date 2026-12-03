"""Native contract coverage of closure joins; no gate promotion."""
import json,sys,unittest,subprocess
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_closure_inventory import closure_inventory,inputs

class ClosureInventoryTests(unittest.TestCase):
    def test_current_closure_inventory(self):
        r=closure_inventory(*inputs())
        self.assertEqual(67,r["registered_families"])
        self.assertEqual(67,r["depth_records_present"])
        self.assertEqual([],r["depth_missing"])
        self.assertEqual(147,sum(len(f["lab_scenario_ids"]) for f in r["families"]))
        self.assertEqual(67,r["lab_review_required"])
        self.assertEqual(3,len(r["scope_questions_open"]))
        self.assertTrue(all(f["gate_authority"]=="NONE" and f["acceptance"]=="UNKNOWN" for f in r["families"]))
        self.assertIsNone(r["approved_competency_denominator"])
        self.assertIsNone(r["accepted_curricular_units"])
        self.assertIsNone(r["portfolio_denominator"])
        r["checkout"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        print("STEM_UNI_CLOSURE "+json.dumps({k:v for k,v in r.items() if k!="families"},ensure_ascii=False),flush=True)

    def test_missing_depth_not_false_acceptance(self):
        docs=inputs()
        docs[4][6]["families"]=[f for f in docs[4][6]["families"] if f["family"]!="F46"]
        r=closure_inventory(*docs)
        self.assertEqual(["F46"],r["depth_missing"])
        self.assertEqual(66,r["depth_records_present"])
        self.assertIsNone(r["accepted_curricular_units"])

    def test_invalid_scope_and_authority_fail_closed(self):
        for mutate in (
            lambda d:d[4][0]["families"].append(deepcopy(d[4][0]["families"][0])),
            lambda d:d[4][0]["families"][0].update(status="PASS"),
            lambda d:d[4][0].update(module_batch=["M9"]),
            lambda d:d[2].update(official_denominator=67),
            lambda d:d[3]["families"][0].update(certification_transfer=True),
            lambda d:d[1]["families"][0]["assessment"].update(academic="PASS"),
            lambda d:d[2]["scope_questions"][0].update(status="PASS"),
        ):
            docs=inputs();mutate(docs)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                closure_inventory(*docs)
