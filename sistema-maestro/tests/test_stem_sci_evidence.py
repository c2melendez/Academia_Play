import hashlib
import gzip
import base64
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from sci_evidence import manifest_index,verify_report,capture,KEYS,SCI_REPOS,parse_matrix_rows,read_matrix_inventory,compare_diagnostics,latest_current_run,current_head_observation

class SciEvidenceTests(unittest.TestCase):
    def fixture(self):
        sha="1"*40
        manifest=manifest_index([{"key":k,"canonical_gz":k+".md.gz","sha256_raw":"a"*64,"bytes_raw":1} for k in sorted(KEYS)])
        rows=[{"id":"case-"+str(i),"matrix":"TR324","source_sha256":"a"*64,"fixture_row_sha256":"b"*64,
               "observation":"FAIL_OBSERVED" if i==0 else "REVIEW_TEST_OK","certification":"REVIEW"} for i in range(324)]
        xml=b"<testsuites/>";junit=hashlib.sha256(xml).hexdigest()
        report={"schema":"certification-observation-v2","product":"lite","matrix":"TR324","sha":sha,"run":"10","attempt":"1",
                "sources":manifest,"certification_pass_count":0,"rows":rows,"counts":{"FAIL_OBSERVED":1,"REVIEW_TEST_OK":323},
                "test_exit_code":1,"junit_sha256":junit}
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("tr324.xml",xml)
        raw=b.getvalue();digest=hashlib.sha256(raw).hexdigest()
        receipt={"certification_pass_count":0,"counts":dict(report["counts"]),"fail_ids":["case-0"],
                 "artifact_sha256":digest,"junit_sha256":junit}
        return [report,SCI_REPOS[0],sha,10,receipt,manifest,raw,"sha256:"+digest]

    def test_native_failure_is_diagnostic_not_pass(self):
        row=verify_report(*self.fixture())
        self.assertEqual(row["diagnostic_ids"],324)
        self.assertEqual(row["certification_pass_count"],0)
        self.assertEqual(row["fail_ids"],["case-0"])

    def test_reject_tampered_cohort_count_digest_and_promotion(self):
        for alter in (lambda x:x[0]["rows"].pop(),lambda x:x[0]["rows"].append(x[0]["rows"][0]),
                      lambda x:x[0]["rows"][0].update(certification="PASS"),
                      lambda x:x[0].update(attempt="2"),lambda x:x[4].update(junit_sha256="c"*64),
                      lambda x:x[4].update(artifact_sha256="d"*64),lambda x:x[0]["counts"].update(FAIL_OBSERVED=0)):
            args=self.fixture();alter(args)
            with self.subTest(alter=alter),self.assertRaises(ValueError):verify_report(*args)

    def test_manifest_rejects_truncation_and_duplicate(self):
        rows=[{"key":k,"canonical_gz":k+".md.gz","sha256_raw":"a"*64,"bytes_raw":1} for k in sorted(KEYS)]
        with self.assertRaises(ValueError):manifest_index(rows[:-1])
        rows[-1]=rows[0]
        with self.assertRaises(ValueError):manifest_index(rows)

    def test_unavailable_peer_does_not_promote(self):
        def observe(repo):
            if repo==SCI_REPOS[1]:raise ValueError("unavailable")
            return {"repository":repo,"global_accepted":None}
        r=capture(observe)
        self.assertEqual(r["errors"][SCI_REPOS[1]]["status"],"UNKNOWN")
        self.assertIsNone(r["pair"])
        self.assertIsNone(r["members"][SCI_REPOS[0]]["global_accepted"])

    def test_physical_rows_and_qualified_identity_not_pass(self):
        text="| ID | prompt |\n| --- | --- |\n| AS-A-01 | x |\n| "+chr(96)+"AS-A-01"+chr(96)+" | y |\n| AS-A-02 | z |\n| 12 | summary |\n"
        r=parse_matrix_rows(text.encode(),"AS229")
        self.assertEqual(r["candidate_rows"],3)
        self.assertEqual(r["unique_ids"],2)
        self.assertEqual(r["duplicate_ids"],{"AS-A-01":[3,4]})
        self.assertEqual(r["unmatched_id_like_cells"],{"12":1})
        self.assertFalse(r["row_count_matches_history"])
        self.assertNotEqual(r["rows"][0]["row_sha256"],r["rows"][1]["row_sha256"])

    def test_pinned_compressed_source_and_cross_matrix_collision(self):
        raw=b"| EV-D-01 | sample |\n"
        compressed=gzip.compress(raw,mtime=0)
        blob=hashlib.sha1(("blob %d"%len(compressed)).encode()+bytes(1)+compressed).hexdigest()
        index={k:{"file":k+".md.gz","sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)} for k in KEYS}
        blobs={r["file"]:blob for r in index.values()}
        def get(repo,path):
            return {"encoding":"base64","content":base64.b64encode(compressed).decode(),"sha":blob}
        report=read_matrix_inventory(SCI_REPOS[0],"a"*40,index,blobs,get)
        self.assertEqual(report["candidate_rows"],9)
        self.assertEqual(report["unique_matrix_qualified_ids"],9)
        self.assertEqual(report["unique_unqualified_ids"],1)
        self.assertIsNone(report["contractual_denominator"])
        self.assertEqual(len(report["cross_matrix_id_collisions"]["EV-D-01"]),9)
        with self.assertRaises(ValueError):
            read_matrix_inventory(SCI_REPOS[0],"a"*40,index,blobs,lambda repo,path:dict(get(repo,path),sha="b"*40))
        index["AS229"]["sha256"]="b"*64
        with self.assertRaises(ValueError):
            read_matrix_inventory(SCI_REPOS[0],"a"*40,index,blobs,get)

    def test_duplicate_context_retains_primary_and_secondary_tables(self):
        raw=b"## Cases\n| ID | Input |\n| --- | --- |\n| EN-EX-01 | x |\n\n## Report example\n| ID | Result |\n| --- | --- |\n| EN-EX-01 | REVIEW |\n"
        r=parse_matrix_rows(raw,"IN625")
        self.assertEqual(r["duplicate_ids"],{"EN-EX-01":[4,9]})
        self.assertEqual([c["heading"]["text"] for c in r["duplicate_contexts"]["EN-EX-01"]],["## Cases","## Report example"])
        self.assertEqual([c["header"]["text"] for c in r["duplicate_contexts"]["EN-EX-01"]],["| ID | Input |","| ID | Result |"])

    def test_only_source_observed_template_with_unique_primary_is_auxiliary(self):
        heading="## Plantilla de registro de resultados (copiar y completar)\n"
        template="| ID | Canal | Lite | Plus | Código de fallo | Observaciones |\n| --- | --- | --- | --- | --- | --- |\n| EN-EX-01 | R | | | | |\n"
        primary="## B1. Exponentes\n| ID | Nivel | Entrada | Interpretación esperada |\n| --- | --- | --- | --- |\n| EN-EX-01 | N1 | x | y |\n\n"
        r=parse_matrix_rows((primary+heading+template).encode(),"IN625")
        self.assertEqual(r["candidate_rows"],2)
        self.assertEqual(r["source_case_candidate_rows"],1)
        self.assertEqual(r["auxiliary_template_rows"],1)
        self.assertEqual(r["unresolved_duplicate_or_template_ids"],[])
        self.assertEqual(r["rows"][-1]["role"],"RESULT_TEMPLATE")
        r=parse_matrix_rows((heading+template).encode(),"IN625")
        self.assertEqual(r["auxiliary_template_rows"],0)
        self.assertEqual(r["unresolved_duplicate_or_template_ids"],["EN-EX-01"])
        r=parse_matrix_rows((primary+heading+template.replace("Canal","Other")).encode(),"IN625")
        self.assertEqual(r["source_case_candidate_rows"],2)
        self.assertEqual(r["unresolved_duplicate_or_template_ids"],["EN-EX-01"])

    def test_current_native_report_without_ledger_is_diagnostic_only(self):
        args=self.fixture()
        args[4]=None
        row=verify_report(*args)
        self.assertEqual(row["certification_pass_count"],0)
        self.assertEqual(len(row["per_id"]),324)
        args[0]["counts"]["FAIL_OBSERVED"]=0
        with self.assertRaises(ValueError):verify_report(*args)

    def test_diagnostic_transitions_require_identical_source_cohort(self):
        old=verify_report(*self.fixture())
        new=json.loads(json.dumps(old))
        new["per_id"]["case-0"]["observation"]="REVIEW_TEST_OK"
        d=compare_diagnostics(old,new,list(old["per_id"]))
        self.assertEqual(d["recovered_from_failure"],["case-0"])
        self.assertIsNone(d["certification_pass_delta"])
        new["per_id"]["case-0"]["fixture_row_sha256"]="c"*64
        with self.assertRaises(ValueError):compare_diagnostics(old,new,list(old["per_id"]))
        with self.assertRaises(ValueError):compare_diagnostics(old,old,["case-0"])

    def test_latest_current_run_never_falls_back_to_success_or_pr(self):
        head="a"*40
        template={"head_sha":head,"head_branch":"qa/syntax-audit-in625-a1","event":"push","path":".github/workflows/certification-tr324-v2.yml"}
        runs=[dict(template,id=1,created_at="2026-11-29T01:00:00Z",status="completed",conclusion="success"),
              dict(template,id=2,created_at="2026-11-29T02:00:00Z",status="in_progress"),
              dict(template,id=3,created_at="2026-11-29T03:00:00Z",status="completed",event="pull_request")]
        get=lambda repo,path:{"total_count":len(runs),"workflow_runs":runs}
        self.assertEqual(latest_current_run(SCI_REPOS[0],head,get)["id"],2)
        r=current_head_observation(SCI_REPOS[0],head,{"execution_checkout":"b"*40},{},{},{},get,None)
        self.assertEqual(r["status"],"CURRENT_RUN_PENDING")
        self.assertFalse(r["certification_transfer"])
        self.assertEqual(current_head_observation(SCI_REPOS[0],head,{"execution_checkout":"b"*40},{},{},{},lambda repo,path:{"total_count":0,"workflow_runs":[]},None)["status"],"NO_EXACT_HEAD_PUSH_OBSERVED")

class FrontendOverlapTests(unittest.TestCase):
    def fixture(self):
        sha="a"*40;lock="b"*64
        rows=["2026-12-02T01:00:00Z [command]/usr/bin/git log -1 --format=%H","2026-12-02T01:00:00Z "+sha]
        for i,phase in enumerate(("install","typecheck","test","build"),1):
            stamp=f"2026-12-02T01:00:0{i}Z"
            rows.extend([f"{stamp} STEM frontend phase={phase} checkout={sha} node=v22.0.0 npm=10.0.0",
                         f"{stamp} Lockfile SHA256: {lock}  package-lock.json"])
            if phase=="typecheck":rows.append(stamp+" > tsc --noEmit")
            if phase=="test":rows.extend([stamp+" > vitest run",stamp+"  Test Files  2 passed (2)",stamp+"  Tests  3 passed | 1 todo (4)"])
            if phase=="build":rows.extend([stamp+" > tsc --noEmit && vite build",stamp+" ✓ built in 1.0s"])
        return "\n".join(rows),sha

    def test_overlap_is_observed_not_reuse(self):
        from sci_evidence import frontend_log_receipt,compare_frontend_receipts
        log,sha=self.fixture()
        a=frontend_log_receipt(log,sha,"tsc --noEmit","tsc --noEmit && vite build")
        r=compare_frontend_receipts(a,a)
        self.assertEqual(r["status"],"OBSERVED_OVERLAP")
        self.assertEqual(r["observed_phase_invocations"],8)
        self.assertFalse(r["reuse_authorized"])
        self.assertIsNone(r["saved_seconds"])
        self.assertEqual(a["test_to_build_seconds"],1)
        self.assertEqual(compare_frontend_receipts(a,{**a,"node":"v23"})["status"],"CONTEXT_MISMATCH")

    def test_missing_or_mixed_native_receipts_fail_closed(self):
        from sci_evidence import frontend_log_receipt
        log,sha=self.fixture()
        for altered in (log.replace("phase=test","phase=install"),
                        log.replace("checkout="+sha,"checkout="+"c"*40,1),
                        log.replace("Lockfile SHA256: "+"b"*64,"Lockfile SHA256: "+"c"*64,1),
                        log.replace(" > vitest run"," > vitest --watch"),
                        log.replace("✓ built in","not built in")):
            with self.subTest(altered=altered),self.assertRaises(ValueError):
                frontend_log_receipt(altered,sha,"tsc --noEmit","tsc --noEmit && vite build")


class IndependentInventoryTests(unittest.TestCase):
    def observe(self, receipt_present=True, changed=False, fail_receipt=False, moving_head=False, bad_manifest=False):
        from unittest.mock import patch
        import sci_evidence as sci
        repo=SCI_REPOS[0]; head="a"*40; old="b"*40; blob="c"*40
        checkpoint={"repository":repo,"canonical_branch":sci.BRANCH,"global_certification":"OPEN",
                    "next_action":None,"blockers":[]}
        if receipt_present:
            checkpoint["pending_tr324_v2"]={"tr324_observations":{"sha":old,"run_id":10,"artifact_id":20}}
        index={k:{"sha256":"d"*64} for k in KEYS}
        blobs={"MANIFEST.json":blob}
        inventory={"contractual_denominator":None,"matrices":{}}
        diagnostic={"execution_checkout":old,"run_id":10,"native_diagnostic":{"certification_pass_count":0}}
        heads=iter([head,"e"*40 if moving_head else head])
        def get(repo_arg,path):
            return {"full_name":repo} if not path else {"object":{"sha":next(heads)}}
        def sources(repo_arg,sha,idx,get_arg):
            if bad_manifest and sha==head:return {"MANIFEST.json":"f"*40}
            return {"MANIFEST.json":"f"*40} if changed and sha==old else blobs
        with patch.object(sci,"pinned_json",side_effect=[(checkpoint,blob),([],blob)]), \
             patch.object(sci,"manifest_index",return_value=index), \
             patch.object(sci,"source_blobs",side_effect=sources), \
             patch.object(sci,"read_matrix_inventory",return_value=inventory), \
             patch.object(sci,"read_native_report",side_effect=ValueError("expired receipt") if fail_receipt else None,return_value=diagnostic) as native, \
             patch.object(sci,"current_head_observation",return_value={"status":"NO_EXACT_HEAD_PUSH_OBSERVED","certification_transfer":False}):
            result=sci.observe_member(repo,get,None)
            return result,native.call_count

    def test_missing_historical_receipt_preserves_current_inventory(self):
        r,calls=self.observe(receipt_present=False)
        self.assertEqual(calls,0)
        self.assertEqual(r["source_families_verified"],9)
        self.assertEqual(r["native_diagnostic_status"]["status"],"UNKNOWN")
        self.assertIsNone(r["execution_checkout"])
        self.assertIsNone(r["next_action"])
        self.assertIsNone(r["global_accepted"])

    def test_changed_source_does_not_promote_or_reuse_historical_receipt(self):
        r,calls=self.observe(changed=True)
        self.assertEqual(calls,0)
        self.assertFalse(r["source_identity_unchanged"])
        self.assertEqual(r["native_diagnostic_status"]["status"],"UNKNOWN")
        self.assertIsNone(r["global_denominator"])

    def test_failed_receipt_keeps_source_identity_but_not_diagnostic(self):
        r,calls=self.observe(fail_receipt=True)
        self.assertEqual(calls,1)
        self.assertTrue(r["source_identity_unchanged"])
        self.assertEqual(r["native_diagnostic_status"]["reason"],"expired receipt")
        self.assertNotIn("native_diagnostic",r)

    def test_valid_receipt_retains_legacy_diagnostic_without_pass(self):
        r,calls=self.observe()
        self.assertEqual(calls,1)
        self.assertEqual(r["native_diagnostic_status"]["status"],"OBSERVED_HISTORICAL_TR324")
        self.assertEqual(r["native_diagnostic"]["certification_pass_count"],0)
        self.assertIsNone(r["global_accepted"])

    def test_current_manifest_and_head_still_fail_closed(self):
        for kwargs in ({"moving_head":True},{"bad_manifest":True}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                self.observe(**kwargs)


class LegacyZeroFailureReceiptTests(unittest.TestCase):
    fixture=SciEvidenceTests.fixture
    def zero_failure_fixture(self):
        args=self.fixture()
        args[0]["rows"][0]["observation"]="REVIEW_CAPABILITY_NEGATIVE"
        args[0]["counts"]={"REVIEW_CAPABILITY_NEGATIVE":1,"REVIEW_TEST_OK":323}
        args[0]["test_exit_code"]=0
        args[4]["counts"]=dict(args[0]["counts"])
        args[4].pop("fail_ids")
        return args

    def test_legacy_zero_failure_receipt_can_omit_fail_ids(self):
        row=verify_report(*self.zero_failure_fixture())
        self.assertEqual(row["fail_ids"],[])
        self.assertEqual(row["counts"]["REVIEW_CAPABILITY_NEGATIVE"],1)
        self.assertEqual(row["certification_pass_count"],0)

    def test_missing_failure_ids_rejected_when_native_rows_fail(self):
        args=self.fixture()
        args[4].pop("fail_ids")
        with self.assertRaises(ValueError):verify_report(*args)

    def test_explicit_invalid_failure_ids_are_not_treated_as_omission(self):
        for ids in (None,["case-0"],""):
            args=self.zero_failure_fixture()
            args[4]["fail_ids"]=ids
            with self.subTest(ids=ids),self.assertRaises(ValueError):verify_report(*args)
