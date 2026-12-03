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


class NativeSimPilotTests(unittest.TestCase):
    def fixture(self):
        from pilot import SIM_TAP_NAMES
        sha="a"*40
        lines=["[command]/usr/bin/git log -1 --format=%H",sha,"> node --test tests/*.test.js"]
        for i,n in enumerate(SIM_TAP_NAMES,196):
            lines.extend(["# Subtest: "+n,f"ok {i} - {n}"])
        lines.extend(["# tests 198","# pass 198","# fail 0","# skipped 0","# todo 0"])
        return sha,"\n".join(lines)

    def test_reviewed_tap_blocks_and_totals(self):
        from pilot import inspect_sim_pilot_log
        sha,log=self.fixture()
        row=inspect_sim_pilot_log(log,sha)
        self.assertEqual(row["tap_ordinals"],[196,197,198])
        self.assertEqual(len(row["reviewed_frozen_ids"]),3)
        self.assertEqual(row["synthetic_negative_witnesses"],8)

    def test_missing_duplicate_skipped_failed_or_other_checkout_rejected(self):
        from pilot import inspect_sim_pilot_log,SIM_TAP_NAMES
        sha,log=self.fixture()
        for bad in (log.replace(sha,"b"*40),log.replace("ok 196","not ok 196"),
                    log.replace("ok 196 - "+SIM_TAP_NAMES[0],"ok 196 - "+SIM_TAP_NAMES[0]+" # SKIP"),
                    log.replace("# skipped 0","# skipped 1"),log.replace("# pass 198","# pass 197"),
                    log.replace("# Subtest: "+SIM_TAP_NAMES[1],"# missing"),
                    log+"\n# pass 198",log.replace("> node --test tests/*.test.js","> echo tests")):
            with self.subTest(log=bad),self.assertRaises(ValueError):
                inspect_sim_pilot_log(bad,sha)

    def test_provider_identity_and_pending_fail_closed(self):
        from pilot import observe_sim_pilot,SIM_PILOT_TEST,SIM_PILOT_TEST_BLOB,SIM_PILOT_WORKFLOW,SIM_PILOT_WORKFLOW_BLOB,PILOT_BLOB
        from adm_evidence import SIM,WORKFLOWS
        sha,log=self.fixture()
        tree={"qa/stem/arithmetic-pilot.json":PILOT_BLOB,SIM_PILOT_TEST:SIM_PILOT_TEST_BLOB,SIM_PILOT_WORKFLOW:SIM_PILOT_WORKFLOW_BLOB}
        lineage={"status":"HISTORICAL_LINEAGE_VERIFIED"};copy_status={"status":"IDENTICAL_BYTES"}
        row={"id":42,"path":SIM_PILOT_WORKFLOW,"event":"push","status":"completed","run_attempt":1}
        run=row|{"workflow_id":WORKFLOWS[SIM],"repository":{"full_name":SIM},"head_sha":sha,"head_branch":"main","conclusion":"success"}
        job={"id":43,"name":"validate","status":"completed","conclusion":"success","steps":[
            {"name":x,"conclusion":"success"} for x in ("Run actions/checkout@v4","Exercise fail-closed M0 QA runner")]}
        def get(repo,path):
            self.assertEqual(repo,SIM)
            if path=="actions/runs/42":return run
            if path.startswith("actions/runs/42/attempts/1/jobs"):return {"total_count":1,"jobs":[job]}
            if path=="git/ref/heads/main":return {"object":{"sha":sha}}
            self.fail(path)
        def observe(rows,source=tree,reader=get):
            return observe_sim_pilot(sha,"main",source,rows,lineage,copy_status,reader,lambda *args:log.encode())
        valid=observe([row])
        self.assertEqual(valid["status"],"NATIVE_PILOT_EXECUTION_VERIFIED")
        self.assertFalse(valid["closure_authorized"])
        self.assertFalse(valid["certification_transfer"])
        self.assertEqual(observe([row|{"status":"in_progress"}])["status"],"CURRENT_RUN_PENDING")
        self.assertEqual(observe([row|{"event":"pull_request"}])["status"],"NO_EXACT_HEAD_RUN")
        self.assertEqual(observe([row],tree|{SIM_PILOT_TEST:"b"*40})["status"],"UNKNOWN")
        run["run_attempt"]=2
        self.assertEqual(observe([row])["status"],"UNKNOWN")
        run["run_attempt"]=1
        self.assertEqual(observe([row],reader=lambda repo,path:{"object":{"sha":"b"*40}} if path.startswith("git/ref") else get(repo,path))["status"],"UNKNOWN")


class LiteHistoricalPilotTests(unittest.TestCase):
    def log(self):
        from pilot import LITE_HISTORY
        sha=LITE_HISTORY["checkout"]
        return "\n".join(["[command]/usr/bin/git log -1 --format=%H",sha,
            "STEM frontend phase=test checkout="+sha+" node=v22 npm=10",
            "Lockfile SHA256: "+"a"*64+"  package-lock.json",
            "✓ tests/stemRationalPilot.test.ts (6 tests) 51ms",
            "Tests 3346 passed | 10 expected fail | 34 todo (3390)"])

    def test_lite_log_uses_actual_merge_checkout_and_exact_file(self):
        from pilot import inspect_lite_pilot_log,LITE_HISTORY
        log=self.log()
        r=inspect_lite_pilot_log(log,LITE_HISTORY["checkout"])
        self.assertEqual(r["file_tests"],6)
        for bad in (log.replace("6 tests","5 tests"),log.replace(LITE_HISTORY["checkout"],LITE_HISTORY["pr_head"]),
                    log.replace("Lockfile SHA256:","missing"),log.replace("✓","×")):
            with self.subTest(log=bad),self.assertRaises(ValueError):
                inspect_lite_pilot_log(bad,LITE_HISTORY["checkout"])

    def test_blob_comparison_catches_added_deleted_and_changed_outside_reviewed_scope(self):
        from pilot import pilot_blob_comparison,LITE_REVIEWED_FILES
        old=LITE_REVIEWED_FILES|{"deleted":"a"*40,"changed":"b"*40}
        new=LITE_REVIEWED_FILES|{"added":"c"*40,"changed":"d"*40}
        r=pilot_blob_comparison(old,new,LITE_REVIEWED_FILES)
        self.assertEqual(r["changed_paths"],["added","changed","deleted"])
        self.assertEqual(r["reviewed_changed_paths"],[])
        self.assertFalse(r["reuse_authorized"])
        self.assertEqual(r["decision"],"REVIEW")
        self.assertEqual(pilot_blob_comparison(old,old,LITE_REVIEWED_FILES)["decision"],"REVIEW")
        with self.assertRaises(ValueError):pilot_blob_comparison({},new,LITE_REVIEWED_FILES)

    def test_history_is_not_current_and_head_movement_invalidates_observation(self):
        from pilot import observe_lite_history,LITE_HISTORY,LITE_REVIEWED_FILES
        h=LITE_HISTORY;head="a"*40
        run={"id":h["run_id"],"workflow_id":363082362,"path":".github/workflows/ci.yml",
             "repository":{"full_name":"c2melendez/precision-lab-lite"},"head_sha":h["pr_head"],"event":"pull_request",
             "run_attempt":1,"status":"completed","conclusion":"success"}
        job={"id":h["job_id"],"name":"frontend","status":"completed","conclusion":"success",
             "steps":[{"name":n,"conclusion":"success"} for n in ("Run actions/checkout@v7","Unit and parity tests")]}
        def get(repo,path):
            if path.startswith("actions/runs/") and "/jobs?" in path:return {"total_count":1,"jobs":[job]}
            if path.startswith("actions/runs/"):return run
            if path.startswith("git/ref/"):return {"object":{"sha":head}}
            self.fail(path)
        def observe(reader=get):
            return observe_lite_history(head,"qa/syntax-audit-in625-a1",LITE_REVIEWED_FILES,[],
                {"status":"HISTORICAL_LINEAGE_VERIFIED"},{"status":"IDENTICAL_BYTES"},reader,
                lambda *args:self.log().encode(),lambda *args:LITE_REVIEWED_FILES)
        r=observe()
        self.assertEqual(r["status"],"HISTORICAL_PILOT_EXECUTION_VERIFIED")
        self.assertEqual(r["current_execution_status"],"NO_EXACT_HEAD_CI_RUN")
        self.assertFalse(r["closure_authorized"])
        self.assertFalse(r["reuse_authorized"])
        self.assertEqual(observe(lambda repo,path:{"object":{"sha":"b"*40}} if path.startswith("git/ref/") else get(repo,path))["status"],"UNKNOWN")
        run["run_attempt"]=2
        self.assertEqual(observe()["status"],"UNKNOWN")


class AdmIndividualReceiptTests(unittest.TestCase):
    def rows(self,member):
        from pilot import ADM_ID_CHECKS
        data=json.loads(PILOT.read_text(encoding="utf-8"))
        return [dict(schema=1,id=c["id"],content_hash=c["content_hash"],
                     stimulus_sha256=hashlib.sha256(c["stimulus"].encode()).hexdigest(),
                     oracle=member+"_BIGINT_RATIONAL_V1",checks=list(ADM_ID_CHECKS[member]),
                     certification_transfer=False) for c in data["cases"]]

    def log(self,rows,member):
        return "\n".join(("2026-12-03T09:00:00.000Z # " if member=="SIM" else "")+
                         "STEM_PILOT_ID "+json.dumps(row) for row in rows)

    def test_exact_individual_records_and_distinct_bank_authority(self):
        from pilot import inspect_adm_id_receipts
        for member in ("PLAY","SIM"):
            rows=self.rows(member)
            result=inspect_adm_id_receipts(self.log(rows[::-1],member),member)
            self.assertEqual(result["status"],"INDIVIDUAL_RECEIPTS_VERIFIED")
            self.assertEqual(len(result["records"]),3)
            self.assertFalse(result["reuse_authorized"])
            self.assertEqual(result["content_hash_semantics"],"NATIVE_BANK_IDENTITY" if member=="PLAY" else "HISTORICAL_FIXTURE_IDENTITY_NOT_NATIVE_BANK")
            self.assertTrue(all("expected" not in r and "stimulus" not in r for r in result["records"]))

    def test_reject_missing_duplicate_foreign_hash_or_claim(self):
        from pilot import inspect_adm_id_receipts
        for member in ("PLAY","SIM"):
            rows=self.rows(member)
            bad=[rows[:-1],rows+[rows[0]]]
            for field,value in (("id","foreign"),("content_hash","0"*64),("stimulus_sha256","0"*64),
                                ("oracle","wrong"),("checks",[]),("certification_transfer",True),("schema",True),("answer","x")):
                bad.append([rows[0]|{field:value},*rows[1:]])
            for candidate in bad:
                with self.subTest(member=member,rows=candidate),self.assertRaises(ValueError):
                    inspect_adm_id_receipts(self.log(candidate,member),member)

    def test_duplicate_json_fields_and_malformed_receipt_rejected(self):
        from pilot import inspect_adm_id_receipts
        log=self.log(self.rows("PLAY"),"PLAY")
        for bad in (log.replace('"schema": 1','"schema": 1, "schema": 1',1),log+"\nSTEM_PILOT_ID not-json"):
            with self.assertRaises(ValueError):inspect_adm_id_receipts(bad,"PLAY")


class ScoringReceiptTests(unittest.TestCase):
    def fixture(self):
        from pilot import SIM_SCORING_FILES,SCORING_TAP_NAMES,SIM_TAP_NAMES
        sha="a"*40
        row={"schema":1,"scope":"QA_ONLY_DIDACTIC_EAP","scenarios":14,"model_checks":112,
             "threshold_only_counterexamples":5,"certification_transfer":False}
        lines=["[command]/usr/bin/git log -1 --format=%H",sha,"> node --test tests/*.test.js",
               "# STEM_SCORING_ORACLE "+json.dumps(row)]
        for i,name in enumerate(SIM_TAP_NAMES+SCORING_TAP_NAMES,200):
            lines.extend(["# Subtest: "+name,f"ok {i} - {name}"])
        lines.extend(["# tests 204","# pass 204","# fail 0","# skipped 0","# todo 0"])
        return sha,"\n".join(lines),dict(SIM_SCORING_FILES)

    def test_scoring_receipt_exact_profile_and_no_closure(self):
        from pilot import inspect_scoring_receipt
        sha,log,tree=self.fixture()
        result=inspect_scoring_receipt(log,sha,tree)
        self.assertEqual(result["status"],"NATIVE_SCORING_ORACLE_VERIFIED")
        self.assertEqual(result["scenario_summary"]["model_checks"],112)
        self.assertEqual(result["tap_ordinals"],[203,204])
        self.assertFalse(result["closure_authorized"])
        self.assertFalse(result["reuse_authorized"])

    def test_scoring_drift_and_missing_do_not_erase_native_pilot(self):
        from pilot import inspect_scoring_receipt,inspect_sim_pilot_log
        sha,log,tree=self.fixture()
        tree["src/scoring/models.js"]="b"*40
        self.assertEqual(inspect_scoring_receipt(log,sha,tree)["status"],"REVIEW_REQUIRED")
        self.assertEqual(inspect_sim_pilot_log(log,sha)["suite_totals"]["pass"],204)
        del tree["tests/stem-scoring-oracle.test.js"]
        self.assertEqual(inspect_scoring_receipt(log,sha,tree)["status"],"NOT_PRESENT")

    def test_wrong_or_duplicate_summary_and_failed_scoring_rejected(self):
        from pilot import inspect_scoring_receipt,SCORING_TAP_NAMES
        sha,log,tree=self.fixture()
        marker=next(l for l in log.splitlines() if l.startswith("# STEM_SCORING_ORACLE "))
        for bad in (log.replace('"model_checks": 112','"model_checks": 111'),
                    log.replace('"schema": 1','"schema": true'),
                    log.replace('"schema": 1','"schema": 1, "schema": 1'),
                    log.replace(marker,marker+"\n"+marker),log.replace(marker,"missing"),
                    log.replace("ok 203","not ok 203"),log.replace("ok 204 - "+SCORING_TAP_NAMES[1],"ok 204 - "+SCORING_TAP_NAMES[1]+" # SKIP"),
                    log.replace("# skipped 0","# skipped 1"),log.replace(sha,"b"*40)):
            with self.subTest(log=bad):
                self.assertEqual(inspect_scoring_receipt(bad,sha,tree)["status"],"UNKNOWN")


class LiteIndividualPilotTests(unittest.TestCase):
    def fixture(self):
        from pilot import LITE_INDIVIDUAL_CHECKOUT,LITE_LOCK_SHA256,LITE_PHASE_CHECKS
        sha=LITE_INDIVIDUAL_CHECKOUT
        rows=[dict(schema=1,id=c["id"],phase=phase,content_hash=c["content_hash"],
                   stimulus_sha256=hashlib.sha256(c["stimulus"].encode()).hexdigest(),
                   expression_sha256=hashlib.sha256(c["expression"].encode()).hexdigest(),
                   oracle="LITE_INDEPENDENT_RATIONAL_V1",checks=checks,certification_transfer=False)
              for c in json.loads(PILOT.read_text(encoding="utf-8"))["cases"]
              for phase,checks in LITE_PHASE_CHECKS.items()]
        lines=["[command]/usr/bin/git log -1 --format=%H",sha,
               "STEM frontend phase=test checkout="+sha+" node=v22 npm=10",
               "Lockfile SHA256: "+LITE_LOCK_SHA256+"  package-lock.json"]
        for row in rows:
            lines.extend(["stdout | tests/stemRationalPilot.test.ts > "+row["id"],
                          "STEM_SCI_PILOT_ID "+json.dumps(row)])
        lines.extend(["✓ tests/stemRationalPilot.test.ts (6 tests) 94ms",
                      "Tests 3405 passed | 10 expected fail | 34 todo (3449)"])
        return sha,"\n".join(lines)

    def test_exact_six_receipts_and_phase_binding(self):
        from pilot import inspect_lite_individual
        sha,log=self.fixture()
        r=inspect_lite_individual(log,sha)
        self.assertEqual(len(r["individual_evidence"]["records"]),6)
        self.assertFalse(r["individual_evidence"]["reuse_authorized"])
        line=next(x for x in log.splitlines() if x.startswith("STEM_SCI_PILOT_ID "))
        for bad in (log.replace(line,"missing",1),log.replace(line,line+"\n"+line,1),
                    log.replace('"phase": "positive"','"phase": "negative"',1),
                    log.replace('"schema": 1','"schema": 1, "schema": 1',1),
                    log.replace('"certification_transfer": false','"certification_transfer": true',1),
                    log.replace("independent_reference","different_reference",1),
                    log.replace(line,"",1)+"\n"+line,log.replace("6 tests","5 tests")):
            with self.subTest(log=bad),self.assertRaises(ValueError):inspect_lite_individual(bad,sha)

    def test_exact_push_provenance_and_successor_review(self):
        from pilot import observe_lite_current,LITE_INDIVIDUAL_FILES
        sha,log=self.fixture();branch="qa/syntax-audit-in625-a1"
        row={"id":42,"path":".github/workflows/ci.yml","event":"push","status":"completed","run_attempt":1}
        run=row|{"workflow_id":363082362,"repository":{"full_name":"c2melendez/precision-lab-lite"},
                 "head_sha":sha,"head_branch":branch,"conclusion":"success"}
        job={"id":43,"name":"frontend","status":"completed","conclusion":"success",
             "steps":[{"name":n,"conclusion":"success"} for n in ("Run actions/checkout@v7","Unit and parity tests",
                          "Production build","Publish exact frontend core receipt")]}
        def get(repo,path):
            if "/jobs?" in path:return {"total_count":1,"jobs":[job]}
            if path.startswith("actions/runs/"):return run
            if path.startswith("git/ref/"):return {"object":{"sha":sha}}
            self.fail(path)
        def observe(head=sha,rows=None,tree=None):
            return observe_lite_current(head,branch,LITE_INDIVIDUAL_FILES if tree is None else tree,
                [row] if rows is None else rows,{"status":"HISTORICAL_LINEAGE_VERIFIED"},{"status":"IDENTICAL_BYTES"},get,
                lambda *args:log.encode())
        r=observe()
        self.assertEqual(r["status"],"NATIVE_PILOT_EXECUTION_VERIFIED")
        self.assertFalse(r["closure_authorized"])
        self.assertEqual(observe("a"*40)["status"],"REVIEW_REQUIRED")
        self.assertEqual(observe(rows=[row|{"event":"pull_request"}])["status"],"NO_EXACT_HEAD_RUN")
        self.assertEqual(observe(rows=[row|{"status":"in_progress"}])["status"],"CURRENT_RUN_PENDING")
        self.assertEqual(observe(tree={})["status"],"UNKNOWN")
        run["run_attempt"]=2
        self.assertEqual(observe()["status"],"UNKNOWN")
