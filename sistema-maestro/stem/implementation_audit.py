"""STEM transversal implementation audit, read-only, not a certification ledger.
Reuse native captures; resolve exact repository trees and pinned policy content.
A cell is never closed by a filename, historical PR, or green workflow alone.
"""
import base64
from copy import deepcopy
import hashlib
import json
import re
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlencode
from adm_evidence import get_json,need,SHA,provider_error_reason
from runner_evidence import observe_play
from pilot import FROZEN_SOURCE, verify_source_lineage, observe_sim_pilot, observe_lite_history, observe_lite_current
from adm_evidence import get_bytes

REPOS={"LITE":"c2melendez/precision-lab-lite","PLUS":"c2melendez/precision-lab-plus",
       "AP":"c2melendez/Academia_Play","PLAY":"c2melendez/desafio-gramatical","SIM":"c2melendez/academia-paa-phuma"}
ROOT="sistema-maestro/stem/"
MASTER=ROOT+"PROMPT_MAESTRO_STEM.md"
PACE=ROOT+"pace.py"
PAIR=ROOT+"PHUMA_PAIR_MASTER.md"
PROMPT="PROMPT_EJECUTOR_REPOSITORIO.md"
SCI_PROMPT="qa/certification/CONTINUATION_PROMPT.md"
# §10 pins the UNI profile independently of the historical sibling prompts.
# Reviewed 2026-12-28 (STEM-01): current consumer entry. The predecessor
# 4d092753 is no longer reachable from branch history. Successive deltas only
# refresh the PROMPT_UNI/PROMPT_MAESTRO pins and restate the owner's
# 2026-12-16 durability decision; gates, enums, authority and PASS stay
# unchanged. Exact blob keeps every future edit in REVIEW_REQUIRED.
UNI_V6_ENTRY = "0e3f6fa65c290a9e2452acc4fc1642d6ee89f691"
# v2.2 profiles that the UNI v6.1 entry and Mensaje 0 link by URL. They live
# only on coordinator main, so they cannot be tree nodes of the consumer.
# Each entry is (linked revision, reviewed blob). A linked revision that is not
# an ancestor of main needs an integrated witness with the same blob.
UNI_V6_URL_PINS = {
    "sistema-maestro/stem/v2.2/PROMPT_UNI.md": (
        "3f0c0183a28bd8d76448b53004fa262cc0bd661f", "b011ba803906ba32d301e6c7b9d823b4778b96f7"),
    "sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md": (
        "8aff410afff5af46d06b8ad1d13fecd74741c6f0", "9d51faebfd4384e48a45d92dbbb5e9ada18c7552"),
}
# same blob into main. Witness is exact and scoped to this path.
UNI_V6_URL_WITNESSES = {}
UNI_V6_COORDINATOR = "372cce2ff1d16cc8c06756ad954c654c74bf1dcf"
UNI_V6_SAC = "3aca6670c7986604ca678615f426fb47b644c4ce"
UNI_V6_DEPS = {
    ROOT + "v2/PROMPT_MAESTRO.md": (UNI_V6_COORDINATOR, "de8dc8c90c4afc9d36c3df5ccc8db3a34de5c3ba"),
    ROOT + "v2/PROMPT_UNI.md": (UNI_V6_COORDINATOR, "6fcc91f8c096c63ed52ea19ba68c24f139d20a3f"),
    PACE: (UNI_V6_SAC, "b1f1ab0c195d565b355eccb407c5b22665915333"),
}
UNI_V6_LOCAL = {
    PROMPT: UNI_V6_ENTRY,
    # Reviewed 2026-12-28 (STEM-01): current v6.1 Mensaje 0. Predecessor
    # eae0d080 was the v6.0 text, so the set mixed generations. The delta adds
    # the owner decisions of 2026-12-14/16, the publication rule and UNI §9.2;
    # it keeps CONSTITUCION, RUNBOOK, GATES, schemas and APROBAR_DISEÑO.
    "sistema-maestro/PROMPT_MAESTRO.md": "dd9293a1ed7c81acb113382a3e1a9894f3007b9d",
    # Reviewed 2026-12-28 (STEM-01): v6.1 successor. Delta changes only the
    # v6.0/v6.1 label and restates the owner's durability decision in rule 7.
    "sistema-maestro/AGENTS.md": "2ff7906e6d48fecf1789fb89b88b64345cdd3421",
    "sistema-maestro/CONSTITUCION.md": "5f5f6352b97dc269071190424a623dcb92c7342c",
    # RUNBOOK is read from the curricular checkout, not from coordinator main.
    # Blob c576ec23 is main's copy; the consumer tree carries 48bdcc58 (low-impact
    # RUNBOOK review, STEM-01 2026-12-26). Pinning main's blob made the UNI
    # reviewer reject the real consumer tree forever.
    "sistema-maestro/RUNBOOK.md": "3d4bfc2d6949b8414c3efd7f54835f9c7892dcd0",
    "sistema-maestro/GATES.md": "f246e41afddc9461d0887150cdb4db2a74262519",
    "sistema-maestro/stem/DIRECTIVA.md": "2febdafec6d3988d66997a341399711656bad6e0",
    "sistema-maestro/stem/PROMPT_MAESTRO_STEM.md": "e98271654a5845601983885632c8dfa055d4b687",
}

# Transitive dependency graph for UNI v6.1. Each entry maps a source file to
# the files it directly references. The auditor reconstructs the full closure
# and verifies every reachable blob, not only the direct pins.
UNI_V6_TRANSITIVE_DEPS = {
    PROMPT: ("sistema-maestro/PROMPT_MAESTRO.md", "sistema-maestro/CONSTITUCION.md",
             "sistema-maestro/RUNBOOK.md", "sistema-maestro/GATES.md"),
    "sistema-maestro/PROMPT_MAESTRO.md": (
        "sistema-maestro/stem/v2/PROMPT_UNI.md",
        "sistema-maestro/stem/v2/PROMPT_MAESTRO.md",
        "sistema-maestro/stem/pace.py",
    ),
}
# Expected blob for every file reachable through UNI_V6_TRANSITIVE_DEPS.
# Derived from UNI_V6_LOCAL and UNI_V6_DEPS so there is one source of truth;
# only nodes in the transitive closure are included (e.g. AGENTS.md is not).
def _uni_transitive_closure_nodes():
    visited = set()
    stack = [PROMPT]
    while stack:
        src = stack.pop()
        if src in visited:
            continue
        visited.add(src)
        for dep in UNI_V6_TRANSITIVE_DEPS.get(src, ()):
            if dep not in visited:
                stack.append(dep)
    return visited

_ALL_UNI_EXPECTED_BLOBS = {**UNI_V6_LOCAL,
                           **{path: blob for path, (_, blob) in UNI_V6_DEPS.items()}}
UNI_V6_TRANSITIVE_BLOBS = {path: _ALL_UNI_EXPECTED_BLOBS[path]
                            for path in _uni_transitive_closure_nodes()}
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
 ("Piloto QA y oráculo de puntuación", ("qa/stem/arithmetic-pilot.json","tests/stem-rational-pilot.test.js","tests/stem-scoring-oracle.test.js"),"Verificar recibos por ID, negativos y puntuación separada; comprobar publicación vigente de GitHub Pages y autoridad local; conservar Render solo como evidencia histórica"),
 ("Originalidad banco y formas", ("scripts/phuma-pair-baseline.mjs","tests/phuma-pair-certification.test.js"),"Adjudicar señales semánticas y capacidad inédita"),
 ("Consolidación runner", ("scripts/qa-module.mjs","scripts/check-syntax.mjs","tests/qa-module.test.js","tests/check-syntax.test.js"),"Verificar recibos nativos de sintaxis, siete obligaciones y build completo del SHA exacto"),
 ("Índice por criterio", ("qa/certification/incremental-index.mjs","tests/incremental-certification.test.js"),"Ampliar recibos semánticos y revalidación por ID"),
 ("Continuidad banco y formas", ("scripts/phuma-pair-baseline.mjs","qa/certification/incremental-index.mjs"),"Reconciliar estado de banco, forma y publicación"),
 ("Huellas y contrato", ("scripts/phuma-pair-baseline.mjs","tests/phuma-pair-certification.test.js"),"Verificar revisión común, adjudicar colisiones y conservar independencia"),
 ("Productividad macro", ("scripts/phuma-pair-baseline.mjs","qa/certification/incremental-index.mjs"),"Definir meta del banco, forma viable y ritmo por criterio"),
]}
# STEM-09..15 additional scopes (extension series, 35 cells). Default is
# PARCIAL/NO_VERIFICADO; no additional cell is closed by a filename.
EXTENDED_SCOPE={
"LITE":[
 ("Reutilización entre etapas",("scripts/certification/continuity.py","scripts/certification/frontend-runner.sh","qa/certification/continuity.json"),"Verificar recibo equivalente consumido una vez y frescura por criterio"),
 ("Regresión por impacto",("scripts/certification/frontend-runner.sh","qa/certification/continuity.json"),"Seleccionar obligaciones afectadas sin perder cobertura amplia"),
 ("Lotes y decisión individual",("scripts/certification/continuity.py","scripts/certification/batch_v2.py"),"Agrupar preparación compatible y adjudicar por ID"),
 ("Paralelismo seguro",("scripts/certification/frontend-runner.sh","qa/certification/continuity.json"),"Aislar salidas, workers y recibos sin ocultar particiones"),
 ("Controles por alcance y linaje",("scripts/certification/continuity.py","qa/certification/continuity.json"),"Conservar controles por linaje y rechazar etiquetas sin alcance"),
 ("Integridad sustantiva",("qa/certification/SYSTEM_V2.md","qa/certification/EXECUTION_PROTOCOL.md"),"Verificar contrato, dominio y decisión en consumidor real"),
 ("Rendimiento y SAC",("scripts/certification/continuity.py","qa/certification/CURRENT_STATE.md"),"Medir ventanas comparables y aplicar SAC sin duplicar cierres"),
],
"PLUS":[
 ("Reutilización entre etapas",("scripts/certification/continuity.py","scripts/certification/frontend-runner.sh","qa/certification/continuity.json"),"Verificar recibo equivalente consumido una vez y frescura por criterio"),
 ("Regresión por impacto",("scripts/certification/frontend-runner.sh","qa/certification/continuity.json","scripts/certification/campaign_scope.py"),"Seleccionar obligaciones afectadas sin omitir mutantes"),
 ("Lotes y decisión individual",("scripts/certification/continuity.py","scripts/certification/campaign_scope.py"),"Agrupar S19 por partición y conservar identidad terminal"),
 ("Paralelismo seguro",("scripts/certification/frontend-runner.sh","qa/certification/continuity.json"),"Aislar salidas, workers y recibos sin ocultar particiones"),
 ("Controles por alcance y linaje",("scripts/certification/continuity.py","qa/certification/continuity.json","qa/certification/SYSTEM_V2.md"),"Conservar controles S25/S19 por linaje y autoridad"),
 ("Integridad sustantiva",("qa/certification/SYSTEM_V2.md","qa/certification/EXECUTION_PROTOCOL.md"),"Verificar contrato, dominio y decisión en consumidor real"),
 ("Rendimiento y SAC",("scripts/certification/continuity.py","qa/certification/CURRENT_STATE.md"),"Medir ventanas comparables y coste S19"),
],
"AP":[
 ("Reutilización entre etapas",("sistema-maestro/stem/uni_receipts.py","sistema-maestro/scripts/mm110_acceptance_receipts.py","sistema-maestro/tests/test_stem_uni_receipts.py","sistema-maestro/tests/test_mm110_acceptance_receipts.py"),"Consumir recibos equivalentes una vez y conservar validación contextual por actividad"),
 ("Regresión por impacto",("sistema-maestro/scripts/mm110_closure_inventory.py","sistema-maestro/tests/test_mm110_closure_inventory.py","sistema-maestro/docs/mm110/MM110_MANIFEST.json"),"Mantener selección por impacto ante fuentes, prerrequisitos y recursos comunes"),
 ("Lotes y decisión individual",("sistema-maestro/scripts/mm110_acceptance_receipts.py","sistema-maestro/tests/test_mm110_acceptance_receipts.py","sistema-maestro/docs/mm110/MM110_MANIFEST.json"),"Agrupar experiencias por módulo sin publicar módulos incompletos"),
 ("Paralelismo seguro",("sistema-maestro/scripts/mm110_f01_store.py","sistema-maestro/scripts/mm110_f01_session.py","sistema-maestro/tests/test_mm110_f01_store.py"),"Aislar sesión y progreso en recorridos simultáneos"),
 ("Controles por alcance y linaje",("sistema-maestro/scripts/branch_continuity.py","sistema-maestro/tests/test_stem_branch_continuity.py","sistema-maestro/tests/test_mm110_design_trace.py"),"Vincular pruebas a diseño exacto sin heredar aprobación por nombre"),
 ("Integridad sustantiva",("sistema-maestro/scripts/mm110_closure_inventory.py","sistema-maestro/tests/test_mm110_closure_inventory.py","sistema-maestro/scripts/validate_academia_play.py"),"Verificar integridad sustantiva y separar gates académicos, empíricos y despliegue"),
 ("Rendimiento y SAC",("sistema-maestro/stem/pace.py","sistema-maestro/stem/policy_sentinel.py","sistema-maestro/scripts/branch_continuity.py","sistema-maestro/tests/test_stem_pace.py","sistema-maestro/tests/test_stem_sac.py","sistema-maestro/tests/test_stem_branch_continuity.py"),"Medir productividad por unidad aceptada y aplicar SAC sin duplicar cierres"),
],
"PLAY":[
 ("Reutilización entre etapas",("scripts/qa_m0.py",".github/workflows/ci.yml","qa/certification/rdg/incremental-index.mjs"),"Consumir recibo equivalente una vez y separar pruebas, build y publicación"),
 ("Regresión por impacto",("scripts/qa_m0.py","qa/certification/rdg/incremental-index.mjs"),"Seleccionar regresión mínima con fallback amplio ante grafo incompleto"),
 ("Lotes y decisión individual",("qa/certification/rdg/incremental-index.mjs","scripts/phuma-pair-operations-index.mjs"),"Agrupar preparación y conservar decisión individual por ID"),
 ("Paralelismo seguro",("scripts/qa_m0.py","qa/certification/rdg/incremental-index.mjs"),"Aislar cohorts y salidas sin ocultar fallos"),
 ("Controles por alcance y linaje",("scripts/phuma-pair-operations-index.mjs","qa/certification/rdg/continuity-v80.json"),"Conservar controles por alcance y linaje de rama"),
 ("Integridad sustantiva",("qa/certification/rdg/validate.mjs","qa/certification/rdg/continuity-v80.json"),"Verificar perfil, fuente y dependencias sustantivas"),
 ("Rendimiento y SAC",("qa/certification/rdg/incremental-index.mjs",),"Medir cobertura macro y aplicar SAC"),
],
"SIM":[
 ("Reutilización entre etapas",("scripts/qa-module.mjs",".github/workflows/deploy.yml","qa/certification/incremental-index.mjs"),"Consumir recibo equivalente una vez y separar pruebas, build y publicación"),
 ("Regresión por impacto",("scripts/qa-module.mjs","qa/certification/incremental-index.mjs"),"Seleccionar regresión mínima con fallback amplio ante grafo incompleto"),
 ("Lotes y decisión individual",("scripts/phuma-pair-baseline.mjs","qa/certification/incremental-index.mjs"),"Agrupar preparación y conservar decisión individual por ID"),
 ("Paralelismo seguro",("scripts/qa-module.mjs","qa/certification/incremental-index.mjs"),"Aislar cohorts y salidas sin ocultar fallos"),
 ("Controles por alcance y linaje",("scripts/phuma-pair-baseline.mjs","qa/certification/incremental-index.mjs"),"Conservar controles por alcance y linaje de rama"),
 ("Integridad sustantiva",("scripts/phuma-pair-baseline.mjs","tests/phuma-pair-certification.test.js"),"Verificar perfil, fuente y dependencias sustantivas"),
 ("Rendimiento y SAC",("scripts/phuma-pair-baseline.mjs","qa/certification/incremental-index.mjs"),"Medir cobertura macro y aplicar SAC"),
],
}
# Historical trace pointers, independently corroborated by the live tree and
# fresh observations. Never infer presence or PASS from these references.
PRS={"LITE":[[68],[64],[65],[65],[66],[66],[64],[67]],
     "PLUS":[[51],[46,49],[47,49],[47],[48,49],[48,49],[46,49],[49,50]],
     "AP":[[24,33,34],[24],[25,31],[],[26,35,43,45,47],[29,42,46],[27,28,32],[30,31,34,41,42,44]],
     "PLAY":[[126,129,131],[114],[122,128],[123],[116,132],[116,128],[115,126],[132]],
     "SIM":[[2,7,10],[5],[5,6,8],[],[4],[4],[2,8],[4,10]]}

def decode_pinned_text(item):
    need(item.get("encoding")=="base64","unsupported pinned text")
    raw=base64.b64decode("".join(item["content"].split()),validate=True)
    blob=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
    need(blob==item.get("sha"),"pinned text blob mismatch")
    return raw.decode("utf-8"),blob


class AuditReads:
    """Deduplicate only immutable, validated reads within one audit.

    Branch refs, run status, artifacts and metadata always reach the provider.
    No disk cache, no cross-run receipt, no product REUSE or gate suppression.
    """
    def __init__(self,get):
        self.get=get
        self.cache={}
        self.logical_requests=0
        self.provider_requests=0
        self.hits=Counter()

    def __call__(self,repo,path):
        self.logical_requests+=1
        kind=("pinned_contents" if re.fullmatch(r"contents/[^?#]+\?ref=[0-9a-f]{40}",path)
              else "pinned_compare" if re.fullmatch(r"compare/[0-9a-f]{40}\.\.\.[0-9a-f]{40}",path)
              else None)
        key=(repo,path)
        if kind and key in self.cache:
            self.hits[kind]+=1
            return deepcopy(self.cache[key])
        self.provider_requests+=1
        result=self.get(repo,path)
        if kind:
            # Bad payloads and exceptions must not poison the next read.
            try:
                if kind=="pinned_contents":
                    decode_pinned_text(result)
                else:
                    need(SHA.fullmatch(result["merge_base_commit"]["sha"]),"invalid merge base")
            except (ValueError,TypeError,KeyError,AttributeError):
                return result
            self.cache[key]=deepcopy(result)
        return result

    def metrics(self):
        return {"logical_requests":self.logical_requests,"provider_requests":self.provider_requests,
                "avoided_provider_requests":sum(self.hits.values()),"hits_by_kind":dict(self.hits),
                "scope":"ONE_AUDIT_IMMUTABLE_VALIDATED_READS_ONLY",
                "certification_transfer":False,"reuse_authorized":False,
                "causal_saved_seconds":None}


def read_text(get,repo,sha,path):
    return decode_pinned_text(get(repo,"contents/"+path+"?"+urlencode({"ref":sha})))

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
    uni_headers = ("# Academia Play — entrada UNI v6.1\n",
                   "# Academia Play — entrada operativa UNI v6.1\n")
    if member == "UNI" and text.startswith(uni_headers):
        urls = {}
        for dest in UNI_V6_URL_PINS:
            refs = set(re.findall(r"https://github\.com/c2melendez/Academia_Play/blob/([0-9a-f]{40})/"
                                  + re.escape(dest) + r"(?![A-Za-z0-9_.-])", text))
            urls[dest] = next(iter(refs)) if len(refs) == 1 else None
        return {"entry": path, "entry_blob": blob, "profile": "UNI_V6", "links": {},
                "uni_url_pins": urls,
                "content_compatible": (blob == UNI_V6_ENTRY and
                                        all(isinstance(v, str) and SHA.fullmatch(v)
                                            for v in urls.values()))}
    local_macro="Enmienda STEM-08 v1.2" in text
    result={"entry":path,"entry_blob":blob,"local_macro_v12":local_macro,"links":{}}
    wanted=[MASTER,PACE]+([PAIR] if member in ("PLAY","SIM") else [])
    for dest in wanted:
        if member in ("AP","UNI"):
            # AP and UNI resolve relative files on their own exact branches.
            ref=sha
            if not ((dest in text) or (dest==PACE and "pace.py" in text)):
                result["links"][dest]={"status":"MISSING_LOCAL_REFERENCE","revision":ref}
                continue
        else:
            refs=set(re.findall(r"https://github\.com/c2melendez/Academia_Play/blob/([0-9a-f]{40})/"+re.escape(dest)+r"(?![A-Za-z0-9_.-])",text))
            if len(refs)!=1:
                result["links"][dest]={"status":"MISSING_OR_AMBIGUOUS_PIN","refs":sorted(refs)}
                continue
            ref=next(iter(refs))
        try:
            _,linked_blob=read_text(get,REPOS["AP"],ref,dest)
            if not isinstance(canonical.get(dest),str) or not SHA.fullmatch(canonical[dest]):
                result["links"][dest]={"revision":ref,"blob":linked_blob,"status":"UNVERIFIED_CANONICAL_DEPENDENCY",
                                       "same_content_as_main":None,"revision_ancestor_of_main":None}
                continue
            same=linked_blob==canonical[dest]
            if ref==master_sha:integrated=True
            else:
                comparison=get(REPOS["AP"],"compare/"+ref+"..."+master_sha)
                integrated=comparison["merge_base_commit"]["sha"]==ref
            # Curricular relative files can legitimately diverge in ancestry;
            # content compatibility remains explicit, not a branch merge claim.
            # Mirror the coordinator's ADM Pages predecessor only for an
            # integrated pin. This link cannot approve the full contract.
            scoped=dest==MASTER and (
                adm_v19_unaffected_master(member,canonical,linked_blob) or
                (integrated and member in ("PLAY","SIM") and
                 canonical[MASTER]==ADM_V22_MASTER and linked_blob==ADM_PAGES_MASTER))
            result["links"][dest]={"revision":ref,"blob":linked_blob,"same_content_as_main":same,
                                   "revision_ancestor_of_main":integrated,
                                   "status":"COMPATIBLE_CONTENT" if same else
                                       "SCOPED_COMPATIBLE_PREDECESSOR" if scoped else "STALE_OR_DIFFERENT_CONTENT"}
        except Exception as exc:
            result["links"][dest]={"revision":ref,"status":"UNVERIFIED","reason":provider_error_reason(exc)}
    result["content_compatible"]=local_macro and all(v["status"] in ("COMPATIBLE_CONTENT","SCOPED_COMPATIBLE_PREDECESSOR") for v in result["links"].values())
    return result


# Reviewed STEM-01 interface revisions. Exact blobs, not keywords, prevent
# silent acceptance of a changed policy. These are compatibility receipts,
# not licenses, local gate approvals or a second certification ledger.
DIRECTIVE=ROOT+"DIRECTIVA.md"
PAIR_SOURCES=ROOT+"phuma-pair-sources.json"
OVERLAP=ROOT+"STEM-03.md"
ADM_ADAPTER=ROOT+"adm_evidence.py"
REVIEWED_CANONICAL={
    MASTER:"68b6c181168a49d398a3cf6589bddc011025ec83",
    PACE:"abf3d1284f5c9cde6c86c3b264d0291cce6cb8fa",
    PAIR:"fcd7e6c5db7bb5ae73042fed7065e58eaa697c72",
    DIRECTIVE:"2febdafec6d3988d66997a341399711656bad6e0",
    PAIR_SOURCES:"b240a4174df23a991b254b31ef9781cc32fa582b",
    OVERLAP:"9803d68cece1ef5591d285083d493641bd1f40b2",
}
REVIEWED_ENTRIES={
    "LITE":"28b91f96a7c177950f4cfec89d727b9d9055de1b",
    "PLUS":"c34e2c19294dc4600039c75778804384223a34ab",
    "AP":"c5cb7af746717efcd1494a42ef1374c08667b6af",
    "UNI":"f92b8b0528e0b3b6e17ebbe626e825d59943653d",
    "PLAY":"1112001b986c164f0496eb2a8c4a2222d3346664",
    "SIM":"0956e560d6201bbef2f7a8a30b377584acb0a2c2",
}
# Reviewed ADM v1.5 and integrated pace #71: coordinator main 65447952.
# Consumer blobs refer to candidates LITE #100, PLUS #67, PLAY #282, SIM #107.
# A candidate receipt is not integration: audit still reads the operative HEAD,
# verifies exact blobs, mandatory integrated pins, authority and license scope.
# UNI remains subject to its own exact branch and compatibility checks.
# Scope is explicit; the coordinator still checks the complete contract.
CONTRACT_PATHS={
    "LITE":(MASTER,PACE,DIRECTIVE,OVERLAP),
    "PLUS":(MASTER,PACE,DIRECTIVE,OVERLAP),
    "AP":tuple(REVIEWED_CANONICAL),
    "UNI":(MASTER,PACE,DIRECTIVE),
    "PLAY":(MASTER,PACE,PAIR,DIRECTIVE,PAIR_SOURCES),
    "SIM":(MASTER,PACE,PAIR,DIRECTIVE,PAIR_SOURCES),
}
REVIEWED_PIN_BASES={
    "LITE":{MASTER:"65447952ca4ab74fad75a24c9788fea19c29443e",PACE:"65447952ca4ab74fad75a24c9788fea19c29443e"},
    "PLUS":{MASTER:"65447952ca4ab74fad75a24c9788fea19c29443e",PACE:"65447952ca4ab74fad75a24c9788fea19c29443e"},
    "PLAY":{MASTER:"65447952ca4ab74fad75a24c9788fea19c29443e",PACE:"65447952ca4ab74fad75a24c9788fea19c29443e",PAIR:"65447952ca4ab74fad75a24c9788fea19c29443e"},
    "SIM":{MASTER:"65447952ca4ab74fad75a24c9788fea19c29443e",PACE:"65447952ca4ab74fad75a24c9788fea19c29443e",PAIR:"65447952ca4ab74fad75a24c9788fea19c29443e"},
}
# Scoped successor review: exact integrated MASTER, unchanged native authority
# and exact candidate consumer entry. No acceptance of future prose or
# extension of ADM/UNI rules to SCI. Candidate receipts are not integration.
SCI_SUCCESSOR_MASTER="4d8bb5ec942f6408257c8894f026d5bca0e9d3ce"
SCI_SUCCESSOR_REF="5e45f1bad7779c492eebe5354d1c9b594e60ae79"
SCI_SUCCESSOR_REVIEWS={
    "LITE":{"entry":"a1e0a7df4226459416a061a3a1fe6189275caac0",
            "authority":{"qa/certification/SYSTEM_V2.md":"90a6a240f35417e0a241e30600c3ebeee4b8382f",
                         "qa/certification/EXECUTION_PROTOCOL.md":"2158b8191e30141e8a18c6cad710938aced44e72"}},
    "PLUS":{"entry":"460f851502b23ec5863579d75d5eeb743d322719",
            "authority":{"qa/certification/SYSTEM_V2.md":"90a6a240f35417e0a241e30600c3ebeee4b8382f",
                         "qa/certification/EXECUTION_PROTOCOL.md":"2eda7a502a9b9a6b5ae735b4a4061e5c49f9671c"}},
}

# Exact ADM/UNI successor receipts. No changes to native gates or product PASS.
ADM_UNI_SUCCESSOR_REF="7b02e8afcde76d96065a36299b2739af9bac194d"
ADM_SUCCESSOR_PAIR="cbff28b4d9f61a68e6383ae7f8ebc490ea72ee4c"
UNI_AUTHORITY={"sistema-maestro/CONSTITUCION.md":"5f5f6352b97dc269071190424a623dcb92c7342c",
               "sistema-maestro/RUNBOOK.md":"c576ec23824d22d7450e94200ee3c6041045ae64",
               "sistema-maestro/GATES.md":"f246e41afddc9461d0887150cdb4db2a74262519"}
ADM_UNI_SUCCESSOR_REVIEWS={
    "PLAY":{"entry":"7ff6d56d3423caadd455e449ab3cc7b7cbd2aad0",
            "authority":{"docs/Sistema_modulos_Academia_PHUMA_Play_v7_6.md":"722197c1df8fbb55dfc20fff6d0d073d057fb888",
                         "qa/certification/rdg/README.md":"e476bb1cb5815f510796e7e6a43f816a47c5bb16"}},
    "SIM":{"entry":"6d8e429b7fdfb48b477e6656fec7047158fef889",
           "authority":{"scripts/qa-module.mjs":"76daeef5f831e0277ab8da598374db9a1655a458",
                        "qa/certification/contracts/ADM-SIM-EXAM-001_v1.0.json":"b26b3e523c7f1bae63496100a7c8799870192a21"}},
    "UNI":{"entry":"cd49bd4978ed156ad80f39b3f8ee4445d0061930","authority":UNI_AUTHORITY},
    "AP":{"entry":"c5cb7af746717efcd1494a42ef1374c08667b6af","authority":UNI_AUTHORITY},
}

# ADM v1.8 #109 is integrated and push-tested. Only AP/PLAY/SIM consume
# PAIR; UNI and SCI retain independent scope. Consumer blobs are candidates
# until the live operative tree and the mandatory references are verified.
ADM_V18_REF="2f718fac600eb3c4a5bcf79af7fcaf941c68bfd9"
ADM_V18_PAIR="64c71247c1128cc282561ad7ee38a73949507d18"
ADM_V18_ENTRIES={
    "PLAY":"41c8b52d8fe82239e544a9d8184b2a0a02e89937",
    "SIM":"7f3fa4c9507d389a9d5362083c7e6b8927899705",
}

# PR #118 integrated and push-tested. Exact append-only MASTER delta
# applies to ADM exclusively. Never infer compatibility for future blobs.
ADM_V19_REF="f674e720790eb224287c3ce5cb447f548f683161"
ADM_V19_MASTER="e98271654a5845601983885632c8dfa055d4b687"
ADM_V19_PAIR="a4b95330a3701d3d0397f2f2657612bd80fce08a"
ADM_V19_ENTRIES={
    "PLAY":"e246731664f7ec6c369cc8ab272db3eab79d0bbe",
    "SIM":"099eabec74863b7a0110fef7a5dc8e5e1ef2e0ac",
}
ADM_V19_PLAY_RDG="50e3af9a3da8f87f3795ac3db7a950aa0840a8c1"

ADM_PAGES_MASTER="53dc626dad55facd0b2447f6302a3e44139d168f"
ADM_V22_MASTER="6023acff082de404bb2eedd234bea9c3b0c3f95a"

def adm_v19_unaffected_master(member,canonical,linked_blob):
    return (member in ("LITE","PLUS","UNI") and
            canonical.get(MASTER)==ADM_V19_MASTER and linked_blob==SCI_SUCCESSOR_MASTER)

# PR #113, integrated and push-tested: a scoped diagnostic successor.
# Historical evidence retains its original tool revision; this receipt only
# recognizes the exact reviewed code, never a product PASS or REUSE.
PACE_SUCCESSOR_REF="fb2394218348b127d01141a2c2a7230cea6218fb"
PACE_SUCCESSOR_BLOB="8b478becb00e559c14966b3f3873b2869bae1b52"

def pace_refreshed_entry(member,text,expected_blob,policy):
    """Accept only an exact pace-pin replacement, not changed authority."""
    old_ref=REVIEWED_PIN_BASES.get(member,{}).get(PACE)
    row=policy.get("links",{}).get(PACE,{})
    if not (old_ref and row.get("revision")==PACE_SUCCESSOR_REF
            and row.get("blob")==PACE_SUCCESSOR_BLOB
            and row.get("same_content_as_main") is True
            and row.get("revision_ancestor_of_main") is True):
        return False
    prefix="https://github.com/c2melendez/Academia_Play/blob/"
    restored,n=re.subn(re.escape(prefix+PACE_SUCCESSOR_REF+"/"+PACE)+r"(?![A-Za-z0-9_.-])",
                       prefix+old_ref+"/"+PACE,text)
    if n!=1:
        return False
    raw=restored.encode("utf-8")
    return hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()==expected_blob

def reviewed_entry(member,text,blob,policy,canonical):
    if blob==REVIEWED_ENTRIES[member]:
        return "EXACT_REVIEWED_ENTRY"
    bases=REVIEWED_PIN_BASES.get(member,{})
    if not bases or set(policy.get("links",{}))!=set(bases):
        return None
    restored=text
    prefix="https://github.com/c2melendez/Academia_Play/blob/"
    for dest,old_ref in bases.items():
        row=policy["links"][dest]
        ref=row.get("revision")
        if not (isinstance(ref,str) and SHA.fullmatch(ref)
                and row.get("revision_ancestor_of_main") is True
                and row.get("same_content_as_main") is True
                and row.get("blob")==canonical.get(dest)==REVIEWED_CANONICAL[dest]):
            return None
        current=prefix+ref+"/"+dest
        restored,n=re.subn(re.escape(current)+r"(?![A-Za-z0-9_.-])",prefix+old_ref+"/"+dest,restored)
        if not n:return None
    # Reproduce the entire previously reviewed Git blob; arbitrary prose,
    # supplemental pins and gate changes cannot pass this normalization.
    raw=restored.encode("utf-8")
    digest=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
    return "VERIFIED_PIN_REFRESH" if digest==REVIEWED_ENTRIES[member] else None

LOCAL_AUTHORITY={
    "LITE":("qa/certification/SYSTEM_V2.md","qa/certification/EXECUTION_PROTOCOL.md","qa/certification/continuity.json"),
    "PLUS":("qa/certification/SYSTEM_V2.md","qa/certification/EXECUTION_PROTOCOL.md","qa/certification/continuity.json"),
    "AP":("sistema-maestro/CONSTITUCION.md","sistema-maestro/RUNBOOK.md","sistema-maestro/GATES.md","continuity.json"),
    "UNI":("sistema-maestro/CONSTITUCION.md","sistema-maestro/RUNBOOK.md","sistema-maestro/GATES.md","continuity.json"),
    "PLAY":("docs/Sistema_modulos_Academia_PHUMA_Play_v7_6.md","qa/certification/rdg/README.md","qa/certification/rdg/continuity-v80.json"),
    "SIM":("qa/certification/verified-checks.json","scripts/qa-module.mjs"),
}
ROLES={
    "LITE":{"line":"SCI","authority":"local native scientific certification","exceptions":"native capabilities, domains, cumulative gates; no bilateral PASS transfer"},
    "PLUS":{"line":"SCI","authority":"local native scientific certification","exceptions":"S19/S25/SG28 and security floors remain mandatory; no bilateral PASS transfer"},
    "AP":{"line":"UNI/coordinator","authority":"coordinate contracts and evidence; no authority to certify sibling products","exceptions":"local constitution/runbook/gates, human/empirical approval and separate curricular branch"},
    "UNI":{"line":"UNI","authority":"local approved course design and curriculum gates","exceptions":"MM-110 local first; deployment, remote database, teacher and empirical acceptance remain separate"},
    "PLAY":{"line":"ADM","authority":"formative P0/P1/P2, RDG, individual A-H/C09","exceptions":"450 per subtopic; 40500 macro; no exam item import, no English, no certification transfer"},
    "SIM":{"line":"ADM","authority":"independent original nonofficial exam and bank; A-H per ID","exceptions":"120/170 form, separate bank goal, no answer-key sharing, no automatic Play acceptance"},
}
EXTRA_LINKS={
    "LITE":{DIRECTIVE:"5f82722ad505980d753666d415c30b50669dbd1f",OVERLAP:REVIEWED_CANONICAL[OVERLAP]},
    "PLUS":{DIRECTIVE:"5f82722ad505980d753666d415c30b50669dbd1f",OVERLAP:REVIEWED_CANONICAL[OVERLAP]},
    "AP":{},"UNI":{},
    "PLAY":{DIRECTIVE:"5f82722ad505980d753666d415c30b50669dbd1f"},
    "SIM":{PAIR_SOURCES:REVIEWED_CANONICAL[PAIR_SOURCES],ADM_ADAPTER:"b4472616415ef48912a48de890b3175d1f910bf8"},
}
# The earlier DIRECTIVA differs only by the later activation section.
# SIM's frozen rubric is the unchanged v8.0 text preceding the later STEM
# amendments. These historical references do not replace current MASTER.
PLAY_RUBRIC_REF="7651dcde565efb22a8260d6638f71f8c38ae9830"
PLAY_RUBRIC_BLOB="252e9a36be8e203cc921c3a58971ee68fac5e2db"


# The PLAY frozen reference was on a PR branch. Its identical directive
# blob is reachable through the integrated SCI reference. Accept only this
# exact reviewed exception, with both content and ancestry verified.
HISTORICAL_WITNESSES={
    ("PLAY",DIRECTIVE,"c87be80eba0b89a00a9f702475e40f9c0cd3492f"):
        "684ad066b1288f117d11742fc958ad4ef7b715cd",
}
def verify_supplementary_pin(get,member,dest,ref,expected,main_sha):
    _,actual=read_text(get,REPOS["AP"],ref,dest)
    need(actual==expected,"supplementary reference changed; review")
    witness=ref
    if ref!=main_sha:
        c=get(REPOS["AP"],"compare/"+ref+"..."+main_sha)
        if c["merge_base_commit"]["sha"]!=ref:
            witness=HISTORICAL_WITNESSES.get((member,dest,ref))
            need(witness is not None,"supplementary reference not integrated")
            _,integrated=read_text(get,REPOS["AP"],witness,dest)
            need(integrated==actual,"supplementary integrated witness mismatch")
            c=get(REPOS["AP"],"compare/"+witness+"..."+main_sha)
            need(c["merge_base_commit"]["sha"]==witness,"supplementary witness not integrated")
    return {"blob":actual,"revision":ref,"integrated_witness":witness,"scope":"HISTORICAL_COMPATIBLE_SUPPLEMENT"}

def license_scope(tree,meta):
    paths=sorted(p for p in tree if re.search(r"(^|/)(licen[cs]e|copying|notice|copyright)([._-]|$)",p,re.I))
    root=[p for p in paths if "/" not in p]
    declared=meta.get("license")
    # No declaration is not an open-source license. Even if one appears,
    # review asset-specific rights before changing this conservative rule.
    return {"provider_license":None if declared is None else declared.get("spdx_id"),
            "license_paths":paths,"root_license_paths":root,
            "scope":"NO_NEW_REDISTRIBUTION_WITHOUT_ASSET_RIGHTS_REVIEW",
            "redistribution_authorized":False,
            "status":"UNDECLARED_RESTRICTED" if declared is None and not root else "REVIEW_DECLARATION"}

def reconstruct_uni_transitive_deps(tree):
    """Reconstruct the transitive dependency closure for UNI v6.1.

    Returns a dict with graph, closure, missing, mismatched, and complete.
    """
    graph = {}
    visited = set()
    missing = set()
    mismatched = set()
    stack = [PROMPT]
    while stack:
        src = stack.pop()
        if src in visited:
            continue
        visited.add(src)
        deps = UNI_V6_TRANSITIVE_DEPS.get(src, ())
        graph[src] = list(deps)
        for dep in deps:
            expected = UNI_V6_TRANSITIVE_BLOBS.get(dep)
            if dep not in tree:
                missing.add(dep)
            elif expected is not None and tree.get(dep) != expected:
                mismatched.add(dep)
            if dep not in visited:
                stack.append(dep)
    return {"graph": graph, "closure": sorted(visited),
            "missing": sorted(missing), "mismatched": sorted(mismatched),
            "complete": not missing and not mismatched}


def verify_uni_url_pins(get, main_sha, policy):
    """Verify the v2.2 profile links of the UNI entry, with integrated witness.

    A link revision that is not an ancestor of main is rejected unless a
    reviewed integrated witness carries the same blob. No integrity claim is
    made about later coordinator revisions of the profile.
    """
    pins = policy.get("uni_url_pins") or {}
    need(set(pins) == set(UNI_V6_URL_PINS), "UNI v2.2 profile link inventory incomplete")
    rows = {}
    for path, (revision, expected) in UNI_V6_URL_PINS.items():
        need(pins.get(path) == revision, "UNI v2.2 profile link changed: " + path)
        _, blob = read_text(get, REPOS["AP"], revision, path)
        need(blob == expected, "UNI v2.2 profile content differs: " + path)
        witness = revision
        comparison = get(REPOS["AP"], "compare/" + revision + "..." + main_sha)
        if comparison["merge_base_commit"]["sha"] != revision:
            witness = UNI_V6_URL_WITNESSES.get(path)
            need(witness is not None, "UNI v2.2 profile link not integrated: " + path)
            _, witnessed = read_text(get, REPOS["AP"], witness, path)
            need(witnessed == expected, "UNI v2.2 integrated witness mismatch: " + path)
            again = get(REPOS["AP"], "compare/" + witness + "..." + main_sha)
            need(again["merge_base_commit"]["sha"] == witness,
                 "UNI v2.2 witness not integrated: " + path)
        rows[path] = {"revision": revision, "blob": expected,
                      "integrated_witness": witness,
                      "scope": "LINK_IDENTITY_AND_INTEGRATION_ONLY"}
    return rows


def review_uni_v6(get, main_sha, tree, canonical, policy, result):
    repo = REPOS["AP"]
    need(policy.get("entry_blob") == UNI_V6_ENTRY, "UNI v6 entry differs from the reviewed entry")
    need(all(tree.get(path) == blob for path, blob in UNI_V6_LOCAL.items()),
         "UNI v6 local authority differs from the reviewed tree")
    need("continuity.json" in tree, "missing UNI continuity")
    need(result["license"]["status"] == "UNDECLARED_RESTRICTED", "license declaration requires scope review")
    links = {}
    for path, (revision, expected) in UNI_V6_DEPS.items():
        need(canonical.get(path) == tree.get(path) == expected, "UNI v6 dependency differs: " + path)
        _, pinned = read_text(get, repo, revision, path)
        need(pinned == expected, "UNI v6 pin content differs: " + path)
        if revision != main_sha:
            comparison = get(repo, "compare/" + revision + "..." + main_sha)
            need(comparison["merge_base_commit"]["sha"] == revision, "UNI v6 pin not integrated: " + path)
        links[path] = {"revision": revision, "blob": expected}
    # Reconstruct transitive dependency closure and verify every reachable blob.
    transitive = reconstruct_uni_transitive_deps(tree)
    need(transitive["complete"], "UNI v6 transitive dependency incomplete: missing=" +
         str(transitive["missing"]) + " mismatched=" + str(transitive["mismatched"]))
    url_links = verify_uni_url_pins(get, main_sha, policy)
    result["uni_v2_2_links"] = url_links
    result.update(status="INTEROPERABILITY_VERIFIED", review_profile="UNI_V6_EXACT_SCOPE",
                  reviewed_entry_blob=UNI_V6_ENTRY, local_authority_blobs=dict(UNI_V6_LOCAL),
                  supplementary_links=links,
                  transitive_dependencies=transitive)
    return result


def contract_review(get,member,sha,main_sha,tree,canonical,policy,meta):
    result={"status":"REVIEW_REQUIRED","role":ROLES[member],"license":license_scope(tree,meta),
            "reviewed_entry_blob":REVIEWED_ENTRIES[member],"canonical_revision":main_sha,
            "authority":"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS"}
    try:
        if member == "UNI" and policy.get("profile") == "UNI_V6":
            return review_uni_v6(get, main_sha, tree, canonical, policy, result)
        scoped=CONTRACT_PATHS[member]
        master_v19=canonical.get(MASTER)==ADM_V19_MASTER
        master_reviewed=canonical.get(MASTER)==SCI_SUCCESSOR_MASTER or master_v19
        sci=SCI_SUCCESSOR_REVIEWS.get(member) if master_reviewed else None
        adm_uni=ADM_UNI_SUCCESSOR_REVIEWS.get(member) if master_reviewed else None
        successor=sci or adm_uni
        adm_v19=bool(master_v19 and adm_uni and PAIR in scoped and canonical.get(PAIR)==ADM_V19_PAIR)
        if adm_v19 and member in ADM_V19_ENTRIES:
            authority=dict(adm_uni["authority"])
            if member=="PLAY":
                authority["qa/certification/rdg/README.md"]=ADM_V19_PLAY_RDG
            successor=dict(adm_uni,entry=ADM_V19_ENTRIES[member],authority=authority)
        adm_v18=bool(adm_uni and PAIR in scoped and canonical.get(PAIR)==ADM_V18_PAIR)
        if adm_v18 and member in ADM_V18_ENTRIES:
            successor=dict(adm_uni,entry=ADM_V18_ENTRIES[member])
        reviewed=dict(REVIEWED_CANONICAL)
        if successor:
            reviewed[MASTER]=ADM_V19_MASTER if master_v19 else SCI_SUCCESSOR_MASTER
            if adm_uni and PAIR in scoped:
                reviewed[PAIR]=ADM_V19_PAIR if adm_v19 else ADM_V18_PAIR if adm_v18 else ADM_SUCCESSOR_PAIR
            result["reviewed_entry_blob"]=successor["entry"]
            result["review_profile"]="ADM_V19_EXACT_SUCCESSOR" if adm_v19 else "ADM_V18_EXACT_SUCCESSOR" if adm_v18 else ("SCI_PREVENTION_EXACT_SUCCESSOR" if sci else "ADM_UNI_EXACT_SUCCESSOR")
            if master_v19 and member in ("LITE","PLUS","UNI"):
                result["master_scope"]={"authority":"EXACT_ADM_ONLY_APPEND_NO_PRODUCT_PASS",
                                        "predecessor_blob":SCI_SUCCESSOR_MASTER,
                                        "current_blob":ADM_V19_MASTER,
                                        "integrated_revision":ADM_V19_REF}
            result["reviewed_authority_blobs"]=successor["authority"]
        pace_successor=bool(successor and canonical.get(PACE)==PACE_SUCCESSOR_BLOB)
        if pace_successor:
            reviewed[PACE]=PACE_SUCCESSOR_BLOB
            result["pace_successor"]={"predecessor_blob":REVIEWED_CANONICAL[PACE],
                "reviewed_blob":PACE_SUCCESSOR_BLOB,"integrated_revision":PACE_SUCCESSOR_REF,
                "review_scope":"DIAGNOSTIC_ONLY_NO_PRODUCT_PASS_NO_REUSE"}
        result["reviewed_dependency_blobs"]={k:reviewed[k] for k in scoped}
        # Dependency identity is narrower than full interoperability. Preserve
        # each verified unchanged blob even when a different contract changes.
        # Missing evidence is UNKNOWN, never unchanged or proof of REUSE.
        checks={}
        for k in scoped:
            actual=canonical.get(k)
            valid=isinstance(actual,str) and bool(SHA.fullmatch(actual))
            status=("UNVERIFIED" if not valid else "UNCHANGED_REVIEWED_BLOB"
                    if actual==reviewed[k] else "CHANGED_REVIEW_REQUIRED")
            checks[k]={"reviewed_blob":reviewed[k],
                       "observed_blob":actual if valid else None,"status":status}
        result["dependency_checks"]=checks
        result["dependency_authority"]="IDENTITY_ONLY_NO_PASS_NO_REUSE"
        changed=[k for k in scoped if checks[k]["status"]=="CHANGED_REVIEW_REQUIRED"]
        unknown=[k for k in scoped if checks[k]["status"]=="UNVERIFIED"]
        result["changed_dependencies"]=changed
        result["unverified_dependencies"]=unknown
        result["unchanged_dependencies"]=[k for k in scoped if checks[k]["status"]=="UNCHANGED_REVIEWED_BLOB"]
        need(not unknown,"canonical dependency unavailable; review compatibility")
        need(not changed,"canonical contract changed; review compatibility")
        need(policy.get("content_compatible") is True,"mandatory policy pin incompatible")
        if successor:
            prefix="SCI" if sci else "ADM/UNI"
            # A reviewed successor may change exactly the diagnostic pin;
            # compare the complete restored entry after reading its real blob.
            need(policy.get("entry_blob")==successor["entry"] or
                 (pace_successor and not adm_v18 and not adm_v19 and member in REVIEWED_PIN_BASES),
                 prefix+" successor consumer entry not integrated or changed")
            need(all(tree.get(p)==b for p,b in successor["authority"].items()),
                 prefix+" successor native authority changed; review compatibility")
        else:
            need(policy.get("entry_blob")==REVIEWED_ENTRIES[member] or
                 (member in REVIEWED_PIN_BASES and set(policy.get("links",{}))==set(REVIEWED_PIN_BASES[member])),
                 "local entry changed; review compatibility")
        need(result["license"]["status"]=="UNDECLARED_RESTRICTED","license declaration requires scope review")
        repo=REPOS["AP" if member=="UNI" else member]
        text,blob=read_text(get,repo,sha,policy["entry"])
        need(blob==policy["entry_blob"]==tree.get(policy["entry"]),"local policy identity drift")
        mode=(("EXACT_SCI_SUCCESSOR_ENTRY" if sci else "EXACT_ADM_UNI_SUCCESSOR_ENTRY") if blob==successor["entry"] else None) if successor else reviewed_entry(member,text,blob,policy,canonical)
        if successor and pace_successor and not adm_v18 and not adm_v19 and mode is None and pace_refreshed_entry(member,text,successor["entry"],policy):
            mode="EXACT_REVIEWED_PACE_PIN_REFRESH"
        need(mode is not None,"local entry changed; review compatibility")
        result["entry_review_mode"]=mode
        need(all(p in tree for p in LOCAL_AUTHORITY[member]),"missing local authority or continuity")
        result["local_authority_blobs"]={p:tree[p] for p in LOCAL_AUTHORITY[member]}
        required_links={MASTER,PACE}|({PAIR} if member in ("PLAY","SIM") else set())
        need(set(policy["links"])==required_links,"incomplete mandatory pin inventory")
        for dest,row in policy["links"].items():
            scoped_predecessor=(dest==MASTER and
                                adm_v19_unaffected_master(member,canonical,row.get("blob")) and
                                row.get("status")=="SCOPED_COMPATIBLE_PREDECESSOR" and
                                row.get("same_content_as_main") is False)
            need(row.get("same_content_as_main") is True or scoped_predecessor,"incompatible mandatory policy")
            if member not in ("AP","UNI"):need(row.get("revision_ancestor_of_main") is True,"unintegrated mandatory pin")
            if successor:
                prefix="SCI" if sci else "ADM/UNI"
                need(row.get("blob")==reviewed[dest] or scoped_predecessor,prefix+" successor pin identity mismatch")
                if sci and dest==MASTER:
                    need(row.get("revision")==SCI_SUCCESSOR_REF,"SCI successor revision mismatch")
                if adm_uni and member in ("PLAY","SIM") and dest in (MASTER,PAIR):
                    expected_ref=ADM_V19_REF if adm_v19 else ADM_V18_REF if adm_v18 and dest==PAIR else ADM_UNI_SUCCESSOR_REF
                    need(row.get("revision")==expected_ref,"ADM/UNI successor revision mismatch")
                if (adm_v18 or adm_v19) and member in ADM_V18_ENTRIES and dest==PACE:
                    need(pace_successor and row.get("revision")==PACE_SUCCESSOR_REF,"ADM diagnostic revision mismatch")
        extras={}
        if member in ("AP","UNI"):
            for dest in scoped:
                expected=reviewed[dest]
                _,actual=read_text(get,repo,sha,dest)
                need(actual==tree.get(dest) and (actual==expected or
                     (dest==MASTER and adm_v19_unaffected_master(member,canonical,actual))),
                     "local coordinator contract diverges")
                extras[dest]={"blob":actual,"revision":sha}
        else:
            for dest,expected in EXTRA_LINKS[member].items():
                refs=set(re.findall(r"https://github\.com/c2melendez/Academia_Play/blob/([0-9a-f]{40})/"+re.escape(dest)+r"(?![A-Za-z0-9_.-])",text))
                need(len(refs)==1,"missing or ambiguous supplementary pin")
                ref=next(iter(refs))
                extras[dest]=verify_supplementary_pin(get,member,dest,ref,expected,main_sha)
        if member=="SIM":
            target="https://github.com/c2melendez/desafio-gramatical/blob/"+PLAY_RUBRIC_REF+"/"+PROMPT
            need(target in text,"frozen sibling rubric missing")
            _,rb=read_text(get,REPOS["PLAY"],PLAY_RUBRIC_REF,PROMPT)
            need(rb==PLAY_RUBRIC_BLOB,"frozen sibling rubric drift")
            extras["PLAY_RUBRIC"]={"blob":rb,"revision":PLAY_RUBRIC_REF,"scope":"FROZEN_V8_RUBRIC_NOT_BANK_OR_PASS"}
        result["supplementary_links"]=extras
        if member == "UNI":
            transitive = reconstruct_uni_transitive_deps(tree)
            result["transitive_dependencies"] = transitive
        result["status"]="INTEROPERABILITY_VERIFIED"
    except Exception as exc:
        result["reason"]=provider_error_reason(exc)
    return result

def observed_payload(path):
    try:return json.loads(Path(path).read_text())
    except (OSError,ValueError):return {}

UNI_WORK_ACTIONS = {
    "MEASURE_AND_CONTINUE": "Recuperar ventanas revisadas de MM-110 y continuar trabajo elegible",
    "CONTINUE": "Continuar el trabajo elegible de MM-110 según la continuidad curricular",
    "REVIEW_SAC": "Revisar las acciones SAC por criterio en MM-110 antes de seleccionar la intervención",
    "REVIEW_INPUT": "Reconciliar las observaciones de entrada SAC de MM-110",
}


def observation(member,sha,adm,sci,uni,s19,uni_head=None):
    repo=REPOS[member]
    if member in ("LITE","PLUS"):
        v=sci.get("members",{}).get(repo,{})
        if v.get("current_head")==sha:
            native=v.get("native_diagnostic_status",{})
            run,artifact=v.get("run_id"),v.get("artifact_id")
            receipt=(type(run) is int and run>0 and type(artifact) is int and artifact>0
                     and native.get("status") in (None,"OBSERVED_HISTORICAL_TR324")
                     and isinstance(v.get("execution_checkout"),str) and SHA.fullmatch(v["execution_checkout"])
                     and v.get("native_diagnostic",{}).get("certification_pass_count")==0)
            return {"kind":"SCI_NATIVE_DIAGNOSTIC" if receipt else "SCI_SOURCE_INVENTORY_ONLY",
                    "run_id":run if receipt else None,"artifact_id":artifact if receipt else None,
                    "source_cases":v.get("matrix_inventory",{}).get("source_case_candidate_rows"),
                    "current_diagnostic":v.get("current_head_observation",{}).get("status"),
                    "native_diagnostic_status":native.get("status") or ("LEGACY_RECEIPT" if receipt else "UNKNOWN"),
                    "global_accepted":v.get("global_accepted"),"global_denominator":v.get("global_denominator")}
    if member in ("PLAY","SIM"):
        v=adm.get("members",{}).get(repo,{})
        if v.get("checkout")==sha:
            m=v.get("macro",{})
            return {"kind":"ADM_NATIVE_ARTIFACT","run_id":v.get("provenance",{}).get("run_id"),"macro":{k:x for k,x in m.items() if k!="subtopics"},
                    "accepted_local":len(v.get("accepted_ids",[]))}
    if member=="AP":
        b=next((x for x in uni.get("branches",[]) if x.get("branch")=="main" and x.get("head")==sha),None)
        if b:
            result={"kind":"BRANCH_OBSERVER","checkpoint":b.get("checkpoint_state"),
                    "uni_macro":{k:v for k,v in (uni.get("uni_macro") or {}).items()
                                 if k not in ("modules","unresolved_questions")}}
            selection=uni.get("uni_work_selection")
            if (uni_head and isinstance(selection,dict) and selection.get("checkout")==uni_head
                    and selection.get("course")=="unah-mm110" and isinstance(selection.get("action"),str)
                    and selection["action"] in UNI_WORK_ACTIONS
                    and selection.get("dispatch_authorized") is False):
                result["uni_work_selection"]=selection
            return result
    return None


RENDER_SERVICES={"PLAY":"srv-dbt0rilg1s2s738eku8g","SIM":"srv-dbthiauc6qcc73987gng"}
RENDER_CAPTURE=ROOT+"render-observations.json"

def publication_match(data,member,checkout,native):
    """A recorded direct provider observation, not a new live provider read.
    Repository content is not cryptographic authentication by Render.
    """
    base={"authority":"RECORDED_EXTERNAL_OBSERVATION_ONLY","current_live_verified":False,
          "certification_transfer":False,"closure_authorized":False}
    try:
        need(member in RENDER_SERVICES and isinstance(data,dict) and type(data.get("schema")) is int and data["schema"]==1
             and data.get("source")=="DIRECT_RENDER_CONNECTOR_OBSERVATION" and data.get("scope")=="HISTORICAL_PUBLICATION_ONLY","unsupported publication capture")
        rows=[r for r in data["observations"] if r.get("member")==member]
        need(len(rows)==1,"missing or duplicate publication observation")
        r=rows[0]
        need(r["repository"]==REPOS[member] and r["branch"]=="main" and r["service"]==RENDER_SERVICES[member]
             and re.fullmatch(r"dep-[a-z0-9]+",r["deploy"]) and SHA.fullmatch(r["checkout"]),"publication identity mismatch")
        finished=datetime.fromisoformat(r["finished_at"].replace("Z","+00:00"))
        updated=datetime.fromisoformat(r["provider_updated_at"].replace("Z","+00:00"))
        need(finished.tzinfo is not None and updated.tzinfo is not None and finished<=updated,"publication timestamp mismatch")
        if r["checkout"]!=checkout:return base|{"status":"HISTORICAL_DIFFERENT_CHECKOUT","observed_checkout":r["checkout"]}
        if r["status"]!="live":return base|{"status":"NOT_LIVE_AT_CAPTURE"}
        native_checkout=native.get("checkout",native.get("head"))
        if native.get("status")!="NATIVE_PILOT_EXECUTION_VERIFIED" or native_checkout!=checkout:
            return base|{"status":"NATIVE_CI_NOT_VERIFIED","observed_checkout":checkout}
        return base|{"status":"RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH","checkout":checkout,"run_id":native["run_id"],
                     "service":r["service"],"deploy":r["deploy"],"finished_at":r["finished_at"],
                     "provider_updated_at":r["provider_updated_at"],"limitation":"Provider snapshot recorded externally; not a fresh Render query."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"UNKNOWN","reason":str(exc)}

def adm_pilot_scope(member,native,contract,publication,missing):
    """Adjudicate only the frozen QA pilot, not product certification or licensing."""
    base={"scope":"FROZEN_QA_PILOT_AND_SIM_SCORING_WHERE_APPLICABLE","certification_transfer":False,
          "reuse_authorized":False,"closure_authorized":False}
    gaps=[]
    if missing:gaps.append("required paths missing")
    if contract.get("status")!="INTEROPERABILITY_VERIFIED" or contract.get("closure_authorized", True) is not True:gaps.append("contract review")
    if native.get("status")!="NATIVE_PILOT_EXECUTION_VERIFIED" or native.get("individual_evidence",{}).get("status")!="INDIVIDUAL_RECEIPTS_VERIFIED":
        gaps.append("exact native per-ID evidence")
    if member=="SIM":
        scoring=native.get("scoring_evidence",{})
        if scoring.get("status")!="NATIVE_SCORING_ORACLE_VERIFIED" or scoring.get("contract_status")!="REVIEWED_PAIR_BLOB_MATCHES":
            gaps.append("independent scoring and contract")
    if publication.get("status")!="RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH":gaps.append("matching recorded publication")
    return base|{"status":"QA_SCOPE_EVIDENCE_RECONCILED" if not gaps else "REVIEW_REQUIRED",
                 "gaps":gaps,"publication":publication,
                 "remaining_authority":"External publication record is not independently authenticated by this CI; no automatic cell closure."}



# Technical STEM-02 adjudication of the exact native pilot executions reviewed
# after #105. The external connector independently confirmed both deployments
# live at review; this is a frozen review, not a live Render assertion in CI.
# Never infer a review for a successor, or change any local certification.
ADM_PILOT_REVIEW_CAPTURE="eba9022b457278980cacada569cda822abd862d2"
ADM_PILOT_REVIEW_CONTRACTS={
    MASTER:"4d8bb5ec942f6408257c8894f026d5bca0e9d3ce",
    PAIR:"cbff28b4d9f61a68e6383ae7f8ebc490ea72ee4c",
    ROOT+"DIRECTIVA.md":"2febdafec6d3988d66997a341399711656bad6e0",
}
ADM_PILOT_REVIEW={
    "PLAY":{"checkout":"b642c413353af57a8b928036cef21cefe082cbbc",
            "run_id":47078641678,"job_id":144156417811,
            "job_log_sha256":"683179b7b98da6e4668317fa988492e623a93b37e21b8f2d4f6033bc6b81641f",
            "deploy":"dep-dc8jishsrm7s73cnkbh0"},
    "SIM":{"checkout":"a6d7236f11b915180d91a8dc89192106bf8bb2df",
           "run_id":47103009518,"job_id":144241362913,
           "job_log_sha256":"8b35de9ef64fff6bb5ac68df35051ee5977096f8b177cc375b6bcb4e02bc2c89",
           "deploy":"dep-dc8locivcj2c7397g8j0","reference_audit_run":47105965078},
}

def reviewed_adm_pilot_closure(member,checkout,native,scoped,capture_blob,canonical):
    from pilot import FROZEN_IDS
    base={"authority":"REVIEWED_STEM_02_IMPLEMENTATION_ONLY",
          "scope":"THREE_FROZEN_RATIONAL_QA_IDS_AND_SIM_DIDACTIC_SCORING_WHERE_APPLICABLE",
          "certification_transfer":False,"reuse_authorized":False,
          "current_live_verified_by_ci":False,"closure_authorized":False}
    try:
        need(member in ADM_PILOT_REVIEW,"unsupported consumer")
        review=ADM_PILOT_REVIEW[member]
        need(scoped.get("status")=="QA_SCOPE_EVIDENCE_RECONCILED","incomplete QA scope")
        need(capture_blob==ADM_PILOT_REVIEW_CAPTURE and
             all(canonical.get(k)==v for k,v in ADM_PILOT_REVIEW_CONTRACTS.items()),
             "reviewed capture or contract changed")
        need(checkout==review["checkout"] and native.get("checkout",native.get("head"))==checkout,
             "consumer checkout changed")
        need(native.get("status")=="NATIVE_PILOT_EXECUTION_VERIFIED" and
             native.get("certification_transfer") is False and
             all(native.get(k)==review[k] for k in ("run_id","job_id","job_log_sha256")),
             "native reviewed receipt changed")
        individual=native.get("individual_evidence",{})
        records=individual.get("records",[])
        need(individual.get("status")=="INDIVIDUAL_RECEIPTS_VERIFIED" and len(records)==len(FROZEN_IDS) and
             {r["id"] for r in records}==FROZEN_IDS and
             all(r.get("certification_transfer") is False for r in records),"individual review incomplete")
        publication=scoped.get("publication",{})
        need(publication.get("status")=="RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH" and
             publication.get("checkout")==checkout and publication.get("run_id")==review["run_id"] and
             publication.get("deploy")==review["deploy"],"publication review mismatch")
        if member=="SIM":
            scoring=native.get("scoring_evidence",{})
            need(scoring.get("status")=="NATIVE_SCORING_ORACLE_VERIFIED" and
                 scoring.get("contract_status")=="REVIEWED_PAIR_BLOB_MATCHES" and
                 scoring.get("checkout")==checkout and scoring.get("certification_transfer") is False and
                 scoring.get("scenario_summary",{}).get("model_checks")==112,
                 "reviewed scoring scope absent")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "reviewed_provenance":dict(review),"reviewed_capture_blob":capture_blob,
                     "reviewed_contracts":dict(ADM_PILOT_REVIEW_CONTRACTS),
                     "reference_audit_run":review.get("reference_audit_run",47091687139),
                     "limits":"No certification of the bank, whole engine, general domain, learning, teacher or empirical acceptance. Publication observed externally at review; fresh Render read not performed by this audit."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}


# Technical STEM-05 review of the exact native UNI receipt observation produced
# by CI run 50072283247 (head 7c22787b6dc9e05b652c52478eec91c1b2aeedef),
# artifact 17126611142
# (sha256:4633ba2fe21441a2fc8243662e00c924ae8e374a5711d952444d4bc6e67969c6).
# The receipt observes the pinned prior verified checkpoint; it grants no PASS.
UNI_RECEIPT_REVIEW={
    "checkout":"a42069b0a64fe2e196cd56dda81408a28a6bf1f5",
    "manifest_blob":"c0c5b016f4893ba487d0b6fda0f0f677d06bdb0b",
    "lab_inventory_blob":"d733b08b68e18eb719da4d2546d8d106d5a7db4d",
    "provenance":{
        "contracts":{"run_id":50006080423,"attempt":1,"job_id":154143794089,
                     "artifact_id":17093279031,
                     "digest":"sha256:878ba9f564ebb6eb530e1a45f0c20d825b706ed20c8ec47d2f6a263e00700e4c",
                     "tests_run":1269},
        "browser":{"run_id":50006080335,"attempt":1,"job_id":154143793877,
                   "artifact_id":17094471507,
                   "digest":"sha256:c94dd37d2efa85dae965ec1a93921f06154c6c04cd6c1860807da13d9e06148d",
                   "tests_run":324},
    },
    "modules":10,"families":67,"scenarios":162,
}

def reviewed_uni_receipt_closure(receipt):
    base={"authority":"REVIEWED_STEM_05_IMPLEMENTATION_ONLY",
          "scope":"UNI_INCREMENTAL_RECEIPT_OBSERVATION_PINNED_PRIOR_CHECKPOINT",
          "certification_transfer":False,"reuse_authorized":False,
          "current_live_verified_by_ci":False,"closure_authorized":False}
    try:
        need(receipt.get("schema_version")=="stem-uni-receipts/v2",
             "receipt schema v1/unknown: criterion-level dependency fingerprints are unavailable")
        dependency=receipt.get("dependency_fingerprints") or {}
        families=dependency.get("families") if isinstance(dependency,dict) else None
        need(isinstance(dependency,dict)
             and dependency.get("schema")=="stem-05-dependency-fingerprint/v1"
             and dependency.get("graph_complete") is True
             and isinstance(families,list) and len(families)==67
             and all(isinstance(row,dict) and row.get("complete") is True
                     and row.get("fingerprint_sha256") for row in families)
             and isinstance(dependency.get("baseline"),dict)
             and isinstance(dependency.get("head"),dict)
             and isinstance(dependency.get("candidate"),dict),
             "criterion-level dependency fingerprints missing or incomplete")
        need(isinstance(receipt,dict) and receipt.get("status")=="OBSERVED"
             and receipt.get("authority")=="DIAGNOSTIC_ONLY_NO_PASS"
             and receipt.get("selection")=="PINNED_PRIOR_VERIFIED_CHECKPOINT",
             "receipt status or authority mismatch")
        need(receipt.get("checkout")==UNI_RECEIPT_REVIEW["checkout"]
             and receipt.get("manifest_blob")==UNI_RECEIPT_REVIEW["manifest_blob"],
             "receipt checkout or manifest changed")
        need(receipt.get("suite_observations")=={"contracts":"COMPLETE","browser":"COMPLETE"},
             "suite observations incomplete")
        need(receipt.get("registered_modules_observed")==UNI_RECEIPT_REVIEW["modules"]
             and receipt.get("registered_modules_total")==UNI_RECEIPT_REVIEW["modules"],
             "registered module observation incomplete")
        need(receipt.get("provenance")==UNI_RECEIPT_REVIEW["provenance"],
             "receipt provenance changed")
        lab=receipt.get("lab") or {}
        need(lab.get("authority")=="DIAGNOSTIC_ONLY_NO_PASS"
             and lab.get("checkout")==UNI_RECEIPT_REVIEW["checkout"]
             and lab.get("inventory_blob")==UNI_RECEIPT_REVIEW["lab_inventory_blob"]
             and lab.get("families_total")==UNI_RECEIPT_REVIEW["families"]
             and lab.get("families_all_scenarios_observed_ok")==UNI_RECEIPT_REVIEW["families"]
             and lab.get("scenarios_total")==UNI_RECEIPT_REVIEW["scenarios"]
             and lab.get("scenarios_observed_ok")==UNI_RECEIPT_REVIEW["scenarios"]
             and lab.get("browser_receipt_complete") is True,
             "lab observation changed")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "reviewed_provenance":dict(UNI_RECEIPT_REVIEW["provenance"]),
                     "limits":"Observation of pinned prior verified checkpoint. Not product PASS, curriculum acceptance, publication, academic or empirical review. Revalidate on checkpoint, receipt or mechanism change."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}

def apply_uni_receipt_closure(cell,receipt):
    review=reviewed_uni_receipt_closure(receipt)
    cell["evidence"]=review
    if review["closure_authorized"]:
        cell["state"]="IMPLEMENTADO"
        cell["closure_authorized"]=True
        cell["next_action"]="Conservar recibo verificado; revalidar si cambia el checkpoint fijado, el recibo o el mecanismo; sin PASS ni transferencia"
    return review


# Technical STEM-07 review of the exact native UNI contract execution produced
# by CI run 50086318420 (head e59aae94b3ee180b98770a443d4af805668476dc),
# job 154420242354, artifact 17133895842
# (sha256:044742ebcd4ff1639bc5088ffd3d438ff3533a7d04669951463d88e87e40ea9f).
# The receipt records 19/19 inventory tests OK and grants no PASS or license.
STEM07_REVIEW={
    "checkout":"e59aae94b3ee180b98770a443d4af805668476dc",
    "blobs":{
        "sistema-maestro/stem/mm110-reuse-inventory.json":"0e00f2b4e649dc5d170190fcc9b3818b0a9d43b0",
        "sistema-maestro/stem/mm110_inventory.py":"6e087f20818e21fd814d373def4765928f521eb3",
        "sistema-maestro/tests/test_stem_mm110_inventory.py":"81f2d31cf144fd7db80c8cd7e9a236f4d72cc660",
        "sistema-maestro/pilot/stem_area_grid.js":"8214decbc99043702ac337b05fe95c514526c455",
        "sistema-maestro/pilot/mm110_m1.html":"179693280c9ce38e301b4e10be38cd041a1a4557",
    },
    "provenance":{
        "contracts":{"run_id":50086318420,"attempt":1,"job_id":154420242354,
                     "artifact_id":17133895842,
                     "digest":"sha256:044742ebcd4ff1639bc5088ffd3d438ff3533a7d04669951463d88e87e40ea9f",
                     "tests_run":1282,"module_tests":19},
    },
}

def reviewed_uni_stem07_closure(tree):
    base={"authority":"REVIEWED_STEM_07_IMPLEMENTATION_ONLY",
          "scope":"UNI_STATIC_REUSE_INVENTORY_LICENSE_INTERFACES_PRECISION_LAB_PROVENANCE",
          "certification_transfer":False,"reuse_authorized":False,
          "redistribution_authorized":False,"closure_authorized":False}
    try:
        need(isinstance(tree,dict),"missing AP tree")
        need(STEM07_REVIEW.get("checkout")=="e59aae94b3ee180b98770a443d4af805668476dc",
             "reviewed checkout changed")
        need(all(tree.get(path)==blob for path,blob in STEM07_REVIEW["blobs"].items()),
             "reviewed inventory or consumer blobs changed")
        receipt=STEM07_REVIEW["provenance"]["contracts"]
        need(receipt.get("run_id")==50086318420 and receipt.get("attempt")==1
             and receipt.get("job_id")==154420242354
             and receipt.get("artifact_id")==17133895842
             and receipt.get("digest")=="sha256:044742ebcd4ff1639bc5088ffd3d438ff3533a7d04669951463d88e87e40ea9f"
             and receipt.get("tests_run")==1282 and receipt.get("module_tests")==19,
             "reviewed receipt provenance changed")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "reviewed_provenance":dict(receipt),
                     "reviewed_blobs":dict(STEM07_REVIEW["blobs"]),
                     "limits":"Static reuse inventory with licenses unreleased, interface versions and Precision Lab provenance on exact checkout. Not redistribution authorization, product PASS, curriculum acceptance, publication, academic or empirical review. Revalidate on inventory, validator, test, consumer or receipt change."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}

def apply_uni_stem07_closure(cell,tree):
    review=reviewed_uni_stem07_closure(tree)
    cell["evidence"]=review
    if review["closure_authorized"]:
        cell["state"]="IMPLEMENTADO"
        cell["closure_authorized"]=True
        cell["missing_paths"]=[]
        cell["observed_blobs"]={f"UNI:{p}":b for p,b in review["reviewed_blobs"].items()}
        cell["next_action"]="Conservar inventario revisado; revalidar licencias, interfaces y consumidores al cambiar blobs o recibo; sin redistribución ni PASS"
    return review


# Technical STEM-09..15 extended review of the exact native UNI
# contract execution produced by CI run 52440603430 (head
# 25d4c62994bfbd3ef3e7df78003204f012d23a19), attempt 1, job 162222432186,
# artifact 18111516803
# (sha256:1dbec25f0dd45a6de4bc7094b4a0f599b94ba60390c4164777473c9f2152f9d3).
# The receipt records 1329/1329 OK contract observations and grants no PASS.
UNI_EXTENDED_MODULE_TESTS={"STEM-09":12,"STEM-10":16,"STEM-11":9,"STEM-12":13,
                          "STEM-13":16,"STEM-14":16,"STEM-15":47}
UNI_EXTENDED_REVIEW={
    "checkout":"25d4c62994bfbd3ef3e7df78003204f012d23a19",
    "provenance":{
        "contracts":{"run_id":52440603430,"attempt":1,"job_id":162222432186,
                     "artifact_id":18111516803,
                     "digest":"sha256:1dbec25f0dd45a6de4bc7094b4a0f599b94ba60390c4164777473c9f2152f9d3",
                     "tests_run":1329},
    },
    "cells":{
        "STEM-09":{"scope":"UNI_RECIBO_EQUIVALENTE_CONSUMO_UNICO_Y_CONTEXTO","module_tests":12,"blobs":{
            "sistema-maestro/stem/uni_receipts.py":"eefdcf2bf6de9faeeb0f1bd8e58c09d5f73e4f4f",
            "sistema-maestro/scripts/mm110_acceptance_receipts.py":"4380f0bdaa53ca948bc1a408d054c0ebd65a477f",
            "sistema-maestro/tests/test_stem_uni_receipts.py":"4bbdd8ff7cb277da186f8625d66d427236114cdf",
            "sistema-maestro/tests/test_mm110_acceptance_receipts.py":"c3e66758f2b15127bd2098b85add3461940b56a2"}},
        "STEM-10":{"scope":"UNI_REGRESION_POR_IMPACTO_FUENTES_PREREQUISITOS","module_tests":16,"blobs":{
            "sistema-maestro/scripts/mm110_closure_inventory.py":"b3cc0eaa8eee8533737c269cc126bf9de26655fa",
            "sistema-maestro/tests/test_mm110_closure_inventory.py":"69fbcbeadb8814a854f4a83244a4531bf8facd65",
            "sistema-maestro/docs/mm110/MM110_MANIFEST.json":"c0c5b016f4893ba487d0b6fda0f0f677d06bdb0b"}},
        "STEM-11":{"scope":"UNI_LOTES_POR_MODULO_DECISION_INDIVIDUAL_SIN_PUBLICAR_INCOMPLETOS","module_tests":9,"blobs":{
            "sistema-maestro/scripts/mm110_acceptance_receipts.py":"4380f0bdaa53ca948bc1a408d054c0ebd65a477f",
            "sistema-maestro/tests/test_mm110_acceptance_receipts.py":"c3e66758f2b15127bd2098b85add3461940b56a2",
            "sistema-maestro/docs/mm110/MM110_MANIFEST.json":"c0c5b016f4893ba487d0b6fda0f0f677d06bdb0b"}},
        "STEM-12":{"scope":"UNI_PARALELISMO_SEGURO_SESIONES_PISTAS_DESBLOQUEOS","module_tests":13,"blobs":{
            "sistema-maestro/scripts/mm110_f01_store.py":"e5f71ec33c7f43dbdbbdd9c599b8cf56cfd32f84",
            "sistema-maestro/scripts/mm110_f01_session.py":"aa8a4c3420f66b87813b8e80f0d4de1528e2b57d",
            "sistema-maestro/tests/test_mm110_f01_store.py":"fa8e93a025682486136c6987bc66661e45efe67e"}},
        "STEM-13":{"scope":"UNI_LINAJE_EXACTO_RAMA_DISENO_APROBACION","module_tests":16,"blobs":{
            "sistema-maestro/scripts/branch_continuity.py":"2b77c4f2e89ab20f6da558eca518f4a0f406ec55",
            "sistema-maestro/tests/test_stem_branch_continuity.py":"6c6bcfe937e3d817578467850b3bf72fdcf44421",
            "sistema-maestro/tests/test_mm110_design_trace.py":"28dd897883c9adf185b5b4955f706396493d77bb"}},
        "STEM-14":{"scope":"UNI_INTEGRIDAD_SUSTANTIVA_PREREQUISITOS_APROBACIONES_GATES_SEPARADOS","module_tests":16,"blobs":{
            "sistema-maestro/scripts/mm110_closure_inventory.py":"b3cc0eaa8eee8533737c269cc126bf9de26655fa",
            "sistema-maestro/tests/test_mm110_closure_inventory.py":"69fbcbeadb8814a854f4a83244a4531bf8facd65",
            "sistema-maestro/scripts/validate_academia_play.py":"1d3c2c75619fff75ff17536be29fc782946ebf1c"}},
        "STEM-15":{"scope":"UNI_RENDIMIENTO_SAC_UNIDAD_ACEPTADA_SIN_DUPLICAR_CIERRES","module_tests":47,"blobs":{
            "sistema-maestro/stem/pace.py":"b1f1ab0c195d565b355eccb407c5b22665915333",
            "sistema-maestro/stem/policy_sentinel.py":"831ecc00f35cdf21025447b6f462cc3c7e7397f2",
            "sistema-maestro/scripts/branch_continuity.py":"2b77c4f2e89ab20f6da558eca518f4a0f406ec55",
            "sistema-maestro/tests/test_stem_pace.py":"28dce5770c87c59288b723547f31f54221f10b00",
            "sistema-maestro/tests/test_stem_sac.py":"133cac3d6323570931a156d3877609c6f7a7eabd",
            "sistema-maestro/tests/test_stem_branch_continuity.py":"6c6bcfe937e3d817578467850b3bf72fdcf44421"}},
    },
}

def reviewed_uni_extended_closure(index,trees):
    key=f"STEM-{index:02d}"
    spec=UNI_EXTENDED_REVIEW["cells"].get(key,{})
    base={"authority":"REVIEWED_STEM_09_15_IMPLEMENTATION_ONLY","stem":key,
          "scope":spec.get("scope","UNI_EXTENDED_SCOPE_UNKNOWN"),
          "checkout":UNI_EXTENDED_REVIEW.get("checkout"),
          "certification_transfer":False,"reuse_authorized":False,
          "publication_authorized":False,"closure_authorized":False}
    try:
        need(9<=index<=15 and bool(spec),"unreviewed extended mechanism")
        need(UNI_EXTENDED_REVIEW.get("checkout")=="25d4c62994bfbd3ef3e7df78003204f012d23a19",
             "reviewed checkout changed")
        tree=trees.get("UNI",{}) if isinstance(trees,dict) else None
        need(isinstance(tree,dict),"missing UNI tree")
        blobs=spec["blobs"]
        need(all(tree.get(path)==blob for path,blob in blobs.items()),
             "reviewed mechanism or consumer blobs changed")
        receipt=UNI_EXTENDED_REVIEW["provenance"]["contracts"]
        need(receipt.get("run_id")==52440603430 and receipt.get("attempt")==1
             and receipt.get("job_id")==162222432186
             and receipt.get("artifact_id")==18111516803
             and receipt.get("digest")=="sha256:1dbec25f0dd45a6de4bc7094b4a0f599b94ba60390c4164777473c9f2152f9d3"
             and receipt.get("tests_run")==1329
             and spec.get("module_tests")==UNI_EXTENDED_MODULE_TESTS.get(key),
             "reviewed receipt provenance changed")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "reviewed_provenance":{**receipt,"module_tests":spec["module_tests"]},
                     "reviewed_blobs":dict(blobs),
                     "limits":"Technical UNI scope review on exact checkout and contract receipt. Not product PASS, curriculum acceptance, publication, academic, empirical or manual accessibility approval. Revalidate on mechanism, consumer, test, UI or receipt change."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}

def apply_uni_extended_closure(cell,index,trees):
    review=reviewed_uni_extended_closure(index,trees)
    cell["evidence"]=review
    if review["closure_authorized"]:
        cell["state"]="IMPLEMENTADO"
        cell["closure_authorized"]=True
        cell["missing_paths"]=[]
        cell["observed_blobs"]={f"UNI:{p}":b for p,b in review["reviewed_blobs"].items()}
        cell["next_action"]="Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación"
    return review


# Technical STEM-01/02/03/04/06/08 base review of the exact native UNI
# contract execution produced by CI run 52440603430 (head
# 25d4c62994bfbd3ef3e7df78003204f012d23a19), attempt 1, job 162222432186,
# artifact 18111516803
# (sha256:1dbec25f0dd45a6de4bc7094b4a0f599b94ba60390c4164777473c9f2152f9d3).
# The receipt records 1329/1329 OK contract observations and grants no PASS.
UNI_BASE_MODULE_TESTS={"STEM-01":5,"STEM-02":40,"STEM-03":6,
                        "STEM-04":17,"STEM-06":22,"STEM-08":41}
UNI_BASE_REVIEW={
    "checkout":"25d4c62994bfbd3ef3e7df78003204f012d23a19",
    "provenance":{
        "contracts":{"run_id":52440603430,"attempt":1,"job_id":162222432186,
                     "artifact_id":18111516803,
                     "digest":"sha256:1dbec25f0dd45a6de4bc7094b4a0f599b94ba60390c4164777473c9f2152f9d3",
                     "tests_run":1329},
    },
    "cells":{
        "STEM-01":{"scope":"UNI_AUTORIDAD_PRECEDENCIA_LOCAL_SIN_ADM_NI_SCI","module_tests":5,"blobs":{
            "sistema-maestro/stem/policy_sentinel.py":"831ecc00f35cdf21025447b6f462cc3c7e7397f2",
            "sistema-maestro/tests/test_stem_policy_sentinel.py":"bc80e729f01378c5190fc9a14d3a45a0fd8fc6ab",
            "sistema-maestro/CONSTITUCION.md":"5f5f6352b97dc269071190424a623dcb92c7342c",
            "sistema-maestro/RUNBOOK.md":"3d4bfc2d6949b8414c3efd7f54835f9c7892dcd0",
            "sistema-maestro/GATES.md":"f246e41afddc9461d0887150cdb4db2a74262519"}},
        "STEM-02":{"scope":"UNI_ORACULO_INDEPENDIENTE_FIJO_POSITIVO_NEGATIVO","module_tests":40,"blobs":{
            "sistema-maestro/scripts/mm110_f01_oracle.py":"263fd02535ec42f8ad2054172129cf8c092df630",
            "sistema-maestro/scripts/mm110_f01_oracle_worker.py":"e1e8136d7f32f192bf48f9d8dbbd91fe0ce0d7c5",
            "sistema-maestro/stem/pilot.py":"4e285f82273cffe19c3f21be4f247e827503c6ac",
            "sistema-maestro/stem/arithmetic-pilot.json":"fcea552a7aee4431261d195bf81a3423fc1bf544",
            "sistema-maestro/tests/test_mm110_f01_oracle.py":"ebfc4e1480312ba924cb64368e06094c44a92dab",
            "sistema-maestro/tests/test_mm110_f01_oracle_worker.py":"f4fe7e034be4dbb39e0eed4432759862db84c320",
            "sistema-maestro/tests/test_stem_pilot.py":"3922e1e21a45f211b2fde338fce85e4341c61847"}},
        "STEM-03":{"scope":"UNI_REDUNDANCIA_EXACTA_COBERTURA_Y_APARENTE_CONSERVADO","module_tests":6,"blobs":{
            "sistema-maestro/stem/workflow_overlap.py":"f8243253f20ecdfe15a3dd939dc1c3f5b32e4861",
            "sistema-maestro/stem/workflow-observations.json":"86468875668245be21bc4b8b2379fde1cc5e321a",
            "sistema-maestro/tests/test_stem_workflow_overlap.py":"113bb307b0910af85aae23b418d89c10653d1738"}},
        "STEM-04":{"scope":"UNI_EJECUCION_PROPORCIONAL_FALLBACK_AMPLIO","module_tests":17,"blobs":{
            "sistema-maestro/scripts/mm110_closure_inventory.py":"b3cc0eaa8eee8533737c269cc126bf9de26655fa",
            "sistema-maestro/docs/mm110/MM110_MANIFEST.json":"c0c5b016f4893ba487d0b6fda0f0f677d06bdb0b",
            "sistema-maestro/tests/test_mm110_closure_inventory.py":"69fbcbeadb8814a854f4a83244a4531bf8facd65",
            "sistema-maestro/stem/runner_evidence.py":"64e37a0bec04fe661f0ac73cda55607ee977e641",
            "sistema-maestro/tests/test_stem_runner_evidence.py":"b65395b8877b51062a654411b147336fe0fd7336"}},
        "STEM-06":{"scope":"UNI_CONTINUIDAD_RAMA_CHECKPOINT_SIN_PROMOCION","module_tests":22,"blobs":{
            "sistema-maestro/scripts/branch_continuity.py":"2b77c4f2e89ab20f6da558eca518f4a0f406ec55",
            "sistema-maestro/scripts/provider_evidence.py":"6293f4d4c6033ccb495d097eaa517f4189a55675",
            "sistema-maestro/tests/test_stem_branch_continuity.py":"6c6bcfe937e3d817578467850b3bf72fdcf44421",
            "sistema-maestro/tests/test_continuity.py":"acc2e8f2b727537e355597b84f7e1d3b680082ec"}},
        "STEM-08":{"scope":"UNI_PRODUCTIVIDAD_UNIDAD_ACEPTADA_SAC_DIAGNOSTICO","module_tests":41,"blobs":{
            "sistema-maestro/stem/pace.py":"b1f1ab0c195d565b355eccb407c5b22665915333",
            "sistema-maestro/stem/productivity.py":"a9697ba3c1cbc68a7278105a022a603501d692d1",
            "sistema-maestro/stem/adm_evidence.py":"62253b3e1512400a4387376e07a9ff95a789e8a5",
            "sistema-maestro/stem/sci_evidence.py":"fe17c668a9cce98ea3efe812ea831ddae8ea2128",
            "sistema-maestro/stem/cross_repo_productivity.py":"4574172adac1d0f54d2fd230355383603c21ee85",
            "sistema-maestro/tests/test_stem_productivity.py":"b26660549477e9e24d8570469b64982a8b860cbd",
            "sistema-maestro/tests/test_stem_pace.py":"28dce5770c87c59288b723547f31f54221f10b00",
            "sistema-maestro/tests/test_stem_sac.py":"133cac3d6323570931a156d3877609c6f7a7eabd"}},
    },
}

def reviewed_uni_base_closure(index,trees):
    key=f"STEM-{index:02d}"
    spec=UNI_BASE_REVIEW["cells"].get(key,{})
    base={"authority":"REVIEWED_STEM_BASE_IMPLEMENTATION_ONLY","stem":key,
          "scope":spec.get("scope","UNI_BASE_SCOPE_UNKNOWN"),
          "checkout":UNI_BASE_REVIEW.get("checkout"),
          "certification_transfer":False,"reuse_authorized":False,
          "publication_authorized":False,"closure_authorized":False}
    try:
        need(key in UNI_BASE_MODULE_TESTS and bool(spec),"unreviewed base mechanism")
        need(UNI_BASE_REVIEW.get("checkout")=="25d4c62994bfbd3ef3e7df78003204f012d23a19",
             "reviewed checkout changed")
        tree=trees.get("UNI",{}) if isinstance(trees,dict) else None
        need(isinstance(tree,dict),"missing UNI tree")
        blobs=spec["blobs"]
        need(all(tree.get(path)==blob for path,blob in blobs.items()),
             "reviewed mechanism or consumer blobs changed")
        receipt=UNI_BASE_REVIEW["provenance"]["contracts"]
        need(receipt.get("run_id")==52440603430 and receipt.get("attempt")==1
             and receipt.get("job_id")==162222432186
             and receipt.get("artifact_id")==18111516803
             and receipt.get("digest")=="sha256:1dbec25f0dd45a6de4bc7094b4a0f599b94ba60390c4164777473c9f2152f9d3"
             and receipt.get("tests_run")==1329
             and spec.get("module_tests")==UNI_BASE_MODULE_TESTS.get(key),
             "reviewed receipt provenance changed")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "reviewed_provenance":{**receipt,"module_tests":spec["module_tests"]},
                     "reviewed_blobs":dict(blobs),
                     "limits":"Technical UNI base scope review on exact checkout and contract receipt. Not product PASS, curriculum acceptance, publication, academic, empirical or manual accessibility approval. Revalidate on mechanism, consumer, test, UI or receipt change."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}

def apply_uni_base_closure(cell,index,trees):
    review=reviewed_uni_base_closure(index,trees)
    cell["evidence"]=review
    if review["closure_authorized"]:
        cell["state"]="IMPLEMENTADO"
        cell["closure_authorized"]=True
        cell["missing_paths"]=[]
        cell["observed_blobs"]={f"UNI:{p}":b for p,b in review["reviewed_blobs"].items()}
        cell["next_action"]="Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación"
    return review


# The product ledgers and the reviewed historical contracts retain their own
# authority. These identities bind only the current normative reading.
PROFILE_BLOBS = {'MAESTRO': '9d51faebfd4384e48a45d92dbbb5e9ada18c7552', 'ADM': '0c5e88d8ea82c622fe46cb1eccb0002845c1c2dc', 'SCI': 'ceddf8a6a42d07d662676f8e988322bcb4e9fa25', 'UNI': 'b011ba803906ba32d301e6c7b9d823b4778b96f7'}
PROFILE_ENTRIES = {
    "UNI": "0e3f6fa65c290a9e2452acc4fc1642d6ee89f691",
    "PLAY": "f4c1299eeb98b81412be45413b5394442db64cbb",
    "SIM": "08d586dc2e4b5a7fb3d708a03ed5c5377db07151",
    "LITE": "9eabf628349309bd1b2ed2b433c151ec7dda1d73",
    "PLUS": "cc643e44ee99a8c115de9cbf0d4ab1166f55254c",
}
NATIVE_ADM = "qa/certification/stem-adm-matrix-2026-12-16.json"
NATIVE_SCI = "qa/certification/continuity.json"


ADM_PAGES_REF="4b81f5c9c0b20b1fa1f68a5def30b14c11750cfe"

ADM_SIM_LEGACY_REF="68a90fe98960736c01f0f2c5b2c02536ee538f5f"
ADM_SIM_LEGACY_BLOB="7f3c921a619b2322204cee481611bb50f683deb9"

def adm_sim_legacy(get,sha,entry,*,version="2.1"):
    repo=REPOS["SIM"]
    refs=re.findall(r"https://github\.com/c2melendez/academia-paa-phuma/blob/([0-9a-f]{40})/"+re.escape(PROMPT)+r"(?![A-Za-z0-9_.-])",entry)
    need(refs==[ADM_SIM_LEGACY_REF],"PAA operative reference changed or ambiguous")
    guards=("Hasta la activación expresa por ámbito, aplica el",
                  "Esta rama prepara la sustitución, no activa mandatos.",
                  "Esta corrección documental no activa el candidato ADM v"+version+".")
    if version=="9.2":
        guards=("ADM v2.2 y STEM v2.2 son definitivas y vigentes.",
                "conserva los mecanismos y contratos locales aplicables durante la migración técnica.",
                "La vigencia normativa por sí sola no concede aceptación ni cambia condiciones de publicación.")
    for guard in guards:
        need(guard in entry,"PAA activation guard missing")
    text,actual=read_text(get,repo,ADM_SIM_LEGACY_REF,PROMPT)
    need(actual==ADM_SIM_LEGACY_BLOB,"PAA operative executor changed")
    need(get(repo,"compare/"+ADM_SIM_LEGACY_REF+"..."+sha)["merge_base_commit"]["sha"]==ADM_SIM_LEGACY_REF,
         "PAA operative executor not integrated")
    need("Enmienda STEM-08 v1.2" in text and "ADM v1.11" in text,"PAA operative amendments missing")
    return text


ADM_V22_PIN="ba4666a5089d04dafd6d1309e2ecab790452e775"
ADM_V22_INTEGRATED="3c02bc3fcff83de420e654c46953ea7105d82a6c"
ADM_V22_CUT=ROOT+"CORTE_2026-12-14.md"
ADM_V22_UNI=ROOT+"v2.2/PROMPT_UNI.md"
ADM_V22_DEPS={
    ROOT+"v2.2/PROMPT_MAESTRO.md":"3891d1ce4b2904a4a1a823402912497d1a64e7d2",
    ROOT+"v2.2/PROMPT_ADM.md":"4f7efbedfbc3f390f76f69ac0ad053d5b202815d",
    ADM_V22_CUT:"05ccf4559df3f99240e584215e2ca60b4168bcd5",
    ADM_V22_UNI:"eaa16102b43677aef28f2b669f5bc5973fd8d94a",
}

SCI22_LOCAL="qa/certification/PROMPT_SCI_v2.2.md"
SCI22_BLOB="68bdbf3bc52edbd765676639d010a3cd940ee9a5"
SCI22_ENTRIES={"LITE":"9eabf628349309bd1b2ed2b433c151ec7dda1d73",
               "PLUS":"cc643e44ee99a8c115de9cbf0d4ab1166f55254c"}
SCI22_CHECKED="31f1c783a9039e8debd6f6ed07cdc63a393ebe64"
SCI22_CHECK_RUN=49956620211
SCI22_MASTER=ROOT+"v2.2/PROMPT_MAESTRO.md"
SCI22_PROFILE=ROOT+"v2.2/PROMPT_SCI.md"
SCI22_FILES={SCI22_MASTER:ADM_V22_DEPS[SCI22_MASTER],SCI22_PROFILE:"fc73b731198bb62f0a2273c0c7a27a28d9779f59"}

def sci22_identity(get,member,sha,main_sha,tree,coordinator_tree):
    result={"authority":"STEM_01_PROFILE_IDENTITY_ONLY","effective_versions":["STEM v2.2","SCI v2.2"],
            "status":"REVIEW_REQUIRED","local_revision":sha,"canonical_revision":main_sha,
            "reuse_authorized":False,"product_pass":False,"dispatch_authorized":False}
    try:
        need(member in SCI22_ENTRIES and SHA.fullmatch(sha) and SHA.fullmatch(main_sha),"SCI profile scope")
        repo=REPOS[member];ap=REPOS["AP"]
        entry,entry_blob=read_text(get,repo,sha,SCI_PROMPT)
        local,local_blob=read_text(get,repo,sha,SCI22_LOCAL)
        need(entry_blob==tree.get(SCI_PROMPT)==SCI22_ENTRIES[member] and
             local_blob==tree.get(SCI22_LOCAL)==SCI22_BLOB,"SCI local profile drift")
        prefix="https://github.com/"+ap+"/blob/"+ADM_V22_PIN+"/"
        # The historical check authenticates the consumer basis only.
        # Require either the entire original pair or the entire reviewed
        # successor. A mixed checkout cannot inherit either identity.
        current = {path: coordinator_tree.get(path) for path in SCI22_FILES}
        successor = {SCI22_MASTER: PROFILE_BLOBS["MAESTRO"],
                     SCI22_PROFILE: PROFILE_BLOBS["SCI"]}
        need(current in (SCI22_FILES, successor), "SCI profile pin drift")
        for path,expected in SCI22_FILES.items():
            need(entry.count(prefix+path)==1,"SCI profile pin drift")
            for rev in dict.fromkeys((ADM_V22_PIN,ADM_V22_INTEGRATED,SCI22_CHECKED)):
                body,blob=read_text(get,ap,rev,path)
                need(blob==expected,"SCI coordinator witness mismatch")
            active,actual=read_text(get,ap,main_sha,path)
            need(actual==current[path],"SCI coordinator witness mismatch")
            if path==SCI22_PROFILE:
                normalized=local.split("\n\n> Copia consumidora",1)[0].replace(prefix+SCI22_MASTER,"PROMPT_MAESTRO.md")
                need(normalized.rstrip("\n")==body.rstrip("\n"),"SCI adaptation changed normative content")
                if current == successor:
                    section = "## M1."
                    need(section in body and section in active and
                         body.split(section,1)[1] == active.split(section,1)[1],
                         "SCI M1-M6 obligations changed")
        for older,newer in ((ADM_V22_INTEGRATED,SCI22_CHECKED),(SCI22_CHECKED,main_sha)):
            if older!=newer:
                need(get(ap,"compare/"+older+"..."+newer)["merge_base_commit"]["sha"]==older,
                     "SCI coordinator lineage mismatch")
        run=get(ap,"actions/runs/"+str(SCI22_CHECK_RUN))
        need(run["id"]==SCI22_CHECK_RUN and run["head_sha"]==SCI22_CHECKED and run["event"]=="push"
             and run["head_branch"]=="main" and run["repository"]["full_name"]==ap
             and run["path"]==".github/workflows/academia-play-contracts.yml"
             and run["status"]=="completed" and run["conclusion"]=="success","SCI check mismatch")
        return result|{"status":"EXACT_REVIEWED_MANDATE_CONTENT","local_blob":local_blob,
                       "entry_blob":entry_blob,"coordinator_blobs":current,
                       "consumer_basis_blobs":dict(SCI22_FILES),
                       "scope":"SCI_M1_M6_IDENTITY_ONLY",
                       "master_delta_review_required":current == successor,
                       "pin":ADM_V22_PIN,"integration":ADM_V22_INTEGRATED,
                       "checked_revision":SCI22_CHECKED,"check_run":SCI22_CHECK_RUN}
    except Exception as exc:
        return result|{"reason":provider_error_reason(exc)}


# Owner cut of 16 Dec, consolidated in #339. The old evaluator stays intact
# for historical checkouts. Only reviewed interfaces qualify here.
CURRENT_COORDINATOR = "8340652f580db1423f2dc8122b6c5a33e18f01eb"
CURRENT_DEPENDENCIES = {
    **REVIEWED_CANONICAL,
    MASTER: "6023acff082de404bb2eedd234bea9c3b0c3f95a",
    PACE: "b1f1ab0c195d565b355eccb407c5b22665915333",
    PAIR: "6bb86ebbed09c158dce79d75492f47dbdd502ad5",
}
CURRENT_PROFILES = {
    "AP": ("MAESTRO", "ADM", "SCI", "UNI"),
    "UNI": ("MAESTRO", "UNI"),
    "PLAY": ("MAESTRO", "ADM", "UNI"),
    "SIM": ("MAESTRO", "ADM", "UNI"),
    "LITE": ("MAESTRO", "SCI"),
    "PLUS": ("MAESTRO", "SCI"),
}
# Continuity and inventory must exist but their normal growth is not a
# normative change. The role-specific authorities below are exact.
CURRENT_LOCAL = {'UNI': {'sistema-maestro/AGENTS.md': '2ff7906e6d48fecf1789fb89b88b64345cdd3421',
         'sistema-maestro/CONSTITUCION.md': '5f5f6352b97dc269071190424a623dcb92c7342c',
         'sistema-maestro/GATES.md': 'f246e41afddc9461d0887150cdb4db2a74262519',
         'sistema-maestro/PROMPT_MAESTRO.md': 'dd9293a1ed7c81acb113382a3e1a9894f3007b9d',
         'sistema-maestro/RUNBOOK.md': '3d4bfc2d6949b8414c3efd7f54835f9c7892dcd0',
         'sistema-maestro/stem/DIRECTIVA.md': '2febdafec6d3988d66997a341399711656bad6e0',
         'sistema-maestro/stem/PROMPT_MAESTRO_STEM.md': 'e98271654a5845601983885632c8dfa055d4b687',
         'sistema-maestro/stem/pace.py': 'b1f1ab0c195d565b355eccb407c5b22665915333'},
 'PLAY': {'docs/CORTE_STEM_2026-12-14.md': '6891a3c48405c272a9bde5d4167741d775bc79a1',
          'docs/Sistema_modulos_Academia_PHUMA_Play_v7_6.md': '7fcb89144e0056f555703fb3c19fb7638eda6efe',
          'qa/certification/rdg/README.md': 'eeb809d56c12cde97cfcfd77f0ff5c303fb8551b'},
 'SIM': {'docs/CORTE_STEM_2026-12-14.md': '73ed4ffb66134a54d3b0666252752f368f33e320',
         'qa/certification/contracts/ADM-SIM-EXAM-001_v1.0.json': 'b26b3e523c7f1bae63496100a7c8799870192a21',
         'scripts/qa-module.mjs': '0f0a1c255b0230b823329784e1bf024e2a84211f',
         'tests/stem-v21-authority-precedence.test.js': '528416f8a461f5cfec0c4de9cc8d173a3662967f'},
 'LITE': {'qa/certification/CORTE_STEM_2026-12-14.md': 'e3614aecb39bfa459531f5255f033dbd246dedad',
          'qa/certification/EXECUTION_PROTOCOL.md': 'e30c9422a32662baa8e46edf94cb62f3d749f734',
          'qa/certification/PROMPT_SCI_v2.2.md': '68bdbf3bc52edbd765676639d010a3cd940ee9a5',
          'qa/certification/SYSTEM_V2.md': 'b568d37cef51aafac6e2f0b020682aa6e33f3add',
          'scripts/certification/pace.py': 'b1f1ab0c195d565b355eccb407c5b22665915333'},
 'PLUS': {'qa/certification/CORTE_STEM_2026-12-14.md': '76ae6cd913e70eb8cf346b1edaae56da1fad1904',
          'qa/certification/EXECUTION_PROTOCOL.md': 'fdc1116d874b857d415ca054c0e1b351a999fe1c',
          'qa/certification/PROMPT_SCI_v2.2.md': '68bdbf3bc52edbd765676639d010a3cd940ee9a5',
          'qa/certification/SYSTEM_V2.md': 'b568d37cef51aafac6e2f0b020682aa6e33f3add',
          'scripts/certification/pace.py': 'b1f1ab0c195d565b355eccb407c5b22665915333'},
 'AP': {'sistema-maestro/AGENTS.md': 'ce916973609b601a32ee74671199caebb555d398',
        'sistema-maestro/CONSTITUCION.md': '5f5f6352b97dc269071190424a623dcb92c7342c',
        'sistema-maestro/GATES.md': 'f246e41afddc9461d0887150cdb4db2a74262519',
        'sistema-maestro/PROMPT_MAESTRO.md': '72f06a0f2a77b36db7b08c63dea3db39c039241a',
        'sistema-maestro/RUNBOOK.md': 'c576ec23824d22d7450e94200ee3c6041045ae64'}}
CURRENT_ENTRIES = {**PROFILE_ENTRIES, "AP": "4a43b055249f3fae50b4b9e0f8ee13331bcd3d62"}
ADM92_PATH = ROOT + "v2.2/PROMPT_ADM.md"
ADM_PUBLICATION_PIN = "d1cd4bd1500211ed2c333061e5628bd54d902dfb"
ADM_COMMON_PIN = "671d1b7951f4e0ee26be3653940dba575722913c"
CURRENT_CUT = ROOT + "CORTE_2026-12-14.md"
CURRENT_CUT_BLOB = "05ccf4559df3f99240e584215e2ca60b4168bcd5"
HISTORICAL_ADM = "e6a8b504050cfc3818e4a6a7b150a5ebf0d73f8d"
HISTORICAL_ADM_MERGE = "38e3027a01dc5bee0a39a2337b8f3831b31808bc"
HISTORICAL_ADM_BLOB = "b3e26b5097383f59d4fda0735cbf7e96e627b4d3"
CURRENT_DELTAS = {
    "AP": "Coordinator only. The integrated 40+35 inventory preserves both series and separate authorities.",
    "PLAY": "ADM §9.2 adds contextual typesetting. Preserve H by component/version/ID, independent B, RDG and Pages.",
    "SIM": "ADM §9.2 adds typesetting. Preserve the inherited executor, eight scoring models, no hints and Pages.",
    "UNI": "The pinned UNI §9.2 is identical. U09/U10 still require contextual evidence. No design or LIVE approval.",
    "LITE": "M1–M6 unchanged. Lite syntax cannot certify results or Plus. Preserve fresh S25.",
    "PLUS": "M1–M6 unchanged. Preserve S19 terminal inventory, fresh S25 and independent scientific decisions.",
}


def integrated_revision(get, repo, revision, head_sha):
    if revision != head_sha:
        comparison = get(repo, "compare/" + revision + "..." + head_sha)
        need(comparison["merge_base_commit"]["sha"] == revision, "unintegrated revision " + revision)


def current_authorities(member, tree, coordinator, canonical, policy, branches):
    """Validate only the dependencies of this role, including its own local authority."""
    science = member in ("LITE", "PLUS")
    need(branches.get("AP") == "main", "wrong coordinator branch")
    if science:
        need(branches.get("LITE") == branches.get("PLUS") == "qa/syntax-audit-in625-a1",
             "unreviewed bilateral SCI pointer")
    else:
        need(branches.get(member) == ("curriculum/mm110" if member == "UNI" else "main"),
             "wrong consumer branch")
    entry = SCI_PROMPT if science else PROMPT
    need(policy["entry"] == entry and policy["entry_blob"] == tree.get(entry) ==
         CURRENT_ENTRIES[member], "unreviewed consumer entry")
    for path in LOCAL_AUTHORITY[member]:
        need(SHA.fullmatch(tree.get(path, "")), "missing local authority or continuity " + path)
    for path, expected in CURRENT_LOCAL[member].items():
        need(tree.get(path) == expected, "changed native authority " + path)
    deps = {path: CURRENT_DEPENDENCIES[path] for path in CONTRACT_PATHS[member]}
    for path, expected in deps.items():
        need(canonical.get(path) == expected, "unverified dependency " + path)
    deps[CURRENT_CUT] = CURRENT_CUT_BLOB
    for name in CURRENT_PROFILES[member]:
        deps[ROOT + "v2.2/PROMPT_" + name + ".md"] = PROFILE_BLOBS[name]
    for path, expected in deps.items():
        need(coordinator.get(path) == expected, "changed coordinator dependency " + path)
    return deps


def review_current_contract(get, member, heads, branches, trees, canonical, policy, prior, integrations):
    """Verify the successor against the live trees without modifying the old receipt."""
    ap = REPOS["AP"]
    repo = ap if member == "UNI" else REPOS[member]
    head_sha, main = heads[member], heads["AP"]
    tree = trees[member]
    need(prior["license"]["status"] == "UNDECLARED_RESTRICTED" and
         prior["license"]["redistribution_authorized"] is False, "license scope changed")
    deps = current_authorities(member, tree, trees["AP"], canonical, policy, branches)
    integrated_revision(get, ap, CURRENT_COORDINATOR, main)
    entry, actual = read_text(get, repo, head_sha, policy["entry"])
    need(actual == CURRENT_ENTRIES[member], "entry/tree mismatch")
    prefix = "https://github.com/" + ap + "/blob/"
    witnesses = {}

    def witness(path, rev, expected, merged=None):
        need(prefix + rev + "/" + path in entry, "missing historical reference " + path)
        need(read_text(get, ap, rev, path)[1] == expected, "historical pin drift " + path)
        if merged:
            number, merge = merged
            if number not in integrations:
                integrations[number] = get(ap, "pulls/" + str(number))
            pr = integrations[number]
            need(pr["number"] == number and pr["merged"] is True and pr["base"]["ref"] == "main"
                 and pr["head"]["sha"] == rev and pr["merge_commit_sha"] == merge,
                 "wrong squash integration")
            need(read_text(get, ap, merge, path)[1] == expected, "integration witness mismatch")
        integrated_revision(get, ap, merged[1] if merged else rev, main)
        witnesses[path] = {"revision": rev, "blob": expected,
                           "integrated_witness": merged[1] if merged else rev}

    need(SHA.fullmatch(head_sha) and SHA.fullmatch(main), "invalid checkout")
    # The coordinator reads the integrated profiles directly. Consumers
    # retain the original squash head as a witness to the 40-cell series.
    if member in ("PLAY", "SIM"):
        witness(SCI22_MASTER, ADM_COMMON_PIN, PROFILE_BLOBS["MAESTRO"])
        witness(CURRENT_CUT, ADM_COMMON_PIN, CURRENT_CUT_BLOB)
    elif member == "UNI":
        witness(SCI22_MASTER, UNI_V6_URL_PINS["sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md"][0],
                PROFILE_BLOBS["MAESTRO"])
    elif member in ("LITE", "PLUS"):
        witness(SCI22_MASTER, ADM_V22_PIN, SCI22_FILES[SCI22_MASTER], (295, ADM_V22_INTEGRATED))
    if member == "UNI":
        witness(CURRENT_CUT, ADM_V22_PIN, CURRENT_CUT_BLOB, (295, ADM_V22_INTEGRATED))
    for path, expected in EXTRA_LINKS[member].items():
        refs = set(re.findall(re.escape(prefix) + r"([0-9a-f]{40})/" + re.escape(path), entry))
        need(len(refs) == 1, "ambiguous historical reference")
        witnesses[path] = verify_supplementary_pin(get, member, path, refs.pop(), expected, main)
    if member in ("PLAY", "SIM"):
        # The coordinator integrates #346 with squash. The linked mandate is
        # the first commit of the PR, before synchronization of reader hashes.
        pr = get(ap, "pulls/346")
        need(pr["number"] == 346 and pr["merged"] is True and pr["base"]["ref"] == "main",
             "ADM open certification not integrated")
        integrated_revision(get, ap, ADM_PUBLICATION_PIN, pr["head"]["sha"])
        merge = pr["merge_commit_sha"]
        for revision in (pr["head"]["sha"], merge):
            need(read_text(get, ap, revision, ADM92_PATH)[1] == PROFILE_BLOBS["ADM"],
                 "ADM open certification content drift")
        need(prefix + ADM_PUBLICATION_PIN + "/" + ADM92_PATH in entry and
             read_text(get, ap, ADM_PUBLICATION_PIN, ADM92_PATH)[1] == PROFILE_BLOBS["ADM"],
             "ADM open certification pin drift")
        integrated_revision(get, ap, merge, main)
        witnesses[ADM92_PATH] = {"revision": ADM_PUBLICATION_PIN, "blob": PROFILE_BLOBS["ADM"],
                                 "integrated_witness": merge}
        for path in (MASTER, PAIR, PACE):
            row = policy["links"][path]
            need(row["revision"] == ADM_PAGES_REF and row["revision_ancestor_of_main"] is True
                 and row["blob"] == (ADM_PAGES_MASTER if path == MASTER else deps[path])
                 and row["same_content_as_main"] is (path != MASTER)
                 and row["status"] == ("SCOPED_COMPATIBLE_PREDECESSOR" if path == MASTER
                                       else "COMPATIBLE_CONTENT"), "ADM Pages witness mismatch")
        if member == "SIM":
            witness(ROOT + "v2.2/PROMPT_UNI.md", ADM_COMMON_PIN, PROFILE_BLOBS["UNI"])
            legacy = adm_sim_legacy(get, head_sha, entry, version="9.2")
            need("https://github.com/" + REPOS["PLAY"] + "/blob/" + PLAY_RUBRIC_REF + "/" + PROMPT in legacy
                 and read_text(get, REPOS["PLAY"], PLAY_RUBRIC_REF, PROMPT)[1] == PLAY_RUBRIC_BLOB,
                 "frozen Play rubric mismatch")
            witnesses["PLAY_RUBRIC"] = {"revision": PLAY_RUBRIC_REF, "blob": PLAY_RUBRIC_BLOB}
            witnesses["SIM_EXECUTOR"] = {"revision": ADM_SIM_LEGACY_REF, "blob": ADM_SIM_LEGACY_BLOB}
        else:
            need(policy["content_compatible"] is True, "missing Play macro amendment")
    elif member == "UNI":
        witness(ROOT + "v2.2/PROMPT_UNI.md", "3f0c0183a28bd8d76448b53004fa262cc0bd661f",
                PROFILE_BLOBS["UNI"])
        # MM110 delegates to pinned files on the coordinator, not local copies.
        message_path = "sistema-maestro/PROMPT_MAESTRO.md"
        message, digest = read_text(get, repo, head_sha, message_path)
        need(digest == tree[message_path], "UNI message identity mismatch")
        for path, item in witnesses.items():
            need(message.count(prefix + item["revision"] + "/" + path) ==
                 (1 if path == CURRENT_CUT else 2), "UNI message pin mismatch")
        need(prefix + UNI_V6_SAC + "/" + PACE in message, "UNI SAC pin mismatch")
        witnesses[PACE] = verify_supplementary_pin(get, member, PACE, UNI_V6_SAC, deps[PACE], main)
        need(tree.get(PACE) == deps[PACE] and tree.get(DIRECTIVE) == deps[DIRECTIVE],
             "UNI diagnostic or directive drift")
    elif member in ("LITE", "PLUS"):
        profile = prior["effective_profile"]
        need(profile["status"] == "EXACT_REVIEWED_MANDATE_CONTENT" and
             profile["local_revision"] == head_sha and profile["canonical_revision"] == main and
             profile["entry_blob"] == actual and profile["master_delta_review_required"] is True,
             "SCI M1-M6 or integrated check unavailable")
        row = policy["links"][PACE]
        need(row["revision_ancestor_of_main"] is True and row["blob"] == deps[PACE] and
             row["same_content_as_main"] is True and policy["local_macro_v12"] is True,
             "SCI pace mismatch")
    else:
        need(head_sha == main and policy["content_compatible"] is True, "wrong coordinator checkout")
        need(set(policy["links"]) == {MASTER, PACE}, "coordinator pin inventory mismatch")
        for path, item in policy["links"].items():
            need(item["revision"] == main and item["blob"] == deps[path] and
                 item["same_content_as_main"] is True and item["revision_ancestor_of_main"] is True
                 and item["status"] == "COMPATIBLE_CONTENT", "coordinator link mismatch")
    transitive = reconstruct_uni_transitive_deps(tree) if member == "UNI" else None
    return {"status": "INTEROPERABILITY_VERIFIED", "role": prior["role"], "license": prior["license"],
            "authority": "STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS",
            "review_profile": "STEM_22_" + member + "_SCOPED", "reviewed_entry_blob": actual,
            "canonical_revision": main, "local_revision": head_sha, "historical_review": prior,
            "reviewed_dependency_blobs": deps, "supplementary_links": witnesses,
            "transitive_dependencies": transitive,
            "local_authority_blobs": {p: tree[p] for p in sorted(set(LOCAL_AUTHORITY[member]) | set(CURRENT_LOCAL[member]))},
            "delta": CURRENT_DELTAS[member], "closure_authorized": False,
            "product_pass": False, "reuse_authorized": False, "dispatch_authorized": False,
            "publication_authorized": False, "changed_dependencies": [], "unverified_dependencies": []}


def reconcile_contracts(get, heads, branches, trees, canonical, policies, contracts):
    # No promotion by fallback after a failed check against an unrelated profile.
    integrations = {}
    for member, prior in list(contracts.items()):
        if (prior.get("status") != "REVIEW_REQUIRED" or
                prior.get("reason") != "canonical contract changed; review compatibility" or
                policies[member].get("entry_blob") != CURRENT_ENTRIES.get(member)):
            continue
        try:
            current = review_current_contract(get, member, heads, branches, trees, canonical,
                                              policies[member], prior, integrations)
            if "effective_profile" in prior:
                current["effective_profile"] = dict(prior["effective_profile"], master_delta_review_required=False)
            contracts[member] = current
        except Exception as exc:
            prior["successor_review_reason"] = provider_error_reason(exc)


def unique_fields(pairs):
    data = dict(pairs)
    need(len(data) == len(pairs), "duplicate native key")
    return data


def native_observations(member, branch, doc):
    """Project labels, never scores, from a complete product-specific series."""
    repo = REPOS[member]
    need(doc["repository"] == repo, "wrong native repository")
    ids = [f"STEM-{i:02d}" for i in range(1, 16)]
    if member in ("PLAY", "SIM"):
        need(type(doc["schema"]) is int and doc["schema"] == 1 and doc["authority"] ==
             "STEM_V22_COORDINATION_OBSERVATION_ONLY_NO_PASS", "wrong ADM authority")
        rows = doc["cells"]
        need([r["mechanism"] for r in rows] == ids, "invalid ADM series")
        need(all(r["estado_legacy"] in STATES and r["estado_vigencia"] in
                 ("VIGENTE", "REVALIDACION_PENDIENTE", "REABIERTO_POR_REGRESION",
                  "NO_VERIFICADO") for r in rows), "unknown ADM status")
        return {r["mechanism"]: {"legacy": r["estado_legacy"],
                                  "vigence": r["estado_vigencia"]} for r in rows}
    need(member in ("LITE", "PLUS") and doc["canonical_branch"] == branch
         and type(doc["schema_version"]) is int and doc["schema_version"] == 1, "wrong SCI branch or schema")
    records = doc["v2_reconciliation"]
    keys = [key for key in records if key.startswith("stem_sci_cells_")]
    need(len(keys) == 1, "ambiguous SCI series")
    series = records[keys[0]]
    need(series["product"] == repo and series["authority"] ==
         "STEM_EXECUTOR_OBSERVATION_ONLY_NO_PASS_NO_REUSE", "wrong SCI authority")
    prefix = "SL" if member == "LITE" else "SP"
    rows = series["cells"]
    need(set(rows) == {prefix + k[4:] for k in ids}, "invalid SCI series")
    result = {}
    for k in ids:
        row = rows[prefix + k[4:]]
        need(row["mechanism"] == k and row["state"] in STATES, "wrong SCI cell")
        result[k] = {"state": row["state"], "series": keys[0]}
    return result


def reconcile_profiles(get, heads, branches, trees, cells):
    """Use pinned reads only. No workflow search, dispatch or re-adjudication."""
    summarize_matrix(cells,heads,branches)
    for cell in cells:
        cell.pop("native_observation", None)
    profiles = {}
    # A reviewed blob on a different branch does not identify this consumer.
    canonical = {"AP": "main", "UNI": "curriculum/mm110", "PLAY": "main", "SIM": "main",
                 "LITE": "qa/syntax-audit-in625-a1", "PLUS": "qa/syntax-audit-in625-a1"}
    for name, expected in PROFILE_BLOBS.items():
        path = ROOT + "v2.2/PROMPT_" + name + ".md"
        actual = trees.get("AP", {}).get(path)
        profiles[name] = {"path": path, "expected": expected, "observed": actual,
                          "matched": bool(heads.get("AP")) and actual == expected}
    members = {}
    for member, entry in PROFILE_ENTRIES.items():
        science = member in ("LITE", "PLUS")
        profile = "SCI" if science else "UNI" if member == "UNI" else "ADM"
        path = SCI_PROMPT if science else PROMPT
        tree = trees.get(member, {})
        sha = heads.get(member)
        branch_ok = branches.get("AP") == canonical["AP"] and branches.get(member) == canonical[member]
        if science:
            branch_ok = branch_ok and branches.get("LITE") == branches.get("PLUS")
        aligned = bool(branch_ok and sha and tree.get(path) == entry and profiles[profile]["matched"]
                       and profiles["MAESTRO"]["matched"])
        info = members[member] = {
            "profile": profile, "checkout": sha, "entry_blob": tree.get(path),
            "branch": branches.get(member), "expected_branch": canonical[member],
            "branch_verified": branch_ok,
            "expected_entry": entry,
            "entry_path": path,
            "consumer_basis": {
                "ADM": ADM_PUBLICATION_PIN,
                "SCI": "ba4666a5089d04dafd6d1309e2ecab790452e775",
                "UNI": "3f0c0183a28bd8d76448b53004fa262cc0bd661f",
            }[profile] if tree.get(path) == entry else None,
            "master_basis": ((ADM_COMMON_PIN if profile == "ADM" else
                              UNI_V6_URL_PINS["sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md"][0]
                              if profile == "UNI" else ADM_V22_PIN)
                             if tree.get(path) == entry else None),
            "equivalence_authorized": False,
            "identity": "MATCHED" if aligned else "REVIEW_REQUIRED",
            "scope": {"ADM": "ADM_9_2_H_OPEN_C09", "SCI": "M1_M6_SAC",
                      "UNI": "UNI_9_2_U09_U10"}[profile],
        }
        if member == "UNI":
            continue
        path = NATIVE_SCI if science else NATIVE_ADM
        info["native_path"] = path
        try:
            if science:
                need(branches.get("LITE") and branches.get("LITE") == branches.get("PLUS"),
                     "SCI pointer mismatch")
            need(branch_ok, "wrong consumer or coordinator branch")
            need(sha and tree.get(path), "native source unavailable")
            raw, blob = read_text(get, REPOS[member], sha, path)
            need(blob == tree[path], "native tree mismatch")
            doc = json.loads(raw, object_pairs_hook=unique_fields)
            labels = native_observations(member, branches[member], doc)
            target = [c for c in cells if c["repository"] == REPOS[member]]
            need(all(c["head"] == sha for c in target), "stale cell")
            for c in target:
                c["native_observation"] = labels[c["stem"]]
            info.update(native="OBSERVED", source_blob=blob, count=len(labels))
        except Exception as exc:
            info.update(native="REVIEW_REQUIRED", reason=provider_error_reason(exc))
    return {"authority": "OBSERVATION_ONLY_NO_PASS_NO_REUSE", "dispatch_authorized": False,
            "coordinator": heads.get("AP"), "profiles": profiles, "members": members}


def matrix_cell_head(member, heads, branches):
    """Bind Academia_Play matrix cells to curriculum/mm110, not coordinator main."""
    if member == "AP":
        return heads.get("UNI")
    return heads.get(member)


def derive_cell(member,index,paths,trees,policy,obs,s19,head_sha):
    need(isinstance(index,int) and 1<=index<=15,"unsupported STEM mechanism index")
    scope,required,gap=(SCOPE[member][index-1] if index<=8
                        else EXTENDED_SCOPE[member][index-9])
    files={};missing=[]
    if member=="AP" and index>8:
        required=tuple("UNI:"+p for p in required)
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
    if member=="AP" and index==8 and obs:
        selection=obs.get("uni_work_selection",{})
        gap=UNI_WORK_ACTIONS.get(selection.get("action"),gap)
    return {"repository":REPOS[member],"stem":f"STEM-{index:02d}","scope":scope,"state":state,
            "head":head_sha,"observed_blobs":files,"missing_paths":missing,"evidence":obs if index in (5,6,8) else None,
            "policy":policy if index==1 else None,
            "historical_prs":[f"https://github.com/{REPOS[member]}/pull/{n}" for n in (PRS[member][index-1] if index<=8 else [])],
            "next_action":gap,"closure_authorized":False}

def summarize_cells(cells):
    expected={(repo,f"STEM-{i:02d}") for repo in REPOS.values() for i in range(1,9)}
    keys={(x["repository"],x["stem"]) for x in cells}
    need(len(cells)==len(keys)==40 and keys==expected,"incomplete or duplicate 40-cell inventory")
    need(all(x["state"] in STATES for x in cells),"invalid transversal state")
    counts=Counter(x["state"] for x in cells)
    return {k:counts[k] for k in STATES}

def summarize_matrix(cells, heads=None, branches=None):
    """Validate the 75-cell view while keeping the historical 40 series separate."""
    expected={(repo,f"STEM-{i:02d}") for repo in REPOS.values() for i in range(1,16)}
    keys={(x.get("repository"),x.get("stem")) for x in cells if isinstance(x,dict)}
    need(len(cells)==len(keys)==75 and keys==expected,"incomplete or duplicate 75-cell inventory")
    need(all(isinstance(x,dict) and x.get("repository") in REPOS.values() and x.get("state") in STATES for x in cells),"invalid or misattributed transversal cell")
    base=[x for x in cells if int(x["stem"].split("-")[1])<=8]
    extended=[x for x in cells if int(x["stem"].split("-")[1])>8]
    need(len(base)==40 and len(extended)==35,"matrix series partition mismatch")
    uni_consumer=None
    if heads is not None or branches is not None:
        need(isinstance(heads,dict) and isinstance(branches,dict),"incomplete branch identity inputs")
        uni_rows=[x for x in cells if x.get("repository")==REPOS["AP"]]
        need(len(uni_rows)==15,"UNI matrix row must contain exactly 15 cells")
        uni_head=heads.get("UNI")
        uni_branch=branches.get("UNI")
        need(isinstance(uni_head,str) and re.fullmatch(r"[0-9a-f]{40}",uni_head),
             "missing exact UNI consumer HEAD")
        need(isinstance(uni_branch,str) and uni_branch,
             "missing exact UNI consumer branch")
        need(all(x.get("head")==uni_head and x.get("branch")==uni_branch for x in uni_rows),
             "UNI matrix row is not bound to the current consumer branch/HEAD")
        uni_consumer={"repository":REPOS["AP"],"branch":uni_branch,
                      "expected_branch":"curriculum/mm110",
                      "coordinator_branch":branches.get("AP"),
                      "identity":"MATCHED" if branches.get("AP")=="main" and uni_branch=="curriculum/mm110" else "REVIEW_REQUIRED",
                      "head":uni_head,"cells":15}
    def counts(rows):
        c=Counter(x["state"] for x in rows)
        return {k:c[k] for k in STATES}
    result={"base_total":40,"extended_total":35,"total":75,
            "counts":counts(cells),"counts_base":counts(base),"counts_extended":counts(extended)}
    if uni_consumer is not None:
        result["uni_consumer"]=uni_consumer
    return result

def audit(get=get_json,adm=None,sci=None,uni=None,s19=None,uni_receipts=None):
    get=AuditReads(get)
    adm=adm or {};sci=sci or {};uni=uni or {};s19=s19 or {}
    heads={};branches={};trees={};policies={};errors={};runs={};metadata={};contracts={}
    # Resolve provider defaults and the bilateral scientific pointer, rather
    # than silently choosing one side if the pointers disagree.
    defaults={}
    for member,repo in REPOS.items():
        try:
            meta=get(repo,"")
            need(meta["full_name"]==repo,"repository identity mismatch")
            defaults[member]=meta["default_branch"];metadata[member]=meta
        except Exception as exc:errors[member]=provider_error_reason(exc)
    try:
        l,p=(resolve_science(get,REPOS[m],defaults[m]) for m in ("LITE","PLUS"))
        need(l==p,"SCI canonical pointer mismatch")
        branches.update(LITE=l,PLUS=p)
    except Exception as exc:errors["SCI_POINTER"]=provider_error_reason(exc)
    for member in ("AP","PLAY","SIM"):
        if member in defaults:branches[member]=defaults[member]
    branches["UNI"]="curriculum/mm110"
    for member,branch in branches.items():
        repo=REPOS["AP" if member=="UNI" else member]
        try:
            h=head(get,repo,branch);trees[member]=tree_at(get,repo,h);heads[member]=h
        except Exception as exc:
            errors[member]=provider_error_reason(exc)
            continue
        try:
            page=get(repo,"actions/runs?"+urlencode({"head_sha":h,"branch":branch,"per_page":100}))
            need(page["total_count"]==len(page["workflow_runs"]),"incomplete exact-head run page")
            runs[member]=[{k:r.get(k) for k in ("id","path","event","status","conclusion","run_attempt")} for r in page["workflow_runs"] if r.get("head_sha")==h and r.get("head_branch")==branch]
        except Exception as exc:
            # Unknown executions are not an empty run list.
            errors[member+"_RUNS"]=provider_error_reason(exc)
    if "AP" in heads:
        canonical={}
        for dest in dict.fromkeys((*REVIEWED_CANONICAL, *UNI_V6_DEPS)):
            try:
                _,blob=read_text(get,REPOS["AP"],heads["AP"],dest)
                need(trees["AP"].get(dest)==blob,"canonical contract tree identity drift")
                canonical[dest]=blob
            except Exception as exc:
                errors["CANONICAL_POLICY:"+dest]=provider_error_reason(exc)
        # Do not erase independent contracts when one canonical file is
        # unavailable. Each member still requires its complete scoped set.
        for member,h in heads.items():
            try:
                policies[member]=policy_check(get,member,REPOS["AP" if member=="UNI" else member],h,heads["AP"],canonical)
                contracts[member]=contract_review(get,member,h,heads["AP"],trees[member],canonical,policies[member],metadata["AP" if member=="UNI" else member])
                if member in SCI22_ENTRIES:
                    contracts[member]["effective_profile"]=sci22_identity(
                        get,member,h,heads["AP"],trees[member],trees["AP"])
            except Exception as exc:errors[member+"_POLICY"]=provider_error_reason(exc)
        reconcile_contracts(get, heads, branches, trees, canonical, policies, contracts)
    # Recheck the coordinator last: every consumer review depends on its
    # observed canonical revision, not just on the consumer head.
    for member in sorted(heads,key=lambda m:m=="AP"):
        h=heads[member]
        repo=REPOS["AP" if member=="UNI" else member]
        try:need(head(get,repo,branches[member])==h,"HEAD changed during observation")
        except Exception as exc:
            errors[member+"_HEAD"]=provider_error_reason(exc)
            heads.pop(member);trees.pop(member,None);policies.pop(member,None);runs.pop(member,None);contracts.pop(member,None)
    if not {"LITE", "PLUS"}.issubset(heads):
        for side in ("LITE", "PLUS"):
            if "historical_review" in contracts.get(side, {}):
                contracts[side] = contracts[side]["historical_review"]
                contracts[side]["successor_review_reason"] = "SCI bilateral snapshot incomplete"
    if "AP" not in heads:
        # Do not retain cross-repository compatibility claims from a rejected
        # coordinator snapshot. Independent native observations remain usable.
        for member in set(policies)|set(contracts):
            errors[member+"_CANONICAL_SNAPSHOT"]="canonical coordinator HEAD not verified"
        policies.clear()
        contracts.clear()
    runner=observe_play(heads['PLAY'],get,tree=trees['PLAY']) if 'PLAY' in heads else {'status':'UNKNOWN'}
    pilot_lineage={"status":"UNKNOWN","authority":"IDENTITY_ONLY_NO_PASS_NO_REUSE_NO_REDISTRIBUTION"}
    if "AP" in heads:
        try:
            fixture,_=read_text(get,REPOS["AP"],heads["AP"],ROOT+"arithmetic-pilot.json")
            raw,_=read_text(get,FROZEN_SOURCE["repository"],FROZEN_SOURCE["commit"],FROZEN_SOURCE["path"])
            pilot_lineage=verify_source_lineage(json.loads(fixture),raw.encode("utf-8"))
        except Exception as exc:
            pilot_lineage["reason"]=provider_error_reason(exc)
    # Report identity of existing consumer copies separately from native
    # execution and licensing. A divergent or missing fixture is not reusable.
    pilot_copies={}
    canonical_fixture=trees.get("AP",{}).get(ROOT+"arithmetic-pilot.json")
    for member in ("LITE","PLUS","PLAY","SIM"):
        if member not in heads:
            pilot_copies[member]={"status":"UNKNOWN"}
            continue
        actual=trees[member].get("qa/stem/arithmetic-pilot.json")
        status=("UNKNOWN" if not canonical_fixture else "MISSING" if not actual
                else "IDENTICAL_BYTES" if actual==canonical_fixture else "DIFFERENT_BYTES")
        pilot_copies[member]={"status":status,"head":heads[member],"blob":actual,
                             "canonical_blob":canonical_fixture,
                             "authority":"IDENTITY_ONLY_NO_PASS_NO_REUSE"}
    pilot_execution={"SIM":observe_sim_pilot(heads["SIM"],branches["SIM"],trees["SIM"],runs.get("SIM"),
        pilot_lineage,pilot_copies["SIM"],get,get_bytes) if "SIM" in heads else {"status":"UNKNOWN"}}
    pilot_execution["PLAY"]=(runner.get("pilot_execution",{"status":runner.get("status","UNKNOWN")})
        if pilot_lineage.get("status")=="HISTORICAL_LINEAGE_VERIFIED" and pilot_copies["PLAY"].get("status")=="IDENTICAL_BYTES"
        else {"status":"SOURCE_UNVERIFIED"})
    pilot_execution["LITE"]=observe_lite_history(heads["LITE"],branches["LITE"],trees["LITE"],runs.get("LITE"),
        pilot_lineage,pilot_copies["LITE"],get,get_bytes,tree_at) if "LITE" in heads else {"status":"UNKNOWN"}
    if "LITE" in heads:
        native=observe_lite_current(heads["LITE"],branches["LITE"],trees["LITE"],runs.get("LITE"),
            pilot_lineage,pilot_copies["LITE"],get,get_bytes)
        if native["status"]=="NATIVE_PILOT_EXECUTION_VERIFIED":
            pilot_execution["LITE"]=native|{"historical_observation":pilot_execution["LITE"]}
        else:pilot_execution["LITE"]["current_observation"]=native
    # A verified numeric suite is not a current contractual review or publication.
    scoring=pilot_execution["SIM"].get("scoring_evidence")
    if scoring and scoring.get("status")=="NATIVE_SCORING_ORACLE_VERIFIED":
        scoring["contract_status"]=("REVIEWED_PAIR_BLOB_MATCHES" if
            contracts.get("SIM",{}).get("status")=="INTEROPERABILITY_VERIFIED" and
            contracts["SIM"].get("closure_authorized", True) is True and
            trees.get("AP",{}).get(PAIR)==scoring["pair_contract_blob"] else "REVIEW_REQUIRED")
        scoring["publication_status"]="NOT_VERIFIED_BY_THIS_OBSERVER"
    publication_data={};capture_blob=None
    if "AP" in heads and RENDER_CAPTURE in trees["AP"]:
        try:
            raw,capture_blob=read_text(get,REPOS["AP"],heads["AP"],RENDER_CAPTURE)
            need(capture_blob==trees["AP"][RENDER_CAPTURE],"publication capture tree mismatch")
            publication_data=json.loads(raw)
        except Exception as exc:
            capture_blob=None
            errors["RENDER_CAPTURE"]=provider_error_reason(exc)
    publication={m:publication_match(publication_data,m,heads.get(m),pilot_execution.get(m,{})) for m in ("PLAY","SIM")}
    if scoring and scoring.get("status")=="NATIVE_SCORING_ORACLE_VERIFIED":
        scoring["publication_status"]=publication["SIM"]["status"]
    cells=[]
    extended_cells=[]
    for member in REPOS:
        obs=observation(member,heads.get(member),adm,sci,uni,s19,heads.get("UNI")) if heads.get(member) else None
        for index in range(1,16):
            cell_head=matrix_cell_head(member,heads,branches)
            cell=derive_cell(member,index,(),trees,policies.get(member),obs,s19,cell_head)
            cell["branch"]=branches["UNI"] if member=="AP" else branches.get(member)
            if index==1:
                review=contracts.get(member,{})
                cell["evidence"]=review
                # AP includes the separately governed curricular consumer.
                compatible=(review.get("status")=="INTEROPERABILITY_VERIFIED" and
                            review.get("closure_authorized", True) is True)
                if member=="AP":compatible=compatible and contracts.get("UNI",{}).get("status")=="INTEROPERABILITY_VERIFIED" and contracts["UNI"].get("closure_authorized",True) is True
                if compatible and not cell["missing_paths"]:
                    cell["state"]="IMPLEMENTADO"
                    cell["closure_authorized"]=True
                    cell["next_action"]="Revalidar revisión y licencias al cambiar contratos; sin permiso de redistribución ni PASS"
                elif review.get("reason"):
                    cell["next_action"]=review["reason"]+"; "+cell["next_action"]
            if member=="AP" and index==2:
                cell["evidence"]=pilot_lineage
            if member in pilot_copies and index==2:
                cell["evidence"]=pilot_copies[member] | {"native_execution":pilot_execution.get(member,{"status":"NOT_ADAPTED"})}
                if member in ("PLAY","SIM"):
                    scoped=adm_pilot_scope(member,pilot_execution.get(member,{}),contracts.get(member,{}),publication[member],cell["missing_paths"])
                    cell["evidence"]["scope_adjudication"]=scoped
                    adjudication=reviewed_adm_pilot_closure(member,heads.get(member),pilot_execution.get(member,{}),scoped,
                        capture_blob,trees.get("AP",{}))
                    cell["evidence"]["implementation_review"]=adjudication
                    if adjudication["closure_authorized"]:
                        cell["state"]="IMPLEMENTADO"
                        cell["closure_authorized"]=True
                        cell["next_action"]="Revalidar al cambiar SHA, contratos o evidencia; no extender a banco, motor general, aprendizaje o PASS"
                    elif scoped["status"]=="QA_SCOPE_EVIDENCE_RECONCILED":
                        cell["next_action"]="Revisar evidencia de sucesor y publicación externa sin transferir la decisión anterior"
            if member=="PLAY" and index==4:
                cell["evidence"]=runner
                if runner.get("status")=="PRIMARY_EXECUTION_VERIFIED" and runner.get("head")==heads.get("PLAY") and not cell["missing_paths"]:
                    cell["state"]="IMPLEMENTADO"
                    cell["closure_authorized"]=True
                    cell["next_action"]="Conservar verificación M0 y reevaluar ante cambios; otras suites independientes"
            if member=="AP" and index==5:
                apply_uni_receipt_closure(cell,uni_receipts)
            if member=="AP" and index in (1,2,3,4,6,8):
                apply_uni_base_closure(cell,index,trees)
            if member=="AP" and index==7:
                apply_uni_stem07_closure(cell,trees.get("UNI",{}))
            if member=="AP" and index>8:
                apply_uni_extended_closure(cell,index,trees)
            (extended_cells if index>8 else cells).append(cell)
    matrix=summarize_matrix(cells+extended_cells,heads,branches)
    report = {"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","observed_at":datetime.now(timezone.utc).isoformat(),
            "heads":heads,"branches":branches,"current_runs_reported":runs,"policy_checks":policies,"errors":errors,
            "provider_reads":get.metrics(),
            "runner_evidence":runner,"contract_reviews":contracts,"pilot_lineage":pilot_lineage,"pilot_copies":pilot_copies,"pilot_execution":pilot_execution,"cells":cells,"counts":summarize_cells(cells),"extended_cells":extended_cells,"matrix_75":matrix,"closure":"OPEN",
            "limits":"Live blobs, policy identity, provider run metadata and reused native captures; not proof of all local acceptance, license, checkout/log or publication obligations. Historical PR pointers do not confer closure."}
    report["reconciliation"]=reconcile_profiles(get, heads, branches, trees, cells+extended_cells)
    report["provider_reads"]=get.metrics()
    return report

if __name__=="__main__":
    print(json.dumps(audit(adm=observed_payload("stem-adm-observation.json"),sci=observed_payload("stem-sci-observation.json"),
                           uni=observed_payload("stem-branch-observation.json"),s19=observed_payload("stem-s19-recovery.json"),
                           uni_receipts=observed_payload("stem-uni-receipts.json")),ensure_ascii=False,indent=2))
