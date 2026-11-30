"""STEM transversal implementation audit, read-only, not a certification ledger.
Reuse native captures; resolve exact repository trees and pinned policy content.
A cell is never closed by a filename, historical PR, or green workflow alone.
"""
import base64
import hashlib
import json
import re
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlencode
from adm_evidence import get_json,need,SHA
from runner_evidence import observe_play

REPOS={"LITE":"c2melendez/precision-lab-lite","PLUS":"c2melendez/precision-lab-plus",
       "AP":"c2melendez/Academia_Play","PLAY":"c2melendez/desafio-gramatical","SIM":"c2melendez/academia-paa-phuma"}
ROOT="sistema-maestro/stem/"
MASTER=ROOT+"PROMPT_MAESTRO_STEM.md"
PACE=ROOT+"pace.py"
PAIR=ROOT+"PHUMA_PAIR_MASTER.md"
PROMPT="PROMPT_EJECUTOR_REPOSITORIO.md"
SCI_PROMPT="qa/certification/CONTINUATION_PROMPT.md"
STATES=("NO_VERIFICADO","PENDIENTE","PARCIAL","EN_VALIDACION","IMPLEMENTADO","BLOQUEADO","NO_APLICA")
# Evidence pointers only, not a new acceptance registry. Each tuple identifies
# the existing mechanism and the unresolved obligation from master section 5.
SCOPE={
"LITE":[
 ("Directiva y compatibilidad",(SCI_PROMPT,), "Verificar revisión integrada y límites de licencia"),
 ("Piloto racional nativo",("tests/stemRationalPilot.test.ts","qa/stem/arithmetic-pilot.json"),"Verificar resultados por ID, negativos y alcance vigente"),
 ("Solapamiento CI",("scripts/certification/frontend-runner.sh",),"Comparar obligaciones y tiempos con checkout efectivo"),
 ("Runner frontend",("scripts/certification/frontend-runner.sh","scripts/certification/test_frontend_runner.py",".github/workflows/ci.yml",".github/workflows/in625-cumulative-certification.yml"),"Verificar consumo y equivalencia completa de obligaciones"),
 ("Planificador y REUSE",("scripts/certification/continuity.py","scripts/certification/test_continuity.py"),"Verificar decisiones REUSE autorizadas, invalidación y recibos vigentes"),
 ("Continuidad",("qa/certification/continuity.json","scripts/certification/continuity.py"),"Reconciliar nuevo TR324 con ledger local y próxima acción"),
 ("Activos científicos",("qa/stem/arithmetic-pilot.json","tests/stemRationalPilot.test.ts"),"Verificar linaje, consumidor real, límites y licencia"),
 ("Productividad macro",("qa/certification/continuity.json",),"Medir aceptación por obligación, no diagnóstico ni tests"),
],
"PLUS":[
 ("Directiva y compatibilidad",(SCI_PROMPT,),"Verificar revisión integrada y límites de licencia"),
 ("Piloto racional nativo",("backend/tests/test_stem_rational_pilot.py","qa/stem/arithmetic-pilot.json"),"Integrar piloto tras gates S19; conservar candidato histórico"),
 ("Solapamiento CI y mutación",("scripts/certification/frontend-runner.sh","scripts/certification/campaign_scope.py"),"Comparar obligaciones, dependencia y tiempos sin omitir mutantes"),
 ("Runner frontend",("scripts/certification/frontend-runner.sh","scripts/certification/test_frontend_runner.py",".github/workflows/ci.yml",".github/workflows/in625-cumulative-certification.yml"),"Verificar consumo y equivalencia completa"),
 ("Planificador, checkout y S19",("scripts/certification/continuity.py","scripts/certification/test_continuity.py","scripts/certification/campaign_scope.py"),"Completar campaña S19 y revisión del baseline; no REUSE por hash"),
 ("Continuidad de campañas",("qa/certification/continuity.json","scripts/certification/continuity.py"),"Reconciliar shard incompleto y TR324 nativo"),
 ("Activos científicos y dominio",("qa/stem/arithmetic-pilot.json","backend/tests/test_stem_rational_pilot.py"),"Verificar consumidor integrado, dominio, linaje y licencia"),
 ("Productividad macro",("qa/certification/continuity.json","scripts/certification/campaign_scope.py"),"Medir obligaciones aceptadas y coste S19, separar mutantes"),
],
"AP":[
 ("Registro maestro", (PROMPT,MASTER,ROOT+"DIRECTIVA.md",PAIR,PACE),"Verificar referencia curricular y compatibilidad de consumidores"),
 ("Fixture y oráculo", (ROOT+"arithmetic-pilot.json",ROOT+"pilot.py"),"Verificar consumidores nativos y límites del piloto"),
 ("Auditor transversal", (ROOT+"workflow_overlap.py",ROOT+"workflow-observations.json"),"Extender capturas vigentes a MM110 y cinco repositorios"),
 ("Consolidación de obligaciones", (),"No se ha probado solapamiento equivalente en AP; observar antes de consolidar"),
 ("Evidencia incremental", (ROOT+"frontend_evidence.py",ROOT+"adm_evidence.py",ROOT+"sci_evidence.py"),"Validar equivalencia e invalidación, completar cobertura de criterio curricular"),
 ("Reconciliación de ramas", ("sistema-maestro/scripts/branch_continuity.py","sistema-maestro/scripts/provider_evidence.py"),"Reconciliar checkpoint local, PR y publicación sin promover"),
 ("Recursos MM110", ("UNI:sistema-maestro/pilot/stem_area_grid.js","UNI:sistema-maestro/pilot/mm110_m1.html",ROOT+"mm110_inventory.py"),"Verificar consumidores curriculares y ampliar familias/linaje"),
 ("Productividad tres líneas", (PACE,ROOT+"adm_evidence.py",ROOT+"sci_evidence.py",ROOT+"productivity.py"),"Automatizar ventanas auténticas y medir suficiencia macro"),
],
"PLAY":[
 ("Directiva y PHUMA Pair", (PROMPT,),"Verificar compatibilidad de revisión integrada y excepciones"),
 ("Piloto y linaje", ("qa/stem/arithmetic-pilot.json","src/test/stem-rational-pilot.test.ts"),"Verificar negativos por ID y transferencia real"),
 ("Solapamiento y originalidad", ("scripts/audit_stem_m0_overlap.py","scripts/phuma-pair-operations-index.mjs"),"Adjudicar diversidad intra/interbanco y ampliar alcance"),
 ("Consolidación Vitest M0", ("scripts/qa_m0.py","scripts/verify_m0_report.py","scripts/test_verify_m0_report.py"),"Verificar obligaciones preservadas, resultado primario y checkout"),
 ("Índice incremental", ("qa/certification/rdg/incremental-index.mjs","qa/certification/rdg/test-incremental-index.mjs"),"Verificar REUSE por criterio y cubrir todas las cohortes"),
 ("Continuidad RDG", ("qa/certification/rdg/continuity-v80.json","qa/certification/rdg/incremental-index.mjs"),"Reconciliar P0/P1/P2 y gates por subtema; macro incompleto"),
 ("SharedReview y huellas", ("src/lib/rdg/stem-rational-candidate.ts","src/test/stem-rational-learning-candidate.test.tsx","scripts/phuma-pair-identity.mjs"),"Verificar activación real, licencia, adjudicación bilateral"),
 ("Productividad 40500", ("qa/certification/rdg/incremental-index.mjs",),"Completar numerador macro y ventanas comparables"),
],
"SIM":[
 ("Contrato PHUMA Pair", (PROMPT,),"Verificar revisión integrada y límites de licencia"),
 ("Piloto QA", ("qa/stem/arithmetic-pilot.json","tests/stem-rational-pilot.test.js"),"Verificar negativos nativos sin exponer claves de examen"),
 ("Originalidad banco y formas", ("scripts/phuma-pair-baseline.mjs","tests/phuma-pair-certification.test.js"),"Adjudicar señales semánticas y capacidad inédita"),
 ("Consolidación runner", (),"No se ha probado solapamiento equivalente en SIM; observar antes de consolidar"),
 ("Índice por criterio", ("qa/certification/incremental-index.mjs","tests/incremental-certification.test.js"),"Ampliar recibos semánticos y revalidación por ID"),
 ("Continuidad banco y formas", ("scripts/phuma-pair-baseline.mjs","qa/certification/incremental-index.mjs"),"Reconciliar estado de banco, forma y publicación"),
 ("Huellas y contrato", ("scripts/phuma-pair-baseline.mjs","tests/phuma-pair-certification.test.js"),"Verificar revisión común, adjudicar colisiones y conservar independencia"),
 ("Productividad macro", ("scripts/phuma-pair-baseline.mjs","qa/certification/incremental-index.mjs"),"Definir meta del banco, forma viable y ritmo por criterio"),
]}
# Historical trace pointers, independently corroborated by the live tree and
# fresh observations. Never infer presence or PASS from these references.
PRS={"LITE":[[68],[64],[65],[65],[66],[66],[64],[67]],
     "PLUS":[[51],[46,49],[47,49],[47],[48,49],[48,49],[46,49],[49,50]],
     "AP":[[24,33,34],[24],[25,31],[],[26,35,43,45,47],[29,42,46],[27,28,32],[30,31,34,41,42,44]],
     "PLAY":[[126,129,131],[114],[122,128],[123],[116,132],[116,128],[115,126],[132]],
     "SIM":[[2,7,10],[5],[5,6,8],[],[4],[4],[2,8],[4,10]]}

def read_text(get,repo,sha,path):
    item=get(repo,"contents/"+path+"?"+urlencode({"ref":sha}))
    need(item.get("encoding")=="base64","unsupported pinned text")
    raw=base64.b64decode("".join(item["content"].split()),validate=True)
    blob=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
    need(blob==item.get("sha"),"pinned text blob mismatch")
    return raw.decode("utf-8"),blob

def head(get,repo,branch):
    sha=get(repo,"git/ref/heads/"+branch)["object"]["sha"]
    need(isinstance(sha,str) and SHA.fullmatch(sha),"invalid branch SHA")
    return sha

def resolve_science(get,repo,default):
    sha=head(get,repo,default)
    text,blob=read_text(get,repo,sha,"qa/certification/README.md")
    hits=re.findall(r"(?m)^## Rama canónica activa\s*\n"+chr(96)+r"([A-Za-z0-9/_\-.]+)"+chr(96)+r"\s*$",text)
    need(len(hits)==1,"ambiguous canonical SCI pointer")
    return hits[0]

def tree_at(get,repo,sha):
    commit=get(repo,"git/commits/"+sha)
    need(commit.get("sha")==sha and SHA.fullmatch(commit["tree"]["sha"]),"tree commit identity mismatch")
    tree=get(repo,"git/trees/"+commit["tree"]["sha"]+"?recursive=1")
    need(tree.get("sha")==commit["tree"]["sha"] and tree.get("truncated") is False,"incomplete or wrong tree")
    rows={x["path"]:x["sha"] for x in tree["tree"] if x["type"]=="blob"}
    need(len(rows)==sum(x["type"]=="blob" for x in tree["tree"]) and all(SHA.fullmatch(v) for v in rows.values()),"invalid tree blobs")
    return rows

def policy_check(get,member,repo,sha,master_sha,canonical):
    path=SCI_PROMPT if member in ("LITE","PLUS") else PROMPT
    text,blob=read_text(get,repo,sha,path)
    local_macro="Enmienda STEM-08 v1.2" in text
    result={"entry":path,"entry_blob":blob,"local_macro_v12":local_macro,"links":{}}
    wanted=[MASTER,PACE]+([PAIR] if member in ("PLAY","SIM") else [])
    for dest in wanted:
        if member=="AP":
            # AP resolves the canonical relative files on its own exact branch.
            ref=sha
            need((dest in text) or (dest==PACE and "pace.py" in text),"missing local coordinator reference")
        else:
            refs=set(re.findall(r"https://github\.com/c2melendez/Academia_Play/blob/([0-9a-f]{40})/"+re.escape(dest)+r"(?![A-Za-z0-9_.-])",text))
            if len(refs)!=1:
                result["links"][dest]={"status":"MISSING_OR_AMBIGUOUS_PIN","refs":sorted(refs)}
                continue
            ref=next(iter(refs))
        try:
            _,linked_blob=read_text(get,REPOS["AP"],ref,dest)
            same=linked_blob==canonical[dest]
            if ref==master_sha:integrated=True
            else:
                comparison=get(REPOS["AP"],"compare/"+ref+"..."+master_sha)
                integrated=comparison["merge_base_commit"]["sha"]==ref
            # Curricular relative files can legitimately diverge in ancestry;
            # content compatibility remains explicit, not a branch merge claim.
            result["links"][dest]={"revision":ref,"blob":linked_blob,"same_content_as_main":same,
                                   "revision_ancestor_of_main":integrated,
                                   "status":"COMPATIBLE_CONTENT" if same else "STALE_OR_DIFFERENT_CONTENT"}
        except Exception as exc:
            result["links"][dest]={"revision":ref,"status":"UNVERIFIED","reason":type(exc).__name__}
    result["content_compatible"]=local_macro and all(v["status"]=="COMPATIBLE_CONTENT" for v in result["links"].values())
    return result

def observed_payload(path):
    try:return json.loads(Path(path).read_text())
    except (OSError,ValueError):return {}

def observation(member,sha,adm,sci,uni,s19):
    repo=REPOS[member]
    if member in ("LITE","PLUS"):
        v=sci.get("members",{}).get(repo,{})
        if v.get("current_head")==sha:
            return {"kind":"SCI_NATIVE_DIAGNOSTIC","run_id":v.get("run_id"),"artifact_id":v.get("artifact_id"),
                    "source_cases":v.get("matrix_inventory",{}).get("source_case_candidate_rows"),
                    "current_diagnostic":v.get("current_head_observation",{}).get("status"),
                    "global_accepted":v.get("global_accepted"),"global_denominator":v.get("global_denominator")}
    if member in ("PLAY","SIM"):
        v=adm.get("members",{}).get(repo,{})
        if v.get("checkout")==sha:
            m=v.get("macro",{})
            return {"kind":"ADM_NATIVE_ARTIFACT","run_id":v.get("provenance",{}).get("run_id"),"macro":{k:x for k,x in m.items() if k!="subtopics"},
                    "accepted_local":len(v.get("accepted_ids",[]))}
    if member=="AP":
        b=next((x for x in uni.get("branches",[]) if x.get("branch")=="main" and x.get("head")==sha),None)
        if b:return {"kind":"BRANCH_OBSERVER","checkpoint":b.get("checkpoint_state"),"uni_macro":{k:v for k,v in (uni.get("uni_macro") or {}).items() if k not in ("modules","unresolved_questions")}}
    return None

def derive_cell(member,index,paths,trees,policy,obs,s19,head_sha):
    scope,required,gap=SCOPE[member][index-1]
    files={};missing=[]
    for ref in required:
        if ref.startswith("UNI:"):tree=trees.get("UNI",{});path=ref[4:]
        else:tree=trees.get(member,{});path=ref
        if path in tree:files[ref]=tree[path]
        else:missing.append(ref)
    # A working file is only partial implementation without all acceptance
    # evidence. Absence can be a confirmed gap only for a specific obligation.
    if not required:state="NO_VERIFICADO"
    elif not head_sha:state="NO_VERIFICADO"
    elif member=="PLUS" and index in (2,7) and missing:state="PENDIENTE"
    elif files or (index==1 and policy):state="PARCIAL"
    else:state="NO_VERIFICADO"
    if member=="PLUS" and index in (2,5,7,8) and s19.get("status")=="CURRENT_CAMPAIGN_PENDING" and s19.get("current_base")==head_sha:
        state="EN_VALIDACION"
    # Explicitly report contract drift rather than granting closure from a
    # successful lookup. Full authority/license/compatibility review remains.
    if index==1 and policy and not policy.get("content_compatible"):
        gap="Reconciliar referencias locales con revisión coordinadora vigente; "+gap
    return {"repository":REPOS[member],"stem":f"STEM-{index:02d}","scope":scope,"state":state,
            "head":head_sha,"observed_blobs":files,"missing_paths":missing,"evidence":obs if index in (5,6,8) else None,
            "policy":policy if index==1 else None,
            "historical_prs":[f"https://github.com/{REPOS[member]}/pull/{n}" for n in PRS[member][index-1]],
            "next_action":gap,"closure_authorized":False}

def summarize_cells(cells):
    expected={(repo,f"STEM-{i:02d}") for repo in REPOS.values() for i in range(1,9)}
    keys={(x["repository"],x["stem"]) for x in cells}
    need(len(cells)==len(keys)==40 and keys==expected,"incomplete or duplicate 40-cell inventory")
    need(all(x["state"] in STATES for x in cells),"invalid transversal state")
    counts=Counter(x["state"] for x in cells)
    return {k:counts[k] for k in STATES}

def audit(get=get_json,adm=None,sci=None,uni=None,s19=None):
    adm=adm or {};sci=sci or {};uni=uni or {};s19=s19 or {}
    heads={};branches={};trees={};policies={};errors={};runs={}
    # Resolve provider defaults and the bilateral scientific pointer, rather
    # than silently choosing one side if the pointers disagree.
    defaults={}
    for member,repo in REPOS.items():
        try:
            meta=get(repo,"")
            need(meta["full_name"]==repo,"repository identity mismatch")
            defaults[member]=meta["default_branch"]
        except Exception as exc:errors[member]=type(exc).__name__
    try:
        l,p=(resolve_science(get,REPOS[m],defaults[m]) for m in ("LITE","PLUS"))
        need(l==p,"SCI canonical pointer mismatch")
        branches.update(LITE=l,PLUS=p)
    except Exception as exc:errors["SCI_POINTER"]=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
    for member in ("AP","PLAY","SIM"):
        if member in defaults:branches[member]=defaults[member]
    branches["UNI"]="curriculum/mm110"
    for member,branch in branches.items():
        repo=REPOS["AP" if member=="UNI" else member]
        try:
            h=head(get,repo,branch);trees[member]=tree_at(get,repo,h);heads[member]=h
            page=get(repo,"actions/runs?"+urlencode({"head_sha":h,"branch":branch,"per_page":100}))
            need(page["total_count"]==len(page["workflow_runs"]),"incomplete exact-head run page")
            runs[member]=[{k:r.get(k) for k in ("id","path","event","status","conclusion","run_attempt")} for r in page["workflow_runs"] if r.get("head_sha")==h and r.get("head_branch")==branch]
        except Exception as exc:errors[member]=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
    if "AP" in heads:
        try:
            canonical={dest:read_text(get,REPOS["AP"],heads["AP"],dest)[1] for dest in (MASTER,PACE,PAIR)}
            for member,h in heads.items():
                try:policies[member]=policy_check(get,"AP" if member=="UNI" else member,REPOS["AP" if member=="UNI" else member],h,heads["AP"],canonical)
                except Exception as exc:errors[member+"_POLICY"]=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
        except Exception as exc:errors["CANONICAL_POLICY"]=type(exc).__name__
    for member,h in list(heads.items()):
        repo=REPOS["AP" if member=="UNI" else member]
        try:need(head(get,repo,branches[member])==h,"HEAD changed during observation")
        except Exception as exc:
            errors[member+"_HEAD"]=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
            heads.pop(member);trees.pop(member,None);policies.pop(member,None);runs.pop(member,None)
    runner=observe_play(heads['PLAY'],get) if 'PLAY' in heads else {'status':'UNKNOWN'}
    cells=[]
    for member in REPOS:
        obs=observation(member,heads.get(member),adm,sci,uni,s19) if heads.get(member) else None
        for index in range(1,9):
            cell=derive_cell(member,index,(),trees,policies.get(member),obs,s19,heads.get(member))
            if member=="PLAY" and index==4:
                cell["evidence"]=runner
                if runner.get("status")=="PRIMARY_EXECUTION_VERIFIED" and runner.get("head")==heads.get("PLAY") and not cell["missing_paths"]:
                    cell["state"]="IMPLEMENTADO"
                    cell["closure_authorized"]=True
                    cell["next_action"]="Conservar verificación M0 y reevaluar ante cambios; otras suites independientes"
            cells.append(cell)
    return {"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","observed_at":datetime.now(timezone.utc).isoformat(),
            "heads":heads,"branches":branches,"current_runs_reported":runs,"policy_checks":policies,"errors":errors,
            "runner_evidence":runner,"cells":cells,"counts":summarize_cells(cells),"closure":"OPEN",
            "limits":"Live blobs, policy identity, provider run metadata and reused native captures; not proof of all local acceptance, license, checkout/log or publication obligations. Historical PR pointers do not confer closure."}

if __name__=="__main__":
    print(json.dumps(audit(adm=observed_payload("stem-adm-observation.json"),sci=observed_payload("stem-sci-observation.json"),
                           uni=observed_payload("stem-branch-observation.json"),s19=observed_payload("stem-s19-recovery.json")),ensure_ascii=False,indent=2))
