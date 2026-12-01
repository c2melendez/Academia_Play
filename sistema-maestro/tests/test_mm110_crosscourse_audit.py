"""Cross-course audit: inventory and literal stimulus separation, not certification.

No new PASS authority. Runtime banks are the source; manifest is reconciled.
Semantic equivalence, instructional quality and institutional coverage require
separate evidence, even if these checks pass.
"""
import json,sys,unittest
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_f01_activities import ITEMS as F01
from mm110_m1_activities import ITEMS as M1, RESERVED
from mm110_m2_f08 import POOLS as M2, SUBSKILLS
from mm110_m3_f14 import POOLS as M3
from mm110_m4_f22 import POOLS as M4
from mm110_m5_assess import POOLS as M5
from mm110_m6_assess import POOLS as M6
from mm110_m7_assess import POOLS as M7
from mm110_m8_assess import POOLS as M8
from mm110_m9_assess import POOLS as M9
META={"id","stage","slot","family","subskill","prompt","choices","correct_reason","expected","feedback","explanation","reasoning_prompt","coverage_only"}
def normalize(x):
    if isinstance(x,str):return "".join(x.split()).replace("−","-")
    if isinstance(x,list):return [normalize(a) for a in x]
    if isinstance(x,dict):return {k:normalize(v) for k,v in sorted(x.items())}
    return x
def fingerprint(i):
    fields={k:v for k,v in i.items() if k not in META}
    if not fields:raise ValueError("no stimulus")
    return json.dumps(normalize(fields),sort_keys=True,ensure_ascii=False)
def banks():
    yield "M0",[{"id":i.item_id,"stage":"E" if i.mode=="exam_preparation" else "practice","stimulus":i.prompt} for i in F01]
    yield "M1",list(M1)+list(RESERVED)
    for n,pools in enumerate((M2,M3,M4,M5,M6,M7,M8,M9),2):
        yield "M"+str(n),[i for p in pools.values() for i in p]
class CrossCourseAudit(unittest.TestCase):
    def test_runtime_global_ids_and_reservation(self):
        m=json.loads((ROOT/"docs/mm110/MM110_MANIFEST.json").read_text(encoding="utf8"))
        obj={o["objective_id"] for o in m["objectives"]}
        self.assertEqual(obj,{r["objective_id"] for r in m["routes"]})
        ids=[v["item_id"] for a in m["activities"] for v in a["variants"]]
        actual=[i for _,pool in banks() for i in pool]
        self.assertEqual(len(actual),len({i["id"] for i in actual}))
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(ids),{i["id"] for i in actual})
        exam={v["item_id"] for a in m["activities"] for v in a["variants"] if v["role"]=="EXAM"}
        practice={i for a in m["activities"] for mode,items in a["mode_item_ids"].items() if mode!="exam_preparation" for i in items}
        self.assertEqual(exam,{i["id"] for i in actual if i["stage"]=="E"})
        self.assertFalse(exam&practice)
        self.assertEqual(set(ids),exam|practice)
        print("MM110_GLOBAL_INVENTORY",len(obj),len(ids),len(exam),flush=True)
    def test_literal_stimulus_separation_and_coverage_floor(self):
        # Literal fingerprints are an inexpensive negative screen, not a
        # mathematical/semantic duplicate detector. Report all groups, including
        # non-exam reuse, rather than claiming uniqueness from IDs.
        cross=defaultdict(list)
        report={}
        for module,pool in banks():
            groups=defaultdict(list)
            for i in pool:
                key=fingerprint(i)
                groups[key].append(i)
                cross[key].append((module,i["id"],i["stage"]))
            collisions=[a for a in groups.values() if len(a)>1]
            exam_leaks=[[i["id"] for i in a] for a in collisions if any(i["stage"]=="E" for i in a) and any(i["stage"]!="E" for i in a)]
            self.assertFalse(exam_leaks,(module,exam_leaks))
            skills=defaultdict(set)
            for i in pool:
                skill=SUBSKILLS.get(i["id"]) if module=="M2" else i.get("subskill")
                if skill and i["stage"] in ("C1","C2"):
                    skills[(i["id"].split("-")[1],skill)].add(fingerprint(i))
            under=[k for k,v in skills.items() if len(v)<2]
            if module in ("M5","M6","M7","M8","M9"):self.assertFalse(under,(module,under))
            report[module]={"items":len(pool),"literal_collision_groups":len(collisions),"registered_skills":len(skills),"under_two_literal_variants":under}
        across=[a for a in cross.values() if len({i[0] for i in a})>1]
        print("MM110_LITERAL_AUDIT",json.dumps({"modules":report,"cross_module_collision_groups":across},ensure_ascii=False),flush=True)
