import copy
import hashlib
from unittest.mock import patch
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from pilot import PILOT, reference, validate, canonical_fingerprint, verify_source_lineage

class StemPilotTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(PILOT.read_text(encoding="utf-8"))
    def test_frozen_cases(self):
        for case in self.data["cases"]:
            with self.subTest(id=case["id"]):
                self.assertEqual(str(reference(case["stimulus"])),case["expected"])
        self.assertEqual(len(validate(self.data)),3)
    def test_mutants_rejected(self):
        for field,value in [("expected","99"),("expression","sqrt(0)"),("stimulus","Calcula √(2/3) + 7/17 − 12/17.")]:
            with self.subTest(field=field):
                mutant=copy.deepcopy(self.data)
                mutant["cases"][0][field]=value
                with self.assertRaises(ValueError):
                    validate(mutant)
        mutant=copy.deepcopy(self.data)
        mutant["cases"].append(mutant["cases"][0])
        with self.assertRaises(ValueError):
            validate(mutant)
    def test_zero_denominator_rejected(self):
        with self.assertRaises(ValueError):
            reference("Calcula √(9/0) + 7/17 − 12/17.")
    def test_fingerprint_changes_per_dependency(self):
        inputs=dict(repository="p",scope="s",criterion_revision="1",oracle_revision="1",source_hash="a"*64,dependency_hash="b"*64,environment="python")
        original=canonical_fingerprint(inputs)
        self.assertEqual(original,canonical_fingerprint(dict(reversed(list(inputs.items())))))
        for field in inputs:
            changed=dict(inputs)
            changed[field]="c"*64 if field.endswith("_hash") else "changed"
            self.assertNotEqual(original,canonical_fingerprint(changed))
        del inputs["environment"]
        with self.assertRaises(ValueError):
            canonical_fingerprint(inputs)

    def test_source_lineage_requires_exact_bytes_and_source_identity(self):
        records=[dict(id=c["id"],content_hash=c["content_hash"],stimulus=c["stimulus"],
                      respuesta_esperada=c["expected"],oracle_status="VERIFIED",semantic_status="PASS_SEMANTIC",
                      oraculo_independiente={"status":"VERIFIED","result":c["expected"]}) for c in self.data["cases"]]
        ledger=dict(scope="MAT-ARIT-01",criteria_revision="7.9",records=records)
        raw=json.dumps(ledger).encode()
        digest=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
        with patch("pilot.FROZEN_SOURCE_BLOB",digest):
            result=verify_source_lineage(self.data,raw)
            self.assertEqual(result["verified_ids"],sorted(c["id"] for c in self.data["cases"]))
            self.assertEqual(result["authority"],"IDENTITY_ONLY_NO_PASS_NO_REUSE_NO_REDISTRIBUTION")
            with self.assertRaisesRegex(ValueError,"source blob mismatch"):
                verify_source_lineage(self.data,raw+b" ")
            changed=copy.deepcopy(self.data)
            changed["source"]["commit"]="a"*40
            with self.assertRaisesRegex(ValueError,"source pointer"):
                verify_source_lineage(changed,raw)
            changed=copy.deepcopy(self.data)
            changed["cases"][0]["content_hash"]="0"*64
            with self.assertRaisesRegex(ValueError,"source record mismatch"):
                verify_source_lineage(changed,raw)

    def test_source_lineage_rejects_review_and_duplicate_ids_even_with_matching_blob(self):
        case=self.data["cases"][0]
        record=dict(id=case["id"],content_hash=case["content_hash"],stimulus=case["stimulus"],
                    respuesta_esperada=case["expected"],oracle_status="VERIFIED",semantic_status="REVIEW",
                    oraculo_independiente={"status":"VERIFIED","result":case["expected"]})
        for records,reason in [([record],"source record mismatch"),([record,record],"duplicate source ID")]:
            raw=json.dumps(dict(scope="MAT-ARIT-01",criteria_revision="7.9",records=records)).encode()
            digest=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
            with patch("pilot.FROZEN_SOURCE_BLOB",digest),self.assertRaisesRegex(ValueError,reason):
                verify_source_lineage(self.data,raw)

    def test_cross_language_domain_and_canonical_output(self):
        # Synthetic witnesses; no exam-bank items or acceptance transfer.
        for stimulus,expected in [
            ("Calcula √(2/8) + 1/2 − 1/4.","3/4"),
            ("Calcula √(8/2) + 1/3 − 1/3.","2"),
            ("Calcula √(0/8) + 1/3 − 1/3.","0"),
            ("Calcula √(998001/1) + 0/1 − 0/1.","999"),
        ]:
            with self.subTest(stimulus=stimulus):
                self.assertEqual(str(reference(stimulus)),expected)
        for stimulus in [
            "Calcula √(2/3) + 1/2 − 1/4.",
            "Calcula √(1/0) + 1/2 − 1/4.",
            "Calcula √(1/4) + 1/0 − 1/4.",
            "Calcula √(1/4) + 1/2 − 1/0.",
            "Calcula √(1000000/1) + 1/2 − 1/4.",
            "Calcula √(1/4) + 1/2 − 1/4.\n",
            "Calcula √(١/٤) + 1/2 − 1/4.",
        ]:
            with self.subTest(stimulus=stimulus), self.assertRaises(ValueError):
                reference(stimulus)

    def test_fixture_requires_canonical_expected_and_integer_schema(self):
        data=copy.deepcopy(self.data)
        data["cases"][0]["expected"]="-4/34"
        with self.assertRaisesRegex(ValueError,"incorrect expected"):
            validate(data)
        data=copy.deepcopy(self.data)
        data["schema_version"]=True
        with self.assertRaisesRegex(ValueError,"unsupported"):
            validate(data)


    def test_frozen_cohort_rejects_valid_subset_and_substituted_id(self):
        for operation in ("omit","substitute","add"):
            data=copy.deepcopy(self.data)
            if operation=="omit":
                data["cases"].pop()
            elif operation=="substitute":
                data["cases"][0]["id"]="other-valid-id"
            else:
                case=copy.deepcopy(data["cases"][0])
                case["id"]="other-valid-id"
                data["cases"].append(case)
            with self.subTest(operation=operation),self.assertRaisesRegex(ValueError,"cohort mismatch"):
                validate(data)

    def test_scope_must_match_and_order_is_not_identity(self):
        data=copy.deepcopy(self.data)
        data["cases"].reverse()
        self.assertEqual(validate(data),validate(self.data))
        data["scope"]="all-rational-expressions"
        with self.assertRaisesRegex(ValueError,"pilot scope"):
            validate(data)
