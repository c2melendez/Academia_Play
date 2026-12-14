"""STEM-04: verify actual primary M0 execution, not a new product gate."""
from datetime import datetime,timezone
import math
import re
from urllib.parse import urlencode
from adm_evidence import PLAY,WORKFLOWS,get_json,get_bytes,read_archive,need,SHA,ACTIVE_PRODUCER_STATES
BEFORE=46109167723
BEFORE_CHECKOUT="0a146c06758f6f87ec6203b60fe5719286efde27"
ORIGIN="regresion_suite_existente"
ALIAS="regresion_y_funcional"
CMD=["bun","run","test"]
MUT_ORIGIN="mutaciones_m0_integracion_y_progreso"
MUT_ALIAS="mutacion_critica"
MUT_CMD=["node","--import","./scripts/ts-resolve.mjs","scripts/test-m0-critical-mutations.mjs"]
REQUIRED=set("""grafo negativos_grafo inventario_tecnico inventario_individual auditoria_seleccion oraculos_seleccion negativos_runner negativos_verificador_estado evidencia_baseline_estado contratos_y_mutaciones_fixtures mutaciones_m0_integracion_y_progreso trazabilidad_editorial negativos_editoriales familias cuarentena build regresion_suite_existente lint auditoria_contenido_existente contratos_lock_negativos estado_y_contratos inventario_por_item_y_calidad regresion_y_funcional mutacion_critica seguridad_estatica_cliente seguridad_mutaciones_fixture dependencias_produccion dependencias_completas seguridad_y_privacidad privacidad_estatica_negativos verificador_independiente_de_estado""".split())

def inspect_primary(report,verification,checkout,shared):
    need(report.get("module")=="M0" and report.get("revision")==checkout and report.get("status")=="PASS","wrong M0 identity or outcome")
    stages=report["stages"];by={r["name"]:r for r in stages}
    need(len(stages)==len(by)==31 and set(by)==REQUIRED,"M0 obligation inventory drift")
    need(verification.get("integrity")=="PASS" and verification.get("closure_ready") is True and verification.get("pass")==31 and verification.get("fail")==0 and not verification.get("problems"),"independent verifier did not close M0")
    version=report.get("version")
    need(version in ((2,3) if shared else (1,)),"unsupported M0 report version")
    aliases={ALIAS:(ORIGIN,CMD)} if shared else {}
    if version==3:aliases[MUT_ALIAS]=(MUT_ORIGIN,MUT_CMD)
    for name,row in by.items():
        need(row.get("required") is True and row.get("status")=="PASS" and type(row.get("exit_code")) is int and row["exit_code"]==0 and isinstance(row.get("command"),list) and bool(row["command"]),"unexecuted required obligation")
        seconds=row.get("seconds")
        need(type(seconds) in (int,float) and math.isfinite(seconds) and seconds>=0,"invalid execution time")
        if name in aliases:
            origin,command=aliases[name]
            need(row.get("shared_execution_from")==origin and row["command"]==by[origin]["command"]==command and seconds==0 and "stdout" not in row and "stderr" not in row and stages.index(by[origin])+1==stages.index(row),"invalid primary reference")
        else:
            need("shared_execution_from" not in row and isinstance(row.get("stdout"),str) and isinstance(row.get("stderr"),str),"missing executed primary output")
    need(by[ORIGIN]["command"]==by[ALIAS]["command"]==CMD,"regression command drift")
    if shared:
        need(verification.get("shared_obligations")==len(aliases) and verification.get("executed_pass")==31-len(aliases),"independent accounting mismatch")
    return {"commands":{k:v["command"] for k,v in by.items()},"order":[r["name"] for r in stages],"obligations":31,
            "actual_executions":31-len(aliases),"vitest_invocations":1 if shared else 2,
            "report_version":version,
            "vitest_seconds":sum(by[k]["seconds"] for k in (ORIGIN,ALIAS))}

def compare_primary(before,after,*,reviewed_build_first=False):
    need(before["commands"]==after["commands"],"obligation commands changed")
    moved={ORIGIN,ALIAS}
    if after.get("report_version")==3:
        moved.update((MUT_ORIGIN,MUT_ALIAS))
        need(after["commands"][MUT_ORIGIN]==after["commands"][MUT_ALIAS]==MUT_CMD and
             after["order"].index(ALIAS)<after["order"].index(MUT_ORIGIN)<after["order"].index("seguridad_estatica_cliente"),"mutation checkpoint drift")
    if reviewed_build_first:
        need(after.get("report_version")==3 and after["order"][0]=="build","reviewed build-first order mismatch")
        moved.add("build")
    need([x for x in before["order"] if x not in moved]==[x for x in after["order"] if x not in moved],"independent obligations reordered")
    need(before["order"].index("build")<before["order"].index(ORIGIN) and after["order"].index("build")<after["order"].index(ORIGIN),"build no longer precedes regression")
    need(after["order"].index("inventario_por_item_y_calidad")<after["order"].index(ORIGIN),"regression not after intervening checks")
    return {"obligations":31,"before_executions":before["actual_executions"],"after_executions":after["actual_executions"],"removed_invocations":before["actual_executions"]-after["actual_executions"],
            "before_vitest_seconds":before["vitest_seconds"],"after_vitest_seconds":after["vitest_seconds"],
            "causal_saved_seconds":None,"scope":"M0_INTERNAL_VITEST_AND_MUTATION" if after.get("report_version")==3 else "M0_INTERNAL_VITEST_ONLY","reuse_authorized":False}

# Exact reviewed native M0 successor; no general acceptance of renamed steps.
PLAY_PILOT_FILES={
    ".github/workflows/ci.yml":"560fc52b97d4c1534f47456b4e020c801e8ce6ef",
    "scripts/qa_m0.py":"7b79e1523fb7e516d31381d8fb56a86a02848a82",
    "scripts/verify_m0_report.py":"87ba08349f84753ffe833e5bf501279cb6fd9218",
    "src/test/stem-rational-pilot.test.ts":"c4b80452bc6b64c8545f3389fe0b5d7daf5cd385",
    "qa/stem/arithmetic-pilot.json":"fcea552a7aee4431261d195bf81a3423fc1bf544",
}
PLAY_M0_V3_FILES=PLAY_PILOT_FILES|{
    "scripts/qa_m0.py":"fd0f7877d2147e1914a598857590f3e28f8561f0",
    "scripts/verify_m0_report.py":"aec94d9c04b63f054a85906ffd34fef7c8ce731c",
    "scripts/audit_stem_m0_overlap.py":"439656d4dcd3b9838f1f1c5102e8922b702abffe",
}
# Reviewed v3 successor: only preflight, job dependencies and Cell browser
# additions in the workflow; all 696 predecessor lines preserved in order.
# Keep the exact individual-pilot test and all v3 runner/verifier pins.
PLAY_M0_V3_PREFLIGHT_FILES=PLAY_M0_V3_FILES|{
    ".github/workflows/ci.yml":"089fff82c8324729825c82bcc5f2376e5cb3219e",
    "src/test/stem-rational-pilot.test.ts":"52ec94133d3eb0b6955a6548199a3d35d8c4b679",
}
# Reviewed exact native successor at Play f2752f5: build moved before dependent
# checks, exclusive output guard, stronger verifier and same-run report exports.
# Other workflow changes are not credited by this M0-specific profile.
PLAY_M0_V3_BUILD_FIRST_FILES=PLAY_M0_V3_PREFLIGHT_FILES|{
    ".github/workflows/ci.yml":"512b505f8619145d96a97734136436250ded9566",
    "scripts/qa_m0.py":"03532a5bfa15789aab7f4f58c00ec8a091a42c65",
    "scripts/verify_m0_report.py":"0a622e36234657aa3b82161676d832f0f84da13f",
    "scripts/audit_stem_m0_overlap.py":"6cad16cabeadb007472a6de84859e832e2a11e7b",
}
# Reviewed PR 363 successor: same verified report buffer is written exclusively.
# Both native consumer regression blobs must match; no acceptance of arbitrary workflow drift.
PLAY_M0_V3_SINGLE_BUFFER_FILES=PLAY_M0_V3_BUILD_FIRST_FILES|{
    ".github/workflows/ci.yml":"baf8fa68137c500ff76d9b4eec3c624cf51b0471",
    "scripts/test_qa_m0.py":"dab444844dbc982190cf0ccf93b5622b660da2d0",
}
# Play #369 adds the shared review browser audit and its artifact in M4.
# The native regression now names required M4 audits and checks uniqueness.
PLAY_M0_V3_SHARED_REVIEW_FILES=PLAY_M0_V3_SINGLE_BUFFER_FILES|{
    ".github/workflows/ci.yml":"ea37d0780f7f98df9a6dbf52e03463674a30cc23",
    "scripts/test_qa_m0.py":"9602e1361581fae8a151743e2f282a0d9b007fc5",
}
# Reviewed Play Cell R4 successor at bc4aa5df: only the public Cell M4
# browser command and its additional artifact path changed in ci.yml.
# M0 producer, independent verifier, regressions and pilot remain identical.
PLAY_M0_V3_CELL_R4_FILES=PLAY_M0_V3_SHARED_REVIEW_FILES|{
    ".github/workflows/ci.yml":"150a5bddb33609a82f36bb27be4af009320b38d6",
}
HISTORICAL_STEPS=("Obtener código","Validar inventario y grafo de módulos",
                  "Evidencia ejecutable de M0 (cierre independiente)","Verificar integridad independiente del resultado M0",
                  "Guardar evidencia M0","Aplicar puerta de cierre M0")
CURRENT_STEPS=("Obtener código","Ejecutar pruebas y evidencia M0 (una ejecución nativa)",
               "Validaciones adicionales no incluidas en runner M0","Verificar integridad independiente del resultado M0",
               "Guardar evidencia M0","Aplicar puerta de cierre M0")

def inspect_play_pilot_log(log,*,individual=False):
    """File-level result, not an assertion trace or product acceptance."""
    import hashlib
    from pilot import FROZEN_IDS
    lines=[re.sub(r"\x1b\[[0-9;]*m","",re.sub(r"^\d{4}-\d{2}-\d{2}T\S+Z ","",l)).strip() for l in log.splitlines()]
    # Vitest also prints stdout headers with this path for per-ID receipts.
    rows=[l for l in lines if "src/test/stem-rational-pilot.test.ts" in l and not l.startswith("stdout |")]
    need(len(rows)==1 and re.fullmatch(r"✓\s+src/test/stem-rational-pilot\.test\.ts\s+\(16 tests\)\s+\d+(?:\.\d+)?\s*ms",rows[0]) is not None,
         "pilot file execution missing, ambiguous or incomplete")
    need(any(re.fullmatch(r"Test Files\s+\d+ passed\s+\(\d+\)",l) for l in lines),"missing Vitest suite summary")
    result={"status":"NATIVE_PILOT_EXECUTION_VERIFIED","reviewed_frozen_ids":sorted(FROZEN_IDS),
            "file_tests":16,"synthetic_positive_witnesses":5,"synthetic_negative_witnesses":8,
            "job_log_sha256":hashlib.sha256(log.encode("utf-8")).hexdigest(),
            "execution_granularity":"REVIEWED_FILE_AND_VITEST_FILE_RESULT_NOT_PER_ID_LOG",
            "authority":"STEM_02_OBSERVATION_ONLY_NO_PRODUCT_PASS_NO_REUSE",
            "closure_authorized":False,"certification_transfer":False}
    if individual:
        from pilot import inspect_adm_id_receipts
        result["individual_evidence"]=inspect_adm_id_receipts(log,"PLAY")
        result["execution_granularity"]="REVIEWED_FILE_VITEST_RESULT_AND_INDIVIDUAL_RECEIPTS"
    else:result["individual_evidence"]={"status":"NOT_EMITTED_BY_REVIEWED_REVISION"}
    return result

def checked_m0_job(page,run_id,attempt,head_sha,conclusion):
    need(page["total_count"]==len(page["jobs"]),"incomplete jobs")
    jobs=[j for j in page["jobs"] if j["name"]=="verificar"]
    need(len(jobs)==1 and jobs[0]["conclusion"]==conclusion,"missing native M0 job")
    job=jobs[0]
    need(type(job.get("id")) is int and job["id"]>0
         and type(job.get("run_id")) is int and job["run_id"]==run_id
         and type(job.get("run_attempt")) is int and job["run_attempt"]==attempt
         and isinstance(head_sha,str) and SHA.fullmatch(head_sha) and job.get("head_sha")==head_sha
         and job.get("status")=="completed","M0 job provenance mismatch")
    return job

def check_m0_steps(job,names,*,closure_conclusion="success"):
    for name in names:
        expected=closure_conclusion if name=="Aplicar puerta de cierre M0" else "success"
        matches=[step for step in job["steps"] if step["name"]==name]
        need(len(matches)==1 and matches[0].get("status")=="completed"
             and matches[0].get("conclusion")==expected,"M0 step evidence mismatch: "+name)

def receipt(run,checkout,shared,get,fetch,*,reviewed_successor=False,individual=False):
    need(not shared or reviewed_successor,"unreviewed current M0 producer profile")
    r=get(PLAY,f"actions/runs/{run}")
    need(r["id"]==run and r["workflow_id"]==WORKFLOWS[PLAY] and r["status"]=="completed" and r["conclusion"]=="success" and type(r["run_attempt"]) is int and r["run_attempt"]==1 and r["repository"]["full_name"]==PLAY,"run provenance mismatch")
    if shared:need(r["head_sha"]==checkout and r["event"]=="push" and r["head_branch"]=="main","not current main push")
    else:need(run==BEFORE and checkout==BEFORE_CHECKOUT and r["event"]=="pull_request","unexpected historical baseline")
    page=get(PLAY,f"actions/runs/{run}/attempts/1/jobs?per_page=100")
    # On a pull request, the provider's head and the checkout logged by CI
    # are distinct identities. The log still has to match the actual checkout.
    j=checked_m0_job(page,run,1,r["head_sha"],"success")
    check_m0_steps(j,CURRENT_STEPS if shared else HISTORICAL_STEPS)
    log=fetch(PLAY,f"actions/jobs/{j['id']}/logs").decode()
    ls=log.splitlines()
    hits=[ls[i+1].split()[-1] for i,l in enumerate(ls[:-1]) if "git log -1 --format=%H" in l]
    need(hits==[checkout],"actual checkout mismatch")
    need("test_verify_m0_report.py" in log and "M0 PASS; informe: m0-evidence.json" in log,"missing native negative regression or M0 result")
    page=get(PLAY,f"actions/runs/{run}/artifacts?name=m0-auditoria&per_page=100")
    need(page["total_count"]==len(page["artifacts"])==1,"ambiguous M0 artifact")
    a=page["artifacts"][0];ar=a["workflow_run"]
    need(a["name"]=="m0-auditoria" and not a["expired"] and ar["id"]==run and ar["head_sha"]==r["head_sha"] and ar["repository_id"]==r["repository"]["id"],"M0 artifact provenance mismatch")
    need(f"Artifact ID {a['id']}" in log and "SHA256 digest of uploaded artifact zip is "+a["digest"].removeprefix("sha256:") in log,"M0 artifact upload mismatch")
    raw=fetch(PLAY,f"actions/artifacts/{a['id']}/zip")
    files=read_archive(raw,a["digest"],["m0-evidence.json","m0-verification.json"],strict_adm_json=True)
    primary=inspect_primary(files["m0-evidence.json"],files["m0-verification.json"],checkout,shared)
    provenance={"run_id":run,"job_id":j["id"],"checkout":checkout,"artifact_id":a["id"],"digest":a["digest"]}
    if reviewed_successor:
        try:
            primary["pilot_execution"]=inspect_play_pilot_log(log,individual=individual)|provenance
        except ValueError as exc:
            primary["pilot_execution"]={"status":"UNKNOWN","reason":str(exc),"head":checkout}
    return primary,provenance


# Reviewed rerun, separate from the attempt-1 efficiency comparison.
M0_RETRY={"run":47336960681,"checkout":"416b8a69e3342f549e4a97f24ad3ccbe241c4319",
          "attempts":(
              {"attempt":1,"job":145054818571,"artifact":15842855274,"digest":"sha256:b11785ff6f8d46d5c6318c8d8212ebead741fa7b433fa09b324a8b0171cb118f","conclusion":"failure"},
              {"attempt":2,"job":145059501708,"artifact":15843451288,"digest":"sha256:8b66755835c0e41d78129f1b85dbc32a371db0c879517af53e6b4a4472e00685","conclusion":"success"})}


def inspect_reviewed_m0_retry(first,second,checkout):
    failed,verifier=first["m0-evidence.json"],first["m0-verification.json"]
    success=inspect_primary(second["m0-evidence.json"],second["m0-verification.json"],checkout,True)
    by={r["name"]:r for r in failed["stages"]}
    need(failed["revision"]==checkout and failed["module"]=="M0" and failed["version"]==3
         and failed["status"]=="FAIL" and len(failed["stages"])==len(by)==31 and set(by)==REQUIRED,
         "failed attempt identity mismatch")
    need(verifier["integrity"]=="PASS" and verifier["closure_ready"] is False and verifier["pass"]==29
         and verifier["fail"]==2 and verifier["executed_pass"]==28 and verifier["shared_obligations"]==2
         and not verifier["problems"] and not verifier["missing"] and verifier["not_run"]==0,
         "failed attempt verifier mismatch")
    need({k for k,r in by.items() if r["status"]!="PASS"}=={ORIGIN,ALIAS}
         and all(r["required"] is True and r["command"]==success["commands"][k]
                 and type(r["exit_code"]) is int and r["exit_code"]==(1 if k in (ORIGIN,ALIAS) else 0)
                 for k,r in by.items()),"failed attempt obligations mismatch")
    need(by[ALIAS]["shared_execution_from"]==ORIGIN and by[ALIAS]["seconds"]==0
         and "stdout" not in by[ALIAS] and "stderr" not in by[ALIAS],"failed alias mismatch")
    need([r["name"] for r in failed["stages"]]==success["order"],"retry order drift")
    return {"first_pass":29,"second_pass":31,"first_failed":2,"second_failed":0,
            "first_vitest_seconds":by[ORIGIN]["seconds"],"second_vitest_seconds":success["vitest_seconds"],
            "first_tree_modified":failed["arbol_modificado"],"second_tree_modified":second["m0-evidence.json"]["arbol_modificado"],
            "causal_saved_seconds":None,"reuse_authorized":False}


def observe_reviewed_m0_retry(head,run,get,fetch):
    pin=M0_RETRY
    result={"status":"UNKNOWN","head":head,"run_id":run["id"],"run_attempt":run["run_attempt"],
            "reason":"native run attempt > 1; review attempt-specific receipt without crediting attempt 1"}
    try:
        need(head==pin["checkout"] and run["id"]==pin["run"] and run["run_attempt"]==2,"unreviewed retry")
        def g(path):return get(PLAY,path)
        r=g("actions/runs/"+str(pin["run"]))
        need(r["id"]==pin["run"] and r["workflow_id"]==WORKFLOWS[PLAY] and r["run_attempt"]==2
             and r["status"]=="completed" and r["conclusion"]=="success" and r["head_sha"]==head
             and r["event"]=="push" and r["head_branch"]=="main" and r["repository"]["full_name"]==PLAY,"retry run mismatch")
        page=g("actions/runs/"+str(pin["run"])+"/artifacts?name=m0-auditoria&per_page=100")
        need(page["total_count"]==len(page["artifacts"])==2
             and {a["id"] for a in page["artifacts"]}=={p["artifact"] for p in pin["attempts"]},"retry archive set mismatch")
        files=[]
        for p in pin["attempts"]:
            jpage=g(f"actions/runs/{pin['run']}/attempts/{p['attempt']}/jobs?per_page=100")
            j=checked_m0_job(jpage,pin["run"],p["attempt"],r["head_sha"],p["conclusion"])
            need(j["id"]==p["job"],"retry job mismatch")
            check_m0_steps(j,CURRENT_STEPS,closure_conclusion=p["conclusion"])
            log=fetch(PLAY,f"actions/jobs/{p['job']}/logs").decode()
            ls=log.splitlines()
            need([ls[i+1].split()[-1] for i,l in enumerate(ls[:-1]) if "git log -1 --format=%H" in l]==[head],"retry checkout mismatch")
            a=next(a for a in page["artifacts"] if a["id"]==p["artifact"]);ar=a["workflow_run"]
            need(a["name"]=="m0-auditoria" and not a["expired"] and a["digest"]==p["digest"]
                 and ar["id"]==pin["run"] and ar["head_sha"]==head and ar["repository_id"]==r["repository"]["id"]
                 and f"Artifact ID {a['id']}" in log and "SHA256 digest of uploaded artifact zip is "+a["digest"].removeprefix("sha256:") in log,
                 "retry artifact provenance mismatch")
            need("test_verify_m0_report.py" in log,"retry verifier log missing")
            if p["attempt"]==1:
                need("rdg-cell-ce01-classification.test.ts" in log and "Test timed out in 5000ms" in log,"reviewed first failure missing")
            else:need("M0 PASS; informe: m0-evidence.json" in log,"reviewed retry result missing")
            files.append(read_archive(fetch(PLAY,f"actions/artifacts/{a['id']}/zip"),a["digest"],["m0-evidence.json","m0-verification.json"],strict_adm_json=True))
        comparison=inspect_reviewed_m0_retry(*files,head)
        need(g("git/ref/heads/main")["object"]["sha"]==head,"PLAY HEAD moved during retry observation")
        return result|{"retry_evidence":{"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE",
                     "status":"ATTEMPT_PAIR_VERIFIED","attempts":list(pin["attempts"]),**comparison},
                     "reason":"reviewed attempt pair; first failed, second passed; no attempt-1 credit"}
    except Exception as exc:
        return result|{"retry_evidence":{"status":"UNKNOWN","reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}}


def observe_play(head,get=get_json,fetch=get_bytes,*,tree=None):
    from pilot import ADM_ID_TEST_BLOBS
    individual=tree is not None and tree.get("src/test/stem-rational-pilot.test.ts")==ADM_ID_TEST_BLOBS["PLAY"]
    reviewed=PLAY_PILOT_FILES|({"src/test/stem-rational-pilot.test.ts":ADM_ID_TEST_BLOBS["PLAY"]} if individual else {})
    reviewed_v3=PLAY_M0_V3_FILES|({"src/test/stem-rational-pilot.test.ts":ADM_ID_TEST_BLOBS["PLAY"]} if individual else {})
    reviewed_build_first=tree is not None and any(all(tree.get(p)==b for p,b in profile.items())
        for profile in (PLAY_M0_V3_BUILD_FIRST_FILES,PLAY_M0_V3_SINGLE_BUFFER_FILES,PLAY_M0_V3_SHARED_REVIEW_FILES,PLAY_M0_V3_CELL_R4_FILES))
    reviewed_successor=reviewed_build_first or (tree is not None and any(all(tree.get(p)==b for p,b in profile.items()) for profile in (reviewed,reviewed_v3,PLAY_M0_V3_PREFLIGHT_FILES)))
    try:
        page=get(PLAY,"actions/runs?"+urlencode({"head_sha":head,"branch":"main","event":"push","per_page":100}))
        need(page["total_count"]==len(page["workflow_runs"]),"incomplete native runs")
        rows=[r for r in page["workflow_runs"] if r.get("workflow_id")==WORKFLOWS[PLAY] and r["head_sha"]==head and r["event"]=="push" and r["head_branch"]=="main"]
        if not rows:return {"status":"NO_EXACT_HEAD_RUN","head":head}
        run=max(rows,key=lambda x:(x["created_at"],x["id"]))
        if run["status"]!="completed":
            need(run["status"] in ACTIVE_PRODUCER_STATES and run.get("conclusion") is None
                 and (run.get("repository") or {}).get("full_name")==PLAY
                 and type(run.get("id")) is int and run["id"]>0
                 and type(run.get("run_attempt")) is int and run["run_attempt"]>0,
                 "invalid active M0 producer")
            need(get(PLAY,"git/ref/heads/main")["object"]["sha"]==head,"PLAY HEAD moved during active M0 observation")
            return {"status":"CURRENT_RUN_PENDING","head":head,"run_id":run["id"]}
        # A rerun is not attempt 1. Keep it separate, without weakening the
        # native receipt identity or granting reuse from a successful retry.
        if type(run.get("run_attempt")) is int and run["run_attempt"]>1:
            if reviewed_successor and head==M0_RETRY["checkout"] and run["id"]==M0_RETRY["run"]:
                return observe_reviewed_m0_retry(head,run,get,fetch)
            return {"status":"UNKNOWN","head":head,"run_id":run["id"],"run_attempt":run["run_attempt"],
                    "reason":"native run attempt > 1; review attempt-specific receipt without crediting attempt 1"}
        if not reviewed_successor:
            return {"status":"UNKNOWN","head":head,"run_id":run["id"],
                    "reason":"unreviewed current M0 producer profile"}
        # Current receipt first. Its verified pilot need not depend on the
        # availability or comparability of the historical efficiency baseline.
        after,a=receipt(run["id"],head,True,get,fetch,reviewed_successor=True,individual=individual)
        pilot=after.get("pilot_execution",{"status":"NOT_ADAPTED"})
        try:
            before,b=receipt(BEFORE,BEFORE_CHECKOUT,False,get,fetch)
            report=compare_primary(before,after,reviewed_build_first=reviewed_build_first)
            result={"status":"PRIMARY_EXECUTION_VERIFIED","before":b,"after":a,**report,
                    "authority":"STEM_04_SCOPE_ONLY_NO_PRODUCT_PASS"}
        except Exception as exc:
            result={"status":"UNKNOWN","reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__,"after":a}
        need(get(PLAY,"git/ref/heads/main")["object"]["sha"]==head,"PLAY HEAD moved during M0 observation")
        return result|{"head":head,"pilot_execution":pilot,"current_primary":{"status":"VERIFIED_CURRENT_RECEIPT","obligations":after.get("obligations"),"actual_executions":after.get("actual_executions"),"report_version":after.get("report_version"),"provenance":a,"authority":"STEM_04_SCOPE_ONLY_NO_PRODUCT_PASS","reuse_authorized":False},"observed_at":datetime.now(timezone.utc).isoformat()}
    except Exception as exc:
        return {"status":"UNKNOWN","head":head,"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}
