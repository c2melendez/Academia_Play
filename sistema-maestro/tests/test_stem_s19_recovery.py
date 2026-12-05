import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from s19_recovery import PATTERNS,residual_plan,digest_ids,verify_dynamic_preflight,verify_dynamic_aggregate,observe_dynamic_campaign,verify_dynamic_shard,cancelled_observation,get_observation,diagnostic_function_debt,verify_incomplete_dynamic_shard

class RecoveryTests(unittest.TestCase):
    def fixture(self):
        names={
            "parsing":"app.services.parsing.x_parse__mutmut_",
            "ast-responses":"app.services.ast_validator.x_validate__mutmut_",
            "evaluate":"app.routers.evaluate.x_eval__mutmut_",
            "solve-a-g":"app.services.solve_service.x__absolute__mutmut_",
            "solve-h":"app.services.solve_service.x__hyperbolic__mutmut_",
            "solve-other-private":"app.services.solve_service.x__rational__mutmut_",
            "solve-public":"app.services.solve_service.x_solve__mutmut_",
        }
        universe={s:[prefix+str(i) for i in range(1,4 if s=="parsing" else 2)] for s,prefix in names.items()}
        all_ids=[i for values in universe.values() for i in values]
        identity={"checkout":"a"*40,"mutmut":"3.8.0","python":"3.12.16",
                  **{k:"b"*64 for k in ("config_sha256","requirements_sha256","qa_requirements_sha256","environment_sha256")}}
        preflight={"acceptance":"PREFLIGHT_ONLY","identity":identity,"total":len(all_ids),"inventory_sha256":digest_ids(all_ids),
                   "witness":universe["ast-responses"][0],"status":"killed"}
        rows=[{"schema":1,"shard":s,"identity":dict(identity),"exit_code":0,"patterns":list(PATTERNS[s]),
               "inventory":{i:"survived" if i in universe[s] else "not checked" for i in all_ids}}
              for s in names if s!="parsing"]
        return preflight,rows

    def test_exact_residual_union_and_no_acceptance(self):
        p,r=self.fixture()
        result=residual_plan(p,r,2)
        self.assertEqual(result["total"],9)
        self.assertEqual(result["completed_report_ids"],6)
        self.assertEqual(result["residual_ids"],3)
        self.assertEqual([x["selected"] for x in result["residual_chunks"]],[2,1])
        self.assertEqual(result["acceptance"],"REVIEW_REQUIRED")

    def test_reject_incomplete_mixed_or_contaminated_shards(self):
        for alter in (lambda p,r:r.pop(),lambda p,r:r[0].update(exit_code=1),
                      lambda p,r:r[0]["identity"].update(checkout="c"*40),
                      lambda p,r:r[0]["inventory"].update({"app.services.parsing.x_parse__mutmut_1":"killed"}),
                      lambda p,r:p.update(inventory_sha256="c"*64),
                      lambda p,r:r[0]["inventory"].pop(next(iter(r[0]["inventory"])))):
            p,r=self.fixture();alter(p,r)
            with self.subTest(alter=alter),self.assertRaises(ValueError):residual_plan(p,r)

    def dynamic_fixture(self):
        p,r=self.fixture()
        universe=set(r[0]["inventory"])
        parsing=sorted(k for k in universe if k.startswith("app.services.parsing"))
        p["partitions"]={"parsing-01":parsing,**{s:list(v) for s,v in PATTERNS.items() if s!="parsing"}}
        raw="\n".join(f"{k}: "+("killed" if k==p["witness"] else "not checked") for k in sorted(universe))
        return p,raw

    def test_dynamic_preflight_preserves_exact_union(self):
        p,raw=self.dynamic_fixture()
        universe,parts=verify_dynamic_preflight(p,raw)
        self.assertEqual(len(universe),9)
        self.assertEqual(len(parts["parsing-01"]),3)
        p["partitions"]["parsing-01"].pop()
        with self.assertRaises(ValueError):verify_dynamic_preflight(p,raw)

    def test_exact_successor_preflight_all_groups_and_slow_limit(self):
        p,raw=self.dynamic_fixture()
        _,legacy=verify_dynamic_preflight(p,raw)
        with self.assertRaises(ValueError):
            verify_dynamic_preflight(p,raw,exact_required=True)
        ids=set.union(*legacy.values())
        ids.update("app.services.solve_service.x__hyperbolic__mutmut_"+str(i) for i in range(1,202))
        ids.update("app.services.parsing.x_parse__mutmut_"+str(i) for i in range(1,402))
        from s19_recovery import owner
        plan={}
        for group in PATTERNS:
            names=sorted(k for k in ids if owner(k)==group)
            limit=200 if group=="solve-h" else 400
            for i in range(0,len(names),limit):
                plan[f"{group}-{i//limit+1:02d}"]=names[i:i+limit]
        p.update(total=len(ids),inventory_sha256=digest_ids(ids),partitions=plan)
        raw="\n".join(f"{k}: "+("killed" if k==p["witness"] else "not checked") for k in sorted(ids))
        universe,parts=verify_dynamic_preflight(p,raw,exact_required=True)
        self.assertEqual(set(universe),ids)
        self.assertEqual(len(parts["parsing-01"]),400)
        self.assertEqual(len(parts["parsing-02"]),1)
        self.assertEqual(len(parts["solve-h-01"]),200)
        self.assertEqual(len(parts["solve-h-02"]),1)
        from copy import deepcopy
        for alter in (lambda x:x["partitions"]["solve-h-01"].append(x["partitions"]["solve-h-02"][0]),
                      lambda x:x["partitions"]["solve-h-02"].clear(),
                      lambda x:x["partitions"]["solve-h-01"].reverse(),
                      lambda x:x["partitions"].update({"solve-h":list(PATTERNS["solve-h"])})):
            damaged=deepcopy(p);alter(damaged)
            with self.subTest(alter=alter),self.assertRaises(ValueError):
                verify_dynamic_preflight(damaged,raw)

    def test_explicit_successor_without_run_is_unknown_not_historical_pass(self):
        repo="c2melendez/precision-lab-plus"; head="a"*40
        calls=[]
        def get(repository,path):
            self.assertEqual(repository,repo)
            calls.append(path)
            if path=="pulls/65":
                return {"state":"open","head":{"sha":head,"repo":{"full_name":repo}},
                        "base":{"repo":{"full_name":repo}}}
            if path.startswith("actions/runs?"):
                return {"total_count":0,"workflow_runs":[]}
            self.fail("unexpected API path: "+path)
        r=get_observation(get,lambda *a:self.fail("no artifacts"),pr_number=65)
        self.assertEqual(r["pr"],65)
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertIsNone(r["verified_completed_mutants"])
        self.assertFalse(r["historical_reuse_authorized"])
        self.assertEqual(calls.count("pulls/65"),2)

    def test_dynamic_aggregate_never_accepts_and_rejects_missing_ids(self):
        p,raw=self.dynamic_fixture()
        universe,parts=verify_dynamic_preflight(p,raw)
        r={"schema":2,"status":"EXECUTION_COMPLETE_NOT_ACCEPTANCE","acceptance":"REVIEW_REQUIRED","baseline_comparable":None,
           "identity":p["identity"],"preflight_inventory_sha256":p["inventory_sha256"],"partitions":list(parts),
           "mutants":{k:"killed" for k in universe},"total":len(universe),"counts":{"killed":len(universe)},"score_killed_percent":100}
        self.assertEqual(verify_dynamic_aggregate(r,p,universe,parts)["acceptance"],"REVIEW_REQUIRED")
        r["mutants"].pop(next(iter(universe)))
        with self.assertRaises(ValueError):verify_dynamic_aggregate(r,p,universe,parts)

    def test_pending_current_campaign_requires_no_artifact_or_dispatch(self):
        sha="a"*40;base="b"*40
        pr={"head":{"sha":sha},"base":{"ref":"canonical"}}
        r={"id":12,"run_attempt":1,"status":"in_progress","conclusion":None,"pull_requests":[{"number":49,"base":{"sha":base}}]}
        def get(path):
            if path=="git/ref/heads/canonical":return {"object":{"sha":base}}
            if path=="pulls/49":return pr
            raise AssertionError(path)
        row=observe_dynamic_campaign(r,pr,{},get,lambda path:self.fail("unexpected artifact request"))
        self.assertEqual(row["decision"],"WAIT")
        self.assertEqual(row["status"],"CURRENT_CAMPAIGN_PENDING")
        self.assertFalse(row["historical_reuse_authorized"])

    def test_dynamic_shard_receipt_requires_exact_identity_and_terminal_scope(self):
        p,raw=self.dynamic_fixture()
        universe,parts=verify_dynamic_preflight(p,raw)
        name="parsing-01"
        row={"schema":2,"shard":name,"identity":dict(p["identity"]),"exit_code":0,
             "preflight_inventory_sha256":p["inventory_sha256"],"patterns":p["partitions"][name],
             "inventory":{k:"survived" if k in parts[name] else "not checked" for k in universe}}
        self.assertEqual(verify_dynamic_shard(name,row,p,universe,parts[name]),
                         {k:"survived" for k in parts[name]})
        from copy import deepcopy
        outside=next(k for k in universe if k not in parts[name])
        inside=next(iter(parts[name]))
        for alter in (lambda r:r.update(exit_code=137),
                      lambda r:r.update(exit_code=False),
                      lambda r:r.update(preflight_inventory_sha256="c"*64),
                      lambda r:r["identity"].update(checkout="c"*40),
                      lambda r:r.update(patterns=[]),
                      lambda r:r["inventory"].update({inside:"not checked"}),
                      lambda r:r["inventory"].update({outside:"killed"}),
                      lambda r:r["inventory"].pop(outside)):
            damaged=deepcopy(row);alter(damaged)
            with self.subTest(alter=alter),self.assertRaises(ValueError):
                verify_dynamic_shard(name,damaged,p,universe,parts[name])

    def test_cancelled_observation_preserves_unknown_receipts_and_no_reuse(self):
        head="a"*40
        run={"id":77,"run_attempt":2,"status":"completed","conclusion":"cancelled","head_sha":head}
        r=cancelled_observation(run,head)
        self.assertEqual(r["failure_classification"],"CANCELLED_NO_FINAL_RECEIPT")
        self.assertEqual(r["decision"],"REVIEW")
        self.assertIsNone(r["verified_completed_mutants"])
        self.assertFalse(r["aggregate_verified"])
        self.assertFalse(r["historical_reuse_authorized"])
        self.assertNotIn("residual_chunks",r)
        for patch in ({"id":0},{"run_attempt":False},{"head_sha":"b"*40},{"conclusion":"success"}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                cancelled_observation({**run,**patch},head)

    def test_cancelled_run_short_circuits_and_rechecks_pr_head(self):
        head="a"*40
        repo="c2melendez/precision-lab-plus"
        for moved in (False,True):
            calls=[]
            def get(repository,path):
                self.assertEqual(repository,repo)
                calls.append(path)
                if path=="pulls/49":
                    sha="b"*40 if moved and calls.count(path)>1 else head
                    return {"state":"open","head":{"sha":sha,"repo":{"full_name":repo}},
                            "base":{"repo":{"full_name":repo}}}
                if path.startswith("actions/runs?"):
                    return {"total_count":1,"workflow_runs":[{
                        "id":88,"run_attempt":2,"status":"completed","conclusion":"cancelled",
                        "path":".github/workflows/s19-mutation.yml@main","head_sha":head,
                        "created_at":"2026-11-30T00:00:00Z","pull_requests":[{"number":49}]
                    }]}
                self.fail("unexpected API path: "+path)
            def fetch(repository,path):
                self.fail("cancelled observation must not fetch: "+path)
            if moved:
                with self.assertRaisesRegex(ValueError,"PR moved"):
                    get_observation(get,fetch)
            else:
                result=get_observation(get,fetch)
                self.assertEqual(result["status"],"REVIEW_REQUIRED")
                self.assertEqual(result["run_id"],88)
            self.assertEqual(len(calls),3)

    def test_function_debt_separates_verified_incomplete_and_unobserved(self):
        p,raw=self.dynamic_fixture()
        universe,parts=verify_dynamic_preflight(p,raw)
        names=sorted(parts["parsing-01"])
        r=diagnostic_function_debt(universe,{names[0]:"survived"},{names[1]:"survived"})
        row=r["functions"][0]
        self.assertEqual(row["total"],3)
        self.assertEqual(row["verified"],{"survived":1})
        self.assertEqual(row["incomplete"],{"survived":1})
        self.assertEqual(row["unobserved"],1)
        self.assertEqual(sum(x["total"] for x in r["functions"]),len(universe))
        self.assertEqual(sum(x["unobserved"] for x in r["functions"]),len(universe)-2)
        with self.assertRaises(ValueError):
            diagnostic_function_debt(universe,{names[0]:"killed"},{names[0]:"survived"})

    def test_failed_receipt_cannot_enter_successful_partition(self):
        p,raw=self.dynamic_fixture()
        universe,parts=verify_dynamic_preflight(p,raw)
        name="parsing-01"; ids=sorted(parts[name])
        row={"schema":2,"shard":name,"identity":p["identity"],"exit_code":137,
             "preflight_inventory_sha256":p["inventory_sha256"],"patterns":p["partitions"][name],
             "inventory":{k:"not checked" for k in universe}}
        row["inventory"][ids[0]]="survived"
        self.assertEqual(verify_incomplete_dynamic_shard(name,row,p,universe,parts[name]),
                         {k:row["inventory"][k] for k in ids})
        with self.assertRaises(ValueError):
            verify_dynamic_shard(name,row,p,universe,parts[name])
        from copy import deepcopy
        for patch in ({"exit_code":0},{"exit_code":True},{"patterns":[]},
                      {"preflight_inventory_sha256":"c"*64}):
            altered={**row,**patch}
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                verify_incomplete_dynamic_shard(name,altered,p,universe,parts[name])
        outside=next(k for k in universe if k not in parts[name])
        altered=deepcopy(row);altered["inventory"][outside]="killed"
        with self.assertRaises(ValueError):
            verify_incomplete_dynamic_shard(name,altered,p,universe,parts[name])


class ReviewedCampaignTests(unittest.TestCase):
    def fixture(self,index=0):
        from s19_recovery import REVIEWED_CAMPAIGNS,REPO,WORKFLOW
        p=REVIEWED_CAMPAIGNS[index];head=p["head"];base=p["base"]
        repo={"full_name":REPO}
        jobs=[{"name":"change-scope","id":p["scope_job"],"status":"completed","conclusion":"success"},
              {"name":p["backend_name"],"id":p["backend_job"],"status":"in_progress","conclusion":None}]
        if p["scope"]=="focused":
            jobs.extend({"name":name,"status":"completed","conclusion":"skipped"} for name in
                        ("lite-frontend-stryker","plus-frontend-stryker","plus-backend-mutmut-preflight"))
        paths={"pulls/"+str(p["pr"]):{"state":"open","head":{"sha":head,"repo":repo},"base":{"ref":p["base_ref"],"repo":repo}},
               "git/ref/heads/"+p["base_ref"]:{"object":{"sha":base}},
               "actions/runs/"+str(p["run"]):{"id":p["run"],"head_sha":head,"event":"pull_request","path":WORKFLOW,
                  "workflow_id":364807671,"run_attempt":1,"repository":repo,"status":"in_progress","conclusion":None,
                  "pull_requests":[{"number":p["pr"],"head":{"sha":head},"base":{"sha":base}}]},
               "actions/runs/"+str(p["run"])+"/attempts/1/jobs?per_page=100":{"total_count":len(jobs),"jobs":jobs}}
        log=f"2026-12-04T00:00:00Z [command]/usr/bin/git log -1 --format=%H\n2026-12-04T00:00:01Z {head}\n2026-12-04T00:00:02Z S19 mutation scope: {p['scope']}\n"
        return p,paths,log
    def check(self,p,paths,log):
        from s19_recovery import reviewed_campaign
        return reviewed_campaign(lambda repo,path:paths[path],lambda repo,path:log.encode(),p)
    def test_active_full_and_focused_separate_no_reuse(self):
        for index in (0,1):
            p,paths,log=self.fixture(index)
            r=self.check(p,paths,log)
            self.assertEqual(r["status"],"EXACT_CAMPAIGN_OBSERVED")
            self.assertEqual(r["action"],"WAIT_EXISTING")
            self.assertEqual(r["scope"],p["scope"])
            self.assertIsNone(r["verified_completed_mutants"])
            self.assertFalse(r["dispatch_authorized"])
            self.assertFalse(r["reuse_authorized"])
    def test_rejects_wrong_event_sha_scope_attempt_and_ambiguous_jobs(self):
        for variant in ("event","sha","scope","attempt","jobs","base"):
            p,paths,log=self.fixture(1)
            run=paths["actions/runs/"+str(p["run"])]
            if variant=="event":run["event"]="push"
            elif variant=="sha":log=log.replace(p["head"],"f"*40)
            elif variant=="scope":log=log.replace("scope: focused","scope: full")
            elif variant=="attempt":run["run_attempt"]=2
            elif variant=="jobs":paths["actions/runs/"+str(p["run"])+"/attempts/1/jobs?per_page=100"]["total_count"]+=1
            else:run["pull_requests"][0]["base"]["sha"]="f"*40
            self.assertEqual(self.check(p,paths,log)["status"],"UNKNOWN",variant)
    def test_completed_campaign_is_review_only_even_with_moved_base(self):
        p,paths,log=self.fixture()
        run=paths["actions/runs/"+str(p["run"])]
        run.update(status="completed",conclusion="success")
        paths["actions/runs/"+str(p["run"])+"/attempts/1/jobs?per_page=100"]["jobs"][1].update(status="completed",conclusion="success")
        paths["git/ref/heads/"+p["base_ref"]]["object"]["sha"]="f"*40
        r=self.check(p,paths,log)
        self.assertEqual(r["action"],"REVIEW_RESULT")
        self.assertFalse(r["base_matches_execution"])
        self.assertIsNone(r["verified_completed_mutants"])


class FocusedComparisonTests(unittest.TestCase):
    def test_individual_survivor_partition_no_inferred_kills(self):
        from s19_recovery import compare_focused,FOCUSED_FAMILIES
        family=next(iter(FOCUSED_FAMILIES))
        ids=[family+"__mutmut_"+str(i) for i in range(1,6)]
        r=compare_focused(dict.fromkeys(ids,"survived"),
                          dict(zip(ids[:4],("killed","survived","timeout","not checked"))),
                          set(ids),{family:5})[family]
        self.assertEqual((r["same_id_killed"],r["still_survived"],r["other_or_unobserved"]),(1,1,3))
        self.assertEqual(r["outcomes"]["missing"],1)
        self.assertEqual(r["missing_target_ids"],1)
    def test_missing_historical_or_inconsistent_counts_rejected(self):
        from s19_recovery import compare_focused,FOCUSED_FAMILIES
        family=next(iter(FOCUSED_FAMILIES));key=family+"__mutmut_1"
        for before,expected in (({},1),({key:"survived"},2),({key:"not checked"},1)):
            with self.assertRaises(ValueError):
                compare_focused(before,{key:"killed"},{key},{family:expected})
    def test_focused_raw_parser_rejects_duplicate_or_unknown(self):
        from s19_recovery import focused_inventory,FOCUSED_FAMILIES
        key=next(iter(FOCUSED_FAMILIES))+"__mutmut_1"
        self.assertEqual(focused_inventory(key+": killed\n"),{key:"killed"})
        for raw in (key+": killed\n"+key+": survived",key+": unknown", "not a report"):
            with self.assertRaises(ValueError):focused_inventory(raw)


class FocusedExportSuccessorTests(unittest.TestCase):
    def test_exact_repair_pending_no_dispatch_or_inventory_inference(self):
        from s19_recovery import FOCUSED_NEW,FOCUSED_EXPORT_SUCCESSOR,observe_focused_export_successor,REPO,WORKFLOW
        p=FOCUSED_EXPORT_SUCCESSOR;repo={"full_name":REPO}
        run={"id":p["run"],"head_sha":p["head"],"path":WORKFLOW,"workflow_id":364807671,
             "repository":repo,"event":"pull_request","run_attempt":1,"status":"queued","conclusion":None,
             "pull_requests":[{"number":72,"head":{"sha":p["head"]},"base":{"sha":p["base"]}}]}
        paths={"pulls/72":{"state":"open","head":{"sha":p["head"],"repo":repo},
                           "base":{"ref":"sci/dep04-ev-l-ui-plus-20261203","repo":repo}},
               "compare/"+FOCUSED_NEW["head"]+"..."+p["head"]:{"merge_base_commit":{"sha":FOCUSED_NEW["head"]},
                    "behind_by":0,"ahead_by":1,"files":[{"filename":WORKFLOW}]},
               "actions/runs/"+str(p["run"]):run}
        getter=lambda repo,path:paths[path]
        result=observe_focused_export_successor(getter)
        self.assertEqual(result["action"],"WAIT_EXISTING_FULL_EXPORT")
        self.assertFalse(result["full_inventory_verified"])
        self.assertFalse(result["dispatch_authorized"])
        run["head_sha"]="f"*40
        self.assertEqual(observe_focused_export_successor(getter)["status"],"UNKNOWN")


class HistoricalPrReferenceTests(unittest.TestCase):
    def test_mutable_pr_head_does_not_replace_historical_checkout(self):
        from s19_recovery import historical_pr_reference,FOCUSED_NEW,FOCUSED_EXPORT_SUCCESSOR
        p=FOCUSED_NEW;live=FOCUSED_EXPORT_SUCCESSOR["head"]
        run={"pull_requests":[{"number":p["pr"],"head":{"sha":live},"base":{"sha":p["base"]}}]}
        compare={"merge_base_commit":{"sha":p["head"]},"behind_by":0,"ahead_by":1}
        self.assertEqual(historical_pr_reference(lambda _:compare,run,p),live)
        compare["behind_by"]=1
        with self.assertRaises(ValueError):historical_pr_reference(lambda _:compare,run,p)
        self.assertNotEqual(live,p["checkout"])


class CompleteFocusedReceiptTests(unittest.TestCase):
    def test_exact_inventory_distinguishes_killed_and_unchecked_and_rejects_missing(self):
        from s19_recovery import FOCUSED_FAMILIES,FOCUSED_OLD,FOCUSED_NEW,digest_ids,compare_complete_focused
        families={};rows={}
        for family,n in FOCUSED_FAMILIES.items():
            ids=[family+"__mutmut_"+str(i) for i in range(n)]
            rows.update({k:("killed" if i==0 else "not checked" if i==1 else "survived") for i,k in enumerate(ids)})
            families[family]={"target_inventory":n,"target_ids_sha256":digest_ids(ids),
                "historical_survived":n,"historical_survivor_ids_sha256":digest_ids(ids),
                "individual_outcomes":dict.fromkeys(ids,"missing")}
        old={"status":"TARGET_ID_COMPARISON","report_kind":"LEGACY_NON_KILLED_LISTING",
             "old_checkout":FOCUSED_OLD["checkout"],"new_checkout":FOCUSED_NEW["checkout"],
             "authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH","acceptance":"REVIEW_REQUIRED",
             "baseline_comparable":None,"families":families,"historical_environment_sha256":"a"*64}
        checkout="c"*40
        receipt={"schema":1,"authority":"FOCUSED_EXECUTION_DIAGNOSTIC_ONLY","acceptance":"REVIEW_REQUIRED",
                 "baseline_comparable":None,"exit_code":0,"total":len(rows),"inventory":rows,
                 "inventory_sha256":digest_ids(rows),"identity":{"checkout":checkout,"mutmut":"3.8.0","python":"3.12",
                 "config_sha256":"b"*64,"requirements_sha256":"b"*64,"qa_requirements_sha256":"b"*64,"environment_sha256":"d"*64}}
        raw=lambda:"".join(f"{k}: {v}\n" for k,v in rows.items())
        result=compare_complete_focused(old,receipt,raw(),checkout)
        self.assertFalse(result["environment_hash_matches_historical"])
        self.assertEqual(sum(x["same_id_killed"] for x in result["families"].values()),2)
        self.assertEqual(sum(x["other_or_unobserved"] for x in result["families"].values()),2)
        self.assertFalse(all(x["all_target_terminal"] for x in result["families"].values()))
        rows.pop(next(iter(rows)));receipt.update(total=len(rows),inventory_sha256=digest_ids(rows))
        with self.assertRaises(ValueError):compare_complete_focused(old,receipt,raw(),checkout)


class FocusedSuccessorPairTests(unittest.TestCase):
    def test_exact_inventory_and_regression_transitions(self):
        from copy import deepcopy
        from s19_recovery import compare_focused_receipt_pair
        a={f"mutant__mutmut_{i}":"not checked" for i in range(7769)}
        a["mutant__mutmut_1"]="survived";a["mutant__mutmut_2"]="killed";a["mutant__mutmut_3"]="killed"
        b=dict(a);b["mutant__mutmut_1"]="killed";b["mutant__mutmut_2"]="survived";b["mutant__mutmut_3"]="timeout"
        ident={"checkout":"a"*40,"mutmut":"3.8.0","python":"3.12.16",**{k:"b"*64 for k in ("config_sha256","requirements_sha256","qa_requirements_sha256","environment_sha256")}}
        first={"inventory":a,"identity":ident,"total":7769,"inventory_sha256":digest_ids(a)}
        second={"inventory":b,"identity":ident|{"checkout":"c"*40},"total":7769,"inventory_sha256":digest_ids(b)}
        r=compare_focused_receipt_pair(first,second)
        self.assertEqual(r["survived_to_killed"],1)
        self.assertEqual(r["regressions"],{"mutant__mutmut_2":{"before":"killed","after":"survived"},"mutant__mutmut_3":{"before":"killed","after":"timeout"}})
        for k in ("mutmut","python","config_sha256","requirements_sha256","qa_requirements_sha256","environment_sha256","checkout"):
            bad=deepcopy(second);bad["identity"][k]=first["identity"]["checkout"] if k=="checkout" else "different"
            with self.subTest(k=k),self.assertRaises(ValueError):compare_focused_receipt_pair(first,bad)
        for k in ("total","inventory_sha256","inventory"):
            bad=deepcopy(second)
            if k=="inventory":bad[k].pop("mutant__mutmut_1")
            else:bad[k]=0
            with self.subTest(k=k),self.assertRaises(ValueError):compare_focused_receipt_pair(first,bad)


class FocusedSuccessorLineageTests(unittest.TestCase):
    def test_reviewed_one_and_two_commit_successors_only(self):
        from copy import deepcopy
        from s19_recovery import FOCUSED_RECEIPT_PINS,verify_focused_test_successor
        for pin in FOCUSED_RECEIPT_PINS[1:]:
            commits=pin.get("reviewed_commits",(pin["head"],))
            good={"merge_base_commit":{"sha":pin["base"]},"ahead_by":len(commits),"behind_by":0,
                  "total_commits":len(commits),
                  "commits":[{"sha":sha,"parents":[{"sha":parent}]} for sha,parent in zip(commits,(pin["base"],)+commits[:-1])],
                  "files":[{"filename":"backend/tests/test_solve.py","status":"modified"}]}
            verify_focused_test_successor(pin,good)
            for key,value in (("ahead_by",len(commits)+1),("behind_by",1),("total_commits",0),
                              ("files",[{"filename":"backend/tests/test_solve.py","status":"modified"},{"filename":"backend/app/services/solve_service.py","status":"modified"}])):
                with self.subTest(pr=pin["pr"],key=key),self.assertRaises(ValueError):
                    verify_focused_test_successor(pin,good|{key:value})
            for field in ("sha","parents"):
                bad=deepcopy(good);bad["commits"][0][field]="a"*40 if field=="sha" else [{"sha":"a"*40}]
                with self.subTest(pr=pin["pr"],field=field),self.assertRaises(ValueError):
                    verify_focused_test_successor(pin,bad)
        self.assertEqual(len(FOCUSED_RECEIPT_PINS[-1]["reviewed_commits"]),2)
