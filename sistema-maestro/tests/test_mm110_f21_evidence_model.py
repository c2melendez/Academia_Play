"""F21 evidence labels distinguish model forms without adjudicating originality."""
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
    def projection(self, runtime):
        manifest=review_inputs()[0]
        packet=transfer_inventory(manifest,runtime,set(ALL_TRANSFER),{i["id"] for i in RESERVED})
        family=next(r for r in packet["families"] if r["objective_id"]=="mm110-f21")
        return packet,family

    def test_f21_separates_active_model_forms_from_candidate_count(self):
        packet,row=self.projection(list(banks()))
        self.assertEqual(4,len(row["autonomous_ids"]))
        self.assertEqual({"area","travel","cost"},set(row["autonomous_operations"])-{"plans"})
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
