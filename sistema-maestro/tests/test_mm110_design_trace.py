"""Design-to-runtime traceability checks; deliberately no academic PASS."""
import hashlib,json,sys,unittest,unicodedata
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parent
sys.path.insert(0,str(ROOT/"scripts"))
from test_mm110_crosscourse_audit import banks
from mm110_f01_session import FOUNDATION_POOLS
from mm110_f01_activities import INDEX as F01_INDEX
from mm110_direct_probes import DIAGNOSTIC_ORACLE_ID

def load(path):
    return json.loads((REPO/path).read_text(encoding="utf-8"))

def canonical(text):
    return (unicodedata.normalize("NFC",text).replace("\r\n","\n").replace("\r","\n").rstrip("\n")+"\n").encode("utf-8")

MATRIX=load("sistema-maestro/docs/mm110/MM110_DESIGN_TRACE.json")
MANIFEST=load("sistema-maestro/docs/mm110/MM110_MANIFEST.json")
class DesignTrace(unittest.TestCase):
    def test_approved_document_identity_and_exact_clause_anchors(self):
        mods={x["module_id"]:x for x in MATRIX["modules"]}
        self.assertEqual(set(mods),{x["module_id"] for x in MANIFEST["modules"]})
        for mod,row in mods.items():
            with self.subTest(module=mod):
                receipt=load(row["approval_receipt"])
                self.assertEqual("DESIGN_APPROVED",receipt["status"])
                self.assertEqual("HUMAN_APPROVED",receipt["approval_status"])
                self.assertEqual(row["design_path"],receipt["design_path"])
                self.assertEqual(row["approved_sha256"],receipt["design_revision_id"])
                self.assertEqual(row["approved_sha256"],receipt["approval"]["approved_revision_id"])
                self.assertEqual("APROBAR_DISEÑO "+row["approved_sha256"],receipt["approval"]["command"])
                text=(REPO/row["design_path"]).read_text(encoding="utf-8")
                self.assertEqual(row["approved_sha256"],hashlib.sha256(canonical(text)).hexdigest())
                lines=text.splitlines()
                for f in (x for x in MATRIX["families"] if x["module_id"]==mod):
                    self.assertTrue(f["design_requirements"])
                    self.assertTrue(f["mathematical_contract"])
                    for anchor in f["design_requirements"]+f["mathematical_contract"]:
                        self.assertEqual(anchor["text"],lines[anchor["line"]-1])
    def test_family_bijection_runtime_roles_and_evidence_pointers(self):
        modules={x["module_id"]:x for x in MANIFEST["modules"]}
        rows=MATRIX["families"]
        self.assertEqual(len(rows),len({x["objective_id"] for x in rows}))
        self.assertEqual({x["objective_id"] for x in rows},{x["objective_id"] for x in MANIFEST["objectives"]})
        activity={x["activity_id"]:x for x in MANIFEST["activities"]}
        route={x["route_id"]:x for x in MANIFEST["routes"]}
        oracles={x["oracle_id"] for x in MANIFEST["oracles"]}
        sources={x["source_id"] for x in MANIFEST["sources"]}
        source_refs=[ref for family in rows for ref in family["source_refs"]]
        self.assertEqual(139,len(source_refs))
        self.assertTrue(all(family["source_refs"] for family in rows))
        self.assertTrue(all(ref["source_id"] in sources and ref["pages"] for ref in source_refs))
        self.assertEqual(67,len(route))
        self.assertEqual({DIAGNOSTIC_ORACLE_ID},{r["diagnostic_oracle_id"] for r in route.values()})
        runtime={mod:{i["id"] for i in pool} for mod,pool in banks()}
        for f in rows:
            with self.subTest(family=f["objective_id"]):
                mod=modules[f["module_id"]]
                self.assertIn(f["objective_id"],mod["objective_ids"])
                a=activity[f["activity_id"]];r=route[f["route_id"]]
                self.assertIn(f["objective_id"],a["objective_ids"])
                self.assertEqual(f["objective_id"],r["objective_id"])
                self.assertEqual(f["oracle_id"],a["oracle_id"]);self.assertIn(f["oracle_id"],oracles)
                self.assertEqual(f["source_refs"],a["source_refs"])
                self.assertEqual(f["implementation_locator"]["module_test_ids"],mod["acceptance_test_ids"])
                ids={v["item_id"] for v in a["variants"]}
                self.assertTrue(ids);self.assertTrue(ids<=runtime[f["module_id"]])
                self.assertEqual({"PRACTICE","TRANSFER","EXAM"},{v["role"] for v in a["variants"]})
                self.assertTrue(all(v in ("CHECK_BY_CI","REVIEW_REQUIRED") for v in f["assessment"].values()))
        print("MM110_DESIGN_TRACE",json.dumps({
            "approved_documents_checked":len(modules),"families_structurally_linked":len(rows),
            "diagnostic_routes_registered":sum(bool(r["diagnostic_oracle_id"]) for r in route.values()),
            "lab_records":len(MANIFEST["labs"]),
            "family_academic_acceptance":"UNKNOWN",
            "scope":"structural trace only; semantic and pedagogical review independent"
        }),flush=True)
    def test_four_foundations_have_fresh_recovery_not_exam(self):
        self.assertEqual(4,len(FOUNDATION_POOLS))
        for slot,pool in FOUNDATION_POOLS.items():
            self.assertEqual(2,len(set(pool)))
            self.assertEqual({F01_INDEX[slot].family},{F01_INDEX[i].family for i in pool})
            self.assertEqual({"learning_path"},{F01_INDEX[i].mode for i in pool})
            self.assertEqual(2,len({F01_INDEX[i].prompt for i in pool}))
