import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from mm110_inventory import INVENTORY,validate,summarize
class MM110ReuseInventoryTests(unittest.TestCase):
    def setUp(self): self.data=json.loads(INVENTORY.read_text(encoding="utf-8"))
    def test_all_seven_families(self): self.assertEqual(validate(self.data),[f"F{i:02d}" for i in range(1,8)])
    def test_missing_family(self):
        self.data["entries"].pop()
        with self.assertRaises(ValueError): validate(self.data)
    def test_unpinned_source(self):
        self.data["sources"][0]["commit"]="main"
        with self.assertRaises(ValueError): validate(self.data)
    def test_unknown_source(self):
        self.data["entries"][0]["source_ids"].append("missing")
        with self.assertRaises(ValueError): validate(self.data)
    def test_duplicate_pinned_location_under_an_alias(self):
        clone=dict(self.data["sources"][0])
        clone["id"]="design-alias"
        self.data["sources"].append(clone)
        with self.assertRaises(ValueError): validate(self.data)
    def test_external_pass_transfer(self):
        self.data["entries"][0]["certification_transfer"]=True
        with self.assertRaises(ValueError): validate(self.data)
    def test_noncanonical_paths_cannot_alias_a_pinned_source(self):
        source = self.data["sources"][0]
        for prefix in ("./", "dir/../", "/", "dir//", "dir/./"):
            with self.subTest(prefix=prefix):
                alias = dict(source, id="alias", path=prefix + source["path"])
                inventory = dict(self.data, sources=self.data["sources"] + [alias])
                with self.assertRaisesRegex(ValueError, "invalid source path"):
                    validate(inventory)
    def test_external_reuse_without_review(self):
        self.data["entries"][0]["decision"]="REUSE_LOCAL"
        with self.assertRaises(ValueError): validate(self.data)
    def test_license_review_and_provenance_are_complete_without_redistribution(self):
        result=summarize(self.data)
        self.assertFalse(result["certification_transfer"])
        self.assertFalse(result["redistribution_authorized"])
        self.assertEqual(set(result["license_statuses"]),
                         {"c2melendez/Academia_Play","c2melendez/desafio-gramatical",
                          "c2melendez/precision-lab-lite","c2melendez/precision-lab-plus"})
        self.assertTrue(all(v=="UNDECLARED_RESTRICTED" for v in result["license_statuses"].values()))
        self.assertEqual(result["interface_versions"],
                         {f"mm110-f{i:02d}-reuse":"1.0.0" for i in range(1,8)})
    def test_missing_license_review_repository(self):
        self.data["license_review"]["repositories"].pop("c2melendez/precision-lab-plus")
        with self.assertRaisesRegex(ValueError,"incomplete license review coverage"): validate(self.data)
    def test_redistribution_authorized_without_declared_license(self):
        self.data["license_review"]["repositories"]["c2melendez/precision-lab-lite"]["redistribution_authorized"]=True
        with self.assertRaisesRegex(ValueError,"redistribution unauthorized"): validate(self.data)
    def test_invalid_license_status(self):
        self.data["license_review"]["repositories"]["c2melendez/precision-lab-lite"]["status"]="ASSUMED_OPEN"
        with self.assertRaisesRegex(ValueError,"invalid license status"): validate(self.data)
    def test_missing_precision_lab_provenance(self):
        self.data.pop("precision_lab_provenance")
        with self.assertRaisesRegex(ValueError,"invalid Precision Lab provenance authority"): validate(self.data)
    def test_precision_lab_provenance_commit_mismatch(self):
        self.data["precision_lab_provenance"]["repositories"]["c2melendez/precision-lab-lite"]["commit"]="b"*40
        with self.assertRaisesRegex(ValueError,"Precision Lab provenance commit mismatch"): validate(self.data)
    def test_precision_lab_provenance_cannot_transfer_certification(self):
        self.data["precision_lab_provenance"]["certification_transfer"]=True
        with self.assertRaisesRegex(ValueError,"invalid Precision Lab provenance authority"): validate(self.data)
    def test_missing_interface_version(self):
        self.data["entries"][0].pop("interface")
        with self.assertRaisesRegex(ValueError,"missing interface version"): validate(self.data)
    def test_invalid_interface_version(self):
        self.data["entries"][0]["interface"]["version"]="1.0"
        with self.assertRaisesRegex(ValueError,"invalid interface version"): validate(self.data)
    def test_interface_consumer_mismatch(self):
        self.data["entries"][0]["interface"]["consumer"]="M1/F01"
        with self.assertRaisesRegex(ValueError,"interface consumer mismatch"): validate(self.data)
    def test_interface_id_cannot_be_reused_across_entries(self):
        self.data["entries"][1]["interface"]["id"]="mm110-f01-reuse"
        with self.assertRaisesRegex(ValueError,"invalid or duplicate interface id"): validate(self.data)

    def test_schema_v1_remains_readable_as_legacy(self):
        legacy=json.loads(json.dumps(self.data))
        legacy["schema_version"]=1
        legacy["status"]="STATIC_INVENTORY_REVIEW"
        for key in ("consumer_head_sha","capabilities","registry_test_ids","capability_evidence_status","constraints"):
            legacy.pop(key,None)
        result=summarize(legacy)
        self.assertEqual(result["capability_count"],0)
        self.assertEqual(result["capability_graph"]["status"],"LEGACY_SCHEMA_V1")
        self.assertFalse(result["pass"])

    def test_v2_capability_graph_is_complete_and_pinned(self):
        result=summarize(self.data)
        graph=result["capability_graph"]
        self.assertTrue(graph["complete"])
        self.assertGreater(graph["node_count"],0)
        self.assertGreater(graph["edge_count"],0)
        self.assertRegex(graph["sha256"],r"^[0-9a-f]{64}$")
        self.assertEqual(result["consumer_head_sha"],self.data["consumer_head_sha"])

    def test_required_library_categories_are_explicit(self):
        kinds={cap["kind"] for cap in self.data["capabilities"]}
        self.assertTrue({"renderer","editor","contextual_keyboard","lab","feedback","runtime","engine"} <= kinds)

    def test_capability_source_must_match_consumer_head(self):
        source=next(x for x in self.data["sources"] if x["id"]=="uni-math-input-js")
        source["commit"]="a"*40
        with self.assertRaisesRegex(ValueError,"capability source is not pinned to consumer head"):
            validate(self.data)

    def test_capability_source_cannot_be_missing(self):
        self.data["sources"]=[x for x in self.data["sources"] if x["id"]!="uni-area-grid-js"]
        with self.assertRaisesRegex(ValueError,"capability references unknown or unlinked source"):
            validate(self.data)

    def test_capability_dependency_cycle_is_rejected(self):
        area=next(x for x in self.data["capabilities"] if x["id"]=="area-grid-renderer")
        graph=next(x for x in self.data["capabilities"] if x["id"]=="learner-graph-renderers")
        area["depends_on"]=["learner-graph-renderers"]
        graph["depends_on"]=["area-grid-renderer"]
        with self.assertRaisesRegex(ValueError,"capability dependency cycle"):
            validate(self.data)

    def test_capability_interface_is_versioned(self):
        self.data["capabilities"][0]["interface"]["version"]="1.0"
        with self.assertRaisesRegex(ValueError,"invalid or duplicate capability interface"):
            validate(self.data)

    def test_engine_remains_unregistered(self):
        engine=next(x for x in self.data["capabilities"] if x["kind"]=="engine")
        engine["status"]="OBSERVED_IN_PILOT"
        with self.assertRaisesRegex(ValueError,"unregistered engine must remain explicitly unregistered"):
            validate(self.data)

    def test_pilot_labs_cannot_be_promoted_to_product_acceptance(self):
        lab=next(x for x in self.data["capabilities"] if x["kind"]=="lab")
        lab["contract"]["academic_acceptance"]=True
        with self.assertRaisesRegex(ValueError,"pilot labs cannot be promoted"):
            validate(self.data)

    def test_feedback_is_not_exam_help(self):
        feedback=next(x for x in self.data["capabilities"] if x["kind"]=="feedback")
        feedback["contract"]["exam_help"]=True
        with self.assertRaisesRegex(ValueError,"feedback must remain unavailable"):
            validate(self.data)

    def test_external_precision_lab_reference_is_not_redistributable(self):
        source=next(x for x in self.data["sources"] if x["id"]=="pl-plus-natural-math-field")
        source["usage"]="REUSE_LOCAL"
        with self.assertRaisesRegex(ValueError,"reference-only"):
            validate(self.data)

    def test_precision_lab_reference_commits_are_both_pinned(self):
        plus=self.data["precision_lab_provenance"]["repositories"]["c2melendez/precision-lab-plus"]["allowed_commits"]
        lite=self.data["precision_lab_provenance"]["repositories"]["c2melendez/precision-lab-lite"]["allowed_commits"]
        self.assertIn("32bf9554f27e2ec2b31275289351a4f8735ac990",plus)
        self.assertIn("17aac53d01fd9e30888f825192488defa3fc1544",lite)
        self.assertFalse(self.data["license_review"]["repositories"]["c2melendez/precision-lab-plus"]["redistribution_authorized"])

    def test_capability_status_cannot_grant_pass(self):
        self.data["capabilities"][0]["status"]="PASS"
        with self.assertRaisesRegex(ValueError,"cannot grant acceptance"):
            validate(self.data)

    def test_registry_test_references_are_required(self):
        self.data["registry_test_ids"]=["missing"]
        with self.assertRaisesRegex(ValueError,"invalid registry test references"):
            validate(self.data)

    def test_summary_never_grants_product_acceptance_or_reuse(self):
        result=summarize(self.data)
        self.assertFalse(result["pass"])
        self.assertFalse(result["product_acceptance"])
        self.assertFalse(result["reuse_authorized"])
        self.assertFalse(result["redistribution_authorized"])
