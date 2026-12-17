"""Regression tests for the advisory ADM artifact collector."""
import hashlib
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from adm_evidence import PLAY,SIM,SCOPE,IDENTITY,WORKFLOWS,JOBS,FILES,project,screen,read_archive,observe_member,capture,windows,history_windows,play_macro,sim_macro,ci_step_profile
from pace import summarize

SHA="1"*40
def identity(repo,ids):
    return {"schema":1,"repository":repo,"scope":SCOPE,"checkout":SHA,"identity_revision":IDENTITY,
            "status":"SCREEN_ONLY","records":[{"id":i,"prompt_sha256":"a"*64,"stimulus_sha256":"b"*64,"correct":"must not escape"} for i in ids]}

def payload(repo):
    if repo==PLAY:
        ids=[f"p{i}" for i in range(450)]
        entries=[{"id":i,"queue":"EVIDENCIA_VIGENTE" if n==0 else "REVISION_SEMANTICA","content_sha256":"c"*64,
                  "live_content_sha256":"c"*64,"reasons":[] if n==0 else ["NO_PASS_RECORD"],"ledger":"ledger.json" if n==0 else None} for n,i in enumerate(ids)]
        return {"phuma-pair-operations-index.json":identity(repo,ids),
                "qa-rdg-work-queue.json":{"fronts":[{"block_id":SCOPE,"scope":{"area":"matematicas","topic":"Aritmética","subtopic":"Operaciones"},"entries":entries,"counts":{"selected":450,"registered_pass":1,"new_pass":0,"reusable":1,"review":449,"revalidation":0}}]}}
    ids=["s0","s1"]
    return {"phuma-pair-baseline.json":{},"phuma-pair-operations-index.json":identity(repo,ids),"phuma-certification-continuity.json":{"schema":1,"checkout":SHA,
        "semanticPromotionAuthorized":False,"counts":{"selected":2,"semantic_pass":0},"entries":[{"id":i,"area":"matematicas","topic":"Aritmética","subtopic":"Operaciones",
        "semantic_status":"REVIEW","technical_check":"REUSE_VERIFIED_CHECK"} for i in ids]}}

def archive(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(zipfile.ZipInfo(name,date_time=(2026,11,28,0,0,0)),json.dumps(data))
    return b.getvalue()

def provider(repo,mutate=None):
    raw={};meta={}
    for n,(name,wanted) in enumerate(FILES[repo].items(),1):
        raw[n]=archive({k:payload(repo)[k] for k in wanted})
        meta[name]={"id":n,"name":name,"expired":False,"digest":"sha256:"+hashlib.sha256(raw[n]).hexdigest(),
                    "created_at":"2026-11-28T00:00:30Z",
                    "workflow_run":{"id":10,"head_sha":SHA,"repository_id":99}}
    run={"id":10,"head_sha":SHA,"head_branch":"main","event":"push","workflow_id":WORKFLOWS[repo],"repository":{"full_name":repo},
         "created_at":"2026-11-28T00:00:00Z","status":"completed","conclusion":"success","run_attempt":1}
    job={"id":20,"name":JOBS[repo][0],"run_id":10,"run_attempt":1,"head_sha":SHA,
         "status":"completed","conclusion":"success","started_at":"2026-11-28T00:00:10Z",
         "completed_at":"2026-11-28T00:01:00Z",
         "steps":[{"name":n,"conclusion":"success"} for n in JOBS[repo][1]]}
    if mutate:mutate(run,job,meta,raw)
    def get(r,path):
        if path=="":return {"full_name":r,"default_branch":"main","id":99}
        if path=="git/ref/heads/main":return {"object":{"sha":SHA}}
        if path.startswith("actions/workflows/"):return {"total_count":1,"workflow_runs":[run]}
        if "/jobs?" in path:return {"total_count":1,"jobs":[job]}
        if "/artifacts?" in path:
            from urllib.parse import parse_qs,urlsplit
            name=parse_qs(urlsplit(path).query)["name"][0]
            rows=meta[name] if isinstance(meta[name],list) else [meta[name]]
            return {"total_count":len(rows),"artifacts":rows}
        raise AssertionError(path)
    def fetch(r,path):return raw[int(path.split("/")[-2])]
    return get,fetch

class AdmEvidenceTest(unittest.TestCase):
    def test_projection_and_screen(self):
        a=project(PLAY,SHA,payload(PLAY),{});b=project(SIM,SHA,payload(SIM),{})
        self.assertEqual((a["denominator"],a["accepted_ids"]),(450,["p0"]))
        self.assertEqual((b["denominator"],b["accepted_ids"],b["counts"]["numeric_checks_reusable"]),(2,[],2))
        self.assertNotIn("correct",a["identity"][0])
        self.assertFalse(screen(a,b)["semantic_originality_verified"])
        self.assertEqual(len(screen(a,b)["matches"]["stimulus_sha256"]),1)
    def test_fail_closed(self):
        d=payload(PLAY);d["qa-rdg-work-queue.json"]["fronts"][0]["entries"][0]["live_content_sha256"]="d"*64
        with self.assertRaises(ValueError):project(PLAY,SHA,d,{})
        d=payload(SIM);d["phuma-certification-continuity.json"]["entries"][0]["semantic_status"]="PASS_SEMANTIC"
        with self.assertRaises(ValueError):project(SIM,SHA,d,{})
        d=payload(SIM);d["phuma-pair-operations-index.json"]["checkout"]="2"*40
        with self.assertRaises(ValueError):project(SIM,SHA,d,{})
    def test_provider_success(self):
        for repo in (PLAY,SIM):
            get,fetch=provider(repo)
            r=observe_member(repo,get,fetch)
            self.assertEqual(r["provenance"]["run_id"],10)
            self.assertEqual(r["checkout"],SHA)
    def test_provider_rejects_wrong_run_and_missing_step(self):
        for mutate in (lambda r,j,m,z:r.update(event="pull_request"),lambda r,j,m,z:r.update(run_attempt=2),
                       lambda r,j,m,z:j["steps"][0].update(conclusion="skipped"),
                       lambda r,j,m,z:next(iter(m.values()))["workflow_run"].update(head_sha="2"*40),
                       lambda r,j,m,z:z.update({1:b"tampered"})):
            get,fetch=provider(PLAY,mutate)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):observe_member(PLAY,get,fetch)
    def test_producer_job_requires_exact_run_attempt_and_checkout_before_reading_artifacts(self):
        mutations=(dict(run_id=11),dict(run_attempt=2),dict(run_attempt=True),
                   dict(head_sha="2"*40),dict(id=True),dict(status="in_progress"))
        for repo in (PLAY,SIM):
            for changes in mutations:
                raw_get,_=provider(repo,lambda r,j,m,z:j.update(changes))
                def get(member,path):
                    self.assertNotIn("/artifacts?",path,"jobs must match before reading artifact metadata")
                    return raw_get(member,path)
                with self.subTest(repo=repo,changes=changes),self.assertRaisesRegex(ValueError,"producer job provenance"):
                    observe_member(repo,get,lambda *args:self.fail("mismatched job must not read archive"))

        get,fetch=provider(PLAY,lambda r,j,m,z:j.update(run_attempt=2))
        result=capture(lambda repo:observe_member(repo,get,fetch) if repo==PLAY else observe_member(repo,*provider(repo)))
        self.assertEqual(set(result["members"]),{SIM})
        self.assertEqual(result["errors"][PLAY]["status"],"UNKNOWN")

    def test_successful_retry_uses_only_artifacts_created_by_exact_job_attempt(self):
        def retry(run,job,meta,raw):
            run["run_attempt"]=2
            job.update(run_attempt=2,started_at="2026-11-28T00:02:00Z",
                       completed_at="2026-11-28T00:03:00Z")
            for name in list(meta):
                first=dict(meta[name],created_at="2026-11-28T00:00:30Z")
                second=dict(meta[name],id=meta[name]["id"]+100,
                            created_at="2026-11-28T00:02:30Z")
                meta[name]=[first,second]
                raw[second["id"]]=raw[first["id"]]

        get,fetch=provider(PLAY,retry)
        result=observe_member(PLAY,get,fetch)
        self.assertEqual(result["provenance"]["attempt"],2)
        self.assertEqual([a["id"] for a in result["provenance"]["artifacts"]],
                         [101,102])

    def test_retry_rejects_missing_ambiguous_or_unverifiable_attempt_artifacts(self):
        def base_retry(run,job,meta,raw):
            run["run_attempt"]=2
            job.update(run_attempt=2,started_at="2026-11-28T00:02:00Z",
                       completed_at="2026-11-28T00:03:00Z")
            for name in list(meta):
                first=dict(meta[name],created_at="2026-11-28T00:00:30Z")
                second=dict(meta[name],id=meta[name]["id"]+100,
                            created_at="2026-11-28T00:02:30Z")
                meta[name]=[first,second]
                raw[second["id"]]=raw[first["id"]]

        def outside(run,job,meta,raw):
            base_retry(run,job,meta,raw)
            for rows in meta.values():
                rows[1]["created_at"]="2026-11-28T00:03:01Z"

        def ambiguous(run,job,meta,raw):
            base_retry(run,job,meta,raw)
            for rows in meta.values():
                third=dict(rows[1],id=rows[1]["id"]+100,
                           created_at="2026-11-28T00:02:40Z")
                rows.append(third)
                raw[third["id"]]=raw[rows[1]["id"]]

        def unverifiable(run,job,meta,raw):
            base_retry(run,job,meta,raw)
            for rows in meta.values():
                rows[1]["created_at"]="not-a-timestamp"

        for mutate in (outside,ambiguous,unverifiable):
            get,fetch=provider(PLAY,mutate)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                observe_member(PLAY,get,fetch)

    def test_active_producer_is_not_failed_or_accepted(self):
        from adm_evidence import checked_active_producer
        for repo in (PLAY,SIM):
            for status in ("queued","in_progress","waiting"):
                with self.subTest(repo=repo,status=status):
                    get,fetch=provider(repo,lambda r,j,m,z:r.update(status=status,conclusion=None))
                    def observe(member):
                        if member==repo:
                            return observe_member(member,get,lambda *args:self.fail("pending must not read archive"))
                        g,f=provider(member)
                        return observe_member(member,g,f)
                    result=capture(observe)
                    err=result["errors"][repo]
                    self.assertEqual(err["status"],"UNKNOWN")
                    self.assertTrue(checked_active_producer(repo,SHA,err["active_producer"]))
                    self.assertNotIn(repo,result["members"])
                    self.assertEqual(len(result["members"]),1)
            for mutation in (dict(status="completed",conclusion="failure"),
                             dict(status="queued",conclusion="success"),
                             dict(status="queued",conclusion=None,run_attempt=True)):
                get,fetch=provider(repo,lambda r,j,m,z:r.update(**mutation))
                with self.assertRaises(ValueError):observe_member(repo,get,fetch)
                result=capture(lambda member:observe_member(member,get,fetch) if member==repo else project(member,SHA,payload(member),{}))
                self.assertNotIn("active_producer",result["errors"][repo])

    def test_failed_current_producer_preserves_diagnostic_run_without_opening_artifacts(self):
        for conclusion in ("failure","cancelled","timed_out"):
            with self.subTest(conclusion=conclusion):
                raw_get,_=provider(PLAY,lambda r,j,m,z:r.update(conclusion=conclusion,run_attempt=2))
                def get(repo,path):
                    self.assertNotIn("/artifacts?",path)
                    self.assertNotIn("/jobs?",path)
                    return raw_get(repo,path)
                def observe(repo):
                    if repo==PLAY:return observe_member(repo,get,lambda *args:self.fail("failed run must not read archive"))
                    return observe_member(repo,*provider(repo))
                result=capture(observe)
                self.assertEqual(set(result["members"]),{SIM})
                self.assertEqual(result["errors"][PLAY]["status"],"UNKNOWN")
                self.assertEqual(result["errors"][PLAY]["unsuccessful_producer"],{
                    "authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","repository":PLAY,"checkout":SHA,
                    "workflow_id":WORKFLOWS[PLAY],"run_id":10,"attempt":2,"conclusion":conclusion,"action":"DIAGNOSE"})

        raw_get,fetch=provider(PLAY,lambda r,j,m,z:r.update(conclusion="failure"))
        resolved=[]
        def moved(repo,path):
            if path=="git/ref/heads/main":
                resolved.append(path)
                if len(resolved)>1:return {"object":{"sha":"2"*40}}
            return raw_get(repo,path)
        result=capture(lambda repo:observe_member(repo,moved,fetch) if repo==PLAY else observe_member(repo,*provider(repo)))
        self.assertNotIn("unsuccessful_producer",result["errors"][PLAY])

    def test_archive_digest_and_member(self):
        raw=archive({"a.json":{"value":1}})
        digest="sha256:"+hashlib.sha256(raw).hexdigest()
        self.assertEqual(read_archive(raw,digest,["a.json"]),{"a.json":{"value":1}})
        with self.assertRaises(ValueError):read_archive(raw,digest,["missing.json"])
        with self.assertRaises(ValueError):read_archive(raw,"sha256:"+"0"*64,["a.json"])
    def test_adm_archive_rejects_ambiguous_json_without_changing_other_readers(self):
        def pack(name,body):
            out=io.BytesIO()
            with zipfile.ZipFile(out,"w") as z:z.writestr(name,body)
            raw=out.getvalue()
            return raw,"sha256:"+hashlib.sha256(raw).hexdigest()
        for body in ('{"authority":"bad","authority":"good"}',
                     '{"nested":{"id":"a","id":"b"}}',
                     '{"seconds":NaN}','{"seconds":Infinity}',
                     '{"seconds":-Infinity}','{"seconds":1e999}'):
            with self.subTest(body=body):
                raw,digest=pack("receipt.json",body)
                self.assertIn("receipt.json",read_archive(raw,digest,["receipt.json"]))
                with self.assertRaises(ValueError):
                    read_archive(raw,digest,["receipt.json"],strict_adm_json=True)
        raw,digest=pack("receipt.json",'{"nested":{"id":"a"},"seconds":0.25}')
        self.assertEqual(read_archive(raw,digest,["receipt.json"],strict_adm_json=True),
                         {"receipt.json":{"nested":{"id":"a"},"seconds":0.25}})
        # Through the actual native observer, a valid digest cannot rescue an
        # ambiguous mandatory receipt; a valid sibling remains observable.
        for repo in (PLAY,SIM):
            artifact_name=next(iter(FILES[repo]))
            wanted=FILES[repo][artifact_name]
            def mutate(run,job,meta,blobs):
                out=io.BytesIO()
                with zipfile.ZipFile(out,"w") as z:
                    for name in wanted:
                        value=json.dumps(payload(repo)[name])
                        if name==wanted[0]:value=value[:-1]+',"schema":1,"schema":1}'
                        z.writestr(name,value)
                raw=out.getvalue();aid=meta[artifact_name]["id"]
                blobs[aid]=raw;meta[artifact_name]["digest"]="sha256:"+hashlib.sha256(raw).hexdigest()
            get,fetch=provider(repo,mutate)
            with self.assertRaisesRegex(ValueError,"duplicate JSON"):
                observe_member(repo,get,fetch)
            result=capture(lambda member:observe_member(member,get,fetch) if member==repo else
                           observe_member(member,*provider(member)))
            self.assertNotIn(repo,result["members"])
            self.assertEqual(len(result["members"]),1)
            self.assertEqual(result["errors"][repo]["status"],"UNKNOWN")
        # Optional malformed content is isolated, not admitted.
        required="phuma-certification-continuity.json"
        optional="adm-r184-live-projection.json"
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as z:
            z.writestr(required,'{"schema":1}')
            z.writestr(optional,'{"new_pass":1,"new_pass":0}')
        raw=out.getvalue();digest="sha256:"+hashlib.sha256(raw).hexdigest()
        errors={}
        self.assertEqual(read_archive(raw,digest,[required],optional_errors=errors,
                         strict_adm_json=True),{required:{"schema":1}})
        self.assertIn(optional,errors)

    def test_partial_provider_does_not_create_pass(self):
        def observe(repo):
            if repo==SIM:raise ValueError("no current push run")
            return project(repo,SHA,payload(repo),{})
        r=capture(observe)
        self.assertEqual(set(r["members"]),{PLAY})
        self.assertIsNone(r["pair_screen"]);self.assertEqual(r["errors"][SIM]["status"],"UNKNOWN")
    def test_concurrent_observation_preserves_sibling_and_separate_timing(self):
        from threading import Barrier
        barrier=Barrier(2)
        def observe(repo):
            barrier.wait(timeout=5)
            if repo==SIM:raise ValueError("member blocked")
            return project(repo,SHA,payload(repo),{})
        result=capture(observe)
        self.assertEqual(set(result["members"]),{PLAY})
        self.assertEqual(result["errors"][SIM]["reason"],"member blocked")
        self.assertGreaterEqual(result["observation_seconds"][PLAY],0)
        self.assertNotIn("observation_seconds",result["members"][PLAY])
        self.assertIsNone(result["pair_screen"])

    def test_wrong_member_identity_is_isolated_before_receipts(self):
        for bad in (PLAY,SIM):
            for sibling_unavailable in (False,True):
                with self.subTest(bad=bad,sibling_unavailable=sibling_unavailable):
                    sibling=SIM if bad==PLAY else PLAY
                    def observe(repo):
                        if repo==sibling and sibling_unavailable:
                            raise ValueError("no current push run")
                        row=project(repo,SHA,payload(repo),{})
                        if repo==bad:
                            row["repository"]=sibling
                            row["contractual_adm"]={"bogus":True}
                            row["ci_profile"]={"bogus":True}
                        return row
                    result=capture(observe)
                    self.assertNotIn(bad,result["members"])
                    self.assertNotIn(bad,result["ci_profiles"])
                    self.assertNotIn(bad,result["contractual_adm"]["member_observations"])
                    self.assertEqual(result["errors"][bad]["reason"],"member identity mismatch")
                    self.assertEqual(set(result["members"]),set() if sibling_unavailable else {sibling})
                    self.assertIsNone(result["pair_screen"])
                    self.assertIsNone(result["pair_screen_error"])

    def test_incompatible_pair_screen_preserves_local_observations(self):
        from unittest.mock import patch
        from adm_evidence import observation_summary
        def observe(repo):
            return project(repo,SHA,payload(repo),{})
        with patch("adm_evidence.screen",side_effect=ValueError("identity revisions differ")):
            result=capture(observe)
        self.assertEqual(set(result["members"]),{PLAY,SIM})
        self.assertEqual(result["errors"],{})
        self.assertEqual(result["members"][PLAY]["accepted_ids"],["p0"])
        self.assertEqual(result["members"][SIM]["accepted_ids"],[])
        self.assertIsNone(result["pair_screen"])
        self.assertEqual(result["pair_screen_error"],{"status":"UNKNOWN","reason":"identity revisions differ"})
        self.assertIsNone(result["contractual_adm"]["combined_certified"])
        summary=observation_summary(result)
        self.assertIsNone(summary["exact_matches"])
        self.assertEqual(summary["pair_screen_error"],result["pair_screen_error"])

    def calendar_capture(self,hour):
        def observe(repo):
            get,fetch=provider(repo)
            return observe_member(repo,get,fetch)
        row=capture(observe)
        row["observed_at"]=f"2026-11-28T{hour:02d}:00:00Z"
        return row

    def test_distinct_publication_windows_does_not_count_same_sha_or_bridge_missing(self):
        from adm_evidence import distinct_publication_windows
        a,b,c,d=[self.calendar_capture(h) for h in range(4)]
        for n,row in enumerate((c,d),2):
            row["members"][PLAY]["checkout"]=str(n)*40
            row["members"][PLAY]["provenance"].update(run_id=10+n,job_id=1000+(10+n))
        result=distinct_publication_windows([a,b,c,d])
        self.assertEqual(len(result),2)
        self.assertTrue(all(w["repository"]==PLAY and w["before_sha"]!=w["after_sha"] for w in result))
        self.assertTrue(all("active_hours" not in w for w in result))
        del c["members"][PLAY]
        c["errors"][PLAY]={"status":"UNKNOWN"}
        self.assertFalse(distinct_publication_windows([a,b,c,d]))

    def test_automatic_pace_reads_bound_historical_artifact(self):
        from adm_evidence import COORDINATOR, COORDINATOR_WORKFLOW, automatic_pace, prior_captures
        old=self.calendar_capture(0);new=self.calendar_capture(1)
        new["members"][PLAY]["checkout"]="2"*40
        new["members"][PLAY]["provenance"].update(run_id=11,job_id=1000+(11))
        new["members"][PLAY]["accepted_ids"]=["p0","p1"]
        raw=archive({"stem-adm-observation.json":old})
        run={"id":9,"head_sha":"3"*40,"head_branch":"main","event":"push","status":"completed","conclusion":"success","run_attempt":1,"workflow_id":COORDINATOR_WORKFLOW,"repository":{"full_name":COORDINATOR},"created_at":"2026-11-27T23:59:00Z","updated_at":"2026-11-28T00:01:00Z"}
        artifact={"id":5,"name":"stem-adm-observation","expired":False,"digest":"sha256:"+hashlib.sha256(raw).hexdigest(),"workflow_run":{"id":9,"head_sha":"3"*40,"repository_id":99}}
        def get(repo,path):
            self.assertEqual(repo,COORDINATOR)
            if path=="":return {"id":99}
            if path.startswith("actions/runs?"):return {"workflow_runs":[run]}
            if "/artifacts?" in path:return {"total_count":1,"artifacts":[artifact]}
            raise AssertionError(path)
        def fetch(repo,path):return raw
        report=automatic_pace(new,get,fetch)
        self.assertEqual(report["authenticated_prior_captures"],1)
        self.assertEqual(report["distinct_publication_windows"][PLAY],1)
        self.assertEqual(next(x for x in report["members"] if x["repository"]==PLAY)["net"],1)
        artifact["digest"]="sha256:"+"0"*64
        captures,errors=prior_captures(get,fetch)
        self.assertEqual(captures,[]);self.assertEqual(len(errors),1)

    def test_history_boundary_keeps_only_authenticated_chronological_suffix(self):
        from adm_evidence import COORDINATOR,COORDINATOR_WORKFLOW,prior_captures,automatic_pace
        from copy import deepcopy
        def stamp(hour):return f"2026-11-28T{hour:02d}:00:00Z"
        def entry(run_id,created,observed,artifact_id=None):
            row=self.calendar_capture(observed)
            row["members"][PLAY]["checkout"]=str(run_id)*40
            row["members"][PLAY]["provenance"].update(run_id=10+run_id,job_id=1000+(10+run_id))
            raw=archive({"stem-adm-observation.json":row})
            run={"id":run_id,"head_sha":str(run_id)*40,"head_branch":"main",
                 "event":"push","status":"completed","conclusion":"success","run_attempt":1,
                 "workflow_id":COORDINATOR_WORKFLOW,"repository":{"full_name":COORDINATOR},
                 "created_at":stamp(created),"updated_at":stamp(8)}
            artifact={"id":artifact_id if artifact_id is not None else 100+run_id,
                      "name":"stem-adm-observation","expired":False,
                      "digest":"sha256:"+hashlib.sha256(raw).hexdigest(),
                      "workflow_run":{"id":run_id,"head_sha":run["head_sha"],"repository_id":99}}
            return run,artifact,raw,row
        newest=entry(3,3,4)
        good_older=entry(2,2,3)
        oldest=entry(1,1,2)
        current=entry(4,4,6)[3]
        def provider_for(entries):
            by_run={e[0]["id"]:e for e in entries}
            by_artifact={e[1]["id"]:e for e in entries}
            def get(repo,path):
                if path=="":return {"id":99}
                if path.startswith("actions/runs?"):return {"workflow_runs":[e[0] for e in entries]}
                return {"total_count":1,"artifacts":[by_run[int(path.split("/")[2])][1]]}
            def fetch(repo,path):return by_artifact[int(path.split("/")[-2])][2]
            return get,fetch
        get,fetch=provider_for([newest,good_older,oldest])
        rows,errors=prior_captures(get,fetch,before_observed=current["observed_at"])
        self.assertEqual([r["observed_at"] for r in rows],[stamp(2),stamp(3),stamp(4)])
        self.assertEqual(errors,[])
        for invalid,reason in (
            (entry(2,2,5),"nonchronological coordinator history boundary"),
            (entry(2,2,4),"nonchronological coordinator history boundary"),
            (newest,"duplicate coordinator history run"),
            (entry(2,2,3,103),"duplicate coordinator history artifact"),
        ):
            # Keep the newest artifact bytes even in the duplicate-ID fixture.
            get,fetch=provider_for([invalid,oldest,newest])
            with self.subTest(reason=reason):
                rows,errors=prior_captures(get,fetch,before_observed=current["observed_at"])
                self.assertEqual([r["observed_at"] for r in rows],[stamp(4)])
                self.assertEqual(errors[0]["reason"],reason)
                report=automatic_pace(current,get,fetch)
                self.assertEqual(report["authenticated_prior_captures"],1)
                self.assertEqual(report["distinct_publication_windows"][PLAY],1)
                self.assertEqual(report["history_errors"][0]["reason"],reason)
        get,fetch=provider_for([entry(3,3,6),good_older,oldest])
        report=automatic_pace(current,get,fetch)
        self.assertEqual(report["authenticated_prior_captures"],0)
        self.assertEqual(report["distinct_publication_windows"][PLAY],0)
        self.assertEqual(report["history_errors"][0]["reason"],"nonchronological coordinator history boundary")

    def test_same_checkout_calendar_stall_and_no_active_time(self):
        a,b,c=[self.calendar_capture(h) for h in (0,1,2)]
        data=history_windows([a,b,c])
        self.assertEqual(len(data),4)
        self.assertTrue(all(w["before_sha"]==w["after_sha"] and w["accepted_before"]==w["accepted_after"] and "active_hours" not in w and "mapping_sha256" not in w for w in data))
        result=summarize({"windows":data})
        self.assertTrue(all(r["decision"]=="DIAGNOSE" and r["signals"]==["STALLED"] and r["rate_wall"]==0 and r["rate_active"] is None for r in result["members"]))
        self.assertEqual(result["pairs"][0]["decision"],"REVIEW_MAPPING_OR_TIME")

    def test_history_keeps_three_positive_windows_for_baseline(self):
        rows=[self.calendar_capture(h) for h in range(5)]
        for n,snapshot in enumerate(rows):
            row=snapshot["members"][PLAY]
            row["checkout"]=str(n+1)*40
            row["provenance"].update(run_id=10+n,job_id=1000+(10+n))
            row["accepted_ids"]=[f"p{i}" for i in range(1+min(n,3))]
        report=summarize({"windows":history_windows(rows)})
        play=next(r for r in report["members"] if r["repository"]==PLAY)
        self.assertEqual(play["baseline"],1)
        self.assertIn("BELOW_BASELINE",play["signals"])

    def test_capture_rejects_duplicate_time_and_contradictions(self):
        a=self.calendar_capture(0);b=self.calendar_capture(1)
        with self.assertRaises(ValueError):windows(a,a)
        with self.assertRaises(ValueError):windows(b,a)
        for alter in (
            lambda r:r.update(accepted_ids=["p0","p1"]),
            lambda r:r.update(accepted_ids=["outside"]),
            lambda r:r.update(accepted_ids=["p0","p0"]),
            lambda r:r.update(cohort_sha256="d"*64),
            lambda r:r.update(repository=SIM),
            lambda r:r.update(checkout="2"*40),
            lambda r:r["provenance"].update(attempt=2),
            lambda r:r["provenance"]["artifacts"][0].update(digest="bad"),
        ):
            b=self.calendar_capture(1);alter(b["members"][PLAY])
            with self.subTest(alter=alter),self.assertRaises(ValueError):windows(a,b)

    def test_missing_member_breaks_only_its_history(self):
        a,b,c,d=[self.calendar_capture(h) for h in range(4)]
        del b["members"][PLAY]
        b["errors"][PLAY]={"status":"UNKNOWN","reason":"unavailable"}
        data=history_windows([a,b,c,d])
        self.assertEqual(sum(w["repository"]==PLAY for w in data),1)
        self.assertEqual(sum(w["repository"]==SIM for w in data),3)
        self.assertEqual(next(r for r in summarize({"windows":data})["members"] if r["repository"]==PLAY)["decision"],"MEASURE")

    def test_cohort_change_resets_history(self):
        a,b,c=[self.calendar_capture(h) for h in range(3)]
        for index,snapshot in enumerate((b,c),2):
            row=snapshot["members"][SIM]
            row["checkout"]=str(index)*40
            row["provenance"].update(run_id=10+index,job_id=1000+(10+index))
            row["identity"].pop()
            row["denominator"]=1
            from adm_evidence import hash_json
            row["cohort_sha256"]=hash_json({"scope":SCOPE,"criterion":"PASS_SEMANTIC","repository":SIM,"ids":["s0"]})
        data=history_windows([a,b,c])
        self.assertEqual(sum(w["repository"]==SIM for w in data),1)
        self.assertEqual(sum(w["repository"]==PLAY for w in data),2)


    def test_macro_legacy_is_lower_bound_not_global_zero(self):
        row=project(PLAY,SHA,payload(PLAY),{})
        self.assertEqual(row["macro"]["confirmed_minimum"],1)
        self.assertIsNone(row["macro"]["certified"])
        self.assertEqual(row["macro"]["denominator"],40500)
        sim=project(SIM,SHA,payload(SIM),{})
        self.assertIsNone(sim["macro"]["denominator"])
        self.assertEqual(sim["macro"]["inventory_observed"],2)

    def macro_fixture(self):
        queue=payload(PLAY)["qa-rdg-work-queue.json"]
        subs=[]
        for n in range(90):
            cells=[]
            for mode in ("clasificar","quiz","construir"):
                for level,target in (("principiante",30),("intermedio",50),("avanzado",70)):
                    cells.append({"mode":mode,"level":level,"target":target,"technical_records":target,
                                  "selected":target if n==0 else 0,"current_positions":target if n==0 else 0,
                                  "confirmed_minimum":int(n==0 and not cells),
                                  "status":"OBSERVED" if n==0 else "UNKNOWN"})
            subs.append({"area":"matematicas" if n==0 else "fixture","topic":"Aritmética" if n==0 else "fixture","subtopic":"Operaciones" if n==0 else str(n),"block_id":SCOPE if n==0 else None,
                         "phase":"P2" if n==0 else "UNKNOWN","rdg_status":"RDG_READY" if n==0 else "UNKNOWN",
                         "target":450,"status":"OBSERVED" if n==0 else "UNKNOWN","confirmed_minimum":int(n==0),
                         "certified":1 if n==0 else None,"cells":cells})
        queue["macro"]={"schema":1,"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","denominator":40500,
                        "subtopic_target":90,"subtopics_observed":1,"status":"UNKNOWN","certified":None,
                        "confirmed_minimum":1,"remaining":None,"remaining_upper_bound":40499,"subtopics":subs}
        return queue

    def test_macro_real_shape_reconciles_local_index(self):
        queue=self.macro_fixture()
        result=play_macro(queue,["p0"])
        self.assertEqual(result["confirmed_minimum"],1)
        self.assertEqual(result["subtopics_observed"],1)
        self.assertIsNone(result["percentage"])

    def test_macro_front_identity_uses_full_scope_when_block_id_is_shared(self):
        q=self.macro_fixture()
        for index,name in ((1,"Idea principal"),(2,"Vocabulario en contexto")):
            sub=q["macro"]["subtopics"][index]
            sub.update(area="espanol",topic="Comprensión lectora",subtopic=name,
                       block_id="ESPANOL-01",phase="P2",rdg_status="RDG_READY")
            for cell in sub["cells"]:
                cell.update(selected=cell["target"],current_positions=0,
                            confirmed_minimum=0,status="UNKNOWN")
            entries=[{"id":f"{name}-{n}","queue":"REVISION_SEMANTICA",
                      "content_sha256":"c"*64,"live_content_sha256":"c"*64,
                      "reasons":["NO_PASS_RECORD"],"ledger":None} for n in range(450)]
            q["fronts"].append({"block_id":"ESPANOL-01",
                "scope":{"area":"espanol","topic":"Comprensión lectora","subtopic":name},
                "entries":entries,"counts":{"selected":450,"registered_pass":0,
                "new_pass":0,"reusable":0,"review":450,"revalidation":0}})
        result=play_macro(q,["p0"])
        self.assertEqual(result["confirmed_minimum"],1)
        self.assertEqual(result["subtopics_observed"],1)
        self.assertIsNone(result["certified"])
        self.assertEqual(
            [s["subtopic"] for s in result["subtopics"] if s["block_id"]=="ESPANOL-01"],
            ["Idea principal","Vocabulario en contexto"])

    def test_macro_front_scope_rejects_duplicate_crossed_and_ambiguous_bindings(self):
        from copy import deepcopy
        q=self.macro_fixture()
        duplicate=deepcopy(q["fronts"][0])
        for n,row in enumerate(duplicate["entries"]):
            row["id"]=f"duplicate-{n}"
        q["fronts"].append(duplicate)
        with self.assertRaisesRegex(ValueError,"duplicate macro producer front scope"):
            play_macro(q,["p0"])

        q=self.macro_fixture()
        q["macro"]["subtopics"][1].update(area="espanol",topic="Comprensión lectora",
                                          subtopic="Vocabulario en contexto")
        q["fronts"][0]["scope"]={"area":"espanol","topic":"Comprensión lectora",
                                 "subtopic":"Vocabulario en contexto"}
        with self.assertRaisesRegex(ValueError,"macro producer front block/scope mismatch"):
            play_macro(q,["p0"])

        q=self.macro_fixture()
        sub=q["macro"]["subtopics"][1]
        sub.update(area="espanol",topic="Comprensión lectora",subtopic="Vocabulario en contexto",
                   block_id="ESPANOL-01",phase="P2",rdg_status="RDG_READY")
        for cell in sub["cells"]:
            cell.update(selected=cell["target"],current_positions=0,
                        confirmed_minimum=0,status="UNKNOWN")
        entries=[{"id":f"vocab-{n}","queue":"REVISION_SEMANTICA",
                  "content_sha256":"c"*64,"live_content_sha256":"c"*64,
                  "reasons":["NO_PASS_RECORD"],"ledger":None} for n in range(450)]
        entries[0]["id"]=q["fronts"][0]["entries"][0]["id"]
        q["fronts"].append({"block_id":"ESPANOL-01",
            "scope":{"area":"espanol","topic":"Comprensión lectora",
                     "subtopic":"Vocabulario en contexto"},
            "entries":entries,"counts":{"selected":450,"registered_pass":0,
            "new_pass":0,"reusable":0,"review":450,"revalidation":0}})
        with self.assertRaisesRegex(ValueError,"duplicate macro producer ID"):
            play_macro(q,["p0"])

    def test_macro_rejects_inflation_shortened_denominator_and_unobserved_pass(self):
        for alter in (lambda q:q["macro"].update(denominator=450),
                      lambda q:q["macro"]["subtopics"].pop(),
                      lambda q:q["macro"].update(confirmed_minimum=2),
                      lambda q:q["macro"]["subtopics"][1]["cells"][0].update(confirmed_minimum=1),
                      lambda q:q["macro"]["subtopics"][0]["cells"][0].update(confirmed_minimum=2),
                      lambda q:q["macro"]["subtopics"][1].update(area="matematicas",topic="Aritmética",subtopic="Operaciones")):
            queue=self.macro_fixture();alter(queue)
            with self.subTest(alter=alter),self.assertRaises(ValueError):play_macro(queue,["p0"])

    def test_macro_current_positions_must_match_native_observed_status(self):
        from copy import deepcopy
        q=self.macro_fixture()
        q["macro"].update(checkout=SHA,inventory_positions=40500,
                          unique_inventory_ids=40500,shared_inventory_ids=0)
        r=play_macro(q,["p0"],SHA)
        self.assertEqual(r["current_position_coverage"],"VERIFIED_PRODUCER_COUNTS")
        self.assertEqual(r["subtopics"][0]["cells"][0]["current_positions"],30)
        for patch in ({"current_positions":29},{"current_positions":0},
                      {"current_positions":31},{"current_positions":True},
                      {"technical_records":31},{"status":"UNKNOWN"}):
            bad=deepcopy(q);bad["macro"]["subtopics"][0]["cells"][0].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                play_macro(bad,["p0"],SHA)
        bad=deepcopy(q);del bad["macro"]["subtopics"][1]["cells"][0]["current_positions"]
        with self.assertRaises(ValueError):play_macro(bad,["p0"],SHA)
        bad=deepcopy(q)
        for sub in bad["macro"]["subtopics"]:
            for cell in sub["cells"]:del cell["current_positions"]
        with self.assertRaises(ValueError):play_macro(bad,["p0"],SHA)

    def test_macro_legacy_without_position_receipt_preserves_lower_bound_only(self):
        q=self.macro_fixture()
        for sub in q["macro"]["subtopics"]:
            for cell in sub["cells"]:del cell["current_positions"]
        r=play_macro(q,["p0"])
        self.assertEqual(r["current_position_coverage"],"LEGACY_UNVERIFIED")
        self.assertEqual(r["confirmed_minimum"],1)
        self.assertEqual(r["producer_reported_subtopics_observed"],1)
        self.assertEqual(r["subtopics_observed"],0)
        self.assertIsNone(r["certified"])
        self.assertEqual(r["subtopics"][0]["status"],"UNKNOWN")
        self.assertIsNone(r["subtopics"][0]["certified"])
        self.assertEqual(r["subtopics"][0]["cells"][0]["status"],"UNKNOWN")

    def test_macro_inventory_receipt_binds_checkout_and_deduplicates_counts(self):
        queue=self.macro_fixture()
        raw=queue["macro"]
        raw.update(checkout=SHA,inventory_positions=40500,unique_inventory_ids=40498,
                   shared_inventory_ids=1,minimum_percentage=100/40500,percentage=None)
        result=play_macro(queue,["p0"],SHA)
        inv=result["technical_inventory"]
        self.assertEqual(inv["status"],"PRODUCER_COUNTS_RECONCILED")
        self.assertEqual(inv["duplicate_positions"],2)
        self.assertEqual(inv["unique_inventory_ids"],40498)
        self.assertFalse(inv["independent_id_ownership_verified"])
        self.assertEqual(result["confirmed_minimum"],1)
        self.assertIsNone(result["certified"])
        self.assertAlmostEqual(result["minimum_percentage"],100/40500)

    def test_macro_inventory_receipt_rejects_bad_identity_counts_and_percentage(self):
        from copy import deepcopy
        queue=self.macro_fixture()
        queue["macro"].update(checkout=SHA,inventory_positions=40500,unique_inventory_ids=40498,
                              shared_inventory_ids=1,minimum_percentage=100/40500,percentage=None)
        for patch in ({"checkout":"2"*40},{"inventory_positions":40501},
                      {"unique_inventory_ids":40501},{"shared_inventory_ids":0},
                      {"shared_inventory_ids":3},{"unique_inventory_ids":1,"shared_inventory_ids":1},
                      {"shared_inventory_ids":True},{"minimum_percentage":100},{"percentage":0}):
            altered=deepcopy(queue);altered["macro"].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                play_macro(altered,["p0"],SHA)
        altered=deepcopy(queue);del altered["macro"]["unique_inventory_ids"]
        with self.assertRaises(ValueError):play_macro(altered,["p0"],SHA)
        with self.assertRaises(ValueError):play_macro(queue,["p0"],"2"*40)
        legacy=play_macro(self.macro_fixture(),["p0"],SHA)
        self.assertEqual(legacy["technical_inventory"]["status"],"UNKNOWN")
        self.assertEqual(legacy["confirmed_minimum"],1)

    def sim_macro_fixture(self):
        data=payload(SIM)
        q=data["phuma-certification-continuity.json"]
        for i,r in enumerate(q["entries"]):
            r.update(level="basico",reasons=["A_H_NOT_ADJUDICATED","STIMULUS_COLLISION"])
        q["counts"].update(collision_ids=2,structural_ids=0,reuse_checks=2)
        capacity=[{"level":l,"forms":0,"distinctQuestions":0,
                   "block":{"area":"espanol","reason":"cantidad bruta"}}
                  for l in ("basico","intermedio","avanzado")]
        data["phuma-pair-baseline.json"]={"schema":1,"checkout":SHA,"status":"BASELINE_REVIEW",
            "certificationTransfer":False,"semanticPass":0,"records":2,"duplicateIds":[],
            "stimulusCollisions":[{"key":"DO_NOT_EXPORT","ids":["s0","s1"]}],
            "structuralReview":[],"distinctStimuli":1,"capacity":capacity}
        q["macro"]={"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","approved_bank_target":None,
            "global_completion":None,"remaining_to_target":None,"inventory":2,"review":2,"semantic_pass":0,
            "official_form":{"questions":120,"minutes":170},"candidate_capacity":capacity,
            "unmapped_ids":0,"strata":[{"area":"matematicas","topic":"Aritmética","subtopic":"Operaciones",
            "level":"basico","inventory":2,"review":2,"semantic_pass":0,"collision_ids":2,
            "structural_ids":0,"cosmetic_ids":0,"numeric_reuse":2}]}
        return data

    def test_optional_archive_damage_preserves_only_authenticated_legacy_scope(self):
        required=FILES[SIM]["m0-verification"]
        for optional in ("adm-r146-live-projection.json","adm-r184-live-projection.json"):
            for damage in ("json","encoding","duplicate"):
                with self.subTest(optional=optional,damage=damage):
                    data=self.sim_macro_fixture()
                    data["phuma-certification-continuity.json"]["published_native_admissions"]={"authority":"NATIVE_PUBLISHED_SEMANTIC_ADMISSION"}
                    out=io.BytesIO()
                    with zipfile.ZipFile(out,"w") as z:
                        for name in required:z.writestr(name,json.dumps(data[name]))
                        if damage=="duplicate":
                            z.writestr("a/"+optional,"{}");z.writestr("b/"+optional,"{}")
                        else:z.writestr(optional,b"{" if damage=="json" else b"\xff")
                    raw=out.getvalue();digest="sha256:"+hashlib.sha256(raw).hexdigest()
                    with self.assertRaises(ValueError):read_archive(raw,digest,required)
                    errors={}
                    decoded=read_archive(raw,digest,required,optional_errors=errors)
                    self.assertEqual(set(decoded),set(required))
                    self.assertIn(optional,errors)
                    def mutate(run,job,meta,blobs):
                        blobs[1]=raw;meta["m0-verification"]["digest"]=digest
                    get,fetch=provider(SIM,mutate)
                    row=observe_member(SIM,get,fetch)
                    self.assertEqual(row["denominator"],2)
                    self.assertEqual(row["accepted_ids"],[])
                    self.assertEqual(row["macro"]["legacy_inventory_observed"],2)
                    self.assertIsNone(row["macro"]["certified_in_observed_inventory"])
                    self.assertIsNone(row["macro"]["inventory_observed"])
                    self.assertEqual(row["macro"]["native_publication_status"]["status"],"UNKNOWN")
                    self.assertIn(optional,row["macro"]["native_publication_status"]["reason"])
                    with self.assertRaises(ValueError):
                        read_archive(raw,"sha256:"+"0"*64,required,optional_errors={})
        # Required JSON corruption is never isolated as optional.
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as z:z.writestr(required[0],b"{")
        raw=out.getvalue()
        with self.assertRaises(ValueError):
            read_archive(raw,"sha256:"+hashlib.sha256(raw).hexdigest(),required,optional_errors={})

    def test_sim_macro_reconciles_native_strata_without_exporting_keys(self):
        row=project(SIM,SHA,self.sim_macro_fixture(),{})
        m=row["macro"]
        self.assertEqual(m["native_macro_status"],"PRODUCER_STRATA_RECONCILED")
        self.assertEqual((m["strata_count"],m["distinct_stimuli"],m["collision_ids"]),(1,1,2))
        self.assertEqual(m["candidate_capacity"][0]["forms"],0)
        self.assertNotIn("DO_NOT_EXPORT",json.dumps(row))
        self.assertFalse(m["independent_exam_replay_verified"])
        self.assertFalse(m["cross_level_originality_verified"])
        self.assertIsNone(m["denominator"])

    def test_sim_macro_rejects_drift_counts_and_capacity_inflation(self):
        from copy import deepcopy
        for alter in (
            lambda q,b:q["macro"].update(approved_bank_target=2),
            lambda q,b:q["macro"]["strata"][0].update(inventory=3),
            lambda q,b:q["macro"]["strata"][0].update(semantic_pass=1),
            lambda q,b:q["macro"]["strata"].append(deepcopy(q["macro"]["strata"][0])),
            lambda q,b:b.update(checkout="2"*40),
            lambda q,b:b.update(distinctStimuli=2),
            lambda q,b:b["stimulusCollisions"][0].update(ids=["s0","outside"]),
            lambda q,b:q["macro"]["candidate_capacity"][0].update(forms=1,distinctQuestions=120),
            lambda q,b:q["macro"]["candidate_capacity"][0].update(block=None),
            lambda q,b:q["macro"]["candidate_capacity"][0].update(level="intermedio"),
        ):
            data=self.sim_macro_fixture();q=data["phuma-certification-continuity.json"];b=data["phuma-pair-baseline.json"]
            alter(q,b)
            with self.subTest(alter=alter),self.assertRaises(ValueError):project(SIM,SHA,data,{})
        # A current native receipt cannot be replaced by an unrelated baseline.
        data=self.sim_macro_fixture();data["phuma-pair-baseline.json"]={}
        with self.assertRaises(ValueError):project(SIM,SHA,data,{})
        self.assertIsNone(project(SIM,SHA,payload(SIM),{})["macro"]["candidate_capacity"])



    def test_native_published_admission_reconciles_hashes_and_preserves_legacy_scope(self):
        d=self.sim_macro_fixture();q=d["phuma-certification-continuity.json"]
        original=len(q["entries"]);i="native-fixture";reviewed="e"*64;live="f"*64
        rubric={k:{"status":"ASSESSED_SUFFICIENT","score":3,"reason":"fixture reviewed","evidence":[{"source":"fixture"}]} for k in "ABCDEFGH"}
        rubric["B"]["oracle_status"]="VERIFIED"
        q["published_native_admissions"]={"authority":"NATIVE_PUBLISHED_SEMANTIC_ADMISSION","inventory":original+1,"activated":1,"semantic_pass":1,"records":[{"id":i,"content_hash":live,"reviewed_content_hash":reviewed,"criteria_revision":"7.10","criteria":rubric,"oracle_status":"VERIFIED","semantic_status":"PASS_SEMANTIC","teacher_status":"PENDING","empirical_status":"NOT_RUN","publication":{"checkout":"2"*40,"run":12,"job":23,"deploy":"dep-fixture"}}]}
        q["macro"].update(active_inventory=original+1,published_semantic_pass=1,published_pending_admission=0)
        d["adm-r146-live-projection.json"]={"authority":"REVIEWED_ACTIVATION_BUILD_NO_SEMANTIC_PASS","source_inventory":original,"live_inventory":original+1,"new_pass":0,"ids":[{"id":i,"reviewed_content_hash":reviewed,"live_content_hash":live}]}
        result=project(SIM,SHA,d,{})
        self.assertEqual(result["macro"]["inventory_observed"],original+1)
        self.assertEqual(result["macro"]["certified_in_observed_inventory"],1)
        self.assertEqual(result["macro"]["review_in_observed_inventory"],original)
        self.assertEqual(result["accepted_ids"],[]) # do not forge bilateral identity or comparable pace
        self.assertEqual(result["macro"]["native_published"]["records"][0]["id"],i)
        for mutation in ("hash","B","duplicate","missing"):
            import copy
            changed=copy.deepcopy(d)
            p=changed["phuma-certification-continuity.json"]["published_native_admissions"]
            if mutation=="hash":p["records"][0]["content_hash"]="0"*64
            if mutation=="B":p["records"][0]["criteria"]["B"]["oracle_status"]="INCONCLUSIVE"
            if mutation=="duplicate":p["records"].append(p["records"][0])
            if mutation=="missing":del changed["adm-r146-live-projection.json"]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):project(SIM,SHA,changed,{})
        raw=archive(d);digest="sha256:"+hashlib.sha256(raw).hexdigest()
        self.assertIn("adm-r146-live-projection.json",read_archive(raw,digest,["phuma-certification-continuity.json"]))

    def test_two_native_publication_cohorts_are_reconciled_without_legacy_promotion(self):
        from copy import deepcopy
        d=self.sim_macro_fixture();q=d["phuma-certification-continuity.json"]
        original=len(q["entries"]);rubric={k:{"status":"ASSESSED_SUFFICIENT","score":3,
            "reason":"fixture reviewed","evidence":[{"source":"fixture"}]} for k in "ABCDEFGH"}
        rubric["B"]["oracle_status"]="VERIFIED"
        def receipt(i,reviewed,live):
            return {"id":i,"content_hash":live,"reviewed_content_hash":reviewed,
                "criteria_revision":"7.10","criteria":deepcopy(rubric),"oracle_status":"VERIFIED",
                "semantic_status":"PASS_SEMANTIC","teacher_status":"PENDING","empirical_status":"NOT_RUN",
                "publication":{"checkout":"2"*40,"run":12,"job":23,"deploy":"dep-fixture"}}
        a=receipt("native-operation","e"*64,"f"*64);b=receipt("native-proportion","a"*64,"b"*64)
        for k in "ADF":del b["criteria"][k]["evidence"]
        b["criteria"]["G"]["evidence"]={k:[] for k in
            ("local_exact","local_compound","bilateral_exact","bilateral_compound","bilateral_near")}
        b["criteria"]["G"]["evidence"]["distribution"]={"level":"basico","forms":5,
            "distinct":50,"families":5,"per_session_family":2}
        d["proportions_individual_receipt"]={"authority":"OBSERVED_INDIVIDUAL_PROPORTIONS_AG_H_NO_PASS",
            "repository":SIM,"scope":"Proporciones","criteria_revision":"7.10","new_pass":0,
            "records":[{"id":b["id"],"content_hash":b["reviewed_content_hash"],
                "criteria":deepcopy({k:b["criteria"][k] for k in "ABCDEFG"})}]}
        q["published_native_admissions"]={"authority":"NATIVE_PUBLISHED_SEMANTIC_ADMISSION",
            "inventory":original+2,"activated":2,"semantic_pass":2,"records":[a,b],
            "by_scope":{"Operaciones":1,"Proporciones":1}}
        q["macro"].update(active_inventory=original+2,published_semantic_pass=2,published_pending_admission=0)
        def row(r):
            return {"id":r["id"],"reviewed_content_hash":r["reviewed_content_hash"],
                "live_content_hash":r["content_hash"]}
        first="adm-r146-live-projection.json";second="adm-r184-live-projection.json"
        d[first]={"authority":"REVIEWED_ACTIVATION_BUILD_NO_SEMANTIC_PASS","source_inventory":original,
            "live_inventory":original+1,"new_pass":0,"ids":[row(a)]}
        d[second]={"authority":"REVIEWED_ACTIVATION_BUILD_NO_SEMANTIC_PASS","scope":"Proporciones",
            "new_pass":0,"ids":[row(b)]}
        result=project(SIM,SHA,d,{})
        self.assertEqual(result["macro"]["inventory_observed"],original+2)
        self.assertEqual(result["macro"]["certified_in_observed_inventory"],2)
        self.assertEqual(result["macro"]["review_in_observed_inventory"],original)
        self.assertEqual(result["accepted_ids"],[])
        self.assertIsNone(result["macro"]["denominator"])
        raw=archive(d);digest="sha256:"+hashlib.sha256(raw).hexdigest()
        self.assertIn(second,read_archive(raw,digest,["phuma-certification-continuity.json"]))
        for mutation in ("missing","overlap","hash","scope","count","source","authority","legacy",
                         "missing_receipt","changed_reason","changed_source_hash","G","B","missing_H"):
            changed=deepcopy(d)
            pub=changed["phuma-certification-continuity.json"]["published_native_admissions"]
            if mutation=="missing":del changed[second]
            if mutation=="overlap":changed[second]["ids"]=[row(a)]
            if mutation=="hash":changed[second]["ids"][0]["live_content_hash"]="0"*64
            if mutation=="scope":changed[second]["scope"]="Operaciones"
            if mutation=="count":pub["by_scope"]={"Operaciones":2,"Proporciones":0}
            if mutation=="source":changed[first]["live_inventory"]=original+2
            if mutation=="authority":changed[second]["new_pass"]=1
            if mutation=="missing_receipt":del changed["proportions_individual_receipt"]
            if mutation=="changed_reason":pub["records"][1]["criteria"]["A"]["reason"]="unbound reason"
            if mutation=="changed_source_hash":changed["proportions_individual_receipt"]["records"][0]["content_hash"]="0"*64
            if mutation=="G":
                pub["records"][1]["criteria"]["G"]["evidence"]["local_exact"]=["collision"]
                changed["proportions_individual_receipt"]["records"][0]["criteria"]["G"]=deepcopy(pub["records"][1]["criteria"]["G"])
            if mutation=="B":pub["records"][1]["criteria"]["B"]["oracle_status"]="INCONCLUSIVE"
            if mutation=="missing_H":pub["records"][1]["criteria"]["H"]["evidence"]=[]
            if mutation=="legacy":
                changed[second]["ids"][0]["id"]="s0";pub["records"][1]["id"]="s0"
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                project(SIM,SHA,changed,{})

    def test_adm_v16_contract_targets_and_exclusive_candidates(self):
        from copy import deepcopy
        from adm_evidence import adm_contract_strata,adm_contract_observation,ADM_LEVELS
        # Synthetic quotas exercise the aggregate contract without copying the actual table.
        contract={"contract_id":"ADM-SIM-EXAM-001","version":"1.0","bank_role":"simulacro",
            "excluded_roles":["play","estudio","repaso"],"subtopic_count":90,"per_level":600,
            "total":1800,"study_total":13500,"play_total":40500,"combined_unique_target":55800,
            "forms_per_level":5,"questions_per_form":120,"duration_minutes":170,
            "alternatives":4,"correct_answers":1,"levels":list(ADM_LEVELS),"areas":[]}
        for area,count,per_form in (("matematicas",22,30),("espanol",21,30),("naturales",19,20),
                                    ("sociales",20,20),("blandas",8,20)):
            subs=[]
            # Distribute each column independently, ensuring every synthetic stratum is positive.
            for i in range(count):
                forms=[per_form//count+int(i<per_form%count)]*5
                subs.append({"topic":"fixture","subtopic":str(i),"per_level":sum(forms),
                    "total":3*sum(forms),"reference_forms":forms})
            contract["areas"].append({"id":area,"per_form":per_form,"per_level":5*per_form,
                "total":15*per_form,"subtopics":subs})
        self.assertEqual(len(adm_contract_strata(contract)),270)
        q={"macro":{"published_semantic_pass":300}}
        result=adm_contract_observation(contract,q)
        self.assertEqual(result["combined_target"],55800)
        self.assertEqual(result["legacy_admissions_not_counted"],300)
        self.assertIsNone(result["estudio"]["certified"])
        self.assertIsNone(result["simulacro"]["certified"])
        self.assertIsNone(result["combined_certified"])
        rubric={k:{"status":"ASSESSED_SUFFICIENT","score":3} for k in "ABCDEFG"}
        rubric["B"]["oracle_status"]="VERIFIED";rubric["H"]={"status":"PARTIAL"}
        q["exclusive_exam"]={"authority":"NATIVE_EXCLUSIVE_DOSSIERS_NO_PASS","repository":SIM,
            "inventory":1,"review":1,"verified_B":1,"criteria_A_G":1,"partial_H":1,
            "activation_authorized":False,"new_pass":0,"records":[{"id":"ex","bank_role":"simulacro",
            "semantic_status":"REVIEW","content_hash":"a"*64,"pending":["H"],"criteria":rubric,
            "scope":{"area":"matematicas","topic":"fixture","subtopic":"0","level":"basico"}}],
            "distributions":[{"level":"basico","forms":[["ex"],[],[],[],[]],"distinct":1}]}
        self.assertEqual(adm_contract_observation(contract,q)["simulacro"]["candidate_review"]["inventory"],1)
        for mutate in (lambda x:x["areas"][0]["subtopics"][0].update(per_level=999),
                       lambda x:x.update(total=1799),lambda x:x.update(excluded_roles=["repaso"]),
                       lambda x:x["areas"][0]["subtopics"][0].update(reference_forms=[0,0,0,0,0])):
            c=deepcopy(contract);mutate(c)
            with self.assertRaises(ValueError):adm_contract_strata(c)
        for mutate in (lambda x:x.update(new_pass=1),lambda x:x["records"][0].update(bank_role="estudio"),
                       lambda x:x["records"][0].update(semantic_status="PASS_SEMANTIC"),
                       lambda x:x["distributions"][0]["forms"][1].append("ex"),
                       lambda x:x["records"][0]["criteria"]["B"].update(oracle_status="INCONCLUSIVE")):
            z=deepcopy(q);mutate(z["exclusive_exam"])
            with self.assertRaises(ValueError):adm_contract_observation(contract,z)

    def test_dep11_exclusive_native_publication_does_not_certify_union(self):
        from copy import deepcopy
        from adm_evidence import exclusive_publication_observation
        scope={"area":"matematicas","topic":"Aritmética","subtopic":"Operaciones","level":"basico"}
        quotas={("matematicas","Aritmética","Operaciones",level):8 for level in ("basico","intermedio","avanzado")}
        origin="2"*40;pub={"checkout":origin,"ci_run":10,"render_deploy":"dep-fixture"}
        records=[];candidates={};decisions=[];proof=[]
        for i in range(24):
            scope={**scope,"level":("basico","intermedio","avanzado")[i//8]}
            id=f"ex{i}";reviewed=f"{i+1:064x}";digest=f"{i+100:064x}"
            candidates[id]={"id":id,"scope":scope,"content_hash":reviewed}
            records.append({"id":id,"scope":scope,"reviewed_content_hash":reviewed,"content_hash":digest,
                "bank_role":"simulacro","criteria_revision":"7.10","semantic_status":"PASS_SEMANTIC",
                "oracle_status":"VERIFIED","teacher_status":"PENDING","empirical_status":"NOT_RUN",
                "scores":{k:3 for k in "ABCDEFGH"},"publication":pub})
            decisions.append({"id":id,"bank_role":"simulacro","decision":"ACTIVATION_APPROVED_PENDING_PUBLICATION","oracle_status":"VERIFIED"})
            proof.append({"id":id,"content_hash":digest,"level":scope["level"],"bank_role":"simulacro"})
        receipt={"schema":1,"authority":"NATIVE_EXCLUSIVE_ACTIVATION_PENDING_PUBLICATION","repository":SIM,
            "scope":"MAT-ARIT-01","criteria_revision":"7.10","new_pass":0,"records":decisions,
            "publication":{"authority":"E1_NATIVE_EXCLUSIVE_PARTIAL_PUBLICATION","repository":SIM,
                "checkout":origin,"ci":{"checkout":origin,"event":"push","conclusion":"success",
                "run":10,"validate_job":20,"browser_job":21},"render":{"checkout":origin,"status":"live","id":"dep-fixture"},"records":proof}}
        q={"entries":[{"id":"legacy-review","content_hash":"a"*64}],
            "published_native_admissions":{"records":[{"id":"legacy-admitted","content_hash":"b"*64}]},
            "exclusive_publication":{"schema":1,"authority":"NATIVE_EXCLUSIVE_BUILD_OBSERVATION_NO_NEW_PASS",
            "repository":SIM,"checkout":SHA,"scope":"MAT-ARIT-01","new_pass":0,
            "full_exam_enabled":False,"inventory":24,"semantic_pass":24,"records":records}}
        r=exclusive_publication_observation(q,quotas,candidates,SHA,receipt)
        self.assertEqual(r["observed_native_admissions"],24);self.assertEqual(r["new_pass"],0)
        self.assertFalse(r["full_exam_enabled"])
        for mutate in (lambda x:x.update(checkout="3"*40),lambda x:x.update(full_exam_enabled=True),
                       lambda x:x["records"][0].update(content_hash="0"*64),
                       lambda x:x["records"][0]["scores"].update(H=2),
                       lambda x:x["records"][0].update(bank_role="estudio"),
                       lambda x:x["records"].pop()):
            bad=deepcopy(q);mutate(bad["exclusive_publication"])
            with self.assertRaises(ValueError):exclusive_publication_observation(bad,quotas,candidates,SHA,receipt)
        bad=deepcopy(q);bad["entries"]=[{"id":"ex0"}]
        with self.assertRaises(ValueError):exclusive_publication_observation(bad,quotas,candidates,SHA,receipt)
        for field in ("entries","published_native_admissions"):
            bad=deepcopy(q);del bad[field]
            with self.assertRaises(ValueError):exclusive_publication_observation(bad,quotas,candidates,SHA,receipt)
        bad=deepcopy(q);bad["published_native_admissions"]["records"][0]["content_hash"]=records[0]["content_hash"]
        with self.assertRaises(ValueError):exclusive_publication_observation(bad,quotas,candidates,SHA,receipt)
        undersized={**quotas,("matematicas","Aritmética","Operaciones","basico"):7}
        with self.assertRaises(ValueError):exclusive_publication_observation(q,undersized,candidates,SHA,receipt)
        bad=deepcopy(receipt);bad["publication"]["render"]["checkout"]="4"*40
        with self.assertRaises(ValueError):exclusive_publication_observation(q,quotas,candidates,SHA,bad)

    def test_dep08_contractual_summary_preserves_targets_and_unknown_on_producer_failure(self):
        from adm_evidence import observation_summary
        def observe(repo):
            if repo==PLAY:raise ValueError("current run not successful")
            row=project(SIM,SHA,payload(SIM),{})
            row["macro"]["certified_in_observed_inventory"]=300
            row["macro"]["native_published"]={"records":[{"id":"historical"}],"semantic_pass":300}
            row["contractual_adm"]={"status":"UNKNOWN","reason":"contract source unavailable"}
            return row
        r=capture(observe);summary=observation_summary(r);m=summary["contractual_adm"]
        self.assertEqual(m["targets"],{"play":40500,"estudio":13500,"simulacro":1800,"repaso":90})
        self.assertEqual(m["combined_target"],55800)
        self.assertEqual(m["roles"]["estudio"]["historical_native_admissions_unallocated"],300)
        self.assertEqual(m["roles"]["play"]["reason"],"current run not successful")
        self.assertEqual(m["roles"]["simulacro"]["contract_observation_reason"],"contract source unavailable")
        self.assertEqual(m["roles"]["estudio"]["checkout"],SHA)
        for role in m["roles"].values():
            for field in ("certified","percentage","remaining"):self.assertIsNone(role[field])
        self.assertIsNone(m["combined_certified"])
        self.assertIsNone(m["combined_percentage"])
        self.assertNotIn("records",summary["members"][SIM]["macro"]["native_published"])
        self.assertEqual(r["members"][SIM]["macro"]["native_published"]["records"],[{"id":"historical"}])
        self.assertNotIn("No approved total bank size",json.dumps(summary))

    def test_dep08_both_missing_producers_do_not_erase_contract(self):
        from adm_evidence import observation_summary
        def observe(repo):raise ValueError("missing artifact")
        m=observation_summary(capture(observe))["contractual_adm"]
        self.assertEqual(m["combined_target"],55800)
        self.assertFalse(m["exclusive_identity_verified"])
        for role in m["roles"].values():
            self.assertEqual(role["status"],"UNKNOWN")
            self.assertIsNone(role["checkout"])
            self.assertIsNone(role["confirmed_minimum"])
            self.assertEqual(role["reason"],"missing artifact")

    def test_ci_stage_profile_measures_only_producer_job_not_active_time(self):
        job={"id":20,"name":"validate","started_at":"2026-12-01T01:00:00Z","completed_at":"2026-12-01T01:05:00Z",
             "steps":[{"number":1,"name":"compile","started_at":"2026-12-01T01:00:10Z","completed_at":"2026-12-01T01:01:00Z","conclusion":"success"},
                      {"number":2,"name":"audit","started_at":"2026-12-01T01:01:10Z","completed_at":"2026-12-01T01:04:00Z","conclusion":"success"},
                      {"number":3,"name":"not needed","conclusion":"skipped"}]}
        r=ci_step_profile(job,SHA,10)
        self.assertEqual(r["status"],"OBSERVED_PRODUCER_JOB")
        self.assertEqual((r["job_seconds"],r["measured_step_seconds"],r["unattributed_seconds"]),(300,220,80))
        self.assertEqual(r["longest_steps"][0]["name"],"audit")
        self.assertIsNone(r["active_hours"])
        self.assertEqual(r["checkout"],SHA)

    def test_ci_profile_unknown_on_missing_or_inconsistent_timestamps(self):
        job={"id":20,"name":"validate","started_at":"2026-12-01T01:00:00Z","completed_at":"2026-12-01T01:05:00Z",
             "steps":[{"number":1,"name":"a","started_at":"2026-12-01T01:00:00Z","completed_at":"2026-12-01T01:03:00Z","conclusion":"success"},
                      {"number":2,"name":"b","started_at":"2026-12-01T01:02:00Z","completed_at":"2026-12-01T01:04:00Z","conclusion":"success"}]}
        for bad in (job,{"id":20,"name":"validate"},{**job,"completed_at":None}):
            r=ci_step_profile(bad,SHA,10)
            self.assertEqual(r["status"],"UNKNOWN")
            self.assertIsNone(r["job_seconds"])
            self.assertIsNone(r["active_hours"])

    def test_dep10_distinct_job_timings_and_step_signature(self):
        from adm_evidence import ci_timing_history
        from copy import deepcopy
        rows=[]
        for i,seconds in enumerate((60,120,180)):
            r=self.calendar_capture(i)
            member=r["members"][PLAY];member["checkout"]=str(i+1)*40
            member["provenance"].update(run_id=10+i,job_id=20+i)
            job={"id":20+i,"name":JOBS[PLAY][0],"started_at":"2026-11-28T00:00:00Z",
                 "completed_at":f"2026-11-28T00:0{seconds//60}:00Z",
                 "steps":[{"number":1,"name":"audit","conclusion":"success",
                           "started_at":"2026-11-28T00:00:00Z",
                           "completed_at":f"2026-11-28T00:0{seconds//60}:00Z"}]}
            r["ci_profiles"][PLAY]=ci_step_profile(job,member["checkout"],10+i)
            rows.append(r)
        duplicate=deepcopy(rows[-1]);duplicate["observed_at"]="2026-11-28T03:00:00Z"
        report=ci_timing_history(rows+[duplicate])["members"]
        self.assertEqual(report[PLAY]["samples"],3)
        self.assertEqual((report[PLAY]["p50_seconds"],report[PLAY]["p95_seconds"]),(120,180))
        self.assertIsNone(report[PLAY]["queue_seconds"])
        self.assertIsNone(report[PLAY]["active_hours"])
        self.assertEqual(report[SIM]["status"],"UNKNOWN")
        self.assertEqual(ci_timing_history(rows[:2])["members"][PLAY]["status"],"MEASURE")
        changed=deepcopy(rows);changed[-1]["ci_profiles"][PLAY]["steps"][0]["name"]="different audit"
        p=ci_timing_history(changed)["members"][PLAY]
        self.assertEqual((p["samples"],p["history_boundary"]),(1,"STEP_SIGNATURE_CHANGED"))
        missing=deepcopy(rows);del missing[1]["ci_profiles"][PLAY]
        self.assertEqual(ci_timing_history(missing)["members"][PLAY]["samples"],1)

    def test_dep10_rejects_unbound_and_inconsistent_timing(self):
        from adm_evidence import ci_timing_history
        from copy import deepcopy
        r=self.calendar_capture(0)
        job={"id":20,"name":JOBS[PLAY][0],"started_at":"2026-11-28T00:00:00Z",
             "completed_at":"2026-11-28T00:01:00Z","steps":[{"number":1,"name":"audit",
             "started_at":"2026-11-28T00:00:00Z","completed_at":"2026-11-28T00:01:00Z","conclusion":"success"}]}
        r["ci_profiles"][PLAY]=ci_step_profile(job,SHA,10)
        for change in (lambda p:p.update(run_id=99),lambda p:p.update(job_seconds=0),
                       lambda p:p.update(active_hours=1),lambda p:p["steps"][0].update(seconds=-1)):
            bad=deepcopy(r);change(bad["ci_profiles"][PLAY])
            self.assertEqual(ci_timing_history([bad])["members"][PLAY]["status"],"UNKNOWN")
        duplicate=deepcopy(r);duplicate["observed_at"]="2026-11-28T01:00:00Z"
        p=duplicate["ci_profiles"][PLAY];p["job_seconds"]=120;p["unattributed_seconds"]=60
        self.assertEqual(ci_timing_history([r,duplicate])["members"][PLAY]["status"],"UNKNOWN")

    def test_dep10_producer_identity_survives_gaps_and_signature_changes(self):
        from adm_evidence import ci_timing_history
        from copy import deepcopy
        def snapshot(hour,checkout,run,job_id,name="audit"):
            r=self.calendar_capture(hour)
            member=r["members"][PLAY]
            member["checkout"]=checkout
            member["provenance"].update(run_id=run,job_id=job_id)
            job={"id":job_id,"name":JOBS[PLAY][0],"started_at":"2026-11-28T00:00:00Z",
                 "completed_at":"2026-11-28T00:01:00Z",
                 "steps":[{"number":1,"name":name,"conclusion":"success",
                           "started_at":"2026-11-28T00:00:00Z",
                           "completed_at":"2026-11-28T00:01:00Z"}]}
            r["ci_profiles"][PLAY]=ci_step_profile(job,checkout,run)
            # Independent sibling has its own valid timing history.
            other=r["members"][SIM]
            other["checkout"]=str(hour+4)*40
            other["provenance"].update(run_id=100+hour,job_id=200+hour)
            r["ci_profiles"][SIM]=ci_step_profile({**job,"id":200+hour,"name":JOBS[SIM][0],
                "steps":[{**job["steps"][0],"name":"sim audit"}]},other["checkout"],100+hour)
            return r
        a=snapshot(0,"1"*40,10,20)
        middle=snapshot(1,"2"*40,11,21,"new signature")
        missing=deepcopy(middle);del missing["ci_profiles"][PLAY]
        for boundary in (middle,missing):
            for sha,run,job in (("3"*40,10,22),("3"*40,12,20),("1"*40,12,22),("1"*40,10,22)):
                with self.subTest(boundary=boundary["ci_profiles"].get(PLAY),identity=(sha,run,job)):
                    last=snapshot(2,sha,run,job,"new signature")
                    report=ci_timing_history([a,boundary,last])["members"]
                    self.assertEqual(report[PLAY]["status"],"UNKNOWN")
                    self.assertEqual(report[PLAY]["samples"],0)
                    self.assertEqual(report[PLAY]["reason"],"contradictory CI timing producer identity")
                    self.assertEqual(report[SIM]["status"],"DESCRIPTIVE_BASELINE")
                    self.assertEqual(report[SIM]["samples"],3)
        # The middle ledger exists, but its timing profile is absent. Its
        # identity must nevertheless constrain a later timing observation.
        for sha,run,job in (("3"*40,11,22),("3"*40,12,21),("2"*40,12,22)):
            with self.subTest(missing_timing_identity=(sha,run,job)):
                last=snapshot(2,sha,run,job,"new signature")
                report=ci_timing_history([a,missing,last])["members"]
                self.assertEqual(report[PLAY]["status"],"UNKNOWN")
                self.assertEqual(report[PLAY]["reason"],"contradictory CI timing producer identity")
                self.assertEqual(report[SIM]["samples"],3)
        for field in ("run_id","job_id"):
            last=snapshot(2,"3"*40,12,22,"new signature")
            last["ci_profiles"][PLAY][field]=float(last["ci_profiles"][PLAY][field])
            report=ci_timing_history([a,missing,last])["members"]
            self.assertEqual(report[PLAY]["status"],"UNKNOWN")
            self.assertEqual(report[PLAY]["reason"],"CI timing provenance mismatch")
            self.assertEqual(report[SIM]["samples"],3)
        fresh=snapshot(2,"3"*40,12,22,"new signature")
        self.assertEqual(ci_timing_history([a,middle,fresh])["members"][PLAY]["samples"],2)
        self.assertEqual(ci_timing_history([a,missing,fresh])["members"][PLAY]["samples"],1)
        replay=deepcopy(a);replay["observed_at"]=fresh["observed_at"]
        replay["members"][SIM]=fresh["members"][SIM]
        replay["ci_profiles"][SIM]=fresh["ci_profiles"][SIM]
        result=ci_timing_history([a,missing,replay])["members"][PLAY]
        self.assertEqual((result["samples"],result["history_boundary"]),(1,"REPEATED_JOB_AFTER_GAP"))
        self.assertIsNone(result["p95_seconds"])
        self.assertIsNone(result["active_hours"])

    def test_ci_profile_does_not_modify_immutable_ledger_projection(self):
        a,b=self.calendar_capture(0),self.calendar_capture(1)
        self.assertEqual(set(a["ci_profiles"]),{PLAY,SIM})
        self.assertNotIn("ci_profile",a["members"][PLAY])
        del a["ci_profiles"]  # legacy capture
        self.assertEqual(len(windows(a,b)),2)



class CellFinalPagesEvidenceTest(unittest.TestCase):
    def fixture(self):
        from adm_evidence import hash_json,ADM_LEVELS
        study=[];exam=[];admissions=[];decisions=[];prior=[];rows=[]
        for role,n,target in (("estudio",50,study),("simulacro",6,exam)):
            for level in ADM_LEVELS:
                for idx in range(n):
                    i=f"fixture-{role}-{level}-{idx}"
                    q={"id":i,"bankRole":role,"area":"naturales","topic":"Biología","subtopic":"Célula","level":level,"fixture":idx}
                    h=hash_json(q);target.append(q)
                    rows.append({"id":i,"bank_role":role,"level":level,"content_hash":h,"reviewed_content_hash":h})
                    if role=="estudio" and len(prior)<4:prior.append({"id":i,"hash":h})
                    elif role=="estudio" or len([d for d in decisions if d["bank_role"]=="simulacro"])<6:
                        decisions.append({"id":i,"bank_role":role,"level":level,"reviewed_content_hash":h,
                                          "oracle_status":"VERIFIED","criteria_scores":"33333333",
                                          "decision":"ADJUDICATION_ACCEPTED_PENDING_CURRENT_PAIR_PUBLICATION"})
                    if role=="simulacro":
                        admissions.append({"id":i,"bank_role":role,"content_hash":h,"semantic_status":"PASS_SEMANTIC",
                            "oracle_status":"VERIFIED","teacher_status":"PENDING","empirical_status":"NOT_RUN",
                            "criteria":{k:{"score":3} for k in "ABCDEFGH"}})
        data={"schema":1,"scope":"NATURALES-01","authority":"NATIVE_CELL_ADJUDICATION_PENDING_PAGES",
              "decisions":decisions,"published":prior,"full_exam_enabled":False}
        proof={"schema":1,"scope":"NATURALES-01","repository":SIM,"authority":"E1_NATIVE_CELL_C09_GITHUB_PAGES",
               "checkout":"2"*40,"adjudication_sha256":hash_json(data),"full_exam_enabled":False,"rows":rows,
               "ci":{"checkout":"2"*40,"event":"push","conclusion":"success"},
               "pages":{"marker":"2"*40,"conclusion":"success","destination":"github-pages","assets":{"cellStudyPublished":"a"*64}}}
        def exp(name,rows):return ("export const "+name+"="+json.dumps(rows,ensure_ascii=False)+";\n").encode()
        assets={"revision-docente.txt":(SHA+"\n").encode(),"data/cellStudyPublished.js":exp("CELL_STUDY_PUBLISHED",study),
                "data/contractualPublished.js":exp("EXCLUSIVE_BANK",exam)+exp("EXCLUSIVE_ADMISSIONS",admissions)}
        return assets,proof,data

    def test_final_cell_pages_exact_receipt_no_promotion(self):
        from adm_evidence import reconcile_cell_pages_assets,CELL_PAGES_AUTHORITY
        assets,proof,adjudication=self.fixture()
        out=reconcile_cell_pages_assets(assets,SHA,proof,adjudication)
        self.assertEqual((out["authority"],out["estudio"],out["simulacro"],len(out["records"])),
                         (CELL_PAGES_AUTHORITY,150,18,168))
        self.assertEqual(out["new_pass"],0)
        self.assertFalse(out["reuse_authorized"])
        self.assertFalse(out["exclusive_union_verified"])
        self.assertFalse(out["full_exam_enabled"])
        self.assertTrue(all(set(r)=={"id","bank_role","level","content_hash","reviewed_content_hash"} for r in out["records"]))

    def test_final_cell_pages_fails_closed_for_marker_identity_admission_and_authority(self):
        from adm_evidence import reconcile_cell_pages_assets
        cases=[
            lambda a,p,d:a.update({"revision-docente.txt":b"incorrect"}),
            lambda a,p,d:a.update({"data/cellStudyPublished.js":a["data/cellStudyPublished.js"].replace(b'"fixture": 0',b'"fixture": 9',1)}),
            lambda a,p,d:a.update({"data/contractualPublished.js":a["data/contractualPublished.js"].replace(b'PASS_SEMANTIC',b'REVIEW',1)}),
            lambda a,p,d:p.update({"adjudication_sha256":"b"*64}),
            lambda a,p,d:p["rows"].pop(),
        ]
        for mutate in cases:
            with self.subTest(mutate=mutate):
                assets,proof,adjudication=self.fixture();mutate(assets,proof,adjudication)
                with self.assertRaises(ValueError):reconcile_cell_pages_assets(assets,SHA,proof,adjudication)

    def test_pages_archive_digest_and_duplicate_member(self):
        import tarfile
        from adm_evidence import read_cell_pages_assets
        assets,_,_=self.fixture()
        def make(duplicate=False):
            b=io.BytesIO()
            with tarfile.open(fileobj=b,mode="w") as t:
                for name,value in list(assets.items())+([("revision-docente.txt",b"bad")] if duplicate else []):
                    member=tarfile.TarInfo("./"+name);member.size=len(value);t.addfile(member,io.BytesIO(value))
            z=io.BytesIO()
            with zipfile.ZipFile(z,"w") as archive:archive.writestr("artifact.tar",b.getvalue())
            raw=z.getvalue()
            return raw,"sha256:"+hashlib.sha256(raw).hexdigest()
        raw,digest=make()
        self.assertEqual(read_cell_pages_assets(raw,digest),assets)
        with self.assertRaises(ValueError):read_cell_pages_assets(raw,"sha256:"+"0"*64)
        raw,digest=make(True)
        with self.assertRaises(ValueError):read_cell_pages_assets(raw,digest)

if __name__=="__main__":unittest.main()


class ProviderFailureClassificationTests(unittest.TestCase):
    def test_safe_http_classification_does_not_infer_permissions(self):
        from urllib.error import HTTPError
        from adm_evidence import provider_error_reason
        for code,headers,expected in (
            (403,{"X-RateLimit-Remaining":"0"},"HTTP 403: RATE_LIMIT_EXHAUSTED"),
            (403,{"Retry-After":"60"},"HTTP 403: THROTTLED"),
            (403,{},"HTTP 403: FORBIDDEN_UNCLASSIFIED"),
            (429,{},"HTTP 429: THROTTLED"),
            (401,{},"HTTP 401: AUTHENTICATION_REQUIRED"),
            (404,{},"HTTP 404: NOT_FOUND_OR_INACCESSIBLE"),
            (503,{},"HTTP 503: PROVIDER_ERROR")):
            with self.subTest(code=code,headers=headers):
                exc=HTTPError("https://api.github.com",code,"sensitive message not emitted",headers,None)
                self.assertEqual(provider_error_reason(exc),expected)


class IndependentPublicationHistoryTests(unittest.TestCase):
    calendar_capture=AdmEvidenceTest.calendar_capture

    def test_artifact_digest_conflict_across_gap_does_not_produce_a_window(self):
        from adm_evidence import publication_history
        a,gap,b,c=[self.calendar_capture(h) for h in range(4)]
        del gap["members"][PLAY]
        gap["errors"][PLAY]={"status":"UNKNOWN"}
        for n,snapshot in enumerate((b,c),2):
            snapshot["members"][PLAY].update(checkout=str(n)*40)
            snapshot["members"][PLAY]["provenance"].update(run_id=10+n,job_id=1000+(10+n))
        b["members"][PLAY]["provenance"]["artifacts"][0]["digest"]="sha256:"+"f"*64
        c["members"][SIM].update(checkout="4"*40)
        c["members"][SIM]["provenance"].update(run_id=24,job_id=1000+(24))
        rows,states=publication_history([a,gap,b,c])
        self.assertEqual([r["repository"] for r in rows],[SIM])
        self.assertEqual(states[PLAY]["status"],"UNKNOWN")
        self.assertEqual(states[PLAY]["reason"],"contradictory history artifact identity")

    def test_other_member_diagnostic_addition_does_not_erase_distinct_window(self):
        from adm_evidence import publication_history
        a,b=[self.calendar_capture(h) for h in (0,1)]
        b["members"][PLAY]["checkout"]="2"*40
        b["members"][PLAY]["provenance"].update(run_id=11,job_id=1000+(11))
        b["members"][SIM]["macro"]["new_diagnostic"]="not a ledger change"
        rows,states=publication_history([a,b])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["repository"],PLAY)
        self.assertEqual(states[SIM]["status"],"MEASURE")
        self.assertIsNone(states[SIM]["current_net"])

    def test_missing_member_reports_unknown_not_zero_and_does_not_bridge(self):
        from adm_evidence import publication_history
        a,b,c,d=[self.calendar_capture(h) for h in range(4)]
        for index,snapshot in enumerate((b,c,d),2):
            snapshot["members"][PLAY]["checkout"]=str(index)*40
            snapshot["members"][PLAY]["provenance"].update(run_id=10+index,job_id=1000+(10+index))
        del b["members"][SIM]
        b["errors"][SIM]={"status":"UNKNOWN"}
        del d["members"][SIM]
        d["errors"][SIM]={"status":"UNKNOWN"}
        rows,states=publication_history([a,b,c,d])
        self.assertEqual(len(rows),3)
        self.assertEqual(states[SIM]["status"],"UNKNOWN")
        self.assertEqual(states[SIM]["history_boundary"],"MISSING_MEMBER")
        self.assertIsNone(states[SIM]["current_checkout"])
        self.assertEqual(states[SIM]["last_observed_checkout"],SHA)
        self.assertIsNone(states[SIM]["current_net"])
        self.assertFalse(states[SIM]["native_admissions_included"])

    def test_contradictory_same_checkout_isolated_to_its_producer(self):
        from adm_evidence import publication_history
        a,b=[self.calendar_capture(h) for h in (0,1)]
        b["members"][PLAY]["checkout"]="2"*40
        b["members"][PLAY]["provenance"].update(run_id=11,job_id=1000+(11))
        b["members"][SIM]["accepted_ids"]=["s0"]
        rows,states=publication_history([a,b])
        self.assertEqual([r["repository"] for r in rows],[PLAY])
        self.assertEqual(states[SIM]["status"],"UNKNOWN")
        self.assertEqual(states[SIM]["history_boundary"],"CONTRADICTORY_MEMBER_HISTORY")

    def test_invalid_member_projection_isolated_in_publication_history(self):
        from adm_evidence import publication_history,checked_capture
        for invalid,valid in ((PLAY,SIM),(SIM,PLAY)):
            with self.subTest(invalid=invalid):
                a,b=[self.calendar_capture(h) for h in (0,1)]
                b["members"][valid]["checkout"]="2"*40
                b["members"][valid]["provenance"].update(run_id=11,job_id=1000+(11))
                b["members"][invalid]["cohort_sha256"]="f"*64
                with self.assertRaises(ValueError):checked_capture(b)
                rows,states=publication_history([a,b])
                self.assertEqual([r["repository"] for r in rows],[valid])
                self.assertEqual(states[invalid]["status"],"UNKNOWN")
                self.assertEqual(states[valid]["status"],"COMPARABLE_WINDOWS")
                b["authority"]="INVALID"
                with self.assertRaises(ValueError):publication_history([a,b])

    def test_reused_run_across_checkouts_is_not_a_productivity_window(self):
        from adm_evidence import publication_history
        a,b=[self.calendar_capture(h) for h in (0,1)]
        b["members"][SIM]["checkout"]="2"*40
        rows,states=publication_history([a,b])
        self.assertFalse(rows)
        self.assertEqual(states[SIM]["status"],"UNKNOWN")
        self.assertEqual(states[SIM]["distinct_windows"],0)
        self.assertEqual(states[PLAY]["status"],"MEASURE")


class NativePublicationIsolationTests(unittest.TestCase):
    sim_macro_fixture=AdmEvidenceTest.sim_macro_fixture

    def native_fixture(self):
        data=self.sim_macro_fixture()
        q=data["phuma-certification-continuity.json"]
        rubric={k:{"status":"ASSESSED_SUFFICIENT","score":3,"reason":"fixture reviewed","evidence":[{"source":"fixture"}]} for k in "ABCDEFGH"}
        rubric["B"]["oracle_status"]="VERIFIED"
        q["published_native_admissions"]={"authority":"NATIVE_PUBLISHED_SEMANTIC_ADMISSION",
            "inventory":3,"activated":1,"semantic_pass":1,"records":[{"id":"native-fixture",
                "content_hash":"f"*64,"reviewed_content_hash":"e"*64,"criteria_revision":"7.10",
                "criteria":rubric,"oracle_status":"VERIFIED","semantic_status":"PASS_SEMANTIC",
                "teacher_status":"PENDING","empirical_status":"NOT_RUN",
                "publication":{"checkout":"2"*40,"run":12,"job":23,"deploy":"dep-fixture"}}]}
        q["macro"].update(active_inventory=3,published_semantic_pass=1,published_pending_admission=0)
        data["adm-r146-live-projection.json"]={"authority":"REVIEWED_ACTIVATION_BUILD_NO_SEMANTIC_PASS",
            "source_inventory":2,"live_inventory":3,"new_pass":0,
            "ids":[{"id":"native-fixture","reviewed_content_hash":"e"*64,"live_content_hash":"f"*64}]}
        return data

    def test_missing_native_projection_preserves_only_legacy_diagnostic(self):
        data=self.native_fixture()
        del data["adm-r146-live-projection.json"]
        with self.assertRaises(ValueError):project(SIM,SHA,data,{})
        row=project(SIM,SHA,data,{},isolate_native=True)
        m=row["macro"]
        self.assertEqual(row["denominator"],2)
        self.assertEqual(row["accepted_ids"],[])
        self.assertEqual(m["legacy_inventory_observed"],2)
        self.assertEqual(m["legacy_semantic_pass_observed"],0)
        self.assertEqual(m["native_publication_status"]["status"],"UNKNOWN")
        for key in ("inventory_observed","certified_in_observed_inventory","review_in_observed_inventory"):
            self.assertIsNone(m[key])
        self.assertNotIn("native_published",m)

    def test_valid_native_receipt_unchanged_in_advisory_mode(self):
        data=self.native_fixture()
        strict=project(SIM,SHA,data,{})
        advisory=project(SIM,SHA,data,{},isolate_native=True)
        self.assertEqual(strict,advisory)
        self.assertEqual(advisory["macro"]["certified_in_observed_inventory"],1)
        self.assertEqual(advisory["macro"]["native_publication_status"]["status"],"RECONCILED")
        self.assertEqual(advisory["accepted_ids"],[])

    def test_advisory_never_accepts_invalid_oracle_or_hash(self):
        for field,value in (("oracle_status","INCONCLUSIVE"),("content_hash","0"*64)):
            data=self.native_fixture()
            data["phuma-certification-continuity.json"]["published_native_admissions"]["records"][0][field]=value
            row=project(SIM,SHA,data,{},isolate_native=True)
            self.assertIsNone(row["macro"]["certified_in_observed_inventory"])
            self.assertNotIn("native_published",row["macro"])
            self.assertEqual(row["macro"]["native_publication_status"]["status"],"UNKNOWN")

    def test_legacy_identity_drift_still_fails_closed(self):
        data=self.native_fixture()
        data["phuma-pair-baseline.json"]["checkout"]="2"*40
        with self.assertRaises(ValueError):project(SIM,SHA,data,{},isolate_native=True)

    def test_source_unavailable_does_not_count_native_admissions_or_union(self):
        from adm_evidence import contractual_macro
        data=self.native_fixture()
        row=project(SIM,SHA,data,{},isolate_native=True,native_source_error="HTTP 403: FORBIDDEN_UNCLASSIFIED")
        r=contractual_macro({SIM:row},{},{},"2026-12-03T07:00:00Z")
        self.assertIsNone(r["roles"]["estudio"]["historical_native_admissions_unallocated"])
        self.assertEqual(r["roles"]["estudio"]["native_publication_status"]["reason"],"HTTP 403: FORBIDDEN_UNCLASSIFIED")
        self.assertIsNone(r["combined_certified"])
        self.assertFalse(r["exclusive_identity_verified"])

    def test_dep08_macro_native_sim_lower_bound_never_certifies_union(self):
        from adm_evidence import contractual_macro
        native={"authority":"NATIVE_EXCLUSIVE_ADMISSIONS_OBSERVED_NOT_UNION_CERTIFIED",
                "checkout":SHA,"observed_native_admissions":24,"new_pass":0,
                "full_exam_enabled":False}
        member={"checkout":SHA,"macro":{"certified_in_observed_inventory":300}}
        def observe(publication):
            receipt={"authority":"CONTRACTUAL_TARGETS_OBSERVATION_ONLY",
                     "simulacro":{"candidate_review":{"inventory":24},
                                  "native_publication":publication}}
            return contractual_macro({SIM:member},{},{SIM:receipt},"2026-12-03T12:00:00Z")
        r=observe(native)
        self.assertEqual(r["roles"]["simulacro"]["confirmed_minimum"],24)
        self.assertEqual(r["roles"]["simulacro"]["minimum_authority"],"NATIVE_SIM_OBSERVED_NOT_BILATERAL_EXCLUSIVITY")
        self.assertIsNone(r["roles"]["simulacro"]["certified"])
        self.assertIsNone(r["roles"]["estudio"]["confirmed_minimum"])
        self.assertEqual(r["roles"]["estudio"]["historical_native_admissions_unallocated"],300)
        self.assertIsNone(r["combined_certified"])
        self.assertFalse(r["exclusive_identity_verified"])
        for changes in ({"checkout":"2"*40},{"authority":"UNVERIFIED"},
                        {"observed_native_admissions":True},{"observed_native_admissions":1801},
                        {"observed_native_admissions":-1},{"new_pass":1},{"new_pass":False},
                        {"full_exam_enabled":True}):
            with self.subTest(changes=changes):
                bad=observe(native|changes)
                self.assertIsNone(bad["roles"]["simulacro"]["confirmed_minimum"])
                self.assertIsNone(bad["combined_certified"])


class StudySelectorObservationTests(unittest.TestCase):
    def fixture(self):
        from adm_evidence import ADM_LEVELS
        old=[];legacy=[];rows=[];held=[];decisions=[];published=[]
        historical_pub={"checkout":"2"*40,"run":3,"job":4,"deploy":"dep-old"}
        new_pub={"checkout":"3"*40,"ci_run":5,"render_deploy":"dep-new"}
        for n,level in enumerate(ADM_LEVELS):
            scope={"area":"matematicas","topic":"Aritmética","subtopic":"Operaciones","level":level}
            for j in range(50):
                i=f"old-{n}-{j}";h=hashlib.sha256(i.encode()).hexdigest()
                old.append({"id":i,"live_content_hash":h})
                legacy.append({"id":i,"content_hash":h,"semantic_status":"PASS_SEMANTIC",
                               "oracle_status":"VERIFIED","publication":historical_pub})
                if j<35:rows.append(dict(legacy[-1],scope=scope,bank_role="estudio",origin="HISTORICAL_RETAINED"))
                else:held.append(i)
            for j in range(15):
                i=f"new-{n}-{j}";h=hashlib.sha256(i.encode()).hexdigest()
                decisions.append({"id":i,"bank_role":"estudio","decision":"ACTIVATION_APPROVED_PENDING_PUBLICATION","oracle_status":"VERIFIED"})
                published.append({"id":i,"bank_role":"estudio","content_hash":h,"level":level,"study_paths":1,"fixture_only":False})
                rows.append({"id":i,"content_hash":h,"scope":scope,"origin":"NATIVE_SUCCESSOR","bank_role":"estudio",
                    "semantic_status":"PASS_SEMANTIC","oracle_status":"VERIFIED","publication":new_pub})
        receipt={"schema":1,"authority":"NATIVE_STUDY_C09_ACTIVATION_PENDING_PUBLICATION","repository":SIM,"scope":SCOPE,
                 "criteria_revision":"7.10","new_pass":0,"records":decisions,
                 "publication":{"authority":"E1_NATIVE_STUDY_C09_PUBLICATION","repository":SIM,"checkout":"3"*40,
                    "ci":{"checkout":"3"*40,"event":"push","conclusion":"success","run":5,"validate_job":6,"browser_job":7},
                    "render":{"checkout":"3"*40,"status":"live","id":"dep-new"},"records":published}}
        q={"study_publication":{"schema":1,"authority":"NATIVE_STUDY_SELECTOR_OBSERVATION_NO_NEW_PASS",
             "repository":SIM,"scope":SCOPE,"checkout":SHA,"inventory":150,"semantic_pass":150,"retained":105,
             "successors":45,"held":45,"held_ids":held,"records":rows,"new_pass":0,"exclusive_union_verified":False},
             "published_native_admissions":{"records":legacy},"exclusive_publication":{"records":[{"id":"sim","content_hash":"f"*64}]},"entries":[{"id":"base","content_hash":"e"*64}]}
        return q,receipt,{"ids":old},{"authority":"PRODUCER_NATIVE_PUBLICATION_RECONCILED","records":legacy}, {"authority":"NATIVE_EXCLUSIVE_ADMISSIONS_OBSERVED_NOT_UNION_CERTIFIED","checkout":SHA}
    def test_current_study_selector_not_added_to_historical_union(self):
        from adm_evidence import study_publication_observation,contractual_macro
        q,r,o,n,e=self.fixture()
        result=study_publication_observation(q,SHA,r,o,n,e)
        self.assertEqual((result["observed_native_admissions"],result["retained"],result["successors"],result["held"]),(150,105,45,45))
        member={"checkout":SHA,"macro":{"certified_in_observed_inventory":300}}
        contract={"authority":"CONTRACTUAL_TARGETS_OBSERVATION_ONLY","estudio":{"native_publication":result},"simulacro":{}}
        m=contractual_macro({SIM:member},{},{SIM:contract},"2026-12-04T00:00:00Z")
        self.assertEqual(m["roles"]["estudio"]["confirmed_minimum"],150)
        self.assertEqual(m["roles"]["estudio"]["historical_native_admissions_unallocated"],300)
        self.assertIsNone(m["combined_certified"])
        self.assertIsNone(m["roles"]["estudio"]["certified"])
        self.assertFalse(m["exclusive_identity_verified"])
    def test_study_rejects_stale_partition_hash_quota_and_overlap(self):
        from adm_evidence import study_publication_observation
        for mutate in (
            lambda q,r,o,n,e:q["study_publication"].update(checkout="2"*40),
            lambda q,r,o,n,e:q["study_publication"]["held_ids"].append(q["study_publication"]["records"][0]["id"]),
            lambda q,r,o,n,e:q["study_publication"]["records"][0].update(content_hash="a"*64),
            lambda q,r,o,n,e:q["study_publication"]["records"][0]["scope"].update(level="intermedio"),
            lambda q,r,o,n,e:q["exclusive_publication"]["records"].append({"id":q["study_publication"]["records"][0]["id"]}),
            lambda q,r,o,n,e:r["publication"]["records"][0].update(fixture_only=True),
            lambda q,r,o,n,e:q["study_publication"].update(semantic_pass=300),
            lambda q,r,o,n,e:q["study_publication"].update(new_pass=False),
            lambda q,r,o,n,e:e.update(checkout="2"*40),
            lambda q,r,o,n,e:n.update(authority="UNKNOWN")):
            q,r,o,n,e=self.fixture();mutate(q,r,o,n,e)
            with self.assertRaises((ValueError,KeyError,TypeError)):
                study_publication_observation(q,SHA,r,o,n,e)


class NativeRolePaceTests(unittest.TestCase):
    def snapshot(self,hour,checkout,run,study=True,sim=True):
        from adm_evidence import native_role_cohort,NATIVE_ROLE_AUTHORITY,NATIVE_ROLE_COHORT_SIZE
        def observe(repo):
            get,fetch=provider(repo)
            return observe_member(repo,get,fetch)
        s=capture(observe)
        s["observed_at"]=f"2026-12-04T{hour:02d}:00:00Z"
        member=s["members"][SIM]
        member["checkout"]=checkout;member["provenance"].update(run_id=run,job_id=20 if run==10 else 1000+run)
        member["native_role_cohorts"]={}
        for role,enabled in (("estudio",study),("simulacro",sim)):
            if not enabled:continue
            rows=[{"id":f"{role}-{n}","content_hash":hashlib.sha256(f"{role}-{n}".encode()).hexdigest(),
                   "bank_role":role,"semantic_status":"PASS_SEMANTIC","oracle_status":"VERIFIED"}
                  for n in range(NATIVE_ROLE_COHORT_SIZE[role])]
            pub={"authority":NATIVE_ROLE_AUTHORITY[role],"checkout":checkout,
                 "new_pass":0,"observed_native_admissions":len(rows)}
            member["native_role_cohorts"][role]=native_role_cohort(role,checkout,rows,pub)
            s["contractual_adm"]["roles"][role].update(checkout=checkout,native_publication=pub,confirmed_minimum=len(rows))
        return s
    def test_baseline_and_same_checkout_are_not_progress_windows(self):
        from adm_evidence import native_role_pace
        a=self.snapshot(0,SHA,10,False,False)
        b=self.snapshot(1,"2"*40,11)
        c=self.snapshot(2,"2"*40,11)
        r=native_role_pace([a,b,c])["roles"]
        for role,n in (("estudio",150),("simulacro",24)):
            self.assertEqual(r[role]["status"],"MEASURE")
            self.assertEqual(r[role]["accepted_count"],n)
            self.assertEqual(r[role]["distinct_windows"],0)
            self.assertIsNone(r[role]["net"])
            self.assertIsNone(r[role]["global_percentage"])
    def test_native_role_windows_and_revocation_are_scoped(self):
        from adm_evidence import native_role_pace
        a=self.snapshot(0,SHA,10);b=self.snapshot(1,"2"*40,11)
        # Synthetic future reviewed producer projection; no product decision.
        b["members"][SIM]["native_role_cohorts"]["estudio"]["accepted_ids"].pop()
        role=b["contractual_adm"]["roles"]["estudio"]
        role["confirmed_minimum"]=149;role["native_publication"]["observed_native_admissions"]=149
        r=native_role_pace([a,b])["roles"]
        self.assertEqual((r["estudio"]["net"],r["estudio"]["revoked"]),(-1,1))
        self.assertEqual(r["estudio"]["action"],"INVESTIGATE")
        self.assertEqual(r["simulacro"]["net"],0)
        self.assertEqual(r["simulacro"]["action"],"CONTINUE")
        self.assertIsNone(r["simulacro"]["global_certified"])
    def test_native_causal_projection_is_scoped_and_cannot_hide_revocation(self):
        from copy import deepcopy
        from adm_evidence import native_role_pace
        a=self.snapshot(0,SHA,10);b=self.snapshot(1,"2"*40,11)
        b["members"][SIM]["native_role_cohorts"]["simulacro"]["accepted_ids"].pop()
        role=b["contractual_adm"]["roles"]["simulacro"]
        role["confirmed_minimum"]=23
        role["native_publication"]["observed_native_admissions"]=23
        baseline=native_role_pace([a,b])["roles"]
        self.assertEqual(baseline["simulacro"]["action"],"INVESTIGATE")
        observed=baseline["simulacro"]["diagnostic"]
        keys=("line","repository","scope","criterion","cohort_sha256",
              "before_sha","after_sha","start","end","evidence_ref")
        reviewed={k:observed[k] for k in keys}
        reviewed.update(source_kind="REVIEWED_CAUSAL_PROJECTION",
                        material_insufficiency=False,independent_work=True,
                        authorized=True,cause_state="NEW",
                        reviewed_cause_evidence=True,cause_evidence_ref="synthetic:role-review",
                        active_equivalent_intervention=True,outcome="NOT_EXECUTED",
                        alternatives_exhausted=False)
        result=native_role_pace([a,b],[reviewed])
        self.assertEqual(result["roles"]["simulacro"]["action"],"RECOVER_EXISTING")
        self.assertIn("REVOCATION",result["roles"]["simulacro"]["sac"]["signals"])
        self.assertEqual(result["roles"]["estudio"]["action"],"CONTINUE")
        self.assertIsNone(result["roles"]["simulacro"]["global_certified"])
        for mutation in (
            lambda x:x.update(after_sha="f"*40),
            lambda x:x.update(scope="MAT-ARIT-01/unknown"),
            lambda x:x.update(source_kind="UNREVIEWED"),
        ):
            invalid=deepcopy(reviewed);mutation(invalid)
            with self.assertRaises(ValueError):
                native_role_pace([a,b],[invalid])
        with self.assertRaises(ValueError):
            native_role_pace([a,b],[reviewed,deepcopy(reviewed)])
        with self.assertRaises(ValueError):
            native_role_pace([a,b],{"invalid":"shape"})

    def test_missing_role_and_changed_cohort_reset_only_affected_history(self):
        from adm_evidence import native_role_pace,hash_json
        a=self.snapshot(0,SHA,10);b=self.snapshot(1,"2"*40,11,False,True);c=self.snapshot(2,"3"*40,12)
        r=native_role_pace([a,b,c])["roles"]
        self.assertEqual(r["estudio"]["distinct_windows"],0)
        self.assertEqual(r["simulacro"]["distinct_windows"],2)
        p=c["members"][SIM]["native_role_cohorts"]["simulacro"]
        p["records"][0]["content_hash"]="f"*64
        p["cohort_sha256"]=hash_json({"repository":SIM,"scope":p["scope"],"criterion":p["criterion"],"records":p["records"]})
        r=native_role_pace([a,b,c])["roles"]
        self.assertEqual(r["simulacro"]["history_boundary"],"COHORT_CHANGED")
        self.assertEqual(r["simulacro"]["distinct_windows"],0)
    def test_invalid_play_projection_does_not_erase_sim_native_role_windows(self):
        from adm_evidence import native_role_pace
        a=self.snapshot(0,SHA,10);b=self.snapshot(1,"2"*40,11)
        b["members"][PLAY]["cohort_sha256"]="f"*64
        r=native_role_pace([a,b])["roles"]
        for role in ("estudio","simulacro"):
            self.assertEqual(r[role]["status"],"COMPARABLE_WINDOWS")
            self.assertEqual(r[role]["distinct_windows"],1)
        b["members"][SIM]["cohort_sha256"]="f"*64
        r=native_role_pace([a,b])["roles"]
        for role in ("estudio","simulacro"):
            self.assertEqual(r[role]["status"],"UNKNOWN")

    def test_tamper_or_contradictory_checkout_does_not_invalidate_sibling(self):
        from adm_evidence import native_role_pace
        from copy import deepcopy
        a=self.snapshot(0,SHA,10);b=self.snapshot(1,"2"*40,11)
        b["members"][SIM]["native_role_cohorts"]["estudio"]["cohort_sha256"]="f"*64
        r=native_role_pace([a,b])["roles"]
        self.assertEqual(r["estudio"]["status"],"UNKNOWN")
        self.assertEqual(r["simulacro"]["distinct_windows"],1)
        b=deepcopy(a);b["observed_at"]="2026-12-04T01:00:00Z"
        b["members"][SIM]["native_role_cohorts"]["estudio"]["accepted_ids"].pop()
        b["contractual_adm"]["roles"]["estudio"]["confirmed_minimum"]=149
        b["contractual_adm"]["roles"]["estudio"]["native_publication"]["observed_native_admissions"]=149
        r=native_role_pace([a,b])["roles"]
        self.assertEqual(r["estudio"]["status"],"UNKNOWN")
        self.assertEqual(r["simulacro"]["status"],"MEASURE")


class MultiScopeNativePaceTests(unittest.TestCase):
    def test_pages_minimum_is_not_operations_pace(self):
        from adm_evidence import contractual_macro,checked_native_role,CELL_PAGES_AUTHORITY,native_role_pace
        from copy import deepcopy
        s=NativeRolePaceTests().snapshot(0,SHA,10)
        roles=s["contractual_adm"]["roles"]
        study=dict(roles["estudio"]["native_publication"],scope=SCOPE,exclusive_union_verified=False)
        old=roles["simulacro"]["native_publication"]
        exam=dict(old,observed_native_admissions=33,full_exam_enabled=False,
                  by_scope={SCOPE:old,"NATURALES-01":{"observed_native_admissions":9}})
        receipt={"authority":"CONTRACTUAL_TARGETS_OBSERVATION_ONLY",
                 "estudio":{"native_publication":study},"simulacro":{"native_publication":exam},
                 "cell_final_pages":{"authority":CELL_PAGES_AUTHORITY,"status":"OBSERVED",
                    "scope":"NATURALES-01","checkout":SHA,"new_pass":0,"exclusive_union_verified":False,
                    "full_exam_enabled":False,"estudio":150,"simulacro":18}}
        s["contractual_adm"]=contractual_macro(s["members"],{},{SIM:receipt},s["observed_at"])
        baseline=deepcopy(s)
        for role,total,count in (("estudio",300,150),("simulacro",42,24)):
            self.assertEqual(s["contractual_adm"]["roles"][role]["confirmed_minimum"],total)
            self.assertEqual(native_role_pace([s])["roles"][role]["accepted_count"],count)
            for mutation in ("total","checkout","missing","foreign","scope"):
                bad=deepcopy(s)["contractual_adm"]
                row=bad["roles"][role]
                if mutation=="total":row["confirmed_minimum"]+=1
                if mutation=="checkout":row["cell_final_pages"]["checkout"]="2"*40
                if mutation=="missing":bad["member_observations"].clear()
                if mutation=="foreign":row["native_publication"]["new_pass"]=1
                if mutation=="scope":bad["member_observations"][SIM]["cell_final_pages"]["scope"]="foreign"
                with self.assertRaises(ValueError):checked_native_role(dict(s,contractual_adm=bad),role)
        self.assertEqual(s,baseline)

    def test_new_cell_scope_does_not_change_operations_cohort(self):
        from adm_evidence import checked_native_role
        s=NativeRolePaceTests().snapshot(0,SHA,10)
        role=s["contractual_adm"]["roles"]["simulacro"]
        old=role["native_publication"]
        role.update(confirmed_minimum=33,native_publication={**old,"observed_native_admissions":33,
             "by_scope":{SCOPE:old,"NATURALES-01":{"observed_native_admissions":9}}})
        projection,_=checked_native_role(s,"simulacro")
        self.assertEqual(projection["denominator"],24)
        self.assertEqual(len(projection["accepted_ids"]),24)
        role["native_publication"]["by_scope"]["NATURALES-01"]["observed_native_admissions"]=10
        with self.assertRaises(ValueError):checked_native_role(s,"simulacro")
    def test_multiscope_rejects_wrong_declared_counts_before_receipts(self):
        from adm_evidence import multi_scope_exclusive_observation
        p={"scope":"MULTI_SCOPE","inventory":33,"semantic_pass":33,"by_scope":{SCOPE:24,"NATURALES-01":10}}
        with self.assertRaises(ValueError):multi_scope_exclusive_observation({"exclusive_publication":p},{},{},SHA,{},[])


class MultiScopeFailureIsolationTests(unittest.TestCase):
    def test_partial_scope_retains_operations_pace_but_not_cell(self):
        from adm_evidence import checked_native_role
        s=NativeRolePaceTests().snapshot(0,SHA,10)
        role=s["contractual_adm"]["roles"]["simulacro"]
        old=role["native_publication"]
        role.update(confirmed_minimum=24,native_publication={**old,"by_scope":{SCOPE:old},
            "scope_complete":False,"cell_observation_status":{"status":"UNKNOWN"}})
        projection,_=checked_native_role(s,"simulacro")
        self.assertEqual(projection["denominator"],24)
        role["confirmed_minimum"]=33
        with self.assertRaises(ValueError):checked_native_role(s,"simulacro")

    def test_cell_receipt_failure_preserves_verified_operations_only(self):
        from unittest.mock import patch
        from adm_evidence import multi_scope_exclusive_observation
        ids=[f"op{i}" for i in range(24)];cells=[f"cell{i}" for i in range(9)]
        rows=[{"id":i,"content_hash":f"{n+1:064x}"} for n,i in enumerate(ids+cells)]
        q={"entries":[{"id":"legacy","content_hash":"a"*64}],
           "published_native_admissions":{"records":[{"id":"historic","content_hash":"b"*64}]},
           "exclusive_publication":{"scope":"MULTI_SCOPE","inventory":33,"semantic_pass":33,
               "by_scope":{SCOPE:24,"NATURALES-01":9},"records":rows},
           "exclusive_cell_publication":{"records":[{"id":i} for i in cells]}}
        old={"observed_native_admissions":24,"strata":[],"checkout":SHA}
        with patch("adm_evidence.exclusive_publication_observation",return_value=old), \
             patch("adm_evidence.cell_native_observation",side_effect=ValueError("Cell receipt invalid")):
            result=multi_scope_exclusive_observation(q,{},dict.fromkeys(ids,{}),SHA,{},[{},{}])
            self.assertEqual(result["observed_native_admissions"],24)
            self.assertFalse(result["scope_complete"])
            self.assertEqual(set(result["by_scope"]),{SCOPE})
            self.assertEqual(result["cell_observation_status"]["status"],"UNKNOWN")
            q["exclusive_cell_publication"]["records"][0]["id"]=ids[0]
            with self.assertRaises(ValueError):
                multi_scope_exclusive_observation(q,{},dict.fromkeys(ids,{}),SHA,{},[{},{}])


class MultiScopeGrowthIsolationTests(unittest.TestCase):
    def test_appended_cell_records_do_not_erase_historical_verified_subsets(self):
        from unittest.mock import patch
        from adm_evidence import multi_scope_exclusive_observation
        ids=[f"op{i}" for i in range(24)]
        historical=[f"cell{i}" for i in range(9)]
        extra=["new1","new2","new3"]
        cells=historical+extra
        rows=[{"id":i,"content_hash":f"{n+1:064x}"} for n,i in enumerate(ids+cells)]
        q={"entries":[{"id":"legacy","content_hash":"a"*64}],
           "published_native_admissions":{"records":[{"id":"historic","content_hash":"b"*64}]},
           "exclusive_publication":{"scope":"MULTI_SCOPE","inventory":36,"semantic_pass":36,
               "by_scope":{SCOPE:24,"NATURALES-01":12},"records":rows},
           "exclusive_cell_publication":{"records":[{"id":i} for i in cells],
               "inventory":36,"operations_certified":24,"cell_semantic_pass":12,"cell_pending":0}}
        old={"observed_native_admissions":24,"strata":[],"checkout":SHA}
        decisions={"records":[{"id":i} for i in historical]}
        cell={"observed_native_admissions":9,"strata":[]}
        with patch("adm_evidence.exclusive_publication_observation",return_value=old), \
             patch("adm_evidence.cell_native_observation",return_value=cell) as verify:
            result=multi_scope_exclusive_observation(q,{},dict.fromkeys(ids,{}),SHA,{},[decisions,{}])
            self.assertEqual(result["observed_native_admissions"],33)
            self.assertFalse(result["scope_complete"])
            self.assertEqual(result["additional_observation_status"],{"status":"UNKNOWN","unverified_records":3})
            observed=verify.call_args.args[0]["exclusive_cell_publication"]
            self.assertEqual(set(r["id"] for r in observed["records"]),set(historical))
            self.assertEqual(observed["inventory"],33)
            q["exclusive_publication"]["by_scope"]["NATURALES-01"]=13
            with self.assertRaises(ValueError):
                multi_scope_exclusive_observation(q,{},dict.fromkeys(ids,{}),SHA,{},[decisions,{}])


class PublicationPaceConsumerTests(unittest.TestCase):
    calendar_capture=AdmEvidenceTest.calendar_capture

    def test_manual_and_authenticated_routes_have_same_publication_semantics(self):
        from adm_evidence import publication_pace,automatic_pace,history_windows
        from unittest.mock import patch
        a,b,c=[self.calendar_capture(h) for h in (0,1,2)]
        manual=publication_pace([a,b,c],[],"CALLER_REVIEWED")
        with patch("adm_evidence.prior_captures",return_value=([a,b],[])):
            automatic=automatic_pace(c)
        for field in ("members","pairs","sac","distinct_publication_windows","member_history"):
            self.assertEqual(manual[field],automatic[field])
        self.assertEqual(manual["distinct_publication_windows"],{PLAY:0,SIM:0})
        self.assertEqual(manual["sac"],[])
        self.assertNotIn("authenticated_prior_captures",manual)
        self.assertEqual(automatic["authenticated_prior_captures"],2)
        self.assertEqual(len(history_windows([a,b,c])),4)

    def test_reviewed_causal_projection_flows_through_existing_publication_pace(self):
        from copy import deepcopy
        from adm_evidence import publication_pace,automatic_pace
        from unittest.mock import patch
        a,b,c=[self.calendar_capture(h) for h in (0,1,2)]
        for n,row in enumerate((b,c),2):
            row["members"][PLAY]["checkout"]=str(n)*40
            row["members"][PLAY]["provenance"].update(run_id=10+n,job_id=1000+(10+n))
        base=publication_pace([a,b,c],[],"CALLER_REVIEWED")
        self.assertEqual(base["sac"][0]["action"],"INVESTIGATE")
        report=base["members"][0]
        fields=("line","repository","scope","criterion","cohort_sha256",
                "before_sha","after_sha","start","end","evidence_ref")
        projection={key:report[key] for key in fields}
        projection.update(source_kind="REVIEWED_CAUSAL_PROJECTION",
                          material_insufficiency=True,independent_work=True,
                          authorized=True,cause_state="NEW",
                          reviewed_cause_evidence=True,cause_evidence_ref="synthetic:causal",
                          active_equivalent_intervention=True,
                          outcome="NOT_EXECUTED",alternatives_exhausted=False)
        revised=publication_pace([a,b,c],[],"CALLER_REVIEWED",[projection])
        self.assertEqual(revised["causal_projections"],[projection])
        self.assertEqual(revised["sac"][0]["action"],"RECOVER_EXISTING")
        self.assertEqual(revised["sac"][0]["signals"],["STALLED"])
        self.assertEqual(revised["members"],base["members"])
        with patch("adm_evidence.prior_captures",return_value=([a,b],[])):
            automatic=automatic_pace(c,causal_projections=[projection])
            self.assertEqual(automatic["sac"],revised["sac"])
        for changes in ({"after_sha":"f"*40},{"source_kind":"UNREVIEWED"}):
            bad=dict(projection,**changes)
            with self.assertRaises(ValueError):
                publication_pace([a,b,c],[],"CALLER_REVIEWED",[bad])
        with self.assertRaises(ValueError):
            publication_pace([a,b,c],[],"CALLER_REVIEWED",[projection,deepcopy(projection)])
        with patch("adm_evidence.prior_captures",return_value=([a,b],[])):
            with self.assertRaises(ValueError):
                automatic_pace(c,causal_projections=[dict(projection,after_sha="f"*40)])

    def test_two_distinct_zero_progress_publications_still_trigger_sac(self):
        from adm_evidence import publication_pace
        a,b,c=[self.calendar_capture(h) for h in (0,1,2)]
        for n,row in enumerate((b,c),2):
            row["members"][PLAY]["checkout"]=str(n)*40
            row["members"][PLAY]["provenance"].update(run_id=10+n,job_id=1000+(10+n))
        report=publication_pace([a,b,c],[],"CALLER_REVIEWED")
        self.assertEqual(report["distinct_publication_windows"],{PLAY:2,SIM:0})
        self.assertEqual(len(report["sac"]),1)
        self.assertEqual(report["sac"][0]["repository"],PLAY)
        self.assertIn("STALLED",report["sac"][0]["signals"])
        self.assertEqual(report["sac"][0]["action"],"INVESTIGATE")


class PublicationReplayIsolationTests(unittest.TestCase):
    calendar_capture=AdmEvidenceTest.calendar_capture

    def test_nonadjacent_checkout_revisit_is_not_a_new_execution(self):
        from adm_evidence import publication_pace
        a,b,c,d=[self.calendar_capture(h) for h in (0,1,2,3)]
        b["members"][PLAY]["checkout"]="2"*40
        b["members"][PLAY]["provenance"].update(run_id=11,job_id=1000+(11))
        d["members"][PLAY]["checkout"]="3"*40
        d["members"][PLAY]["provenance"].update(run_id=12,job_id=1000+(12))
        report=publication_pace([a,b,c,d],[],"CALLER_REVIEWED")
        self.assertEqual(report["distinct_publication_windows"][PLAY],1)
        self.assertEqual(report["member_history"][PLAY]["history_boundary"],"REVISITED_CHECKOUT")
        self.assertNotIn("STALLED",report["sac"][0]["signals"])

    def test_nonadjacent_reused_run_or_mutated_checkout_isolated(self):
        from adm_evidence import publication_history
        for mutation in ("reused_run","mutated_checkout"):
            a,b,c=[self.calendar_capture(h) for h in (0,1,2)]
            b["members"][PLAY]["checkout"]="2"*40
            b["members"][PLAY]["provenance"].update(run_id=11,job_id=1000+(11))
            if mutation=="reused_run":
                c["members"][PLAY]["checkout"]="3"*40
            else:
                c["members"][PLAY]["accepted_ids"]=["p0","p1"]
            for n,row in enumerate((b,c),2):
                row["members"][SIM]["checkout"]=str(n)*40
                row["members"][SIM]["provenance"].update(run_id=20+n,job_id=1000+(20+n))
            rows,states=publication_history([a,b,c])
            self.assertEqual(states[PLAY]["status"],"UNKNOWN")
            self.assertEqual(states[SIM]["distinct_windows"],2)
            self.assertTrue(all(w["repository"]==SIM for w in rows))


class AdmHistoryReplayBoundaryTests(unittest.TestCase):
    calendar_capture=AdmEvidenceTest.calendar_capture


    def test_producer_job_identity_survives_publication_gap(self):
        from adm_evidence import publication_history
        a,gap,b,c=[self.calendar_capture(h) for h in range(4)]
        del gap["members"][PLAY]
        gap["errors"][PLAY]={"status":"UNKNOWN"}
        for n,row in enumerate((b,c),2):
            row["members"][PLAY].update(checkout=str(n)*40)
            row["members"][PLAY]["provenance"].update(run_id=10+n,job_id=20+n)
            row["members"][SIM].update(checkout=str(n)*40)
            row["members"][SIM]["provenance"].update(run_id=30+n,job_id=40+n)
        rows,states=publication_history([a,gap,b,c])
        self.assertEqual(states[PLAY]["distinct_windows"],1)
        self.assertEqual(states[SIM]["distinct_windows"],2)
        b["members"][PLAY]["provenance"]["job_id"]=a["members"][PLAY]["provenance"]["job_id"]
        rows,states=publication_history([a,gap,b,c])
        self.assertEqual(states[PLAY]["status"],"UNKNOWN")
        self.assertEqual(states[PLAY]["reason"],"contradictory history producer job identity")
        self.assertEqual(states[SIM]["distinct_windows"],2)
        self.assertTrue(all(w["repository"]==SIM for w in rows))

    def test_producer_job_identity_survives_native_role_gap(self):
        from adm_evidence import native_role_pace
        make=NativeRolePaceTests().snapshot
        a=make(0,SHA,10);gap=make(1,"2"*40,11,False,False)
        b=make(2,"3"*40,12);c=make(3,"4"*40,13)
        roles=native_role_pace([a,gap,b,c])["roles"]
        self.assertTrue(all(role["distinct_windows"]==1 for role in roles.values()))
        b["members"][SIM]["provenance"]["job_id"]=a["members"][SIM]["provenance"]["job_id"]
        roles=native_role_pace([a,gap,b,c])["roles"]
        for role in roles.values():
            self.assertEqual(role["status"],"UNKNOWN")
            self.assertEqual(role["distinct_windows"],0)
            self.assertEqual(role["reason"],"contradictory history producer job identity")
            self.assertIsNone(role["net"])

    def test_native_role_artifact_conflict_survives_missing_projection(self):
        from adm_evidence import native_role_pace
        make=NativeRolePaceTests().snapshot
        a=make(0,SHA,10); gap=make(1,"2"*40,11,False,False)
        b=make(2,"3"*40,12); c=make(3,"4"*40,13)
        b["members"][SIM]["provenance"]["artifacts"][0]["digest"]="sha256:"+"f"*64
        roles=native_role_pace([a,gap,b,c])["roles"]
        for role in roles.values():
            self.assertEqual(role["status"],"UNKNOWN")
            self.assertEqual(role["distinct_windows"],0)

    def test_publication_replay_after_gap_cannot_form_false_stall(self):
        from adm_evidence import publication_pace
        rows=[self.calendar_capture(h) for h in range(6)]
        del rows[1]["members"][PLAY]
        rows[1]["errors"][PLAY]={"status":"UNKNOWN"}
        for i,sha,run in ((2,"2"*40,11),(4,"3"*40,12),(5,"3"*40,12)):
            rows[i]["members"][PLAY].update(checkout=sha)
            rows[i]["members"][PLAY]["provenance"].update(run_id=run,job_id=20 if run==10 else 1000+run)
        report=publication_pace(rows,[],"CALLER_REVIEWED")
        self.assertEqual(report["member_history"][PLAY]["history_boundary"],"REVISITED_CHECKOUT")
        self.assertEqual(report["distinct_publication_windows"][PLAY],1)
        self.assertNotIn("STALLED",next(x for x in report["sac"] if x["repository"]==PLAY)["signals"])

    def test_native_role_replay_after_missing_projection_preserves_independent_role(self):
        from adm_evidence import native_role_pace
        make=NativeRolePaceTests().snapshot
        a=make(0,SHA,10);b=make(1,"2"*40,11,False,True)
        c=make(2,"3"*40,12);d=make(3,SHA,10);e=make(4,"4"*40,13)
        result=native_role_pace([a,b,c,d,e])["roles"]
        self.assertEqual(result["estudio"]["history_boundary"],"REVISITED_CHECKOUT")
        self.assertEqual(result["estudio"]["distinct_windows"],1)
        self.assertNotIn("STALLED",result["estudio"]["diagnostic"]["signals"])


class NativeCriterionBatchTests(unittest.TestCase):
    def setUp(self):
        from adm_evidence import NUMERIC_CHECK,NUMERIC_SOURCE
        self.source=NUMERIC_SOURCE
        self.old={"id":"x","check":NUMERIC_CHECK,"content_hash":"a"*64,"check_hash":"b"*64,"dependencies":"c"*64}
        self.new=dict(self.old,content_hash="d"*64)
        self.ledger={"schema":1,"receipts":[dict(self.old,repository=SIM,checkout=self.source["checkout"],
            run_id=self.source["run_id"],job_id=self.source["job_id"],status="VERIFIED_CHECK",result="success",
            evidence_kind="E1_CI_EXECUTED_NUMERIC_CHECK")]}
        self.queue={"checkout":SHA,"semanticPromotionAuthorized":False,"entries":[{"id":"x",
            "content_hash":self.new["content_hash"],"check_hash":self.new["check_hash"],
            "semantic_status":"REVIEW","technical_check":"REUSE_VERIFIED_CHECK"}]}

    def log(self,rows,checkout=SHA,ok=True):
        return ("\n".join(["[command]/usr/bin/git log -1 --format=%H",checkout,
            "# PHUMA_EXECUTED_CHECKS "+json.dumps({"checkout":checkout,"records":rows}),
            "# Subtest: Motor matemático v2: 270 reactivos con resultado comprobado de manera independiente",
            ("ok" if ok else "not ok")+" 1 - Motor matemático v2: 270 reactivos con resultado comprobado de manera independiente"])+"\n").encode()

    def test_real_execution_boundary(self):
        from adm_evidence import numeric_log_records
        self.assertEqual(numeric_log_records(self.log([self.new]),SHA),{"x":self.new})
        for raw in (self.log([self.new],checkout="2"*40),self.log([self.new],ok=False),
                    self.log([self.new,self.new]),self.log([dict(self.new,check_hash="bad")]),
                    self.log([self.new]).replace(b"[command]/usr/bin/git log -1 --format=%H",b"fake")):
            with self.assertRaises(ValueError):numeric_log_records(raw,SHA)

    def test_preserve_numeric_only_even_when_full_content_changes(self):
        from adm_evidence import numeric_receipt_batch
        b=numeric_receipt_batch(self.ledger,{"x":self.old},{"x":self.new},self.queue,SHA)
        self.assertEqual(b["counts"],{"PRESERVE_MATCHED_NUMERIC_SUBCHECK":1})
        self.assertTrue(b["records"][0]["content_changed"])
        self.assertFalse(b["reuse_authorized"]);self.assertFalse(b["product_pass"]);self.assertFalse(b["dispatch_authorized"])

    def test_changed_input_and_missing_live_receipt_are_isolated(self):
        from adm_evidence import numeric_receipt_batch
        changed=dict(self.new,dependencies="e"*64)
        b=numeric_receipt_batch(self.ledger,{"x":self.old},{"x":changed},self.queue,SHA)
        self.assertEqual(b["counts"],{"REVIEW_CHANGED_NUMERIC_INPUT":1})
        b=numeric_receipt_batch(self.ledger,{"x":self.old},{},self.queue,SHA)
        self.assertEqual(b["counts"],{"REVIEW_UNBOUND_NUMERIC_RECEIPT":1})

    def test_forged_historical_ledger_and_current_index_rejected_or_held(self):
        from adm_evidence import numeric_receipt_batch
        with self.assertRaises(ValueError):
            numeric_receipt_batch(self.ledger,{"x":dict(self.old,dependencies="e"*64)},{"x":self.new},self.queue,SHA)
        self.queue["entries"][0]["check_hash"]="f"*64
        b=numeric_receipt_batch(self.ledger,{"x":self.old},{"x":self.new},self.queue,SHA)
        self.assertEqual(b["counts"],{"REVIEW_UNBOUND_NUMERIC_RECEIPT":1})

    def test_play_native_partition_separates_preserved_and_pending(self):
        from adm_evidence import play_criterion_batch,checked_criterion_batch
        q=payload(PLAY)["qa-rdg-work-queue.json"];q["macro"]={"checkout":SHA}
        p={"run_id":1,"job_id":2}
        b=play_criterion_batch(q,SHA,p)
        self.assertEqual(b["counts"],{"preserved":1,"revalidation":0,"review":449})
        self.assertEqual(len(b["scopes"][0]["pending"]),449)
        obs={"checkout":SHA,"provenance":p,"macro":{"confirmed_minimum":1},"criterion_batch":b}
        self.assertEqual(checked_criterion_batch(PLAY,obs),b)
        b["current_source"]={"run_id":9,"job_id":2}
        with self.assertRaises(ValueError):checked_criterion_batch(PLAY,obs)

    def test_play_partition_rejects_unbound_preserved_identity(self):
        from adm_evidence import play_criterion_batch
        q=payload(PLAY)["qa-rdg-work-queue.json"];q["macro"]={"checkout":SHA}
        q["fronts"][0]["entries"][0]["live_content_sha256"]="d"*64
        with self.assertRaises(ValueError):play_criterion_batch(q,SHA,{})


    def test_legacy_projection_without_fingerprints_never_queries_receipts(self):
        data=payload(SIM)
        data["phuma-certification-continuity.json"]["counts"]["reuse_checks"]=2
        def mutate(run,job,meta,blobs):
            raw=archive({k:data[k] for k in FILES[SIM]["m0-verification"]})
            blobs[1]=raw
            meta["m0-verification"]["digest"]="sha256:"+hashlib.sha256(raw).hexdigest()
        get,fetch=provider(SIM,mutate)
        row=observe_member(SIM,get,fetch)
        self.assertEqual(row["criterion_batch"]["status"],"REVIEW_REQUIRED")
        self.assertEqual(row["accepted_ids"],[])
        self.assertFalse(row["criterion_batch"]["reuse_authorized"])


class OperationsBSourceTests(unittest.TestCase):
    def fixture(self):
        import base64
        from adm_evidence import OPERATIONS_B_ROOT,OPERATIONS_B_GRAPH,OPERATIONS_B_EXECUTION_INPUTS
        q=payload(PLAY)["qa-rdg-work-queue.json"];q["macro"]={"checkout":SHA}
        front=q["fronts"][0]
        sources={path:path.encode() for path in set(OPERATIONS_B_GRAPH)|OPERATIONS_B_EXECUTION_INPUTS}
        hashes={path:hashlib.sha256(raw).hexdigest() for path,raw in sources.items()}
        front["current_dependency_hashes"]=hashes
        p={"run_id":10,"job_id":20,"attempt":1,"event":"push",
           "artifacts":[{"id":30,"name":"phuma-rdg-incremental-work-queue","digest":"sha256:"+"a"*64}]}
        records=[{"id":row["id"],"content_sha256":row["content_sha256"],"status":"VERIFIED",
                  "observation_sha256":"b"*64} for row in front["entries"]]
        q["criterion_dependency_evidence"]={"scope":SCOPE,"criterion":"B","checkout":SHA,
            "authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","checkout_status":"CI_CHECKOUT_MATCH",
            "graph_status":"REVIEWED","missing_index_bindings":[],"root":OPERATIONS_B_ROOT,
            "imports":OPERATIONS_B_GRAPH,"execution_inputs":sorted(OPERATIONS_B_EXECUTION_INPUTS),
            "producer":{"repository":PLAY,"run_id":"10","attempt":"1","job":"verificar"},
            "files":{k:{"sha256":v,"checkout_sha256":v,"matches_review":True} for k,v in hashes.items()},
            "runtime_sha256":"c"*64,"individual_b_recheck":{"authority":"B_RECHECK_ONLY_NO_PASS_NO_REUSE",
            "status":"OBSERVED","records":records,"counts":{"VERIFIED":450}}}
        def get(repo,path):
            self.assertEqual(repo,PLAY)
            self.assertTrue(path.endswith("?ref="+SHA))
            path=path.split("?")[0].removeprefix("contents/")
            raw=sources[path]
            return {"path":path,"encoding":"base64","content":base64.b64encode(raw).decode(),
                    "sha":hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes(1)+raw).hexdigest()}
        return q,p,get

    def test_full_native_cohort_consumed_without_acceptance(self):
        from adm_evidence import observe_operations_b_source,play_criterion_batch,checked_criterion_batch
        q,p,get=self.fixture()
        b=observe_operations_b_source(q,SHA,p,get)
        self.assertEqual(b["counts"],{"VERIFIED":450})
        self.assertEqual(b["held"],[])
        self.assertFalse(b["complete_acceptance_boundary"])
        self.assertFalse(b["product_pass"]);self.assertFalse(b["reuse_authorized"]);self.assertFalse(b["dispatch_authorized"])
        batch=play_criterion_batch(q,SHA,p)
        batch["operations_b_source_review"]=b
        obs={"checkout":SHA,"provenance":p,"macro":{"confirmed_minimum":1},
             "identity":payload(PLAY)["phuma-pair-operations-index.json"]["records"],"criterion_batch":batch}
        self.assertEqual(checked_criterion_batch(PLAY,obs),batch)
        self.assertEqual(batch["counts"]["preserved"],1)
        b["reuse_authorized"]=True
        with self.assertRaises(ValueError):checked_criterion_batch(PLAY,obs)

    def test_operations_b_receipt_binds_to_the_reconciled_retry_attempt(self):
        from adm_evidence import observe_operations_b_source
        q,p,get=self.fixture()
        p["attempt"]=2
        q["criterion_dependency_evidence"]["producer"]["attempt"]="2"
        b=observe_operations_b_source(q,SHA,p,get)
        self.assertEqual(b["counts"],{"VERIFIED":450})
        self.assertFalse(b["product_pass"])
        self.assertFalse(b["reuse_authorized"])
        self.assertFalse(b["dispatch_authorized"])

        q,p,get=self.fixture()
        p["attempt"]=2
        with self.assertRaisesRegex(ValueError,"Operations B producer mismatch"):
            observe_operations_b_source(q,SHA,p,get)

    def test_identity_provenance_counts_and_graph_fail_closed(self):
        from adm_evidence import observe_operations_b_source
        for mutate in (
            lambda q,e,r:r[0].update(id=r[1]["id"]),
            lambda q,e,r:r[0].update(content_sha256="f"*64),
            lambda q,e,r:q["fronts"][0]["entries"][0].update(live_content_sha256="f"*64),
            lambda q,e,r:r[0].pop("observation_sha256"),
            lambda q,e,r:e["producer"].update(run_id="11"),
            lambda q,e,r:e["individual_b_recheck"].update(counts={"VERIFIED":449}),
            lambda q,e,r:e.update(imports={}),
            lambda q,e,r:e["files"][next(iter(e["files"]))].update(matches_review=False),
            lambda q,e,r:e.update(runtime_sha256="bad"),
        ):
            q,p,get=self.fixture();e=q["criterion_dependency_evidence"];r=e["individual_b_recheck"]["records"]
            mutate(q,e,r)
            with self.assertRaises(ValueError):observe_operations_b_source(q,SHA,p,get)

    def test_only_nonverified_ids_are_held(self):
        from adm_evidence import observe_operations_b_source
        q,p,get=self.fixture();r=q["criterion_dependency_evidence"]["individual_b_recheck"]
        r["records"][0].update(status="REVIEW");r["records"][0].pop("observation_sha256")
        r["counts"]={"VERIFIED":449,"REVIEW":1}
        b=observe_operations_b_source(q,SHA,p,get)
        self.assertEqual(b["counts"],r["counts"])
        self.assertEqual(b["held"],[{"id":"p0","content_sha256":"c"*64,"status":"REVIEW"}])
        self.assertFalse(b["reuse_authorized"])

    def test_actual_provider_bytes_must_match_the_native_graph(self):
        from adm_evidence import observe_operations_b_source
        q,p,get=self.fixture()
        path=next(iter(q["criterion_dependency_evidence"]["files"]))
        f=q["criterion_dependency_evidence"]["files"][path]
        f["sha256"]=f["checkout_sha256"]="f"*64
        q["fronts"][0]["current_dependency_hashes"][path]="f"*64
        with self.assertRaisesRegex(ValueError,"provider bytes mismatch"):
            observe_operations_b_source(q,SHA,p,get)


class CE01ReviewedSourceTests(unittest.TestCase):
    def fixture(self):
        from adm_evidence import CE01_HISTORICAL_LEDGER
        rows=[{"id":"ce"+str(i),"content_sha256":"a"*64,"live_content_sha256":"a"*64,
               "queue":"EVIDENCIA_VIGENTE","reasons":[],"ledger":CE01_HISTORICAL_LEDGER} for i in range(450)]
        proof={"records":[{"id":r["id"],"content_sha256":"a"*64,"oracle_status":"VERIFIED",
                 "scores":[3]*8,"teacher_status":"PENDING","empirical_status":"NOT_RUN","ui_paths":8}
                 for r in rows[:9]],"historical_receipt_blob":"2"*40,
               "dependencies":{"a":"b"*64,"b":"c"*64,"c":"d"*64}}
        graph={"a":["c"],"b":[],"c":[]};tree={p:"3"*40 for p in graph}
        evidence={"checkout":SHA,"scope":"NATURALES-01","criterion":"B",
                  "authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","historical_receipt_blob":"2"*40,
                  "roots":["a","b"],"imports":graph,"files":{p:{"sha256":v,"checkout_sha256":v,"blob":tree[p]}
                   for p,v in proof["dependencies"].items()},"runtime_sha256":"e"*64}
        queue={"macro":{"checkout":SHA},"fronts":[{"block_id":"NATURALES-01","entries":rows,"counts":{"selected":450}}],
               "cell_ce01_dependency_evidence":evidence}
        return queue,proof,tree

    def test_ce01_node_pair_only_preserves_observed_identity(self):
        from copy import deepcopy
        from unittest.mock import patch
        import adm_evidence as adm
        q,p,tree=self.fixture()
        e=q["cell_ce01_dependency_evidence"]
        pair=adm.CE01_NODE_PAIR
        p["dependencies"].update({str(i):"a"*64 for i in range(21)})
        p["dependencies"]["package.json"]=pair["baseline_manifest"]
        for path in [*p["dependencies"],adm.CE01_PROOF_PATH,adm.CE01_HISTORICAL_LEDGER,
                     "qa/certification/rdg/criterion-impact.mjs","qa/certification/rdg/incremental-index.mjs",
                     "qa/certification/rdg/cell-ce01-dependency-evidence.mjs"]:
            tree[path]="3"*40
        e["files"]["package.json"]={"sha256":pair["current_manifest"],
            "checkout_sha256":pair["current_manifest"],"blob":"3"*40}
        e.update(node_identity=dict(pair),checkout_status="UNBOUND",
                 producer=dict(repository=PLAY,run_id="7",job="verificar",attempt="1"))
        source=dict(event="push",attempt=1,run_id=7,job_id=8)
        graph={k:e[k] for k in ("roots","imports","files","runtime_sha256")}
        with patch.object(adm,"CE01_NODE_GRAPH",adm.ce01_node_digest(graph)):
            def project(data,after):
                return adm.ce01_node_projection(data,SHA,source,p,tree,after)
            self.assertEqual(len(project(q,{**tree,"unrelated":"4"*40})),9)
            self.assertEqual(p["dependencies"]["package.json"],pair["baseline_manifest"])
            for key,value in [("node_identity",{**pair,"reuse_authorized":True}),
                              ("node_identity",{**pair,"current_manifest":"9"*64}),
                              ("producer",{**e["producer"],"run_id":"9"}),
                              ("runtime_sha256","0"*64),("checkout","a"*40)]:
                changed=deepcopy(q)
                changed["cell_ce01_dependency_evidence"][key]=value
                with self.assertRaises(ValueError):project(changed,tree)
            with self.assertRaises(ValueError):project(q,{**tree,"0":"4"*40})
            q["fronts"][0]["entries"][0]["live_content_sha256"]="b"*64
            with self.assertRaises(ValueError):project(q,tree)

    def test_individual_source_rows_are_bound_to_current_native_index(self):
        from adm_evidence import ce01_checked_rows
        q,p,_=self.fixture()
        self.assertEqual(len(ce01_checked_rows(q,SHA,p)),9)
        q["fronts"][0]["entries"][0]["live_content_sha256"]="f"*64
        with self.assertRaises(ValueError):ce01_checked_rows(q,SHA,p)

    def test_transitive_graph_must_bind_all_reachable_inputs(self):
        from copy import deepcopy
        from adm_evidence import ce01_dependency_projection
        q,p,t=self.fixture()
        self.assertEqual(ce01_dependency_projection(q,SHA,p,t)["imports"],{"a":["c"],"b":[],"c":[]})
        for mutation in ("unreachable","unknown_child","hash","blob","checkout"):
            x=deepcopy(q);e=x["cell_ce01_dependency_evidence"]
            if mutation=="unreachable":e["imports"]["a"]=[]
            if mutation=="unknown_child":e["imports"]["a"]=["unknown"]
            if mutation=="hash":e["files"]["c"]["sha256"]="f"*64
            if mutation=="blob":e["files"]["c"]["blob"]="4"*40
            if mutation=="checkout":e["checkout"]="5"*40
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):ce01_dependency_projection(x,SHA,p,t)

    def test_missing_current_proof_is_local_review_without_provider_calls(self):
        from adm_evidence import observe_ce01_source
        q,_,_=self.fixture()
        r=observe_ce01_source(q,SHA,{},lambda *a:self.fail("no fetch without current proof"),
                              lambda *a:self.fail("no fetch without current proof"))
        self.assertEqual(r["status"],"REVIEW_CURRENT_PROOF_UNAVAILABLE")
        self.assertFalse(r["reuse_authorized"]);self.assertFalse(r["product_pass"])



    def test_ce01_setup_comparison_is_scoped_and_fails_closed(self):
        from adm_evidence import ce01_setup_delta
        def log(sha,node="v24.22.3"):
            return ("Current runner version: '2.338.2'\n"
                    "##[group]Runner Image Provisioner\nVersion: 20261111.635\n##[endgroup]\n"
                    "##[group]Runner Image\nImage: ubuntu-26.04\nVersion: 20261129.15.1\n##[endgroup]\n"
                    "Download action repository 'actions/checkout@v4' (SHA:"+"1"*40+")\n"
                    "Complete job name: verificar\n"
                    "[command]/usr/bin/git log -1 --format=%H\n"+sha+"\n"
                    "##[group]Environment details\nnode: "+node+"\nnpm: 11.8.0\n##[endgroup]\n"
                    "[command]/tmp/bun --revision\n1.4.5+a7733435c\n"
                    "##[group]Run bun install --frozen-lockfile\n").encode()
        old,new="2"*40,"3"*40
        tree={"bun.lock":"4"*40}
        match=ce01_setup_delta(log(old),log(new),old,new,tree,tree)
        self.assertEqual(match["status"],"OBSERVED_SETUP_AND_LOCK_MATCH")
        self.assertEqual(match["changed_fields"],[])
        for key in ("complete_acceptance_boundary","product_pass","reuse_authorized","dispatch_authorized"):
            self.assertFalse(match[key])
        changed=ce01_setup_delta(log(old),log(new,"v24.22.4"),old,new,tree,{"bun.lock":"5"*40})
        self.assertEqual(changed["status"],"OBSERVED_SETUP_CHANGED")
        self.assertEqual(changed["changed_fields"],["node","bun.lock"])
        for bad in (log(old),log(new).replace(b"npm: 11.8.0\n",b""),
                    log(new).replace(b"##[group]Run bun install --frozen-lockfile",b"other command")):
            with self.assertRaises(ValueError):ce01_setup_delta(log(old),bad,old,new,tree,tree)
        with self.assertRaises(ValueError):ce01_setup_delta(log(old),log(new),old,new,tree,{})


class NumericNativeConsumerTests(unittest.TestCase):
    setUp=NativeCriterionBatchTests.setUp
    def fixture(self):
        from adm_evidence import numeric_receipt_batch,hash_json,NUMERIC_NATIVE_AUTHORITY,NUMERIC_B_SOURCES
        q=self.queue
        e=q["entries"][0];e.update(area="matematicas",topic="Aritmética",subtopic="Operaciones",level="basico")
        receipt=self.ledger["receipts"][0]
        b=numeric_receipt_batch(self.ledger,{"x":self.old},{"x":self.new},q,SHA)
        b["current_source"]={"ledger_blob":"2"*40}
        hashes={p:"3"*64 for p in NUMERIC_B_SOURCES}
        q["native_numeric_source_review"]={"authority":NUMERIC_NATIVE_AUTHORITY,"new_pass":0,
            "reuse_authorized":False,"dispatch_authorized":False,
            "reviewed_source":{"repository":SIM,"checkout":self.source["checkout"],"run_id":self.source["run_id"],
                "job_id":self.source["job_id"],"reviewed_ledger_blob":"2"*40,
                "coordinator_review":"https://github.com/c2melendez/Academia_Play/actions/runs/49466266364"},
            "counts":{"PRESERVE_LEGACY_PARTIAL_B":1},
            "records":[{"id":"x","action":"PRESERVE_LEGACY_PARTIAL_B","source_review":"EXACT_REVIEWED_HISTORICAL_RECEIPT",
                "receipt_sha256":hash_json(receipt),"content_hash":e["content_hash"],"check_hash":e["check_hash"]}]}
        rubric={k:{"status":"MISSING"} for k in "ABCDEFGH"}
        rubric["B"]={"status":"ASSESSED_SUFFICIENT","score":4,"oracle_status":"VERIFIED","reason":"independent visible evaluation",
            "evidence":[{"content_hash":e["content_hash"],"source":"qa/certification/operations-adjudication.mjs","provenance":hashes}]}
        pending=list("ACDEFGH")
        q["adjudication"]={"authority":"DOSSIER_ASSEMBLY_ONLY_NO_PASS_NO_REUSE","routing_authority":"CURRENT_NATIVE_ROUTING_ONLY_NO_PASS_NO_REUSE",
            "repository":SIM,"criteria_revision":"7.11","new_pass":0,"activation_authorized":False,"inventory":1,
            "records":[{"id":"x","content_hash":e["content_hash"],"semantic_status":"REVIEW","criteria_revision":"7.11",
                "criteria":rubric,"stale_criteria":[],"pending":pending,"insufficient":[],"decision":"COMPLETE_CRITERIA"}]}
        q["production_batches"]={"authority":"WORK_BATCHES_ONLY_NO_PASS_NO_REUSE","new_pass":0,"unique_ids":1,
            "batches":[{"scope":json.dumps([e[k] for k in ("area","topic","subtopic","level")]),
                "stage":"COMPLETE_CRITERIA","criteria":pending.copy(),"items":[{"id":"x","content_sha256":e["content_hash"]}]}]}
        return q,b,hashes

    def test_exact_native_source_independent_B_and_remaining_task(self):
        from adm_evidence import numeric_consumer_projection
        q,b,h=self.fixture()
        r=numeric_consumer_projection(q,self.ledger,b,h)
        self.assertEqual(r["counts"],{"PRESERVE_INDEPENDENT_B_COMPLETE_REMAINING":1})
        self.assertEqual(r["remaining_criterion_counts"],dict.fromkeys("ACDEFGH",1))
        self.assertFalse(r["product_pass"]);self.assertFalse(r["reuse_authorized"])

    def test_source_mismatch_and_native_task_mutations_fail_closed(self):
        from adm_evidence import numeric_consumer_projection
        from copy import deepcopy
        q,b,h=self.fixture()
        for mutation in ("receipt_hash","task_hash","duplicate_task","missing_criterion","scope","stale","promotion"):
            x=deepcopy(q)
            if mutation=="receipt_hash":x["native_numeric_source_review"]["records"][0]["receipt_sha256"]="f"*64
            if mutation=="task_hash":x["production_batches"]["batches"][0]["items"][0]["content_sha256"]="f"*64
            if mutation=="duplicate_task":x["production_batches"]["batches"]*=2
            if mutation=="missing_criterion":x["production_batches"]["batches"][0]["criteria"].remove("G")
            if mutation=="scope":x["production_batches"]["batches"][0]["scope"]='["other"]'
            if mutation=="stale":x["entries"][0]["technical_check"]="REVALIDATE_CHECK"
            if mutation=="promotion":x["adjudication"]["new_pass"]=1
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                numeric_consumer_projection(x,self.ledger,b,h)

    def test_independent_B_mismatch_not_counted_as_preserved(self):
        from adm_evidence import numeric_consumer_projection
        q,b,h=self.fixture()
        # Keep the historical numeric subcheck; a mismatching current source
        # is not proof of B and cannot increase its accepted count.
        current=dict(h);current[next(iter(h))]="f"*64
        r=numeric_consumer_projection(q,self.ledger,b,current)
        self.assertEqual(r["counts"],{"REVIEW_INDEPENDENT_B_OR_ROUTE":1})
        self.assertEqual(r["remaining_criterion_counts"],{})
        self.assertFalse(r["reuse_authorized"])

    def test_legacy_missing_projection_has_no_provider_read(self):
        from adm_evidence import observe_numeric_consumer
        q,b,h=self.fixture()
        del q["native_numeric_source_review"]
        r=observe_numeric_consumer(q,self.ledger,b,lambda *a:self.fail("legacy projection must not fetch source"))
        self.assertEqual(r["status"],"LEGACY_INDEX_NO_NATIVE_SOURCE_REVIEW")
        self.assertFalse(r["reuse_authorized"])


class ProportionsFinalPagesEvidenceTest(unittest.TestCase):
    def fixture(self):
        from adm_evidence import hash_json,ADM_LEVELS,PROPORTIONS_SCOPE
        old=[];active=[];decisions=[];published=[]
        for level in ADM_LEVELS:
            for f in range(5):
                for n in range(10):
                    i=f"adm-r169-proporciones-{level}-{f}-{n}"
                    q={"id":i,"level":level,"area":"matematicas","topic":"Aritmética","subtopic":"Proporciones"}
                    h=hash_json(q);old.append({"id":i,"content_hash":h})
                    if (f,n)!=(0,9):active.append(q);continue
                    new={**q,"id":"successor-"+level,"bankRole":"estudio"}
                    active.append(new);nh=hash_json(new)
                    decisions.append({"id":new["id"],"bank_role":"estudio","level":level,"reviewed_content_hash":"a"*64,
                        "proposed_live_content_hash":nh,"criteria_scores":"33333333","oracle_status":"VERIFIED",
                        "decision":"ADJUDICATION_ACCEPTED_PENDING_CURRENT_PAIR_PUBLICATION","semantic_status":"REVIEW",
                        "teacher_status":"PENDING","empirical_status":"NOT_RUN","proposed_replacement_id":i,
                        "retirement_authorized":False})
                    published.append({"id":new["id"],"level":level,"content_hash":nh,"previous_selector_id":i,
                        "positions":50,"retained":49})
        def exp(name,rows):return ("export const "+name+"="+json.dumps(rows,ensure_ascii=False)+";\n").encode()
        assets={"revision-docente.txt":(SHA+"\n").encode(),"data/approvedProportions.js":exp("PROPORTIONS_STUDY",active),
                "data/questionBank.js":b"fixture selector","data/contractualPublished.js":exp("EXCLUSIVE_BANK",[{"id":"other"}])}
        p={"destination":"github-pages","status":"OBSERVED","surface":"PROPORCIONES_STUDY","checkout":"2"*40,
           "deployment":"2"*40,"pages_artifact_sha256":"b"*64,"ci_push_run":1,"pages_run":2,
           "pages_deploy_job":3,"pages_artifact":4,"records":published,"observed_bytes_sha256":{
               k:hashlib.sha256(assets[k]).hexdigest() for k in ("data/approvedProportions.js","data/questionBank.js")}}
        receipt={"schema":1,"repository":SIM,"scope":PROPORTIONS_SCOPE,"criteria_revision":"7.11",
                 "authority":"NATIVE_ADJUDICATION_WITH_STUDY_SELECTOR_PAGES_OBSERVATION","publication_pending":False,
                 "activation":False,"full_exam_enabled":False,"new_pass":0,"records":decisions,"publication":p}
        native={"authority":"PRODUCER_NATIVE_PUBLICATION_RECONCILED","records":old}
        return assets,receipt,native

    def test_active_retained_and_pending_are_not_double_counted(self):
        from adm_evidence import reconcile_proportions_study_pages,PROPORTIONS_STUDY_AUTHORITY
        a,p,n=self.fixture();out=reconcile_proportions_study_pages(a,SHA,p,n)
        self.assertEqual((out["authority"],out["active"],out["historical_admissions_retained"],out["successors_review"]),
                         (PROPORTIONS_STUDY_AUTHORITY,150,147,3))
        self.assertEqual(len(out["records"]),150)
        self.assertEqual(sum(r["status"]=="REVIEW" for r in out["records"]),3)
        self.assertEqual(out["new_pass"],0)
        self.assertFalse(out["retirement_authorized"])
        self.assertFalse(out["exclusive_union_verified"])

    def test_current_proportions_e1_reconciles_pages_without_replacing_legacy(self):
        import adm_evidence as a
        from unittest.mock import patch
        assets,p,n=self.fixture()
        old=a.reconcile_proportions_study_pages(assets,SHA,p,n)
        assets.update({"src/main.js":b"current","data/questionBank.js":b"current selector"})
        pub={"marker":"2"*40,"assets":{k:hashlib.sha256(v).hexdigest() for k,v in assets.items() if k!="revision-docente.txt"}}
        proof={"pages":pub,"checkout":pub["marker"]}
        e={"authority":"NATIVE_PROPORTIONS_STUDY_E1_RECONCILED","repository":SIM,
           "scope":a.PROPORTIONS_SCOPE,"checkout":pub["marker"],"publication":pub,
           "new_pass":0,"exclusive_union_verified":False,"full_exam_enabled":False,
           "records":[{"id":r["id"],"content_hash":r["content_hash"],"semantic_status":"PASS_SEMANTIC"} for r in old["records"]],
           "admissions":[{"id":r["id"]} for r in p["records"]],
           "retired_from_study_only":old["previous_selector_ids_inactive"]}
        with patch.object(a,"PROPORTIONS_E1_DIGEST",a.hash_json(e)):
            read=lambda files,data:a.reconcile_proportions_study_pages(files,SHA,p,n,e1=data,proof=proof)
            out=read(assets,e)
            self.assertEqual((out["native_successors_observed"],out["new_pass"],out["reuse_authorized"]),(3,0,False))
            r={"proportions_study_pages":out}
            macro=lambda:a.contractual_macro({SIM:{"checkout":SHA,"macro":{}}},{},{SIM:r},None)
            self.assertEqual(macro()["roles"]["estudio"]["confirmed_minimum"],150)
            self.assertIsNone(macro()["combined_certified"])
            for path in pub["assets"]:
                with self.assertRaises(ValueError):read({**assets,path:b"changed"},e)
            for bad in (None,dict(e,new_pass=1),dict(e,records=e["records"][:-1])):
                with self.assertRaises(ValueError):read(assets,bad)
            out["reported_e1"]=dict(e,new_pass=1)
            self.assertIsNone(macro()["roles"]["estudio"]["confirmed_minimum"])

    def test_proportions_reader_rejects_drift_or_unauthorized_promotion(self):
        from adm_evidence import reconcile_proportions_study_pages
        cases=[
            lambda a,p,n:a.update({"revision-docente.txt":b"other"}),
            lambda a,p,n:a.update({"data/questionBank.js":b"drift"}),
            lambda a,p,n:n["records"][0].update({"content_hash":"c"*64}),
            lambda a,p,n:p["records"][0].update({"semantic_status":"PASS_SEMANTIC"}),
            lambda a,p,n:p["records"][0].update({"retirement_authorized":True}),
            lambda a,p,n:p["publication"]["records"][0].update({"previous_selector_id":p["records"][1]["proposed_replacement_id"]}),
            lambda a,p,n:n["records"].pop(),
        ]
        for mutate in cases:
            with self.subTest(mutate=mutate):
                a,p,n=self.fixture();mutate(a,p,n)
                with self.assertRaises(ValueError):reconcile_proportions_study_pages(a,SHA,p,n)

    def test_proportions_macro_adds_retained_only_to_independent_scopes(self):
        from adm_evidence import reconcile_proportions_study_pages,contractual_macro,CELL_PAGES_AUTHORITY
        a,p,n=self.fixture();obs=reconcile_proportions_study_pages(a,SHA,p,n)
        member={"checkout":SHA,"macro":{}}
        ops={"authority":"NATIVE_STUDY_SELECTOR_OBSERVED_NOT_UNION_CERTIFIED","checkout":SHA,"scope":SCOPE,
             "observed_native_admissions":150,"new_pass":0,"exclusive_union_verified":False}
        cell={"authority":CELL_PAGES_AUTHORITY,"status":"OBSERVED","checkout":SHA,"scope":"NATURALES-01",
              "estudio":150,"simulacro":18,"new_pass":0,"exclusive_union_verified":False,"full_exam_enabled":False}
        r={"authority":"CONTRACTUAL_TARGETS_OBSERVATION_ONLY","estudio":{"native_publication":ops},
           "simulacro":{},"cell_final_pages":cell,"proportions_study_pages":obs}
        out=contractual_macro({SIM:member},{},{SIM:r},"2026-12-15T00:00:00Z")
        self.assertEqual(out["roles"]["estudio"]["confirmed_minimum"],447)
        self.assertIsNone(out["combined_certified"])
        r["proportions_study_pages"]={**obs,"checkout":"3"*40}
        out=contractual_macro({SIM:member},{},{SIM:r},"2026-12-15T00:00:00Z")
        self.assertEqual(out["roles"]["estudio"]["confirmed_minimum"],300)

class CE01ComponentTests(unittest.TestCase):
    def test_component_masks_are_checked_against_frozen_models(self):
        from adm_evidence import ce01_paths
        models=[dict(id=str(i),content_sha256=hashlib.sha256(str(i).encode()).hexdigest(),
                     visible_decisions=[True,False,True]) for i in range(9)]
        rows=[dict(id=m["id"],content_sha256=m["content_sha256"],engine=e,version="1",mask=b,
                   profile=("desktop","mobile")[b%2],ok=b==5,feedback_sha256="a"*64)
              for m in models for e in ("chromium","firefox") for b in range(8)]
        self.assertEqual(ce01_paths(rows[::-1],models),{"chromium":"1","firefox":"1"})
        for change in ({"id":"1"},{"ok":True},{"mask":False},{"profile":"mobile"},{"version":"2"},
                       {"content_sha256":"b"*64},{"feedback_sha256":"bad"},{"engine":"other"}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                ce01_paths([rows[0]|change]+rows[1:],models)
        with self.assertRaises(ValueError):ce01_paths(rows[:-1],models)

    def test_component_capture_is_not_a_route_or_a_grant(self):
        from adm_evidence import checked_ce01_m4,M4_INPUTS
        from implementation_audit import derive_cell
        ui=dict(checkout=SHA,run=42,attempt=1,job=1,artifact=2,digest="sha256:"+"1"*64,
                authority="CE01_COMPONENT_BROWSER_ONLY",inputs=M4_INPUTS,paths=144,
                versions={"chromium":"1","firefox":"2"},bundle="a"*64,css="b"*64)
        checked_ce01_m4(ui,SHA,42)
        for change in (dict(checkout="2"*40),dict(run=43),dict(attempt=True),dict(inputs="f"*64),
                       dict(paths=143),dict(authority="PASS"),dict(reuse_authorized=True),dict(digest="bad")):
            with self.subTest(change=change),self.assertRaises(ValueError):
                checked_ce01_m4(ui|change,SHA,42)
        ce={"status":"NODE_IDENTITY_ONLY_REVIEW_UI"}
        batch=dict(status="NATIVE_PLAY_PARTITION_RECONCILED",ce01_source_review=ce,
                   counts=dict(preserved=900,revalidation=0,review=43))
        def cell():
            return derive_cell("PLAY",5,{}, {}, {},{"criterion_batch":batch},{},SHA)
        before=cell()
        self.assertIn("Recuperar evidencia de interfaz",before["next_action"])
        ce["component_m4"]=ui
        after=cell()
        self.assertIn("ruta real y publicación",after["next_action"])
        self.assertEqual(before["state"],after["state"])

    def test_m4_requires_same_push_job_archive_and_tree(self):
        import adm_evidence as adm
        from unittest.mock import patch
        steps=[{"name":s,"conclusion":"success"} for s in
               ("Servir compilación local y verificar navegadores","Conservar capturas y solicitudes de red")]
        job=dict(id=33,name="M4 - navegadores reales y privacidad de solicitudes",run_id=42,run_attempt=1,
                 head_sha=SHA,status="completed",conclusion="success",steps=steps,
                 started_at="2026-12-16T00:00:00Z",completed_at="2026-12-16T00:03:00Z")
        deps={"fixture":"a"*64}
        tree={"fixture":"b"*40}
        data=dict(checkout=SHA,run="42",attempt="1",authority="CE01_COMPONENT_BROWSER_ONLY",
                  dependencies=deps,new_pass=0,reuse_authorized=False,publication_authorized=False,
                  bundle_sha256="1"*64,css_sha256="2"*64,records=[])
        def observe(j=job,t=tree,artifact=None,**change):
            stream=io.BytesIO()
            with zipfile.ZipFile(stream,"w") as archive:
                archive.writestr("test/ce01-browser.json",json.dumps(data|change))
            raw=stream.getvalue()
            a=dict(id=11,name=adm.M4_NAME,expired=False,created_at="2026-12-16T00:02:00Z",
                   workflow_run=dict(id=42,head_sha=SHA,repository_id=15),
                   digest="sha256:"+hashlib.sha256(raw).hexdigest())
            return adm.ce01_m4(lambda *_:dict(total_count=1,artifacts=[a|(artifact or {})]),
                               lambda *_:raw,SHA,42,[j],15,t,[])
        with patch.object(adm,"M4_INPUTS",adm.ce01_node_digest(deps)), \
             patch.object(adm,"M4_BLOBS",adm.ce01_node_digest(tree)), \
             patch.object(adm,"ce01_paths",return_value={"chromium":"1","firefox":"2"}):
            self.assertEqual(observe(t=tree|{"unrelated":"c"*40})["artifact"],11)
            for mutation in (dict(j=job|dict(run_attempt=2)),dict(j=job|dict(steps=[])),
                             dict(artifact=dict(expired=True)),dict(artifact=dict(digest="bad")),
                             dict(artifact=dict(created_at="2026-12-16T00:05:00Z")),
                             dict(t={"fixture":"c"*40}),dict(checkout="c"*40),dict(run="43"),
                             dict(new_pass=False),dict(reuse_authorized=True),dict(publication_authorized=True)):
                with self.subTest(mutation=mutation),self.assertRaises(ValueError):observe(**mutation)
