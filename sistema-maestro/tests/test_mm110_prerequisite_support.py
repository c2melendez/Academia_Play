"""Trace the P1 advisory links to actual registered skills, never to invented grades."""
import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Course
from mm110_prerequisite_support import TARGETS,recovery_plan
class PrerequisiteSupport(unittest.TestCase):
    def test_registered_links_and_scope(self):
        manifest=json.loads((ROOT/"docs/mm110/MM110_MANIFEST.json").read_text(encoding="utf8"))
        self.assertEqual({t["design_objective"] for t in TARGETS},
                         {o for m in manifest["modules"] for o in m["objective_ids"]})
        trace=json.loads((ROOT/"docs/mm110/MM110_DESIGN_TRACE.json").read_text(encoding="utf8"))
        rows={f["objective_id"]:f for f in trace["families"]}
        for t in TARGETS:
            self.assertEqual(rows[t["design_objective"]]["module_id"],t["module_id"])
            self.assertIn(t["design_anchor"],rows[t["design_objective"]]["design_requirements"])
        with tempfile.TemporaryDirectory() as tmp:
            course=Course(Path(tmp)/"test.sqlite")
            status=course.status("learner")
            targets=status["prerequisite_support"]["targets"]
            self.assertEqual(67,len(targets))
            self.assertEqual(255,sum(len(t["supports"]) for t in targets))
            for t in targets:
                for e in t["supports"]:
                    self.assertEqual("NOT_OBSERVED",e["state"],e)
                    if e["skill"] is None:
                        self.assertEqual("DIRECT_PROBE",e["action"])
                        self.assertEqual("/diagnostico#"+t["target"],e["href"])
                        self.assertTrue(e["components"])
            self.assertEqual(67,sum(bool(e.get("probe_group")) for t in targets for e in t["supports"]))
            self.assertEqual("ADVISORY_ONLY",status["prerequisite_support"]["authority"])
    def test_pure_projection_state_priority_and_directed_links(self):
        def view(required,observed=(),review=(),exhausted=(),status="EVIDENCE_COLLECTED"):
            return {"status":status,"subskill_coverage":{"required":required,"observed":observed,
                         "review_after_attempt":review,"exhausted":exhausted}}
        v={"F03":view(["Suma con fracciones","Resta con signos"],review=["Suma con fracciones"],exhausted=["Resta con signos"]),
           "F01":view(["foundation-fraction"],observed=["foundation-fraction"]),
           "F09":view(["Producto y exclusiones"],status="COMPLETE")}
        t=next(t for t in recovery_plan(v,{})["targets"] if t["target"]=="F10")
        e={e["skill"]:e for e in t["supports"]}
        self.assertEqual("OBSERVED",e["foundation-fraction"]["state"])
        self.assertIsNone(e["foundation-fraction"]["href"])
        self.assertEqual("REVIEW_AFTER_ATTEMPT",e["Suma con fracciones"]["state"])
        self.assertEqual("TARGETED_COVERAGE",e["Suma con fracciones"]["action"])
        self.assertEqual("/m1#F03/Suma%20con%20fracciones",e["Suma con fracciones"]["href"])
        self.assertEqual("EXHAUSTED",e["Resta con signos"]["state"])
        self.assertEqual("REVIEW_ONLY",e["Resta con signos"]["action"])
        self.assertEqual("/m2-f09#Producto%20y%20exclusiones",e["Producto y exclusiones"]["href"])
        later={"F54":{"status":"COMPLETE","coverage":{"required":["afin"],"observed":[],"missing":["afin"],"exhausted":[],"review_after_attempt":["afin"]}}}
        t=next(t for t in recovery_plan(later,{})["targets"] if t["target"]=="F63")
        edge=next(e for e in t["supports"] if e["source"]=="F54")
        self.assertEqual("TARGETED_COVERAGE",edge["action"])
        self.assertEqual("/m8-f54#afin",edge["href"])
