import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from adm_flow import measure_run, union_seconds, overlap_seconds, span, report, PLAY, SIM, COORDINATOR, REPOS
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
