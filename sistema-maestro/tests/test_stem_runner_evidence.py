import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from runner_evidence import REQUIRED,ORIGIN,ALIAS,CMD,inspect_primary,compare_primary,observe_play

SHA="a"*40
class RunnerEvidenceTests(unittest.TestCase):
    def fixture(self,shared):
        names=["build","lint","inventario_por_item_y_calidad",ORIGIN,ALIAS]+sorted(REQUIRED-{"build","lint","inventario_por_item_y_calidad",ORIGIN,ALIAS})
        rows=[{"name":n,"required":True,"status":"PASS","exit_code":0,"command":CMD if n in (ORIGIN,ALIAS) else ["python",n],"seconds":2,"stdout":"success","stderr":""} for n in names]
        if shared:
            rows[4].update(seconds=0,shared_execution_from=ORIGIN)
            rows[4].pop("stdout");rows[4].pop("stderr")
        return {"module":"M0","revision":SHA,"version":2 if shared else 1,"status":"PASS","stages":rows},{"integrity":"PASS","closure_ready":True,"pass":31,"fail":0,"problems":[],"shared_obligations":int(shared),"executed_pass":31-int(shared)}
    def test_same_obligations_with_one_less_execution(self):
        before=inspect_primary(*self.fixture(False),SHA,False)
        after=inspect_primary(*self.fixture(True),SHA,True)
        r=compare_primary(before,after)
        self.assertEqual(r["removed_invocations"],1)
        self.assertIsNone(r["causal_saved_seconds"])
    def test_reject_fake_origin_missing_stage_and_verifier(self):
        for mutate in (lambda r,v:r["stages"].pop(),lambda r,v:r["stages"][4].update(shared_execution_from="lint"),
                         lambda r,v:r["stages"][4].update(stdout="fake"),lambda r,v:r["stages"][3].update(exit_code=1),
                         lambda r,v:v.update(closure_ready=False),lambda r,v:r["stages"][3].update(shared_execution_from="lint")):
            r,v=self.fixture(True);mutate(r,v)
            with self.assertRaises(ValueError):inspect_primary(r,v,SHA,True)
    def test_pending_no_historical_fallback(self):
        from adm_evidence import PLAY
        r={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,"status":"in_progress","created_at":"2026-11-30T00:00:00Z",
           "repository":{"full_name":PLAY},"run_attempt":1,"conclusion":None}
        def observe(row,head=SHA):
            def get(repo,path):
                return {"object":{"sha":head}} if path.startswith("git/ref") else {"total_count":1,"workflow_runs":[row]}
            return observe_play(SHA,get,lambda *args:self.fail("no fetch"))
        self.assertEqual(observe(r)["status"],"CURRENT_RUN_PENDING")
        for mutation in (dict(status="unknown"),dict(conclusion="failure"),dict(repository={"full_name":"other/repo"}),
                         dict(id=True),dict(run_attempt=0)):
            with self.subTest(mutation=mutation):
                self.assertEqual(observe(r|mutation)["status"],"UNKNOWN")
        self.assertEqual(observe(r,"b"*40)["status"],"UNKNOWN")

    def test_before_and_after_ordinals_are_not_comparable(self):
        r,v=self.fixture(False)
        rows=r["stages"]
        origin=rows.pop(3)
        rows.insert(1,origin)
        before=inspect_primary(r,v,SHA,False)
        after=inspect_primary(*self.fixture(True),SHA,True)
        self.assertEqual(compare_primary(before,after)["removed_invocations"],1)
        r,v=self.fixture(True)
        rows=r["stages"]
        origin,alias=rows[3:5]
        del rows[3:5]
        rows[1:1]=[origin,alias]
        wrong=inspect_primary(r,v,SHA,True)
        with self.assertRaises(ValueError):compare_primary(before,wrong)


    def test_v3_two_explicit_references_preserve_obligations(self):
        from runner_evidence import MUT_ORIGIN,MUT_ALIAS,MUT_CMD
        r,v=self.fixture(False)
        for row in r["stages"]:
            if row["name"] in (MUT_ORIGIN,MUT_ALIAS):row["command"]=MUT_CMD
        before=inspect_primary(r,v,SHA,False)
        import copy
        r=copy.deepcopy(r);r["version"]=3
        rows={row["name"]:row for row in r["stages"]}
        r["stages"]=[row for row in r["stages"] if row["name"] not in (MUT_ORIGIN,MUT_ALIAS)]
        position=next(i for i,row in enumerate(r["stages"]) if row["name"]==ALIAS)+1
        r["stages"][position:position]=[rows[MUT_ORIGIN],rows[MUT_ALIAS]]
        for origin,alias in ((ORIGIN,ALIAS),(MUT_ORIGIN,MUT_ALIAS)):
            rows[alias].update(seconds=0,shared_execution_from=origin)
            del rows[alias]["stdout"],rows[alias]["stderr"]
        v.update(shared_obligations=2,executed_pass=29)
        after=inspect_primary(r,v,SHA,True)
        self.assertEqual(compare_primary(before,after)["removed_invocations"],2)
        self.assertEqual(after["actual_executions"],29)
        for field,value in (("shared_execution_from","lint"),("stdout","fake"),("seconds",1),("exit_code",1)):
            bad=copy.deepcopy(r)
            next(x for x in bad["stages"] if x["name"]==MUT_ALIAS)[field]=value
            with self.assertRaises(ValueError):inspect_primary(bad,v,SHA,True)
        with self.assertRaises(ValueError):inspect_primary(r,v|{"executed_pass":30},SHA,True)

    def test_reviewed_v3_selects_current_profile(self):
        from runner_evidence import PLAY_M0_V3_FILES
        from unittest.mock import patch
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-03T12:00:00Z"}
        with patch("runner_evidence.receipt",side_effect=ValueError("fixture stop")) as read:
            observe_play(SHA,lambda *args:{"total_count":1,"workflow_runs":[run]},tree=PLAY_M0_V3_FILES)
            self.assertTrue(read.call_args.kwargs["reviewed_successor"])


    def test_exact_v3_preflight_successor_and_material_drift(self):
        from runner_evidence import PLAY_M0_V3_PREFLIGHT_FILES
        from unittest.mock import patch
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-04T11:00:00Z"}
        def get(*args):
            return {"total_count":1,"workflow_runs":[run]}
        tree=dict(PLAY_M0_V3_PREFLIGHT_FILES)
        with patch("runner_evidence.receipt",side_effect=ValueError("fixture stop")) as read:
            observe_play(SHA,get,tree=tree)
            self.assertTrue(read.call_args.kwargs["reviewed_successor"])
            self.assertTrue(read.call_args.kwargs["individual"])
        for path in tree:
            with self.subTest(path=path),patch("runner_evidence.receipt",side_effect=ValueError("fixture stop")) as read:
                result=observe_play(SHA,get,tree=tree|{path:"b"*40})
                self.assertEqual(result["reason"],"unreviewed current M0 producer profile")
                read.assert_not_called()


    def test_build_first_profile_is_exact_and_other_reordering_rejected(self):
        from runner_evidence import PLAY_M0_V3_BUILD_FIRST_FILES
        from unittest.mock import patch
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-09T12:00:00Z"}
        def get(*args):return {"total_count":1,"workflow_runs":[run]}
        tree=PLAY_M0_V3_BUILD_FIRST_FILES
        with patch("runner_evidence.receipt",side_effect=ValueError("fixture stop")) as read:
            observe_play(SHA,get,tree=tree)
            self.assertTrue(read.call_args.kwargs["reviewed_successor"])
        for path in tree:
            with self.subTest(path=path),patch("runner_evidence.receipt",side_effect=ValueError("fixture stop")) as read:
                result=observe_play(SHA,get,tree=tree|{path:"b"*40})
                self.assertEqual(result["reason"],"unreviewed current M0 producer profile")
                read.assert_not_called()
        from runner_evidence import MUT_ORIGIN,MUT_ALIAS,MUT_CMD
        before=inspect_primary(*self.fixture(False),SHA,False)
        before["commands"][MUT_ORIGIN]=before["commands"][MUT_ALIAS]=MUT_CMD
        before["order"].remove("build");before["order"].insert(1,"build")
        after=dict(before,report_version=3,actual_executions=29)
        after["order"]=[x for x in before["order"] if x not in ("build",MUT_ORIGIN,MUT_ALIAS)]
        after["order"].insert(0,"build")
        pos=after["order"].index(ALIAS)+1
        after["order"][pos:pos]=[MUT_ORIGIN,MUT_ALIAS]
        self.assertEqual(compare_primary(before,after,reviewed_build_first=True)["removed_invocations"],2)
        with self.assertRaises(ValueError):compare_primary(before,after)
        after["order"][1],after["order"][2]=after["order"][2],after["order"][1]
        with self.assertRaises(ValueError):compare_primary(before,after,reviewed_build_first=True)


class PlayPilotReceiptTests(unittest.TestCase):
    def test_reviewed_file_result_and_scope(self):
        from runner_evidence import inspect_play_pilot_log
        log="2026-12-03T08:18:04.7943346Z  \x1b[32m✓\x1b[39m src/test/stem-rational-pilot.test.ts (16 tests) 11ms\nTest Files 246 passed (246)"
        r=inspect_play_pilot_log(log)
        self.assertEqual(r["file_tests"],16)
        self.assertEqual(len(r["reviewed_frozen_ids"]),3)
        self.assertFalse(r["closure_authorized"])
        for bad in (log.replace("16 tests","15 tests"),log.replace("✓","×"),
                    log+"\n✓ src/test/stem-rational-pilot.test.ts (16 tests) 11ms",log.split("\n")[0]):
            with self.subTest(log=bad),self.assertRaises(ValueError):inspect_play_pilot_log(bad)

    def test_current_pilot_survives_unavailable_historical_comparison(self):
        from unittest.mock import patch
        from runner_evidence import PLAY_PILOT_FILES
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-03T08:00:00Z"}
        def get(repo,path):
            return {"object":{"sha":SHA}} if path.startswith("git/ref") else {"total_count":1,"workflow_runs":[run]}
        current={"pilot_execution":{"status":"NATIVE_PILOT_EXECUTION_VERIFIED"}}
        with patch("runner_evidence.receipt",side_effect=[(current,{"checkout":SHA}),ValueError("historical artifact unavailable")]) as read:
            result=observe_play(SHA,get,tree=PLAY_PILOT_FILES)
            self.assertEqual(result["status"],"UNKNOWN")
            self.assertEqual(result["pilot_execution"]["status"],"NATIVE_PILOT_EXECUTION_VERIFIED")
            self.assertTrue(read.call_args_list[0].kwargs["reviewed_successor"])

    def test_unreviewed_current_producer_cannot_use_the_historical_profile(self):
        from unittest.mock import patch
        from runner_evidence import PLAY_PILOT_FILES
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-03T08:00:00Z"}
        tree=dict(PLAY_PILOT_FILES);tree["scripts/qa_m0.py"]="b"*40
        with patch("runner_evidence.receipt") as read:
            for candidate in (tree, None):
                with self.subTest(tree=candidate):
                    result=observe_play(SHA,lambda *args:{"total_count":1,"workflow_runs":[run]},tree=candidate)
                    self.assertEqual(result["status"],"UNKNOWN")
                    self.assertEqual(result["reason"],"unreviewed current M0 producer profile")
            read.assert_not_called()


    def test_individual_play_stdout_headers_are_not_file_results(self):
        import json,hashlib
        from pilot import PILOT,ADM_ID_CHECKS
        from runner_evidence import inspect_play_pilot_log
        rows=json.loads(PILOT.read_text(encoding="utf-8"))["cases"]
        log="\n".join("stdout | src/test/stem-rational-pilot.test.ts > "+c["id"]+"\nSTEM_PILOT_ID "+
            json.dumps(dict(schema=1,id=c["id"],content_hash=c["content_hash"],
                            stimulus_sha256=hashlib.sha256(c["stimulus"].encode()).hexdigest(),
                            oracle="PLAY_BIGINT_RATIONAL_V1",checks=list(ADM_ID_CHECKS["PLAY"]),
                            certification_transfer=False)) for c in rows)
        log+="\n✓ src/test/stem-rational-pilot.test.ts (16 tests) 11ms\nTest Files 246 passed (246)"
        self.assertEqual(inspect_play_pilot_log(log,individual=True)["individual_evidence"]["status"],"INDIVIDUAL_RECEIPTS_VERIFIED")
        with self.assertRaises(ValueError):inspect_play_pilot_log(log.replace("STEM_PILOT_ID ","missing ",1),individual=True)


class PlayAttemptIdentityTests(unittest.TestCase):
    def test_second_attempt_not_credited_as_first(self):
        from unittest.mock import patch
        from runner_evidence import PLAY_M0_V3_PREFLIGHT_FILES
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","conclusion":"success","created_at":"2026-12-04T12:00:00Z","run_attempt":2}
        def get(*args):return {"total_count":1,"workflow_runs":[run]}
        with patch("runner_evidence.receipt") as read:
            result=observe_play(SHA,get,tree=PLAY_M0_V3_PREFLIGHT_FILES)
            self.assertEqual(result["status"],"UNKNOWN")
            self.assertEqual(result["run_attempt"],2)
            self.assertEqual(result["run_id"],42)
            self.assertIn("attempt > 1",result["reason"])
            read.assert_not_called()


    def test_reviewed_retry_does_not_credit_first_attempt(self):
        from unittest.mock import patch
        from runner_evidence import M0_RETRY,observe_reviewed_m0_retry
        p=M0_RETRY
        run={"id":p["run"],"run_attempt":2}
        r=observe_reviewed_m0_retry(p["checkout"],run,lambda *a:{},lambda *a:b"")
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertEqual(r["retry_evidence"]["status"],"UNKNOWN")
        self.assertFalse(r.get("reuse_authorized",False))
        with patch("runner_evidence.observe_reviewed_m0_retry",return_value={"status":"UNKNOWN","retry_evidence":{"status":"ATTEMPT_PAIR_VERIFIED"}}) as read:
            from runner_evidence import PLAY_M0_V3_PREFLIGHT_FILES
            item=run|{"workflow_id":419377167,"head_sha":p["checkout"],"event":"push","head_branch":"main","status":"completed","created_at":"2026-12-04T12:00:00Z"}
            result=observe_play(p["checkout"],lambda *a:{"total_count":1,"workflow_runs":[item]},tree=PLAY_M0_V3_PREFLIGHT_FILES)
            self.assertEqual(result["status"],"UNKNOWN")
            read.assert_called_once()


class PlaySingleBufferSuccessorTests(unittest.TestCase):
    def test_cell_r4_m4_successor_preserves_exact_m0_receipt(self):
        from unittest.mock import patch
        from runner_evidence import PLAY_M0_V3_CELL_R4_FILES, PLAY_M0_V3_SHARED_REVIEW_FILES
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-14T15:40:00Z"}
        def get(*args):
            return {"object":{"sha":SHA}} if args[1].startswith("git/ref") else {"total_count":1,"workflow_runs":[run]}
        profile=PLAY_M0_V3_CELL_R4_FILES
        self.assertEqual({k:v for k,v in profile.items() if k!=".github/workflows/ci.yml"},
                         {k:v for k,v in PLAY_M0_V3_SHARED_REVIEW_FILES.items() if k!=".github/workflows/ci.yml"})
        current={"obligations":31,"actual_executions":29,"report_version":3}
        with patch("runner_evidence.receipt",side_effect=[(current,{"checkout":SHA}),({},{"checkout":"b"*40})]) as read,patch("runner_evidence.compare_primary",return_value={}) as compare:
            out=observe_play(SHA,get,tree=profile)
            self.assertTrue(read.call_args_list[0].kwargs["reviewed_successor"])
            self.assertTrue(compare.call_args.kwargs["reviewed_build_first"])
            self.assertEqual(out["status"],"PRIMARY_EXECUTION_VERIFIED")
            self.assertEqual(out["current_primary"]["actual_executions"],29)
            self.assertFalse(out["current_primary"]["reuse_authorized"])
        for path in profile:
            with self.subTest(path=path),patch("runner_evidence.receipt",side_effect=ValueError("fixture stop")) as read:
                result=observe_play(SHA,get,tree=profile|{path:"b"*40})
                self.assertEqual(result["reason"],"unreviewed current M0 producer profile")
                read.assert_not_called()

    def test_shared_review_browser_successor_selects_current_m0_and_requires_both_changes(self):
        from unittest.mock import patch
        from runner_evidence import PLAY_M0_V3_SINGLE_BUFFER_FILES

        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-10T11:02:00Z"}
        def get(*args):
            return {"object":{"sha":SHA}} if args[1].startswith("git/ref") else {"total_count":1,"workflow_runs":[run]}

        changes={".github/workflows/ci.yml":"ea37d0780f7f98df9a6dbf52e03463674a30cc23",
                 "scripts/test_qa_m0.py":"9602e1361581fae8a151743e2f282a0d9b007fc5"}
        prior=PLAY_M0_V3_SINGLE_BUFFER_FILES
        reviewed=prior|changes
        cases=[("exact successor",reviewed,True),
               ("workflow only",prior|{".github/workflows/ci.yml":changes[".github/workflows/ci.yml"]},False),
               ("test only",prior|{"scripts/test_qa_m0.py":changes["scripts/test_qa_m0.py"]},False),
               ("verifier drift",reviewed|{"scripts/verify_m0_report.py":"b"*40},False)]
        for label,tree,expected in cases:
            with self.subTest(label=label),patch("runner_evidence.receipt",side_effect=ValueError("fixture stop")) as read:
                result=observe_play(SHA,get,tree=tree)
                if expected:
                    self.assertTrue(read.call_args.kwargs["reviewed_successor"])
                    self.assertTrue(read.call_args.kwargs["individual"])
                else:
                    self.assertEqual(result["reason"],"unreviewed current M0 producer profile")
                    read.assert_not_called()

    def test_single_buffer_profile_requires_every_reviewed_blob(self):
        from runner_evidence import PLAY_M0_V3_SINGLE_BUFFER_FILES
        from unittest.mock import patch
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-09T12:40:00Z"}
        def get(*args):
            return {"object":{"sha":SHA}} if args[1].startswith("git/ref") else {"total_count":1,"workflow_runs":[run]}
        profile=PLAY_M0_V3_SINGLE_BUFFER_FILES
        with patch("runner_evidence.receipt",side_effect=[({"pilot_execution":{}},{"checkout":SHA}),({},{"checkout":"b"*40})]) as read,patch("runner_evidence.compare_primary",return_value={}) as compare:
            out=observe_play(SHA,get,tree=profile)
            self.assertTrue(read.call_args_list[0].kwargs["reviewed_successor"])
            self.assertTrue(read.call_args_list[0].kwargs["individual"])
            self.assertTrue(compare.call_args.kwargs["reviewed_build_first"])
            self.assertEqual(out["status"],"PRIMARY_EXECUTION_VERIFIED")
            self.assertFalse(out["current_primary"]["reuse_authorized"])
        for path in profile:
            with self.subTest(path=path),patch("runner_evidence.receipt",side_effect=ValueError("fixture stop")) as read:
                result=observe_play(SHA,get,tree=profile|{path:"b"*40})
                self.assertEqual(result["reason"],"unreviewed current M0 producer profile")
                read.assert_not_called()


class M0StrictReceiptTests(unittest.TestCase):
    def test_receipt_rejects_incompatible_job_or_steps_before_reading_log(self):
        from adm_evidence import PLAY,WORKFLOWS
        from runner_evidence import CURRENT_STEPS,receipt

        run={"id":42,"workflow_id":WORKFLOWS[PLAY],"status":"completed","conclusion":"success",
             "run_attempt":1,"repository":{"full_name":PLAY,"id":99},"head_sha":SHA,
             "event":"push","head_branch":"main"}
        job={"id":43,"name":"verificar","status":"completed","conclusion":"success",
             "run_id":42,"run_attempt":1,"head_sha":SHA,
             "steps":[{"name":name,"status":"completed","conclusion":"success"} for name in CURRENT_STEPS]}
        for changes in (dict(run_id=41),dict(run_attempt=2),dict(run_attempt=True),
                        dict(head_sha="b"*40),dict(status="in_progress"),dict(id=True),
                        dict(steps=job["steps"]+[job["steps"][-1]|{"conclusion":"failure"}]),
                        dict(steps=job["steps"][:-1]+[job["steps"][-1]|{"status":"in_progress"}])):
            def get(repo,path):
                if "/jobs?" in path:return {"total_count":1,"jobs":[job|changes]}
                return run
            reason="M0 step evidence mismatch" if "steps" in changes else "M0 job provenance mismatch"
            with self.subTest(changes=changes),self.assertRaisesRegex(ValueError,reason):
                receipt(42,SHA,True,get,lambda *args:self.fail("incompatible receipt must not read log"),reviewed_successor=True)

    def test_reviewed_retry_rejects_wrong_attempt_and_ambiguous_closure(self):
        from adm_evidence import PLAY,WORKFLOWS
        from runner_evidence import CURRENT_STEPS,M0_RETRY,observe_reviewed_m0_retry

        pin=M0_RETRY
        run={"id":pin["run"],"workflow_id":WORKFLOWS[PLAY],"status":"completed","conclusion":"success",
             "run_attempt":2,"repository":{"full_name":PLAY,"id":99},"head_sha":pin["checkout"],
             "event":"push","head_branch":"main"}
        first=pin["attempts"][0]
        job={"id":first["job"],"name":"verificar","status":"completed","conclusion":"failure",
             "run_id":pin["run"],"run_attempt":1,"head_sha":pin["checkout"],
             "steps":[{"name":name,"status":"completed","conclusion":"failure" if name=="Aplicar puerta de cierre M0" else "success"}
                      for name in CURRENT_STEPS]}
        duplicate=job["steps"][-1]|{"conclusion":"success"}
        for changes,reason in (({"run_attempt":2},"M0 job provenance mismatch"),
                               ({"steps":job["steps"]+[duplicate]},"M0 step evidence mismatch: Aplicar puerta de cierre M0")):
            def get(repo,path):
                if "/jobs?" in path:return {"total_count":1,"jobs":[job|changes]}
                if "/artifacts?" in path:return {"total_count":2,"artifacts":[{"id":p["artifact"]} for p in pin["attempts"]]}
                return run
            with self.subTest(reason=reason):
                result=observe_reviewed_m0_retry(pin["checkout"],run,get,lambda *args:self.fail("incompatible receipt must not read log"))
                self.assertEqual(result["retry_evidence"],{"status":"UNKNOWN","reason":reason})

    def test_authenticated_m0_archive_rejects_duplicate_keys(self):
        import io,json,zipfile,hashlib
        from runner_evidence import receipt,CURRENT_STEPS
        from adm_evidence import PLAY,WORKFLOWS
        from unittest.mock import patch
        report,verification=RunnerEvidenceTests().fixture(True)
        for bad in (None,"m0-evidence.json","m0-verification.json"):
            with self.subTest(bad=bad):
                out=io.BytesIO()
                with zipfile.ZipFile(out,"w") as z:
                    for name,value in (("m0-evidence.json",report),("m0-verification.json",verification)):
                        body=json.dumps(value)
                        if name==bad:body=body[:-1]+',"ambiguous":1,"ambiguous":2}'
                        z.writestr(name,body)
                raw=out.getvalue();digest="sha256:"+hashlib.sha256(raw).hexdigest()
                run={"id":42,"workflow_id":WORKFLOWS[PLAY],"status":"completed","conclusion":"success",
                     "run_attempt":1,"repository":{"full_name":PLAY,"id":99},"head_sha":SHA,
                     "event":"push","head_branch":"main"}
                job={"id":43,"name":"verificar","status":"completed","conclusion":"success",
                     "run_id":42,"run_attempt":1,"head_sha":SHA,
                     "steps":[{"name":name,"status":"completed","conclusion":"success"} for name in CURRENT_STEPS]}
                artifact={"id":44,"name":"m0-auditoria","expired":False,"digest":digest,
                          "workflow_run":{"id":42,"head_sha":SHA,"repository_id":99}}
                log="git log -1 --format=%H\n"+SHA+"\ntest_verify_m0_report.py\nM0 PASS; informe: m0-evidence.json\nArtifact ID 44\nSHA256 digest of uploaded artifact zip is "+digest.removeprefix("sha256:")
                def get(repo,path):
                    if "/jobs?" in path:return {"total_count":1,"jobs":[job]}
                    if "/artifacts?" in path:return {"total_count":1,"artifacts":[artifact]}
                    return run
                def fetch(repo,path):return log.encode() if path.endswith("/logs") else raw
                if bad:
                    with self.assertRaisesRegex(ValueError,"duplicate JSON"):
                        receipt(42,SHA,True,get,fetch,reviewed_successor=True)
                else:
                    result,prov=receipt(42,SHA,True,get,fetch,reviewed_successor=True)
                    self.assertEqual(result["obligations"],31)
                    self.assertEqual(prov["digest"],digest)


class ArchivedPlayComparisonTests(unittest.TestCase):
    def test_transitive_comparison_requires_exact_current_commands_and_order(self):
        from runner_evidence import PLAY_BASELINE_BRIDGE,compare_archived_play
        from copy import deepcopy
        from adm_evidence import PLAY
        p=PLAY_BASELINE_BRIDGE
        primary={"obligations":31,"report_version":3,"actual_executions":29,"commands":{"build":["bun","run","build"]},
                 "order":["build","syntax"],"vitest_seconds":160.75}
        historical={"heads":{"AP":p["checkout"],"PLAY":p["after"]["checkout"]},
            "runner_evidence":{"status":"PRIMARY_EXECUTION_VERIFIED","before":p["before"],"after":p["after"],
                "obligations":31,"before_executions":31,"after_executions":29,"removed_invocations":2,
                "scope":"M0_INTERNAL_VITEST_AND_MUTATION","reuse_authorized":False,"causal_saved_seconds":None,
                "before_vitest_seconds":145.224,"after_vitest_seconds":160.75},
            "cells":[{"repository":PLAY,"stem":"STEM-04","state":"IMPLEMENTADO","closure_authorized":True}]}
        r=compare_archived_play(historical,primary,primary|{"vitest_seconds":200},p["after"])
        self.assertEqual(r["removed_invocations"],2)
        self.assertEqual(r["after_vitest_seconds"],200)
        self.assertIsNone(r["causal_saved_seconds"])
        for field,value in (("commands",{}),("order",["syntax","build"]),("actual_executions",30),("report_version",2)):
            with self.subTest(field=field),self.assertRaises(ValueError):
                compare_archived_play(historical,primary,primary|{field:value},p["after"])
        for field,value in (("removed_invocations",1),("before",{}),("reuse_authorized",True),("after_vitest_seconds",1)):
            bad=deepcopy(historical);bad["runner_evidence"][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                compare_archived_play(bad,primary,primary,p["after"])
        with self.assertRaises(ValueError):
            compare_archived_play(historical,primary,primary,p["after"]|{"artifact_id":1})

    def test_missing_archive_only_uses_bridge_not_integrity_failure(self):
        from unittest.mock import patch
        from runner_evidence import PLAY_M0_V3_CELL_R4_FILES,HistoricalBaselineUnavailable,observe_play
        run={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,
             "status":"completed","created_at":"2026-12-14T15:40:00Z"}
        def get(repo,path):
            return {"object":{"sha":SHA}} if path.startswith("git/ref") else {"total_count":1,"workflow_runs":[run]}
        for error,expected in ((HistoricalBaselineUnavailable("gone"),True),(ValueError("digest mismatch"),False)):
            with patch("runner_evidence.receipt",side_effect=[({},{"checkout":SHA}),error]),patch("runner_evidence.recover_archived_play",return_value={"removed_invocations":2}) as recover:
                result=observe_play(SHA,get,tree=PLAY_M0_V3_CELL_R4_FILES)
                self.assertEqual(recover.called,expected)
                self.assertEqual(result["status"],"PRIMARY_EXECUTION_VERIFIED" if expected else "UNKNOWN")


class SimNativeConsolidationTests(unittest.TestCase):
    def fixture(self,shared):
        from runner_evidence import SIM_STAGES,SIM_BUILD_TAIL
        rows=[{"stage":s,"status":"PASS","exitCode":0,"durationMs":20,"error":None} for s in SIM_STAGES]
        if shared:rows[-1].update(sharedSyntaxFrom="syntax",syntaxExecutions=1,buildCommands=SIM_BUILD_TAIL)
        log="\n".join(["##[group]Run npm run qa:m0"]+["[PASS] "+s+" 0" for s in SIM_STAGES]+
                      ['ADM_SYNTAX {"checked":357,"failed":0}']*(1 if shared else 2))
        return {"module":"M0","gitSha":SHA,"ok":True,"missing":[],"failed":[],"results":rows},log

    def test_exact_native_obligations_receipt_and_fallback(self):
        from runner_evidence import inspect_sim_primary
        from copy import deepcopy
        for shared in (False,True):
            report,log=self.fixture(shared)
            result=inspect_sim_primary(report,log,SHA,shared)
            self.assertEqual(result["obligations"],7)
            self.assertEqual(result["syntax_invocations"],1 if shared else 2)
            for bad in (report|{"gitSha":"b"*40},report|{"results":report["results"][:-1]},
                        report|{"results":report["results"]+[report["results"][0]]}):
                with self.assertRaises(ValueError):inspect_sim_primary(bad,log,SHA,shared)
            with self.assertRaises(ValueError):inspect_sim_primary(report,log+'\nADM_SYNTAX {"checked":357,"failed":0}',SHA,shared)
            with self.assertRaises(ValueError):inspect_sim_primary(report,log.replace("[PASS] inventory 0",""),SHA,shared)
        report,log=self.fixture(True)
        for field,value in (("sharedSyntaxFrom",None),("syntaxExecutions",2),("buildCommands",[])):
            bad=deepcopy(report);bad["results"][-1][field]=value
            with self.assertRaises(ValueError):inspect_sim_primary(bad,log,SHA,True)

    def test_exact_sim_controls_require_executed_positives_and_negatives(self):
        from runner_evidence import inspect_sim_controls,SIM_NATIVE_CONTROLS
        from hashlib import sha256
        rows=[]
        for number,name in enumerate(SIM_NATIVE_CONTROLS,1):
            rows.extend(["# Subtest: "+name,"ok "+str(number)+" - "+name])
        rows.extend(["# tests 13","# pass 8","# fail 0","# cancelled 0","# skipped 5","# todo 0"])
        log="\n".join(rows)
        result=inspect_sim_controls(log)
        self.assertEqual(result["status"],"NATIVE_CONTROLS_VERIFIED")
        self.assertEqual(result["tap_summary"]["skipped"],5)
        self.assertEqual(len(result["cases"]),8)
        self.assertEqual(result["job_log_sha256"],sha256(log.encode()).hexdigest())
        name=SIM_NATIVE_CONTROLS[0]
        for bad in (
            log.replace("# Subtest: "+name+"\n","",1),
            log.replace("ok 1 - "+name,"not ok 1 - "+name,1),
            log.replace("ok 1 - "+name,"ok 1 - "+name+" # SKIP",1),
            log+"\nok 1 - "+name,
            log.replace("ok 2 - ","ok 1 - ",1),
            log.replace("# pass 8","# pass 13",1),
            log.replace("# fail 0","# fail 1",1),
            log.replace("# skipped 5","# skipped 0",1),
        ):
            self.assertNotEqual(bad,log)
            with self.assertRaises(ValueError):
                inspect_sim_controls(bad)




class RuntimeContextTests(unittest.TestCase):
    def test_setup_witnesses_and_ambiguity_do_not_authorize_reuse(self):
        from runner_evidence import inspect_runtime_context
        lines=[
            "Current runner version: '2.338.2'",
            "##[group]Runner Image Provisioner","Version: 20261111.635","##[endgroup]",
            "##[group]Runner Image","Image: ubuntu-26.04","Version: 20261129.15.1","##[endgroup]",
            "Download action repository 'actions/checkout@v4' (SHA:"+"a"*40+")",
            "Download action repository 'actions/setup-node@v4' (SHA:"+"b"*40+")",
            "Complete job name: verificar",
            "##[group]Environment details","node: v24.22.3","npm: 11.19.1","##[endgroup]",
            "[command]/home/runner/.bun/bin/bun --revision","1.4.5+a7733435c",
            "##[group]Run bun install --frozen-lockfile","node: v99.99.99",
        ]
        log="\n".join("2026-12-14T19:33:38.1094020Z "+l for l in lines)
        r=inspect_runtime_context(log,("node","npm","bun"))
        self.assertEqual(r["status"],"SETUP_CONTEXT_OBSERVED")
        self.assertEqual(r["observed"]["node"],"v24.22.3")
        self.assertEqual(r["observed"]["bun"],"1.4.5+a7733435c")
        self.assertEqual(r["observed"]["resolved_actions"]["actions/checkout@v4"],"a"*40)
        self.assertFalse(r["reuse_authorized"])
        self.assertFalse(r["complete_acceptance_boundary"])
        for bad in (log.replace("node: v24.22.3","node: v24.22.3\nnode: v23.1.0"),
                    log.replace("Version: 20261129.15.1","unavailable"),
                    log.replace("Complete job name: verificar","unavailable"),
                    log.replace("##[group]Run bun install --frozen-lockfile","unavailable"),
                    log.replace("1.4.5+a7733435c","unavailable")):
            self.assertEqual(inspect_runtime_context(bad,("node","npm","bun"))["status"],"PARTIAL_RUNTIME_CONTEXT")
        changed=inspect_runtime_context(log.replace("20261129.15.1","20261129.16.1"),("node","npm","bun"))
        self.assertNotEqual(changed["observed_sha256"],r["observed_sha256"])


class AdmProducerTests(unittest.TestCase):
    def test_checkout_is_scoped_to_producer(self):
        from runner_evidence import verify_archive_checkout as verify, PLAY, SIM
        cmd = "[command]/usr/bin/git log -1 --format=%H\n"
        first = "Syncing repository: "+SIM+"\n"+cmd+SHA+"\n"
        second = "Syncing repository: "+PLAY+"\n"+cmd+"b"*40+"\n"
        verify(cmd+SHA, PLAY, SHA)
        verify(first, SIM, SHA)
        verify(first+second, SIM, SHA)
        for bad in (second+first, first+first, first+second+second, first+cmd,
                    first+second.replace(PLAY, "foreign"), second, cmd+SHA+"\n"+cmd+SHA):
            with self.assertRaises(ValueError):
                verify(bad, SIM, SHA)
        with self.assertRaises(ValueError):
            verify(first+second, SIM, "b"*40)

    def test_only_strict_bounded_queue_gets_larger_limit(self):
        import hashlib, io, zipfile
        from unittest.mock import patch
        import adm_evidence as a
        name = a.PLAY_QUEUE_FILE
        def read(payload, queue=True, strict=True, extra=False, wrong=False):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
                z.writestr(name,payload)
                if extra:
                    z.writestr("other","{}")
            raw = buf.getvalue()
            digest = "sha256:"+hashlib.sha256(raw).hexdigest()
            return a.read_archive(raw, "wrong" if wrong else digest,[name],
                                  strict_adm_json=strict,play_queue=queue)
        large = b"{}"+b" "*1200
        with patch.object(a,"MAX_BYTES",1024), patch.object(a,"PLAY_QUEUE_LIMIT",2048):
            self.assertEqual(read(large), {name:{}})
            self.assertEqual(read(b"{}",queue=False), {name:{}})
            for options in (dict(extra=True),dict(queue=False),dict(strict=False),dict(wrong=True)):
                with self.assertRaises(ValueError):
                    read(large,**options)
            for bad in (large*2,b'{"a":1,"a":2}',b'{"a":NaN}'):
                with self.assertRaises(ValueError):
                    read(bad)
