"""M3 evidence labels distinguish mathematical approaches without adjudicating originality."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_closure_inventory import review_inputs
from mm110_f01_session import ALL_TRANSFER
from mm110_m1_activities import RESERVED
from mm110_transfer_inventory import banks, transfer_inventory


class F21ModelEvidence(unittest.TestCase):
    def projection(self, runtime, objective="mm110-f21"):
        manifest=review_inputs()[0]
        packet=transfer_inventory(manifest,runtime,set(ALL_TRANSFER),{i["id"] for i in RESERVED})
        family=next(r for r in packet["families"] if r["objective_id"]==objective)
        return packet,family

    def test_f21_separates_active_model_forms_from_candidate_count(self):
        packet,row=self.projection(list(banks()))
        self.assertEqual(4,len(row["autonomous_ids"]))
        self.assertEqual({"area":1,"travel":1,"cost":1,"plans":1},dict(row["autonomous_operations"]))
        self.assertEqual({"m3-f21-t-1","m3-f21-t-3","m3-f21-t-4","m3-f21-t-5"},set(row["autonomous_ids"]))
        self.assertNotIn("m3-f21-t-2",row["active_ids"])
        self.assertEqual(1,row["retired"])
        self.assertEqual("DIAGNOSTIC_ONLY_NO_PASS",packet["authority"])
        self.assertEqual(4,sum(row["autonomous_operations"].values()))
        self.assertIsNone(packet["accepted_curricular_units"])
        self.assertEqual("REVIEW_REQUIRED",row["review"])

    def test_unknown_model_kind_stays_unresolved(self):
        data=copy.deepcopy(list(banks()))
        m3=next(items for module,items in data if module=="M3")
        case=next(i for i in m3 if i["id"]=="m3-f21-t-1")
        case["spec"][0]="new_unreviewed_model"
        packet,row=self.projection(data)
        self.assertIn(case["id"],packet["unresolved_ids"])
        self.assertIn(case["id"],row["autonomous_ids"])
        self.assertEqual(3,sum(row["autonomous_operations"].values()))
        self.assertNotIn(case["spec"][0],row["autonomous_operations"])

    def test_quadratic_methods_are_counted_from_the_live_variants(self):
        cases=(
            ("mm110-f15",{"factor":2,"square":2}),
            ("mm110-f16",{"formula":3,"square":1}),
        )
        for objective,methods in cases:
            with self.subTest(objective=objective):
                packet,row=self.projection(list(banks()),objective)
                self.assertEqual(methods,dict(row["autonomous_operations"]))
                self.assertEqual(4,len(row["autonomous_ids"]))
                self.assertEqual("REVIEW_REQUIRED",row["review"])
                self.assertIsNone(packet["accepted_curricular_units"])

    def test_quadratic_unknown_method_is_not_credited_as_a_tag(self):
        data=copy.deepcopy(list(banks()))
        m3=next(items for module,items in data if module=="M3")
        case=next(i for i in m3 if i["id"]=="m3-f15-t-3")
        case["method"]="unknown"
        packet,row=self.projection(data,"mm110-f15")
        self.assertIn(case["id"],packet["unresolved_ids"])
        self.assertIn(case["id"],row["autonomous_ids"])
        self.assertEqual({"factor":2,"square":1},dict(row["autonomous_operations"]))
