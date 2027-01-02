"""Read authentic existing UNI push receipts; never rerun tests or grant gates."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from mm110_acceptance_receipts import project, project_lab, SHA
from mm110_closure_inventory import DEPTH_NAMES, project_depth_receipts, compare_dependency_fingerprints
from branch_continuity import read_pinned_json
from adm_evidence import get_json, get_bytes, read_archive, need
from mm110_inventory import summarize as summarize_mm110_inventory

REPO = "c2melendez/Academia_Play"
BRANCH = "curriculum/mm110"
MANIFEST = "sistema-maestro/docs/mm110/MM110_MANIFEST.json"
LAB = "sistema-maestro/docs/mm110/MM110_LAB_APPLICABILITY.json"
SPECS = {
    "contracts": (".github/workflows/academia-play-contracts.yml", "contracts",
                  "Run positive and negative contract tests", "Preserve exact executed contract receipts",
                  "mm110-contract-receipt"),
    "browser": (".github/workflows/f01-browser.yml", "chromium",
                "Run real browser pilot suite", "Preserve exact executed browser receipts",
                "mm110-browser-receipt"),
}

def complete_page(payload, key):
    rows = payload[key]
    need(isinstance(rows, list) and payload["total_count"] == len(rows), "incomplete provider page")
    return rows

def observe_receipt(suite, sha, run_id, get=get_json, fetch=get_bytes, logs=None, allow_in_progress=False):
    path, job_name, test_step, upload_step, artifact_name = SPECS[suite]
    need(type(run_id) is int and run_id > 0, "invalid run id")
    run = get(REPO, f"actions/runs/{run_id}")
    need(run.get("id") == run_id and run.get("head_sha") == sha
         and run.get("head_branch") == BRANCH and run.get("event") == "push"
         and run.get("path", "").split("@", 1)[0] == path
         and (run.get("repository") or {}).get("full_name") == REPO
         and (run.get("head_repository") or {}).get("full_name") == REPO
         and ((run.get("status") == "completed" and run.get("conclusion") == "success")
              or (allow_in_progress and run.get("status") == "in_progress")),
         "run identity or conclusion mismatch")
    attempt = run.get("run_attempt")
    need(type(attempt) is int and attempt > 0, "invalid run attempt")
    jobs = complete_page(get(REPO, f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100"), "jobs")
    matches = [j for j in jobs if j.get("name") == job_name]
    need(len(matches) == 1, "missing or ambiguous job")
    job = matches[0]
    need(job.get("status") == "completed" and job.get("conclusion") == "success", "job not successful")
    for name in (test_step, upload_step):
        steps = [s for s in job.get("steps", []) if s.get("name") == name]
        need(len(steps) == 1 and steps[0].get("conclusion") == "success", "required step not successful")
    artifacts = complete_page(get(REPO, f"actions/runs/{run_id}/artifacts?per_page=100"), "artifacts")
    matches = [a for a in artifacts if a.get("name") == artifact_name and a.get("expired") is False]
    need(len(matches) == 1, "missing or ambiguous receipt artifact")
    a = matches[0]
    aid, jid, digest = a.get("id"), job.get("id"), a.get("digest")
    need(type(aid) is int and aid > 0 and type(jid) is int and jid > 0
         and isinstance(digest, str) and len(digest) == 71 and digest.startswith("sha256:"), "invalid artifact metadata")
    arun = a.get("workflow_run") or {}
    need(arun.get("id") == run_id and arun.get("head_sha") == sha and arun.get("head_branch") == BRANCH,
         "artifact run binding mismatch")
    log = fetch(REPO, f"actions/jobs/{jid}/logs").decode("utf-8")
    need(f"Artifact {artifact_name}.zip successfully finalized. Artifact ID {aid}" in log
         and "SHA256 digest of uploaded artifact zip is " + digest[7:] in log, "upload log mismatch")
    filename = artifact_name + ".json"
    receipt = read_archive(fetch(REPO, f"actions/artifacts/{aid}/zip"), digest, [filename])[filename]
    need(receipt.get("checkout") == sha and receipt.get("suite") == suite, "receipt checkout or suite mismatch")
    if logs is not None:
        logs[suite]=log
    return receipt, {"run_id": run_id, "attempt": attempt, "job_id": jid, "artifact_id": aid,
                     "digest": digest, "tests_run": receipt.get("tests_run")}


CAPABILITY_CONTRACT_PREFIXES = {
    "inventory_validator": "test_stem_mm110_inventory",
    "pilot_page": "test_stem_pilot_page",
    "guided_bridges": "test_mm110_guided_bridges",
    "lab_unit_tests": "test_mm110_lab_",
    "teacher_local": "test_mm110_teacher_local",
}
CAPABILITY_BROWSER_PREFIXES = {
    "f01_area_grid": "test_f01_browser",
    "m1_area_grid": "test_m1_browser",
    "math_input_keyboard": "test_mm110_math_input_browser",
    "retry_feedback": "test_mm110_retry_feedback_browser",
    "visual_labs": "test_mm110_visual_labs_browser",
    "family_labs": "test_mm110_family_lab_browser",
    "individual_lab_pages": "test_mm110_lab_",
}

def _capability_test_provenance(receipts, provenance, checkout, reuse_inventory):
    by_suite = {receipt.get("suite"): receipt for receipt in receipts}
    def counts(suite, prefixes):
        tests = by_suite.get(suite, {}).get("tests", {})
        if not isinstance(tests, dict):
            return {key: 0 for key in prefixes}
        return {key: sum(1 for name in tests if prefix in str(name))
                for key, prefix in prefixes.items()}
    contract_counts = counts("contracts", CAPABILITY_CONTRACT_PREFIXES)
    browser_counts = counts("browser", CAPABILITY_BROWSER_PREFIXES)
    inventory_names = sorted(
        name for name in by_suite.get("contracts", {}).get("tests", {})
        if "test_stem_mm110_inventory" in str(name)
    )
    required_contract = {
        "inventory_validator": 33, "pilot_page": 3, "guided_bridges": 40,
        "lab_unit_tests": 32, "teacher_local": 1,
    }
    required_browser = {
        "f01_area_grid": 21, "m1_area_grid": 21, "math_input_keyboard": 7,
        "retry_feedback": 2, "visual_labs": 1, "family_labs": 162,
        "individual_lab_pages": 7,
    }
    matched = (
        reuse_inventory.get("schema_version") == 2
        and reuse_inventory.get("consumer_head_sha") == checkout
        and all(contract_counts.get(key, 0) >= count for key, count in required_contract.items())
        and all(browser_counts.get(key, 0) >= count for key, count in required_browser.items())
        and len(inventory_names) >= 33
        and all(receipt.get("checkout") == checkout for receipt in by_suite.values())
    )
    return {
        "status": "CURRENT_CONSUMER_E1_MATCHED" if matched else "BASELINE_ONLY_OR_INCOMPLETE",
        "checkout": checkout,
        "contracts": dict(provenance.get("contracts", {}), test_prefix_counts=contract_counts,
                          inventory_test_names=inventory_names),
        "browser": dict(provenance.get("browser", {}), test_prefix_counts=browser_counts),
        "required_contract_test_counts": required_contract,
        "required_browser_test_counts": required_browser,
        "inventory_test_count": len(inventory_names),
        "current_consumer_e1_matched": matched,
    }

def _pinned_blob(get, sha, path):
    payload = get(REPO, "contents/" + path + "?ref=" + sha)
    blob = payload.get("sha") if isinstance(payload, dict) else None
    need(isinstance(blob, str) and SHA.fullmatch(blob), "missing pinned blob: " + path)
    return blob

def observe(sha, contracts, browser, get=get_json, fetch=get_bytes, allow_in_progress_contract=False):
    need(isinstance(sha, str) and SHA.fullmatch(sha), "invalid checkout")
    manifest, blob = read_pinned_json(lambda path: get(REPO, path), sha, MANIFEST)
    receipts, provenance, logs = [], {}, {}
    for suite, run_id in (("contracts", contracts), ("browser", browser)):
        receipt, meta = observe_receipt(suite, sha, run_id, get, fetch, logs,
                                        allow_in_progress=allow_in_progress_contract and suite=="contracts")
        receipts.append(receipt)
        provenance[suite] = meta
    result = project(manifest, receipts, sha)
    raw_map=combine_suite_dependency_maps(receipts,sha)
    result["raw_dependency_fingerprints"]=raw_map
    result["raw_dependency_fingerprint_status"]=(
        "COMPLETE_SUITE_SPECIFIC_ENVIRONMENTS" if raw_map is not None else "INCOMPLETE_OR_MISMATCHED")
    result["raw_receipt_schema"]="mm110-suite-receipt/v2" if raw_map is not None else "mm110-suite-receipt/v1"
    lab, lab_blob = read_pinned_json(lambda path: get(REPO,path),sha,LAB)
    result["lab"] = project_lab(lab,receipts,sha)
    result["lab"]["inventory_blob"] = lab_blob
    # Reuse authenticated browser log, do not dispatch a test or fetch it again.
    # A missing/older depth inventory must not erase the original module/lab observations.
    try:
        depths, depth_blobs = [], {}
        for n in DEPTH_NAMES:
            data, digest = read_pinned_json(lambda path: get(REPO,path),sha,
                "sistema-maestro/docs/mm110/MM110_P11_DEPTH_"+n+".json")
            depths.append(data);depth_blobs[n]=digest
        result["depth"] = project_depth_receipts(depths, next(r for r in receipts if r["suite"]=="browser"), sha, logs["browser"])
        result["depth"]["inventory_blobs"]=depth_blobs
    except Exception as exc:
        result["depth"]={"authority":"DIAGNOSTIC_ONLY_NO_PASS","checkout":sha,"status":"INCONCLUSIVE",
                         "reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__,
                         "accepted_curricular_units":None}
    result["manifest_blob"] = blob
    result["provenance"] = provenance
    continuity_record, continuity_blob = read_pinned_json(
        lambda path: get(REPO, path), sha, "continuity.json")
    result["continuity_record"] = {
        "repo_head_sha": continuity_record.get("repo_head_sha"),
        "qa_ci_verified_sha": continuity_record.get("qa_ci_verified_sha"),
        "active_branch": continuity_record.get("active_branch"),
        "next_action": continuity_record.get("next_action"),
        "blob": continuity_blob,
    }
    try:
        reuse_data, reuse_blob = read_pinned_json(
            lambda path: get(REPO, path), sha, "sistema-maestro/stem/mm110-reuse-inventory.json")
        validator_blob = _pinned_blob(get, sha, "sistema-maestro/stem/mm110_inventory.py")
        result["reuse_inventory"] = summarize_mm110_inventory(
            reuse_data, inventory_blob=reuse_blob, validator_blob=validator_blob)
        result["reuse_inventory"]["tested_checkout"] = sha
    except Exception as exc:
        result["reuse_inventory"] = {
            "schema_version": None, "inventory_status": "INCONCLUSIVE",
            "tested_checkout": sha, "capability_count": 0,
            "reason": str(exc) if isinstance(exc, ValueError) else type(exc).__name__,
            "pass": False, "product_acceptance": False, "reuse_authorized": False,
        }
    result["capability_test_provenance"] = _capability_test_provenance(
        receipts, provenance, sha, result["reuse_inventory"])
    result["registered_modules_observed"] = sum(m["observation"] == "ALL_REQUIRED_OBSERVED" for m in result["modules"])
    result["registered_modules_total"] = len(result["modules"])
    result["accepted_curricular_units"] = None
    result["approved_competency_denominator"] = None
    return result

def checkpoint_sha(checkpoint):
    need(checkpoint.get("repository_full_name")==REPO and checkpoint.get("active_branch")==BRANCH
         and checkpoint.get("active_course_id")=="unah-mm110","wrong UNI checkpoint identity")
    sha=checkpoint.get("qa_ci_verified_sha")
    need(isinstance(sha,str) and SHA.fullmatch(sha),"missing verified checkpoint")
    return sha

def select_push_runs(sha,get=get_json):
    """Resolve the pinned checkpoint only; never use a newer or PR checkout."""
    need(isinstance(sha,str) and SHA.fullmatch(sha),"invalid checkout")
    query=urlencode({"head_sha":sha,"event":"push","branch":BRANCH,"per_page":100})
    runs=complete_page(get(REPO,"actions/runs?"+query),"workflow_runs")
    ids={}
    for suite,(path,*_) in SPECS.items():
        candidates=[r for r in runs if r.get("head_sha")==sha and r.get("head_branch")==BRANCH
                    and r.get("event")=="push" and r.get("path","").split("@",1)[0]==path
                    and (r.get("repository") or {}).get("full_name")==REPO
                    and (r.get("head_repository") or {}).get("full_name")==REPO]
        need(len(candidates)==1,"missing or ambiguous pinned push: "+suite)
        run=candidates[0]
        need(run.get("status")=="completed" and run.get("conclusion")=="success",
             "pinned push not successful: "+suite)
        run_id=run.get("id")
        need(type(run_id) is int and run_id>0,"invalid run id")
        ids[suite]=run_id
    need(len(set(ids.values()))==len(SPECS),"duplicate run identity")
    return ids

def select_suite_run(suite,sha,get=get_json):
    need(suite in SPECS and isinstance(sha,str) and SHA.fullmatch(sha),"invalid suite checkout")
    path,job_name,test_step,upload_step,artifact_name=SPECS[suite]
    query=urlencode({"head_sha":sha,"event":"push","branch":BRANCH,"per_page":100})
    runs=complete_page(get(REPO,"actions/runs?"+query),"workflow_runs")
    matches=[r for r in runs if r.get("head_sha")==sha and r.get("head_branch")==BRANCH
             and r.get("event")=="push" and r.get("path","").split("@",1)[0]==path
             and (r.get("repository") or {}).get("full_name")==REPO
             and (r.get("head_repository") or {}).get("full_name")==REPO
             and r.get("status")=="completed" and r.get("conclusion")=="success"]
    need(matches,"no completed successful push for "+suite)
    run=max(matches,key=lambda r:(r.get("run_number",0),r.get("run_attempt",0)))
    run_id=run.get("id")
    need(type(run_id) is int and run_id>0,"invalid run id for "+suite)
    return run_id



def _valid_dependency_map(value):
    if (not isinstance(value,dict)
            or value.get("schema") not in ("stem-05-dependency-fingerprint/v1","stem-05-dependency-fingerprint/v2")
            or value.get("graph_complete") is not True):
        return False
    rows=value.get("families")
    if not isinstance(rows,list) or len(rows)!=67:
        return False
    def valid_file_refs(items,required=True):
        if not isinstance(items,list) or (required and not items):
            return False
        return all(isinstance(item,dict) and isinstance(item.get("path"),str) and item.get("path")
                   and isinstance(item.get("sha256"),str) and len(item["sha256"])==64
                   and all(ch in "0123456789abcdef" for ch in item["sha256"])
                   and SHA.fullmatch(str(item.get("git_blob_sha",""))) for item in items)
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or row.get("complete") is not True or row.get("missing"):
            return False
        oid=row.get("objective_id")
        fingerprint=row.get("fingerprint_sha256")
        if (not isinstance(oid,str) or not oid or oid in seen
                or not isinstance(fingerprint,str) or len(fingerprint)!=64
                or any(ch not in "0123456789abcdef" for ch in fingerprint)):
            return False
        seen.add(oid)
        if value.get("schema")=="stem-05-dependency-fingerprint/v2":
            refs=row.get("dependency_refs")
            required={"contract","oracle","fixtures","components","route","design","lab",
                      "math_adapter","probe","support","guide","source","prerequisites"}
            if not isinstance(refs,dict) or not required<=set(refs):
                return False
            contract=refs["contract"]
            contract_hashes=("objective_contract_sha256","module_contract_sha256",
                             "trace_contract_sha256","activity_contract_sha256","route_contract_sha256")
            if (not isinstance(contract,dict) or contract.get("objective_id")!=oid
                    or contract.get("module_id")!=row.get("module_id")
                    or not isinstance(contract.get("activity_id"),str)
                    or not isinstance(contract.get("route_id"),str)
                    or not all(isinstance(contract.get(key),str) and len(contract[key])==64
                               and all(ch in "0123456789abcdef" for ch in contract[key]) for key in contract_hashes)
                    or not isinstance(contract.get("acceptance_test_ids"),list)
                    or not valid_file_refs(contract.get("implementation_files"))):
                return False
            oracle=refs["oracle"]
            if (not isinstance(oracle,dict) or not oracle.get("oracle_id") or not oracle.get("diagnostic_oracle_id")
                    or not all(isinstance(oracle.get(key),str) and len(oracle[key])==64
                               and all(ch in "0123456789abcdef" for ch in oracle[key])
                               for key in ("oracle_contract_sha256","diagnostic_oracle_contract_sha256"))
                    or not valid_file_refs(oracle.get("files"))
                    or not valid_file_refs(oracle.get("independent_test_files"),required=False)):
                return False
            fixtures=refs["fixtures"]
            if (not isinstance(fixtures,dict) or not fixtures.get("fixture_ids")
                    or not fixtures.get("scenario_ids") or not isinstance(fixtures.get("item_ids"),list)
                    or not isinstance(fixtures.get("acceptance_test_ids"),list)
                    or not valid_file_refs(fixtures.get("files"))):
                return False
            if (not isinstance(refs["components"],dict) or not refs["components"].get("component_ids")
                    or not valid_file_refs(refs["components"].get("files"))):
                return False
            if (not isinstance(refs["route"],dict) or not refs["route"].get("route_id")
                    or not refs["route"].get("route_path")
                    or not valid_file_refs(refs["route"].get("files"))):
                return False
            if (not isinstance(refs["design"],dict)
                    or not isinstance(refs["design"].get("design_reference_sha256"),str)
                    or len(refs["design"]["design_reference_sha256"])!=64
                    or not valid_file_refs(refs["design"].get("files"))):
                return False
            lab=refs["lab"]
            applicability=lab.get("applicability")
            if (not isinstance(lab,dict) or not lab.get("family_sha256")
                    or not lab.get("scenario_ids")
                    or not valid_file_refs(lab.get("analytical_modules"))
                    or not valid_file_refs(lab.get("analytical_oracle_files"))
                    or not isinstance(applicability,dict)
                    or not all(applicability.get(key) for key in
                               ("course_oracle_id","formative_oracle","scenario_test","status","external_lab"))
                    or type(applicability.get("certification_transfer")) is not bool):
                return False
            adapter=refs["math_adapter"]
            if (not isinstance(adapter,dict)
                    or not valid_file_refs(adapter.get("files"),required=False)
                    or not valid_file_refs(adapter.get("equivalence_test_files"),required=False)
                    or not valid_file_refs(adapter.get("oracle_files"))
                    or not valid_file_refs(adapter.get("oracle_equivalence_test_files"))
                    or not valid_file_refs(adapter.get("receipt_projection_files"))
                    or not valid_file_refs(adapter.get("receipt_projection_test_files"))
                    or not valid_file_refs(adapter.get("scope_files"),required=False)
                    or adapter.get("projection_function")!="mm110_acceptance_receipts.project_amsmath"):
                return False
            if not isinstance(refs["probe"],dict) or not refs["probe"].get("group_sha256"):
                return False
            if (not isinstance(refs["source"],dict) or not refs["source"].get("source_refs")
                    or not isinstance(refs["source"].get("source_refs_sha256"),str)
                    or len(refs["source"]["source_refs_sha256"])!=64):
                return False
            if (not isinstance(refs.get("support"),dict)
                    or not isinstance(refs["support"].get("support_links"),list)
                    or not isinstance(refs.get("guide"),dict)
                    or not isinstance(refs["guide"].get("supplements_sha256"),str)
                    or len(refs["guide"]["supplements_sha256"])!=64
                    or not isinstance(refs.get("prerequisites"),dict)
                    or not isinstance(refs["prerequisites"].get("prerequisite_ids"),list)
                    or not isinstance(refs["prerequisites"].get("module_dependencies"),list)
                    or not isinstance(refs["prerequisites"].get("module_objective_ids"),list)):
                return False
            if "environment_fingerprint_sha256" in row:
                env_hash=row.get("environment_fingerprint_sha256")
                if not isinstance(env_hash,str) or len(env_hash)!=64 or any(ch not in "0123456789abcdef" for ch in env_hash):
                    return False
            else:
                suite_env=row.get("suite_environment_fingerprints")
                suite_hash=row.get("suite_fingerprints")
                if (not isinstance(suite_env,dict) or set(suite_env)!={"contracts","browser"}
                        or not isinstance(suite_hash,dict) or set(suite_hash)!={"contracts","browser"}
                        or any(not isinstance(v,str) or len(v)!=64 or any(ch not in "0123456789abcdef" for ch in v)
                               for v in list(suite_env.values())+list(suite_hash.values()))):
                    return False
    if len(seen)!=67:
        return False
    shared=value.get("shared_dependencies")
    if not valid_file_refs(shared):
        return False
    if value.get("aggregation")=="SUITE_SPECIFIC_TYPED_DEPENDENCIES_V2":
        suites={"contracts","browser"}
        environments=value.get("suite_environments")
        shared_hashes=value.get("suite_shared_fingerprints")
        if (not isinstance(environments,dict) or set(environments)!=suites
                or any(not isinstance(v,dict) or not v for v in environments.values())
                or not isinstance(shared_hashes,dict) or set(shared_hashes)!=suites
                or any(not isinstance(v,str) or len(v)!=64 or any(ch not in "0123456789abcdef" for ch in v)
                       for v in shared_hashes.values())
                or not isinstance(value.get("shared_fingerprint_sha256"),str)
                or len(value["shared_fingerprint_sha256"])!=64):
            return False
    else:
        if (not isinstance(value.get("environment"),dict) or not value["environment"]
                or value.get("shared_missing")):
            return False
    return True
def combine_suite_dependency_maps(receipts,checkout):
    """Combine per-suite maps without erasing typed dependency references or runner context."""
    if not isinstance(receipts,list) or len(receipts)!=len(SPECS):
        return None
    suite_maps={}
    for receipt in receipts:
        if not isinstance(receipt,dict):
            return None
        suite=receipt.get("suite")
        dependency=receipt.get("dependency_fingerprints")
        if (suite not in SPECS or suite in suite_maps
                or receipt.get("checkout")!=checkout
                or receipt.get("schema_version")!="mm110-suite-receipt/v2"
                or not _valid_dependency_map(dependency)
                or dependency.get("schema")!="stem-05-dependency-fingerprint/v2"
                or dependency.get("head",{}).get("checkout_sha")!=checkout
                or dependency.get("candidate",{}).get("checkout_sha")!=checkout):
            return None
        baseline=dependency.get("baseline")
        if not isinstance(baseline,dict) or not SHA.fullmatch(str(baseline.get("last_verified_checkpoint_sha",""))):
            return None
        suite_maps[suite]=dependency
    if set(suite_maps)!=set(SPECS):
        return None
    pins={m["baseline"]["last_verified_checkpoint_sha"] for m in suite_maps.values()}
    if len(pins)!=1:
        return None
    shared=suite_maps["contracts"].get("shared_dependencies")
    browser_shared=suite_maps["browser"].get("shared_dependencies")
    missing=suite_maps["contracts"].get("shared_missing")
    browser_missing=suite_maps["browser"].get("shared_missing")
    if shared!=browser_shared or missing!=browser_missing or not isinstance(missing,list) or missing:
        return None
    family_maps={}
    for suite,dependency in suite_maps.items():
        indexed_rows={row["objective_id"]:row for row in dependency["families"]}
        family_maps[suite]=indexed_rows
    identities=set(family_maps["contracts"])
    if identities!=set(family_maps["browser"]):
        return None
    identity_fields=("family","objective_id","module_id","prerequisite_ids",
                     "module_dependencies","module_objective_ids")
    families=[]
    for oid in sorted(identities):
        rows={suite:family_maps[suite][oid] for suite in SPECS}
        first=rows["contracts"]
        if any(any(row.get(field)!=first.get(field) for field in identity_fields)
               or row.get("dependency_refs")!=first.get("dependency_refs")
               for row in rows.values()):
            return None
        suite_fingerprints={suite:rows[suite]["fingerprint_sha256"] for suite in SPECS}
        suite_environment_fingerprints={suite:rows[suite]["environment_fingerprint_sha256"] for suite in SPECS}
        combined=hashlib.sha256(json.dumps(suite_fingerprints,sort_keys=True,
                              separators=(",",":")).encode("utf8")).hexdigest()
        families.append({**{field:first.get(field) for field in identity_fields},
                         "dependency_refs":first["dependency_refs"],
                         "fingerprint_sha256":combined,
                         "suite_fingerprints":suite_fingerprints,
                         "suite_environment_fingerprints":suite_environment_fingerprints,
                         "complete":True,"missing":[]})
    environments={suite:dependency.get("environment") for suite,dependency in suite_maps.items()}
    shared_hashes={suite:dependency.get("shared_fingerprint_sha256") for suite,dependency in suite_maps.items()}
    return {"schema":"stem-05-dependency-fingerprint/v2",
            "aggregation":"SUITE_SPECIFIC_TYPED_DEPENDENCIES_V2",
            "authority":"DEPENDENCY_FINGERPRINT_DIAGNOSTIC_ONLY_NO_PASS",
            "graph_complete":True,
            "baseline":{"last_verified_checkpoint_sha":next(iter(pins)),
                        "source":"continuity.qa_ci_verified_sha"},
            "head":{"checkout_sha":checkout,"source":"same-checkout-contract-and-browser-receipts"},
            "candidate":{"checkout_sha":checkout,"branch":suite_maps["contracts"].get("candidate",{}).get("branch")},
            "suite_environments":environments,
            "suite_shared_fingerprints":shared_hashes,
            "shared_fingerprint_sha256":hashlib.sha256(json.dumps(shared_hashes,sort_keys=True,
                                        separators=(",",":")).encode("utf8")).hexdigest(),
            "shared_dependencies":shared,
            "families":families,
            "limitations":"Per-family contract/oracle/fixture/component/route/design/lab/probe/source references are retained. Contract and browser environments remain distinct. A first complete map establishes a diagnostic baseline, not REUSE or product acceptance."}


def compose_dependency_comparison(baseline_result,candidate_result,baseline_sha,head_sha):
    baseline_map=baseline_result.get("raw_dependency_fingerprints")
    candidate_map=candidate_result.get("raw_dependency_fingerprints")
    candidate_pin=(candidate_map.get("baseline") or {}).get("last_verified_checkpoint_sha") if isinstance(candidate_map,dict) else None
    candidate_complete=_valid_dependency_map(candidate_map)
    if not candidate_complete:
        comparison={"complete":False,"status":"UNKNOWN","family_impacts":[],
                    "reason":"candidate dependency map is incomplete"}
        graph_complete=False
    elif head_sha==baseline_sha:
        comparison={"complete":False,"status":"FIRST_NATIVE_TRACKED_BASELINE","family_impacts":[],
                    "reason":"the verified checkpoint is the first complete native dependency baseline; no before/after impact is inferred"}
        graph_complete=True
    elif candidate_pin!=baseline_sha:
        comparison={"complete":False,"status":"UNKNOWN","family_impacts":[],
                    "reason":"candidate dependency map is bound to a different baseline pin"}
        graph_complete=False
    elif (not _valid_dependency_map(baseline_map)
          or baseline_map.get("aggregation")!=candidate_map.get("aggregation")):
        comparison={"complete":False,"status":"FIRST_NATIVE_TRACKED_BASELINE","family_impacts":[],
                    "reason":"no compatible prior dependency map; retain the complete candidate as the first native baseline"}
        graph_complete=True
    else:
        comparison=compare_dependency_fingerprints(baseline_map,candidate_map)
        graph_complete=comparison.get("complete") is True
    families=candidate_map.get("families",[]) if graph_complete else []
    return {"schema":candidate_map.get("schema") if isinstance(candidate_map,dict) else "stem-05-dependency-fingerprint/v2",
            "graph_complete":graph_complete,
            "aggregation":candidate_map.get("aggregation") if graph_complete else None,
            "authority":"DEPENDENCY_FINGERPRINT_DIAGNOSTIC_ONLY_NO_PASS",
            "baseline":{"last_verified_checkpoint_sha":baseline_sha,"checkout_sha":baseline_sha,
                        "raw_schema":baseline_result.get("raw_receipt_schema")},
            "head":{"checkout_sha":head_sha,"raw_schema":candidate_result.get("raw_receipt_schema")},
            "candidate":{"checkout_sha":head_sha},
            "suite_environments":candidate_map.get("suite_environments",{}) if graph_complete else {},
            "suite_shared_fingerprints":candidate_map.get("suite_shared_fingerprints",{}) if graph_complete else {},
            "shared_fingerprint_sha256":candidate_map.get("shared_fingerprint_sha256") if graph_complete else None,
            "shared_dependencies":candidate_map.get("shared_dependencies",[]) if graph_complete else [],
            "families":families,"comparison":comparison}


def current_branch_head(get=get_json):
    env_sha=os.environ.get("GITHUB_SHA")
    env_ref=os.environ.get("GITHUB_REF")
    if env_ref=="refs/heads/"+BRANCH and isinstance(env_sha,str) and SHA.fullmatch(env_sha):
        return env_sha
    payload=get(REPO,"branches/"+BRANCH.replace("/","%2F"))
    sha=(payload.get("commit") or {}).get("sha") if isinstance(payload,dict) else None
    need(isinstance(sha,str) and SHA.fullmatch(sha),"unable to resolve actual UNI branch HEAD")
    return sha


def observe_checkpoint(checkpoint,get=get_json,fetch=get_bytes):
    baseline_sha=checkpoint_sha(checkpoint)
    checkpoint_head=checkpoint.get("repo_head_sha") or baseline_sha
    need(isinstance(checkpoint_head,str) and SHA.fullmatch(checkpoint_head),"invalid continuity repo_head_sha")
    head_sha=current_branch_head(get)
    baseline_runs=select_push_runs(baseline_sha,get)
    baseline_result=observe(baseline_sha,baseline_runs["contracts"],baseline_runs["browser"],get,fetch)
    try:
        if head_sha==baseline_sha:
            candidate_result=baseline_result
        else:
            current_sha=os.environ.get("GITHUB_SHA")
            current_run=os.environ.get("GITHUB_RUN_ID")
            current_ref=os.environ.get("GITHUB_REF")
            if current_sha==head_sha and current_ref=="refs/heads/"+BRANCH and current_run and current_run.isdigit():
                contract_run=int(current_run)
                browser_run=select_suite_run("browser",head_sha,get)
                candidate_result=observe(head_sha,contract_run,browser_run,get,fetch,
                                         allow_in_progress_contract=True)
            else:
                contract_run=select_suite_run("contracts",head_sha,get)
                browser_run=select_suite_run("browser",head_sha,get)
                candidate_result=observe(head_sha,contract_run,browser_run,get,fetch)
    except Exception as exc:
        return {"checkout":head_sha,"status":"INCONCLUSIVE","authority":"DIAGNOSTIC_ONLY_NO_PASS",
                "continuity_alignment":"STALE_REPO_HEAD_SHA" if checkpoint_head!=head_sha else "ALIGNED",
                "continuity":{"repo_head_sha":checkpoint_head,"actual_branch_head_sha":head_sha,
                    "qa_ci_verified_sha":baseline_sha,"branch":BRANCH,
                    "alignment":"STALE_REPO_HEAD_SHA" if checkpoint_head!=head_sha else "ALIGNED",
                    "stale_next_action_ignored":checkpoint_head!=head_sha,
                    "next_action":checkpoint.get("next_action") if checkpoint_head==head_sha else None},
                "reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}
    dependency=compose_dependency_comparison(baseline_result,candidate_result,baseline_sha,head_sha)
    result=dict(candidate_result)
    continuity_record=result.get("continuity_record") or {}
    record_head=continuity_record.get("repo_head_sha") or checkpoint_head
    alignment="ALIGNED" if record_head==head_sha else "STALE_REPO_HEAD_SHA"
    result["continuity_alignment"]=alignment
    result["continuity"]={"repo_head_sha":record_head,"actual_branch_head_sha":head_sha,
        "qa_ci_verified_sha":baseline_sha,"branch":BRANCH,"alignment":alignment,
        "stale_next_action_ignored":alignment!="ALIGNED",
        "next_action":continuity_record.get("next_action") if alignment=="ALIGNED" else None,
        "continuity_blob":continuity_record.get("blob")}
    result["schema_version"]="stem-uni-receipts/v2" if dependency["graph_complete"] else "stem-uni-receipts/v1"
    result["dependency_fingerprints"]=dependency
    result["raw_receipt_schemas"]={"baseline":baseline_result.get("raw_receipt_schema"),
                                   "head":candidate_result.get("raw_receipt_schema")}
    result["baseline_provenance"]=baseline_result.get("provenance")
    result.pop("raw_dependency_fingerprints",None)
    result.pop("raw_receipt_schema",None)
    result["selection"]="ACTUAL_BRANCH_HEAD_WITH_PINNED_BASELINE"
    result["status"]="OBSERVED"
    result["authority"]="DIAGNOSTIC_ONLY_NO_PASS"
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--checkout")
    group.add_argument("--checkpoint",type=Path)
    p.add_argument("--contracts", type=int)
    p.add_argument("--browser", type=int)
    a = p.parse_args()
    if a.checkpoint and (a.contracts is not None or a.browser is not None):
        p.error("--checkpoint resolves run IDs from the provider")
    if a.checkout and (a.contracts is None or a.browser is None):
        p.error("--checkout requires both run IDs")
    sha=a.checkout
    try:
        if a.checkpoint:
            checkpoint=json.loads(a.checkpoint.read_text(encoding="utf8"))
            sha=checkpoint_sha(checkpoint)
            result=observe_checkpoint(checkpoint)
        else:
            result=observe(sha,a.contracts,a.browser)
            result["status"]="OBSERVED"
    except Exception as exc:
        result = {"checkout": sha, "authority": "DIAGNOSTIC_ONLY_NO_PASS",
                  "status": "INCONCLUSIVE", "reason": str(exc) if isinstance(exc, ValueError) else type(exc).__name__}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
