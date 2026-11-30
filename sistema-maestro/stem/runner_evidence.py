"""STEM-04: verify actual primary M0 execution, not a new product gate."""
from datetime import datetime,timezone
import math
import re
from urllib.parse import urlencode
from adm_evidence import PLAY,WORKFLOWS,get_json,get_bytes,read_archive,need,SHA
BEFORE=46109167723
BEFORE_CHECKOUT="0a146c06758f6f87ec6203b60fe5719286efde27"
ORIGIN="regresion_suite_existente"
ALIAS="regresion_y_funcional"
CMD=["bun","run","test"]
REQUIRED=set("""grafo negativos_grafo inventario_tecnico inventario_individual auditoria_seleccion oraculos_seleccion negativos_runner negativos_verificador_estado evidencia_baseline_estado contratos_y_mutaciones_fixtures mutaciones_m0_integracion_y_progreso trazabilidad_editorial negativos_editoriales familias cuarentena build regresion_suite_existente lint auditoria_contenido_existente contratos_lock_negativos estado_y_contratos inventario_por_item_y_calidad regresion_y_funcional mutacion_critica seguridad_estatica_cliente seguridad_mutaciones_fixture dependencias_produccion dependencias_completas seguridad_y_privacidad privacidad_estatica_negativos verificador_independiente_de_estado""".split())

def inspect_primary(report,verification,checkout,shared):
    need(report.get("module")=="M0" and report.get("revision")==checkout and report.get("status")=="PASS","wrong M0 identity or outcome")
    stages=report["stages"];by={r["name"]:r for r in stages}
    need(len(stages)==len(by)==31 and set(by)==REQUIRED,"M0 obligation inventory drift")
    need(verification.get("integrity")=="PASS" and verification.get("closure_ready") is True and verification.get("pass")==31 and verification.get("fail")==0 and not verification.get("problems"),"independent verifier did not close M0")
    for name,row in by.items():
        need(row.get("required") is True and row.get("status")=="PASS" and type(row.get("exit_code")) is int and row["exit_code"]==0 and isinstance(row.get("command"),list) and bool(row["command"]),"unexecuted required obligation")
        seconds=row.get("seconds")
        need(type(seconds) in (int,float) and math.isfinite(seconds) and seconds>=0,"invalid execution time")
        if shared and name==ALIAS:
            need(report.get("version")==2 and row.get("shared_execution_from")==ORIGIN and row["command"]==by[ORIGIN]["command"]==CMD and seconds==0 and "stdout" not in row and "stderr" not in row and stages.index(by[ORIGIN])+1==stages.index(row),"invalid primary reference")
        else:
            need("shared_execution_from" not in row and isinstance(row.get("stdout"),str) and isinstance(row.get("stderr"),str),"missing executed primary output")
    need(by[ORIGIN]["command"]==by[ALIAS]["command"]==CMD,"regression command drift")
    if shared:
        need(verification.get("shared_obligations")==1 and verification.get("executed_pass")==30,"independent accounting mismatch")
    return {"commands":{k:v["command"] for k,v in by.items()},"order":[r["name"] for r in stages],"obligations":31,
            "actual_executions":30 if shared else 31,"vitest_invocations":1 if shared else 2,
            "vitest_seconds":sum(by[k]["seconds"] for k in (ORIGIN,ALIAS))}

def compare_primary(before,after):
    need(before["commands"]==after["commands"],"obligation commands changed")
    need([x for x in before["order"] if x not in (ORIGIN,ALIAS)]==[x for x in after["order"] if x not in (ORIGIN,ALIAS)],"independent obligations reordered")
    need(before["order"].index("build")<before["order"].index(ORIGIN) and after["order"].index("build")<after["order"].index(ORIGIN),"build no longer precedes regression")
    need(before["order"].index("inventario_por_item_y_calidad")<after["order"].index(ORIGIN),"regression not after intervening checks")
    return {"obligations":31,"before_executions":31,"after_executions":30,"removed_invocations":1,
            "before_vitest_seconds":before["vitest_seconds"],"after_vitest_seconds":after["vitest_seconds"],
            "causal_saved_seconds":None,"scope":"M0_INTERNAL_VITEST_ONLY","reuse_authorized":False}

def receipt(run,checkout,shared,get,fetch):
    r=get(PLAY,f"actions/runs/{run}")
    need(r["id"]==run and r["workflow_id"]==WORKFLOWS[PLAY] and r["status"]=="completed" and r["conclusion"]=="success" and r["run_attempt"]==1 and r["repository"]["full_name"]==PLAY,"run provenance mismatch")
    if shared:need(r["head_sha"]==checkout and r["event"]=="push" and r["head_branch"]=="main","not current main push")
    else:need(run==BEFORE and checkout==BEFORE_CHECKOUT and r["event"]=="pull_request","unexpected historical baseline")
    page=get(PLAY,f"actions/runs/{run}/attempts/1/jobs?per_page=100")
    need(page["total_count"]==len(page["jobs"]),"incomplete jobs")
    jobs=[x for x in page["jobs"] if x["name"]=="verificar"]
    need(len(jobs)==1 and jobs[0]["conclusion"]=="success","missing native M0 job")
    j=jobs[0]
    for name in ("Obtener código","Validar inventario y grafo de módulos","Evidencia ejecutable de M0 (cierre independiente)","Verificar integridad independiente del resultado M0","Guardar evidencia M0","Aplicar puerta de cierre M0"):
        need(len([s for s in j["steps"] if s["name"]==name and s["conclusion"]=="success"])==1,"missing successful M0 step: "+name)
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
    files=read_archive(raw,a["digest"],["m0-evidence.json","m0-verification.json"])
    primary=inspect_primary(files["m0-evidence.json"],files["m0-verification.json"],checkout,shared)
    return primary,{"run_id":run,"job_id":j["id"],"checkout":checkout,"artifact_id":a["id"],"digest":a["digest"]}

def observe_play(head,get=get_json,fetch=get_bytes):
    try:
        page=get(PLAY,"actions/runs?"+urlencode({"head_sha":head,"branch":"main","event":"push","per_page":100}))
        need(page["total_count"]==len(page["workflow_runs"]),"incomplete native runs")
        rows=[r for r in page["workflow_runs"] if r.get("workflow_id")==WORKFLOWS[PLAY] and r["head_sha"]==head and r["event"]=="push" and r["head_branch"]=="main"]
        if not rows:return {"status":"NO_EXACT_HEAD_RUN","head":head}
        run=max(rows,key=lambda x:(x["created_at"],x["id"]))
        if run["status"]!="completed":return {"status":"CURRENT_RUN_PENDING","head":head,"run_id":run["id"]}
        before,b=receipt(BEFORE,BEFORE_CHECKOUT,False,get,fetch)
        after,a=receipt(run["id"],head,True,get,fetch)
        report=compare_primary(before,after)
        need(get(PLAY,"git/ref/heads/main")["object"]["sha"]==head,"PLAY HEAD moved during M0 observation")
        return {"status":"PRIMARY_EXECUTION_VERIFIED","head":head,"before":b,"after":a,**report,
                "authority":"STEM_04_SCOPE_ONLY_NO_PRODUCT_PASS","observed_at":datetime.now(timezone.utc).isoformat()}
    except Exception as exc:
        return {"status":"UNKNOWN","head":head,"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}
