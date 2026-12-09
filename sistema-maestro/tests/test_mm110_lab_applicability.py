"""P10.6: enforce complete candidate lab applicability, not gate acceptance."""
import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/"docs/mm110"
def read(name):
    return json.loads((D/name).read_text(encoding="utf8"))

class LabApplicabilityTests(unittest.TestCase):
    def test_family_and_scenario_bijection(self):
        r=read("MM110_LAB_APPLICABILITY.json")
        m=read("MM110_MANIFEST.json")
        d=read("MM110_DESIGN_TRACE.json")
        g=read("MM110_GUIDED_BRIDGES.json")
        self.assertEqual("APPLICABILITY_CANDIDATE_NO_GATE_PROMOTION",r["authority"])
        objectives={x["objective_id"] for x in m["objectives"]}
        trace={x["objective_id"]:x for x in d["families"]}
        base={x["family"]:x for x in g["groups"]}
        activity={a["objective_ids"][0]:a for a in m["activities"]}
        rows=r["families"]
        self.assertEqual(67,len(rows))
        self.assertEqual(objectives,{x["objective_id"] for x in rows})
        self.assertEqual(set(base),{x["family"] for x in rows})
        used=[]
        for x in rows:
            with self.subTest(family=x["family"]):
                b=base[x["family"]];o=x["objective_id"]
                self.assertEqual(b["objective"],o)
                self.assertEqual(trace[o]["module_id"],x["module_id"])
                self.assertEqual(b["anchor"],x["design_anchor"])
                self.assertEqual(b["route"],x["route"])
                self.assertEqual(b["organizer"],x["organizer"])
                self.assertEqual([b["family"]]+[s["family"] for s in g["supplements"] if s["parent_family"]==b["family"]],x["scenario_ids"])
                self.assertEqual(activity[o]["oracle_id"],x["course_oracle_id"])
                self.assertEqual(activity[o]["accessibility_fallback"],x["alternative"])
                self.assertEqual("mm110_guided_bridges.exact/check",x["formative_oracle"])
                self.assertEqual("REVIEW_REQUIRED",x["status"])
                self.assertEqual("REUSE_INTEGRATED",x["decision"])
                self.assertIs(x["certification_transfer"],False)
                self.assertTrue(x["rationale"])
                used.extend(x["scenario_ids"])
        self.assertEqual(161,len(used))
        self.assertEqual(len(used),len(set(used)))
        self.assertEqual({x["family"] for x in g["groups"]+g["supplements"]},set(used))
        for key in ("engine","view","scenarios","decision_adr"):
            self.assertTrue((ROOT.parent/r[key]).is_file())
        print("MM110_LAB_APPLICABILITY",json.dumps({"families":len(rows),"scenarios":len(used),"authority":r["authority"]}),flush=True)
