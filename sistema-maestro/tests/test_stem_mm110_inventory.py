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
