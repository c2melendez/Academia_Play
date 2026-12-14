import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from adm_flow import measure_run, union_seconds, overlap_seconds, span, report, observe, PLAY, SIM, COORDINATOR, REPOS
def at(n):return f"2026-12-01T12:00:{n:02d}Z"
def fixture(repo=PLAY,conclusion="failure"):
    r={"id":1,"run_attempt":1,"head_sha":"a"*40,"workflow_id":REPOS[repo],"repository":{"full_name":repo},"event":"pull_request","status":"completed","conclusion":conclusion,"created_at":at(0),"updated_at":at(30)}
    jobs=[{"id":i,"run_id":1,"run_attempt":1,"head_sha":"a"*40,"status":"completed","conclusion":out,"name":str(i),"started_at":at(a),"completed_at":at(b)} for i,a,b,out in [(2,3,20,"failure"),(3,5,25,"success")]]
    return r,jobs
class FlowTests(unittest.TestCase):
    def test_overlap_failure_and_queue(self):
        r,j=fixture();m=measure_run(PLAY,r,j)
        self.assertEqual(m["runner_seconds"],37)
        self.assertEqual(m["job_union_seconds"],22)
        self.assertEqual(m["failed_job_seconds"],17)
        self.assertEqual(m["time_to_first_job_seconds"],3)
        self.assertIsNone(m["academic_active_hours"])
    def test_partial_retry_excludes_jobs_carried_over_with_the_latest_attempt_number(self):
        run,jobs=fixture(conclusion="success")
        run.update(run_attempt=2,run_started_at=at(24),updated_at=at(45))
        attempt=run|{"created_at":at(25)}
        inherited=jobs[0]|{"run_attempt":2,"conclusion":"success","created_at":at(25)}
        executed=jobs[1]|{"run_attempt":2,"created_at":at(26),"started_at":at(28),"completed_at":at(43)}

        def get(repo,path):
            self.assertEqual(repo,PLAY)
            if path.startswith("actions/workflows/"):
                return {"workflow_runs":[run]}
            if path=="actions/runs/1/attempts/2/jobs?per_page=100":
                return {"total_count":2,"jobs":[inherited,executed]}
            self.assertEqual(path,"actions/runs/1/attempts/2")
            return attempt

        out=observe(PLAY,get)
        self.assertEqual(out["errors"],[])
        result,=out["runs"]
        self.assertEqual([j["job_id"] for j in result["jobs"]],[executed["id"]])
        self.assertEqual(result["time_to_first_job_seconds"],3)
        self.assertEqual(result["runner_seconds"],15)
        self.assertEqual(result["job_union_seconds"],15)
        self.assertEqual(result["inherited_jobs"],1)
        self.assertEqual(result["attempt_created_at"],at(25))
        with self.assertRaisesRegex(ValueError,"retry attempt identity"):
            measure_run(PLAY,run,[executed],attempt_run=attempt|{"run_attempt":1})
        with self.assertRaisesRegex(ValueError,"job crosses retry boundary"):
            measure_run(PLAY,run,[inherited|{"completed_at":at(27)},executed],attempt_run=attempt)
    def test_ambiguous_run_counts_once_as_unobserved_and_other_runs_keep_their_time(self):
        run,jobs=fixture()
        retry=run|{"run_attempt":2,"run_started_at":at(1)}
        sibling=run|{"id":4}
        paths=[]

        def get(repo,path):
            paths.append(path)
            if path.startswith("actions/workflows/"):
                return {"workflow_runs":[run,retry,sibling]}
            if path=="actions/runs/1/attempts/2":
                return retry
            run_id=4 if path.startswith("actions/runs/4/") else 1
            attempt=2 if "/attempts/2/" in path else 1
            return {"total_count":2,"jobs":[j|{"run_id":run_id,"run_attempt":attempt} for j in jobs]}

        out=observe(PLAY,get,limit=2)
        self.assertEqual([r["run_id"] for r in out["runs"]],[4])
        error,=out["errors"]
        self.assertEqual(error["run_id"],1)
        self.assertEqual(error["attempts"],[1,2])
        self.assertFalse(any(path.startswith("actions/runs/1/") for path in paths))
        summary=report(lambda repo:out if repo==PLAY else {"runs":[],"errors":[]})["summary"][PLAY]
        self.assertEqual(summary["coverage_status"],"PARTIAL")
        self.assertEqual(summary["unobserved_runs"],1)
        self.assertEqual(summary["runner_seconds"],37)

    def test_reject_wrong_sha_duplicate_or_outside(self):
        r,j=fixture()
        for mutation in ({**j[0],"head_sha":"b"*40},{**j[0],"id":j[1]["id"]},{**j[0],"completed_at":at(31)}):
            with self.assertRaises(ValueError):measure_run(PLAY,r,[mutation,j[1]])
    def test_overlap_not_double_counted(self):
        a=[span(at(1),at(8)),span(at(2),at(9))]
        b=[span(at(3),at(6)),span(at(4),at(7))]
        self.assertEqual(union_seconds(a),8)
        self.assertEqual(overlap_seconds(a,b),4)
    def test_independent_member_failure(self):
        def observe(repo):
            if repo==SIM:raise RuntimeError("unavailable")
            r,j=fixture(repo)
            return {"runs":[measure_run(repo,r,j)],"errors":[]}
        x=report(observe)
        self.assertIsNone(x["summary"][SIM])
        self.assertIsNone(x["adm_cross_member_runner_overlap_seconds"])
        self.assertEqual(x["summary"][PLAY]["failed_runs"],1)
        self.assertIsNone(x["summary"][COORDINATOR]["active_academic_hours"])

    def test_summary_preserves_cancelled_run_and_successful_sibling_job(self):
        run,jobs=fixture(SIM,conclusion="cancelled")
        jobs[0]["conclusion"]="cancelled"
        observation=measure_run(SIM,run,jobs)
        result=report(lambda repo:{"runs":[observation] if repo==SIM else [],"errors":[]})
        summary=result["summary"][SIM]
        self.assertEqual(summary["run_outcomes"],{"cancelled":1})
        self.assertEqual(summary["job_runner_seconds_by_outcome"],{"cancelled":17,"success":20})
        self.assertEqual(summary["non_success_run_runner_seconds"],37)
        self.assertEqual(summary["failed_job_seconds"],0)

    def test_summary_exposes_incomplete_receipt_coverage_without_losing_observed_time(self):
        run,jobs=fixture(PLAY)
        observed=measure_run(PLAY,run,jobs)
        missing={"run_id":99,"status":"UNKNOWN","reason":"incomplete jobs page"}

        def sample(repo):
            if repo==PLAY:return {"runs":[observed],"errors":[missing]}
            if repo==SIM:return {"runs":[],"errors":[missing]}
            sibling,sibling_jobs=fixture(repo)
            return {"runs":[measure_run(repo,sibling,sibling_jobs)],"errors":[]}

        summaries=report(sample)["summary"]
        self.assertEqual(summaries[PLAY]["coverage_status"],"PARTIAL")
        self.assertEqual(summaries[PLAY]["observed_runs"],1)
        self.assertEqual(summaries[PLAY]["unobserved_runs"],1)
        self.assertEqual(summaries[PLAY]["runner_seconds"],37)
        self.assertEqual(summaries[SIM],{"coverage_status":"UNKNOWN","observed_runs":0,"unobserved_runs":1})
        self.assertEqual(summaries[COORDINATOR]["coverage_status"],"COMPLETE_SAMPLE")

    def test_cross_member_overlap_distinguishes_disjoint_partial_and_zero_windows(self):
        play,pjobs=fixture(PLAY)
        sim,sjobs=fixture(SIM)
        p=measure_run(PLAY,play,pjobs)
        def result(s,errors=()):
            return report(lambda repo: {"runs":[p] if repo==PLAY else [s] if repo==SIM else [],
                                        "errors":list(errors) if repo==SIM else []})
        # Two complete samples with disjoint time envelopes cannot measure concurrency.
        later=sim|{"created_at":at(30),"updated_at":at(59)}
        latejobs=[j|{"started_at":at(35),"completed_at":at(45)} for j in sjobs]
        disjoint=result(measure_run(SIM,later,latejobs))
        self.assertEqual(disjoint["adm_cross_member_overlap_coverage"],"NO_COMMON_WINDOW")
        self.assertIsNone(disjoint["adm_cross_member_runner_overlap_seconds"])
        self.assertIsNone(disjoint["adm_cross_member_common_window_seconds"])
        # Positive overlap from incomplete observations is not a complete measurement.
        overlap=result(measure_run(SIM,sim,sjobs),[{"run_id":99,"status":"UNKNOWN"}])
        self.assertEqual(overlap["adm_cross_member_overlap_coverage"],"PARTIAL")
        self.assertEqual(overlap["adm_cross_member_runner_overlap_seconds"],22)
        self.assertEqual(overlap["adm_cross_member_common_window_seconds"],22)
        # Touching boundaries do not establish a positive common window.
        boundary=sim|{"created_at":at(25),"updated_at":at(59)}
        boundaryjobs=[j|{"started_at":at(25),"completed_at":at(45)} for j in sjobs]
        touching=result(measure_run(SIM,boundary,boundaryjobs))
        self.assertEqual(touching["adm_cross_member_overlap_coverage"],"NO_COMMON_WINDOW")
        self.assertIsNone(touching["adm_cross_member_runner_overlap_seconds"])
        # Overlapping envelopes can have no concurrent jobs.
        p_gap=measure_run(PLAY,play,[pjobs[0]|{"started_at":at(1),"completed_at":at(4)},pjobs[1]|{"started_at":at(20),"completed_at":at(25)}])
        s_gap=measure_run(SIM,sim,[sjobs[0]|{"started_at":at(6),"completed_at":at(10)},sjobs[1]|{"started_at":at(12),"completed_at":at(16)}])
        zero=report(lambda repo:{"runs":[p_gap] if repo==PLAY else [s_gap] if repo==SIM else [],"errors":[]})
        self.assertEqual(zero["adm_cross_member_overlap_coverage"],"COMPLETE_SAMPLE")
        self.assertEqual(zero["adm_cross_member_runner_overlap_seconds"],0)
        self.assertEqual(zero["adm_cross_member_common_window_seconds"],10)

class PublicationFlowTests(unittest.TestCase):
    def audit_fixture(self):
        def observation(checkout,run):
            return {"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","provider":"GITHUB_PAGES",
                    "status":"PAGES_NATIVE_CI_AND_MARKER_SHA_MATCH","current_live_verified":True,
                    "checkout":checkout,"certification_transfer":False,"closure_authorized":False,
                    "run_id":run,"pages_run":run+1,"pages_attempt":1,"deploy_job":run+2}
        a,b="a"*40,"b"*40
        return {"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","observed_at":at(30),
                "heads":{"PLAY":a,"SIM":b},"errors":{},
                "adm_pages_publication":{"PLAY":observation(a,10),"SIM":observation(b,20)}}

    def test_flow_consumes_both_exact_publications_without_inferring_productivity(self):
        r=report(lambda _:{"runs":[],"errors":[]},publication_audit=self.audit_fixture())["adm_publication_snapshot"]
        self.assertEqual(r["verified_members"],2)
        self.assertEqual(r["unknown_members"],0)
        self.assertEqual(r["members"][PLAY]["checkout"],"a"*40)
        self.assertEqual(r["members"][SIM]["pages_run"],21)
        for key in ("accepted_positions","published_positions","conversion_rate","causal_savings_seconds"):
            self.assertIsNone(r[key])
        self.assertFalse(r["closure_authorized"])

    def test_unknown_and_mismatched_member_never_count_as_verified(self):
        from adm_flow import publication_snapshot
        self.assertEqual(publication_snapshot(None)["unknown_members"],2)
        for field,value in (("checkout","b"*40),("current_live_verified",False),
                            ("provider","RENDER"),("run_id",True),("pages_run",10),
                            ("certification_transfer",True),("closure_authorized",True)):
            a=self.audit_fixture();a["adm_pages_publication"]["PLAY"][field]=value
            r=publication_snapshot(a)
            self.assertIsNone(r["members"][PLAY]["technical_publication_verified"])
            self.assertEqual(r["verified_members"],1)
        a=self.audit_fixture();a["errors"]["PLAY_RUNS"]="unavailable"
        self.assertEqual(publication_snapshot(a)["verified_members"],1)
        a=self.audit_fixture();a["adm_pages_publication"]["SIM"]["pages_run"]=11
        self.assertEqual(publication_snapshot(a)["unknown_members"],2)
        a=self.audit_fixture();a["authority"]="UNREVIEWED"
        self.assertEqual(publication_snapshot(a)["unknown_members"],2)
