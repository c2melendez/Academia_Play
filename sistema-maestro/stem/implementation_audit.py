"""STEM transversal implementation audit, read-only, not a certification ledger.
Reuse native captures; resolve exact repository trees and pinned policy content.
A cell is never closed by a filename, historical PR, or green workflow alone.
"""
import base64
from copy import deepcopy
from http.client import RemoteDisconnected
import hashlib
import json
import re
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlencode
import adm_stem08
import adm_stem15
import adm_stem09
from adm_evidence import get_json,need,SHA,provider_error_reason
from runner_evidence import observe_play,observe_sim
from pilot import FROZEN_SOURCE, verify_source_lineage, observe_sim_pilot, observe_lite_history, observe_lite_current
from adm_evidence import get_bytes, capture_envelope, checked_projection, checked_native_role, ADM_TARGETS, SCOPE as ADM_SCOPE, read_archive, unique, HEX
from pace import sac_from_pace, when
from s19_recovery import FOCUSED_FAMILIES, FOCUSED_NEW, FOCUSED_OLD, FOCUSED_EXPORT_SUCCESSOR, FOCUSED_RECEIPT_PINS, FOCUSED_PENDING_SUCCESSOR, digest_ids

REPOS={"LITE":"c2melendez/precision-lab-lite","PLUS":"c2melendez/precision-lab-plus",
       "AP":"c2melendez/Academia_Play","PLAY":"c2melendez/desafio-gramatical","SIM":"c2melendez/academia-paa-phuma"}
ROOT="sistema-maestro/stem/"
MASTER=ROOT+"PROMPT_MAESTRO_STEM.md"
PACE=ROOT+"pace.py"
PAIR=ROOT+"PHUMA_PAIR_MASTER.md"
PROMPT="PROMPT_EJECUTOR_REPOSITORIO.md"
SCI_PROMPT="qa/certification/CONTINUATION_PROMPT.md"
# §10 pins the UNI v6.1 profile to the exact current curricular consumer tree.
# Reviewed 2026-12-28 (STEM-01): current entry, Mensaje 0, local authorities,
# and linked v2.2 profile revisions. These pins establish interoperability
# only; they do not grant product PASS, REUSE, publication, or redistribution.
UNI_V6_ENTRY = "0e3f6fa65c290a9e2452acc4fc1642d6ee89f691"
UNI_V6_COORDINATOR = "372cce2ff1d16cc8c06756ad954c654c74bf1dcf"
UNI_V6_SAC = "3aca6670c7986604ca678615f426fb47b644c4ce"
UNI_V6_DEPS = {
    ROOT + "v2/PROMPT_MAESTRO.md": (UNI_V6_COORDINATOR, "de8dc8c90c4afc9d36c3df5ccc8db3a34de5c3ba"),
    ROOT + "v2/PROMPT_UNI.md": (UNI_V6_COORDINATOR, "6fcc91f8c096c63ed52ea19ba68c24f139d20a3f"),
    PACE: (UNI_V6_SAC, "b1f1ab0c195d565b355eccb407c5b22665915333"),
}
UNI_V6_LOCAL = {
    PROMPT: UNI_V6_ENTRY,
    "sistema-maestro/PROMPT_MAESTRO.md": "dd9293a1ed7c81acb113382a3e1a9894f3007b9d",
    "sistema-maestro/AGENTS.md": "2ff7906e6d48fecf1789fb89b88b64345cdd3421",
    "sistema-maestro/CONSTITUCION.md": "5f5f6352b97dc269071190424a623dcb92c7342c",
    "sistema-maestro/RUNBOOK.md": "3d4bfc2d6949b8414c3efd7f54835f9c7892dcd0",
    "sistema-maestro/GATES.md": "f246e41afddc9461d0887150cdb4db2a74262519",
    "sistema-maestro/stem/DIRECTIVA.md": "2febdafec6d3988d66997a341399711656bad6e0",
    "sistema-maestro/stem/PROMPT_MAESTRO_STEM.md": "e98271654a5845601983885632c8dfa055d4b687",
}
UNI_V6_URL_PINS = {
    "sistema-maestro/stem/v2.2/PROMPT_UNI.md": (
        "3f0c0183a28bd8d76448b53004fa262cc0bd661f", "b011ba803906ba32d301e6c7b9d823b4778b96f7"),
    "sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md": (
        "8aff410afff5af46d06b8ad1d13fecd74741c6f0", "9d51faebfd4384e48a45d92dbbb5e9ada18c7552"),
}
# The linked coordinator master is now integrated at the exact reviewed revision.
UNI_V6_URL_WITNESSES = {}
# Explicit source -> direct dependency graph for the UNI v6.1 consumer.
# The complete closure is eight nodes; AGENTS.md is local authority but not
# transitively referenced by the entry or Mensaje 0.
UNI_V6_TRANSITIVE_DEPS = {
    PROMPT: ("sistema-maestro/PROMPT_MAESTRO.md", "sistema-maestro/CONSTITUCION.md",
             "sistema-maestro/RUNBOOK.md", "sistema-maestro/GATES.md"),
    "sistema-maestro/PROMPT_MAESTRO.md": (
        "sistema-maestro/stem/v2/PROMPT_UNI.md",
        "sistema-maestro/stem/v2/PROMPT_MAESTRO.md",
        "sistema-maestro/stem/pace.py",
    ),
}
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

_ALL_UNI_EXPECTED_BLOBS = {
    **UNI_V6_LOCAL,
    **{path: blob for path, (_, blob) in UNI_V6_DEPS.items()},
}
UNI_V6_TRANSITIVE_BLOBS = {
    path: _ALL_UNI_EXPECTED_BLOBS[path] for path in _uni_transitive_closure_nodes()
}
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
    # One replay of the exact GET per logical read, with an audit-wide bound.
    # Never retry HTTP statuses, permissions, invalid evidence or failed CI.
    MAX_TRANSIENT_READ_RETRIES=3

    def __init__(self,get):
        self.get=get
        self.cache={}
        self.logical_requests=0
        self.provider_requests=0
        self.transient_read_retries=0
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
        try:
            result=self.get(repo,path)
        except RemoteDisconnected:
            if self.transient_read_retries>=self.MAX_TRANSIENT_READ_RETRIES:
                raise
            self.transient_read_retries+=1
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
                "transient_read_retries":self.transient_read_retries,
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
    if member=="SIM" and blob in (ADM_PAGES_SIM_ENTRY,ADM_V22_LOCAL["SIM"][PROMPT],ADM92_LOCAL["SIM"][PROMPT]):
        try:
            if blob==ADM_PAGES_SIM_ENTRY:adm_sim_legacy(get,sha,text)
            else:adm_sim_legacy(get,sha,text,version="9.2" if blob==ADM92_LOCAL["SIM"][PROMPT] else "2.2")
            local_macro=True
        except Exception:
            local_macro=False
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
            scoped=dest==MASTER and scoped_master_predecessor(member,canonical,linked_blob)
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

# AP #120: reviewed exact SCI-only addition to MASTER.
# Coordinator and SCI still require separate review.
SCI_V13_REF="51fe2d77b6b5fe0d4a04530dddd40fa43c9ef34d"
SCI_V13_MASTER="301b7d9a7d186be9aaf6ef02a06cc9f0cff1f5f4"

# Scoped review of the integrated ADM v1.11 / Pages operational contract
# (coordinator 4b81f5c9). Play bc4aa5df consumes this revision, not the
# inactive v2.1 migration candidate. Other members require their own review.
ADM_PAGES_REF="4b81f5c9c0b20b1fa1f68a5def30b14c11750cfe"
ADM_PAGES_MASTER="53dc626dad55facd0b2447f6302a3e44139d168f"
ADM_PAGES_PAIR="6bb86ebbed09c158dce79d75492f47dbdd502ad5"
ADM_PAGES_PACE="b1f1ab0c195d565b355eccb407c5b22665915333"
ADM_PAGES_PLAY_ENTRY="3a96bf4e032850f0c952acdcb57fd86d1a644d22"
ADM_PAGES_PLAY_RDG_SUCCESSOR="eeb809d56c12cde97cfcfd77f0ff5c303fb8551b"
ADM_PAGES_PLAY_AUTHORITY={
    "docs/Sistema_modulos_Academia_PHUMA_Play_v7_6.md":"722197c1df8fbb55dfc20fff6d0d073d057fb888",
    "qa/certification/rdg/README.md":ADM_V19_PLAY_RDG,
}


# PAA #268 keeps the v1.11 native executor operative while the v2.1
# profile remains a candidate. Review these two authorities separately.
ADM_PAGES_SIM_ENTRY="88d3549aa8866c50d90c2ccee30859c57f419a35"
ADM_SIM_LEGACY_REF="68a90fe98960736c01f0f2c5b2c02536ee538f5f"
ADM_SIM_LEGACY_BLOB="7f3c921a619b2322204cee481611bb50f683deb9"
ADM_PAGES_SIM_AUTHORITY={
    "scripts/qa-module.mjs":"096f7c534220dcf979e8bebe99a914bafa3c37f5",
    "qa/certification/contracts/ADM-SIM-EXAM-001_v1.0.json":"b26b3e523c7f1bae63496100a7c8799870192a21",
    "tests/stem-v21-authority-precedence.test.js":"c2d64031d613aafe2c6c0ea790b3a5636164302e",
}
ADM_SIM_CANDIDATE_DEPS={
    ROOT+"v2/PROMPT_MAESTRO.md":("372cce2ff1d16cc8c06756ad954c654c74bf1dcf","de8dc8c90c4afc9d36c3df5ccc8db3a34de5c3ba"),
    ROOT+"v2/PROMPT_ADM.md":("71f3b17fc27d2d28fdc274918f0e204afd662229","015aca02f44c3a523fbee03956a1285164f44a68"),
    ROOT+"v2/PROMPT_UNI.md":("372cce2ff1d16cc8c06756ad954c654c74bf1dcf","6fcc91f8c096c63ed52ea19ba68c24f139d20a3f"),
}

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

def review_adm_sim_pages(get,sha,main_sha,tree,canonical,policy,result):
    need(policy.get("entry_blob")==ADM_PAGES_SIM_ENTRY==tree.get(PROMPT),"PAA guarded entry changed")
    need(policy.get("content_compatible") is True,"PAA operative pin incompatible")
    need(all(tree.get(p)==b for p,b in ADM_PAGES_SIM_AUTHORITY.items()),"PAA native authority changed")
    need(all(p in tree for p in LOCAL_AUTHORITY["SIM"]),"PAA local authority or continuity missing")
    need(result["license"]["status"]=="UNDECLARED_RESTRICTED","license declaration requires scope review")
    text,actual=read_text(get,REPOS["SIM"],sha,PROMPT)
    need(actual==ADM_PAGES_SIM_ENTRY,"PAA local entry identity drift")
    legacy=adm_sim_legacy(get,sha,text)
    expected={MASTER:ADM_PAGES_MASTER,PAIR:ADM_PAGES_PAIR,PACE:ADM_PAGES_PACE,
              DIRECTIVE:REVIEWED_CANONICAL[DIRECTIVE],PAIR_SOURCES:REVIEWED_CANONICAL[PAIR_SOURCES]}
    need(set(policy["links"])=={MASTER,PAIR,PACE},"PAA operative pin inventory incomplete")
    for dest,digest in expected.items():
        need(canonical.get(dest)==digest,"PAA operative dependency changed: "+dest)
        if dest in (MASTER,PAIR,PACE):
            row=policy["links"][dest]
            need(row.get("revision")==ADM_PAGES_REF and row.get("blob")==digest and
                 row.get("same_content_as_main") is True and row.get("revision_ancestor_of_main") is True,
                 "PAA operative pin identity mismatch: "+dest)
    candidate={}
    for dest,(ref,digest) in ADM_SIM_CANDIDATE_DEPS.items():
        refs=re.findall(r"https://github\.com/c2melendez/Academia_Play/blob/([0-9a-f]{40})/"+re.escape(dest)+r"(?![A-Za-z0-9_.-])",text)
        need(refs==[ref],"PAA candidate pin changed or ambiguous: "+dest)
        need(canonical.get(dest)==digest,"PAA candidate dependency changed: "+dest)
        candidate[dest]=verify_supplementary_pin(get,"SIM",dest,ref,digest,main_sha)
        candidate[dest]["scope"]="CANDIDATE_IDENTITY_ONLY_NO_ACTIVATION"
    extras={}
    for dest,digest in EXTRA_LINKS["SIM"].items():
        refs=re.findall(r"https://github\.com/c2melendez/Academia_Play/blob/([0-9a-f]{40})/"+re.escape(dest)+r"(?![A-Za-z0-9_.-])",text)
        need(len(refs)==1,"PAA supplementary pin missing or ambiguous")
        extras[dest]=verify_supplementary_pin(get,"SIM",dest,refs[0],digest,main_sha)
    need("https://github.com/c2melendez/desafio-gramatical/blob/"+PLAY_RUBRIC_REF+"/"+PROMPT in legacy,
         "PAA inherited frozen sibling rubric missing")
    _,rubric=read_text(get,REPOS["PLAY"],PLAY_RUBRIC_REF,PROMPT)
    need(rubric==PLAY_RUBRIC_BLOB,"PAA inherited frozen sibling rubric changed")
    extras["PLAY_RUBRIC"]={"revision":PLAY_RUBRIC_REF,"blob":rubric,"scope":"FROZEN_V8_RUBRIC_NOT_BANK_OR_PASS"}
    result.update(status="INTEROPERABILITY_VERIFIED",review_profile="ADM_SIM_PAGES_OPERATIVE_EXACT",
                  reviewed_entry_blob=ADM_PAGES_SIM_ENTRY,migration_v21_activated=False,
                  operative_executor={"revision":ADM_SIM_LEGACY_REF,"blob":ADM_SIM_LEGACY_BLOB,
                                      "scope":"OPERATIVE_AUTHORITY_WITH_PAGES_OVERRIDE"},
                  reviewed_dependency_blobs=expected,changed_dependencies=[],unverified_dependencies=[],
                  local_authority_blobs={p:tree[p] for p in LOCAL_AUTHORITY["SIM"]},
                  reviewed_authority_blobs=dict(ADM_PAGES_SIM_AUTHORITY),
                  candidate_pins=candidate,supplementary_links=extras)
    return result


# Exact ADM authority successor reviewed at owner cut #295. Candidate pins
# survive a squash merge only through the exact integrated content witness.
# This profile verifies interoperability only; v2.2 activation is separate.
ADM_V22_MASTER="6023acff082de404bb2eedd234bea9c3b0c3f95a"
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
ADM_V22_LOCAL={
    "PLAY":{PROMPT:"78b2b082b9c24b155bc41d15b76d2b8401375c3d",
            "docs/Sistema_modulos_Academia_PHUMA_Play_v7_6.md":"780feae49798b16b4d25875f540cc1b62d35a57c",
            "qa/certification/rdg/README.md":ADM_PAGES_PLAY_RDG_SUCCESSOR,
            "docs/CORTE_STEM_2026-12-14.md":"f72e53766100331405b98655fdb7d76766a53cc5"},
    "SIM":{PROMPT:"bac098c5e383aaae035493254bdad8cd4c755369",
           **ADM_PAGES_SIM_AUTHORITY,
           "tests/stem-v21-authority-precedence.test.js":"1034c4d8cbd91f84ae47b06b922cf7729ecbe9bf",
           "docs/CORTE_STEM_2026-12-14.md":"fd505ef57905ec9d0632301605aa00abb159c8d2"},
}

# ADM-only successor. Preserve the original owner cut for historical replays
# and the shared STEM/SCI pins. A moving branch is never a witness.
ADM92_PIN="d0243b23062501f4843d465c1993882016d3919c"
ADM92_PRIOR=("8b571dc16ec8e5d478b83da072f26a9d22174495","8b80794a11516a23f13d7834929d5923a3cc765e")
ADM92_PATH=ROOT+"v2.2/PROMPT_ADM.md"
ADM92_BLOB="76afa7af3d343b5ca22f43ecd700d584d3aca631"
ADM92_LOCAL={
    "PLAY":{**ADM_V22_LOCAL["PLAY"],PROMPT:"ff08d5c5ce6e5ffee5ffef7b10f2b42057b1ee18",
            "docs/Sistema_modulos_Academia_PHUMA_Play_v7_6.md":"e102a842975f8e66b861e35126a4117120745149"},
    "SIM":{**ADM_V22_LOCAL["SIM"],PROMPT:"231a60549e57630852e8df327e2149dbf0eaf80a",
           "scripts/qa-module.mjs":"0f0a1c255b0230b823329784e1bf024e2a84211f",
           "tests/stem-v21-authority-precedence.test.js":"7d2da0ccb7439155e55fb8e1b7dec0cced3d07a1"},
}

def review_adm_v22_cut(get,member,sha,main_sha,tree,canonical,policy,result):
    """Reconcile the reviewed operative predecessors and owner amendment.
    Never identify the inactive v2.2 candidate as active local authority.
    """
    successor=policy.get("entry_blob")==ADM92_LOCAL[member][PROMPT]
    local=(ADM92_LOCAL if successor else ADM_V22_LOCAL)[member]
    need(policy.get("entry_blob")==local[PROMPT] and all(tree.get(p)==b for p,b in local.items()),
         "ADM v2.2 local authority not integrated or changed")
    need(all(p in tree for p in LOCAL_AUTHORITY[member]),"ADM local continuity or authority missing")
    need(result["license"]["status"]=="UNDECLARED_RESTRICTED","license declaration requires scope review")
    need(policy.get("content_compatible") is True,"ADM v2.2 operative pins incompatible")
    expected={MASTER:ADM_V22_MASTER,PAIR:ADM_PAGES_PAIR,PACE:ADM_PAGES_PACE,
              DIRECTIVE:REVIEWED_CANONICAL[DIRECTIVE],PAIR_SOURCES:REVIEWED_CANONICAL[PAIR_SOURCES]}
    need(set(policy["links"])=={MASTER,PAIR,PACE},"ADM operative pin inventory incomplete")
    checks={}
    for dest,b in expected.items():
        need(canonical.get(dest)==b,"ADM operative dependency changed: "+dest)
        if dest in (MASTER,PAIR,PACE):
            row=policy["links"][dest]
            linked=ADM_PAGES_MASTER if dest==MASTER else b
            need(row.get("revision")==ADM_PAGES_REF and row.get("blob")==linked and
                 row.get("revision_ancestor_of_main") is True and
                 row.get("same_content_as_main") is (dest!=MASTER) and
                 row.get("status")==("SCOPED_COMPATIBLE_PREDECESSOR" if dest==MASTER else "COMPATIBLE_CONTENT"),
                 "ADM operative pin identity mismatch: "+dest)
            checks[dest]=dict(row)
    # The PR head is not a main ancestor after squash. Authenticate the
    # precise PR/merge identity and the integrated tree witness instead.
    pr=get(REPOS["AP"],"pulls/295")
    need(pr.get("number")==295 and pr.get("merged") is True and
         pr.get("head",{}).get("sha")==ADM_V22_PIN and
         pr.get("base",{}).get("ref")=="main" and pr.get("merge_commit_sha")==ADM_V22_INTEGRATED,
         "ADM owner cut integration identity mismatch")
    if main_sha!=ADM_V22_INTEGRATED:
        need(get(REPOS["AP"],"compare/"+ADM_V22_INTEGRATED+"..."+main_sha)["merge_base_commit"]["sha"]==ADM_V22_INTEGRATED,
             "ADM owner cut not integrated in current coordinator")
    repo=REPOS[member]
    text,actual=read_text(get,repo,sha,PROMPT)
    need(actual==local[PROMPT],"ADM local entry identity drift")
    legacy=adm_sim_legacy(get,sha,text,version="9.2" if successor else "2.2") if member=="SIM" else None
    paths={p:b for p,b in ADM_V22_DEPS.items() if member=="SIM" or p!=ADM_V22_UNI}
    candidate={}
    if successor:
        paths[ADM92_PATH]=ADM92_BLOB
    for dest,b in paths.items():
        refs=re.findall(r"https://github\.com/c2melendez/Academia_Play/blob/([^/\s)]+)/"+re.escape(dest)+r"(?![A-Za-z0-9_.-])",text)
        count=2 if member=="SIM" and dest in (ROOT+"v2.2/PROMPT_MAESTRO.md",ROOT+"v2.2/PROMPT_ADM.md") else 1
        if successor and dest==ADM92_PATH:
            need(refs==[ADM92_PIN]*count,"ADM §9.2 pin changed or ambiguous")
            _,pinned=read_text(get,REPOS["AP"],ADM92_PIN,dest)
            _,current=read_text(get,REPOS["AP"],main_sha,dest)
            need(canonical.get(dest)==pinned==current==ADM92_BLOB,"ADM §9.2 witness mismatch")
            need(read_text(get,REPOS["AP"],ADM92_PRIOR[0],dest)[1]==ADM92_PRIOR[1],"ADM §9.2 predecessor drift")
            for rev in (ADM_V22_PIN,ADM_V22_INTEGRATED):
                need(read_text(get,REPOS["AP"],rev,dest)[1]==ADM_V22_DEPS[dest],"ADM predecessor drift")
            candidate[dest]={"revision":ADM92_PIN,"blob":b,"integrated_witness":main_sha,
                             "scope":"ADM_9_2_CONTENT_ONLY_NO_PRODUCT_PASS"}
            continue
        need(refs==[ADM_V22_PIN]*count,"ADM candidate pin changed or ambiguous: "+dest)
        need(canonical.get(dest)==b,"ADM candidate dependency changed: "+dest)
        _,pinned=read_text(get,REPOS["AP"],ADM_V22_PIN,dest)
        _,integrated=read_text(get,REPOS["AP"],ADM_V22_INTEGRATED,dest)
        need(pinned==integrated==b,"ADM candidate integrated witness differs: "+dest)
        candidate[dest]={"revision":ADM_V22_PIN,"blob":b,"integrated_witness":ADM_V22_INTEGRATED,
                         "scope":"CANDIDATE_IDENTITY_AND_OWNER_CUT_ONLY_NO_ACTIVATION"}
    extras={}
    for dest,b in EXTRA_LINKS[member].items():
        refs=set(re.findall(r"https://github\.com/c2melendez/Academia_Play/blob/([0-9a-f]{40})/"+re.escape(dest)+r"(?![A-Za-z0-9_.-])",text))
        need(len(refs)==1,"ADM supplementary pin missing or ambiguous")
        extras[dest]=verify_supplementary_pin(get,member,dest,next(iter(refs)),b,main_sha)
    if member=="SIM":
        need("https://github.com/c2melendez/desafio-gramatical/blob/"+PLAY_RUBRIC_REF+"/"+PROMPT in legacy,
             "PAA inherited frozen sibling rubric missing")
        _,rubric=read_text(get,REPOS["PLAY"],PLAY_RUBRIC_REF,PROMPT)
        need(rubric==PLAY_RUBRIC_BLOB,"PAA inherited frozen sibling rubric changed")
        extras["PLAY_RUBRIC"]={"revision":PLAY_RUBRIC_REF,"blob":rubric,"scope":"FROZEN_V8_RUBRIC_NOT_BANK_OR_PASS"}
        result["operative_executor"]={"revision":ADM_SIM_LEGACY_REF,"blob":ADM_SIM_LEGACY_BLOB,
                                      "scope":"OPERATIVE_AUTHORITY_WITH_OWNER_CUT"}
    result.update(status="INTEROPERABILITY_VERIFIED",review_profile="ADM_"+member+("_V22_92_EXACT" if successor else "_V22_OWNER_CUT_EXACT"),
                  reviewed_entry_blob=local[PROMPT],migration_v21_activated=False,migration_v22_activated=False,
                  reviewed_dependency_blobs=expected|paths,changed_dependencies=[],unverified_dependencies=[],
                  dependency_checks=checks,scope_compatible_dependencies=[MASTER],
                  local_authority_blobs={p:tree[p] for p in LOCAL_AUTHORITY[member]},
                  reviewed_authority_blobs=dict(local),candidate_pins=candidate,supplementary_links=extras,
                  owner_cut={"pr":295,"candidate":ADM_V22_PIN,"integrated":ADM_V22_INTEGRATED,
                             "authority":"EXACT_OWNER_AMENDMENT_NO_PRODUCT_PASS_NO_REUSE"})
    return result


def sci_v13_independent_scope(member,canonical):
    return member in ("PLAY","SIM","UNI") and canonical.get(MASTER)==SCI_V13_MASTER

def adm_v19_unaffected_master(member,canonical,linked_blob):
    return (member in ("LITE","PLUS","UNI") and
            canonical.get(MASTER)==ADM_V19_MASTER and linked_blob==SCI_SUCCESSOR_MASTER)

def scoped_master_predecessor(member,canonical,linked_blob):
    return ((member in ("PLAY","SIM") and canonical.get(MASTER)==ADM_V22_MASTER and linked_blob==ADM_PAGES_MASTER) or
            adm_v19_unaffected_master(member,canonical,linked_blob) or
            (sci_v13_independent_scope(member,canonical) and
             (linked_blob==ADM_V19_MASTER or
              (member=="UNI" and linked_blob==SCI_SUCCESSOR_MASTER))))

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


# Native SCI v1.3 mandate is a distinct dependency: identical bytes do not
# cure stale MASTER/PACE references, nor prove local scientific acceptance.
SCI_MANDATE_PATH="qa/certification/PROMPT_SCI.md"
SCI_MANDATE_CANONICAL=ROOT+"PROMPT_SCI.md"
SCI_MANDATE_BLOB="e638abace62a0cb3849995e0345453ca2a6f4c39"

# Owner decision 2026-12-16. Normative version and adapter readiness are independent.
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

def sci_mandate_identity(get,member,sha,main_sha,tree):
    result={"status":"REVIEW_REQUIRED","authority":"STEM_01_MANDATE_IDENTITY_ONLY_NO_PRODUCT_PASS_NO_REUSE"}
    try:
        need(member in ("LITE","PLUS"),"not SCI")
        _,local=read_text(get,REPOS[member],sha,SCI_MANDATE_PATH)
        _,master=read_text(get,REPOS["AP"],main_sha,SCI_MANDATE_CANONICAL)
        need(local==tree.get(SCI_MANDATE_PATH)==master==SCI_MANDATE_BLOB,"SCI mandate differs or not reviewed")
        return result|{"status":"EXACT_REVIEWED_MANDATE_CONTENT","local_blob":local,
                       "canonical_blob":master,"local_revision":sha,"canonical_revision":main_sha}
    except Exception as exc:
        return result|{"reason":provider_error_reason(exc)}


def reconstruct_uni_transitive_deps(tree):
    """Reconstruct UNI v6.1's transitive dependency closure from the reviewed graph."""
    graph, visited, missing, mismatched = {}, set(), set(), set()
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
    """Verify exact v2.2 URL pins, using an integrated exact-content witness when needed."""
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


def review_uni_v6(get, head_sha, main_sha, tree, canonical, policy, result, coordinator_tree=None):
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
    transitive = reconstruct_uni_transitive_deps(tree)
    need(transitive["complete"], "UNI v6 transitive dependency incomplete: missing=" +
         str(transitive["missing"]) + " mismatched=" + str(transitive["mismatched"]))
    url_links = verify_uni_url_pins(get, main_sha, policy)
    result.update(status="INTEROPERABILITY_VERIFIED", review_profile="UNI_V6_EXACT_SCOPE",
                  reviewed_entry_blob=UNI_V6_ENTRY, local_authority_blobs=dict(UNI_V6_LOCAL),
                  supplementary_links=links, transitive_dependencies=transitive,
                  uni_v2_2_links=url_links)
    tracked = (set(UNI_V6_LOCAL) | set(CURRENT_LOCAL["UNI"]) | set(UNI_V6_DEPS)
               | set(UNI_BOUNDARY_OBSERVED) | {PROMPT, "sistema-maestro/PROMPT_MAESTRO.md"})
    result["dependency_boundary"] = uni_dependency_boundary(tree, coordinator_tree or {}, head_sha, tracked)
    return result


def contract_review(get,member,sha,main_sha,tree,canonical,policy,meta,coordinator_tree=None):
    result={"status":"REVIEW_REQUIRED","role":ROLES[member],"license":license_scope(tree,meta),
            "reviewed_entry_blob":REVIEWED_ENTRIES[member],"canonical_revision":main_sha,
            "authority":"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS"}
    if member in ("LITE","PLUS") and canonical.get(MASTER)==SCI_V13_MASTER:
        result["sci_mandate_identity"]=sci_mandate_identity(get,member,sha,main_sha,tree)
    try:
        if member in ADM_V22_LOCAL and policy.get("entry_blob") in (ADM_V22_LOCAL[member][PROMPT],ADM92_LOCAL[member][PROMPT]):
            return review_adm_v22_cut(get,member,sha,main_sha,tree,canonical,policy,result)
        if member == "UNI" and policy.get("profile") == "UNI_V6":
            return review_uni_v6(get, sha, main_sha, tree, canonical, policy, result, coordinator_tree)
        if member=="SIM" and policy.get("entry_blob")==ADM_PAGES_SIM_ENTRY:
            return review_adm_sim_pages(get,sha,main_sha,tree,canonical,policy,result)
        scoped=CONTRACT_PATHS[member]
        sci_v13_scoped=sci_v13_independent_scope(member,canonical)
        # AP consumes the actual integrated SCI delta, unlike the independent
        # ADM/UNI readers that retain an exact predecessor. Its local entry
        # and native authority must still match the complete reviewed profile.
        ap_v13=member=="AP" and canonical.get(MASTER)==SCI_V13_MASTER
        master_v19=canonical.get(MASTER)==ADM_V19_MASTER or sci_v13_scoped or ap_v13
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
            reviewed[MASTER]=SCI_V13_MASTER if ap_v13 else ADM_V19_MASTER if master_v19 else SCI_SUCCESSOR_MASTER
            if adm_uni and PAIR in scoped:
                reviewed[PAIR]=ADM_V19_PAIR if adm_v19 else ADM_V18_PAIR if adm_v18 else ADM_SUCCESSOR_PAIR
            result["reviewed_entry_blob"]=successor["entry"]
            result["review_profile"]="AP_SCI_V13_ADM_V19_EXACT" if ap_v13 else "ADM_V19_EXACT_SUCCESSOR" if adm_v19 else "ADM_V18_EXACT_SUCCESSOR" if adm_v18 else ("SCI_PREVENTION_EXACT_SUCCESSOR" if sci else "ADM_UNI_EXACT_SUCCESSOR")
            if master_v19 and member in ("LITE","PLUS","UNI"):
                result["master_scope"]={"authority":"EXACT_ADM_ONLY_APPEND_NO_PRODUCT_PASS",
                                        "predecessor_blob":SCI_SUCCESSOR_MASTER,
                                        "current_blob":ADM_V19_MASTER,
                                        "integrated_revision":ADM_V19_REF}
            if sci_v13_scoped:
                result["master_scope"]={"authority":"EXACT_SCI_ONLY_DELTA_NO_PRODUCT_PASS",
                    "predecessor_blob":ADM_V19_MASTER,"current_blob":SCI_V13_MASTER,
                    "integrated_revision":SCI_V13_REF}
            result["reviewed_authority_blobs"]=successor["authority"]
        pages_play=member=="PLAY" and canonical.get(MASTER)==ADM_PAGES_MASTER
        if pages_play:
            authority=dict(ADM_PAGES_PLAY_AUTHORITY)
            # Reviewed RDG README successor at Play 3ab4429e: only two
            # publication clauses changed from Render to the Pages contract.
            # Other authorities, entry, and dependencies remain exact.
            rdg_path="qa/certification/rdg/README.md"
            if tree.get(rdg_path)==ADM_PAGES_PLAY_RDG_SUCCESSOR:
                authority[rdg_path]=ADM_PAGES_PLAY_RDG_SUCCESSOR
            successor={"entry":ADM_PAGES_PLAY_ENTRY,"authority":authority}
            reviewed.update({MASTER:ADM_PAGES_MASTER,PAIR:ADM_PAGES_PAIR,PACE:ADM_PAGES_PACE})
            result["reviewed_entry_blob"]=successor["entry"]
            result["reviewed_authority_blobs"]=successor["authority"]
            result["review_profile"]="ADM_PLAY_PAGES_OPERATIVE_EXACT"
            result["migration_v21_activated"]=False
        pace_successor=bool(not pages_play and successor and canonical.get(PACE)==PACE_SUCCESSOR_BLOB)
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
                    if actual==reviewed[k] else "SCOPED_COMPATIBLE_SUCCESSOR"
                    if k==MASTER and sci_v13_scoped and reviewed[k]==ADM_V19_MASTER
                    else "CHANGED_REVIEW_REQUIRED")
            checks[k]={"reviewed_blob":reviewed[k],
                       "observed_blob":actual if valid else None,"status":status}
        result["dependency_checks"]=checks
        result["dependency_authority"]="IDENTITY_ONLY_NO_PASS_NO_REUSE"
        changed=[k for k in scoped if checks[k]["status"]=="CHANGED_REVIEW_REQUIRED"]
        unknown=[k for k in scoped if checks[k]["status"]=="UNVERIFIED"]
        result["changed_dependencies"]=changed
        result["unverified_dependencies"]=unknown
        result["unchanged_dependencies"]=[k for k in scoped if checks[k]["status"]=="UNCHANGED_REVIEWED_BLOB"]
        result["scope_compatible_dependencies"]=[k for k in scoped if checks[k]["status"]=="SCOPED_COMPATIBLE_SUCCESSOR"]
        need(not unknown,"canonical dependency unavailable; review compatibility")
        need(not changed,"canonical contract changed; review compatibility")
        if ap_v13:
            # Do not certify an incomplete or older mixed coordinator profile.
            need(canonical.get(PAIR)==ADM_V19_PAIR and canonical.get(PACE)==PACE_SUCCESSOR_BLOB,
                 "AP current pair or diagnostic profile not reviewed")
            need(sha==main_sha,"AP contract must be read at integrated coordinator head")
            _,mandate=read_text(get,REPOS["AP"],sha,SCI_MANDATE_CANONICAL)
            need(mandate==tree.get(SCI_MANDATE_CANONICAL)==SCI_MANDATE_BLOB,
                 "AP native SCI mandate differs or not reviewed")
            result["coordinator_sci_mandate"]={"blob":mandate,"revision":sha,
                 "authority":"IDENTITY_ONLY_NO_PRODUCT_PASS_NO_REUSE"}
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
                                scoped_master_predecessor(member,canonical,row.get("blob")) and
                                row.get("status")=="SCOPED_COMPATIBLE_PREDECESSOR" and
                                row.get("same_content_as_main") is False)
            need(row.get("same_content_as_main") is True or scoped_predecessor,"incompatible mandatory policy")
            if member not in ("AP","UNI"):need(row.get("revision_ancestor_of_main") is True,"unintegrated mandatory pin")
            if successor:
                prefix="SCI" if sci else "ADM/UNI"
                need(row.get("blob")==reviewed[dest] or scoped_predecessor,prefix+" successor pin identity mismatch")
                if pages_play:
                    need(row.get("revision")==ADM_PAGES_REF,"ADM Play operational Pages pin revision mismatch")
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
                     (dest==MASTER and scoped_master_predecessor(member,canonical,actual))),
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
        result["status"]="INTEROPERABILITY_VERIFIED"
    except Exception as exc:
        result["reason"]=provider_error_reason(exc)
    return result

def observed_payload(path):
    try:return json.loads(Path(path).read_text())
    except (OSError,ValueError):return {}

def adm_sac_selection(repo,sha,adm):
    """Consume the native pace observer in the existing next-action queue.
    Advisory only: no dispatch, authority, acceptance or global extrapolation.
    Reviewed causal projections are checked against the same observed row;
    their asserted references are not authenticated and grant no dispatch.
    """
    try:
        current=checked_projection(repo,adm["members"][repo])
        need(current["checkout"]==sha,"stale producer checkout")
        pace=adm["pace"]
        need(pace["authority"]=="DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE","wrong pace authority")
        reports=[r for r in pace["members"] if r["repository"]==repo]
        rows=[r for r in pace["sac"] if r["repository"]==repo]
        history=pace["member_history"][repo]
        need(history["current_checkout"]==sha and history["scope"]==ADM_SCOPE and
             history["criterion"]==current["criterion"] and
             history["native_admissions_included"] is False,"unverified history scope")
        kind=history["cohort_kind"]
        need(kind==("LEGACY_BILATERAL_OPERACIONES" if repo==REPOS["SIM"] else "PLAY_NATIVE_OPERACIONES"),
             "unknown cohort kind")
        # A checked current producer with no comparable window is a baseline,
        # not an unavailable receipt. Keep measuring with eligible work.
        if history["status"]=="MEASURE":
            need(not reports and not rows and type(history["distinct_windows"]) is int
                 and history["distinct_windows"]==0 and history["current_net"] is None
                 and history["last_observed_checkout"]==sha
                 and when(history["last_observed_at"])<=when(adm["observed_at"]),
                 "invalid current pace baseline")
            return {"status":"ADVISORY_SELECTED","authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
                    "cohort_kind":kind,"action":"MEASURE_AND_CONTINUE","diagnostic":None,
                    "baseline_only":True,"native_admissions_included":False}
        need(history["status"]=="COMPARABLE_WINDOWS" and len(reports)==len(rows)==1,
             "missing or ambiguous SAC scope")
        report=reports[0]
        need(report["line"]=="ADM" and report["scope"]==ADM_SCOPE and
             report["criterion"]==current["criterion"] and report["after_sha"]==sha and
             report["cohort_sha256"]==current["cohort_sha256"] and
             report["denominator"]==current["denominator"] and
             report["accepted_count"]==len(current["accepted_ids"]),"SAC/current projection mismatch")
        need(when(report["start"])<when(report["end"])<=when(adm["observed_at"]),"invalid SAC interval")
        need(isinstance(report["evidence_ref"],str) and report["evidence_ref"].strip() and
             SHA.fullmatch(report["before_sha"]),"missing SAC evidence identity")
        # Match the unadjudicated diagnostic generated by the same observer.
        # A supplied causal outcome cannot silently change the next action.
        reviewed=pace.get("causal_projections",[])
        # Validate the complete observed envelope first: a reviewed projection
        # for the sibling must not be mistaken for a stale local projection.
        expected_rows=sac_from_pace(pace["members"],pace["pairs"],reviewed)
        need(pace["sac"]==expected_rows,"SAC action does not match measured signal")
        expected=next(row for row in expected_rows if row["repository"]==repo)
        need(rows[0]==expected,"ambiguous member SAC action")
        return {"status":"ADVISORY_SELECTED","authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
                "cohort_kind":kind,"diagnostic":expected,
                "native_admissions_included":False}
    except (ValueError,KeyError,TypeError,AttributeError,IndexError):
        return {"status":"MEASURE_OR_REVIEW","authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"}


def adm_native_role_selection(sha,adm):
    """Advisory work ordering for independent native role cohorts.
    Never infer a global deficit from a local minimum or dispatch work.
    """
    authority="DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
    roles={}
    for role in ("estudio","simulacro"):
        fallback={"status":"MEASURE_OR_REVIEW","action":"RECOVER_EVIDENCE",
                  "scope":ADM_SCOPE+"/"+role,"target_global":ADM_TARGETS[role]}
        try:
            checked=checked_native_role(adm,role)
            need(checked is not None,"native role projection missing")
            current,prov=checked
            pace=adm["pace"]["native_role_pace"]
            need(pace["authority"]==authority,"wrong native role pace authority")
            row=pace["roles"][role]
            need(row["scope"]==current["scope"] and row["checkout"]==sha==current["checkout"]
                 and row["cohort_sha256"]==current["cohort_sha256"]
                 and row["producer_run"]==prov["run_id"]
                 and row["denominator"]==current["denominator"]
                 and row["accepted_count"]==len(current["accepted_ids"])
                 and row["target_global"]==ADM_TARGETS[role]
                 and row["global_certified"] is None and row["global_percentage"] is None,
                 "native role pace/current projection mismatch")
            need(when(row["observed_at"])<=when(adm["observed_at"]),"future role observation")
            windows=row["distinct_windows"]
            need(type(windows) is int and windows>=0,"invalid native window count")
            if row["status"]=="MEASURE":
                need(windows==0 and row["net"] is None and row["revoked"] is None
                     and row["action"]=="MEASURE_AND_CONTINUE" and "sac" not in row
                     and "diagnostic" not in row,"unsupported baseline action")
                action="MEASURE_AND_CONTINUE"
                diagnostic=None
            else:
                need(row["status"]=="COMPARABLE_WINDOWS" and windows>0,"unknown role history")
                d=row["diagnostic"]
                need(d["line"]=="ADM" and d["repository"]==REPOS["SIM"]
                     and d["scope"]==current["scope"] and d["criterion"]==current["criterion"]
                     and d["after_sha"]==sha and SHA.fullmatch(d["before_sha"])
                     and d["before_sha"]!=sha and d["cohort_sha256"]==current["cohort_sha256"]
                     and d["denominator"]==current["denominator"]
                     and d["accepted_count"]==row["accepted_count"]
                     and d["net"]==row["net"] and d["revoked"]==row["revoked"]
                     and d["comparable_windows"]==windows
                     and when(d["start"])<when(d["end"])==when(row["observed_at"])
                     and isinstance(d["evidence_ref"],str) and d["evidence_ref"].strip(),
                     "native role measured window mismatch")
                reviewed=pace.get("causal_projections",[])
                measured=[r["diagnostic"] for r in pace["roles"].values()
                          if r.get("status")=="COMPARABLE_WINDOWS"]
                candidates=sac_from_pace(measured,[],reviewed)
                need(len({r["scope"] for r in candidates})==len(candidates),
                     "ambiguous native role SAC scopes")
                diagnostic=next(r for r in candidates if r["scope"]==d["scope"])
                need(diagnostic==row["sac"] and diagnostic["action"]==row["action"],
                     "native role action mismatch")
                action=diagnostic["action"]
            roles[role]={"status":"ADVISORY_SELECTED","scope":current["scope"],
                         "action":action,"diagnostic":diagnostic,"target_global":ADM_TARGETS[role],
                         "local_accepted":len(current["accepted_ids"]),"local_denominator":current["denominator"],
                         "global_remaining":None,"distinct_windows":windows}
        except (ValueError,KeyError,TypeError,AttributeError,IndexError):
            roles[role]=fallback
    # Rank actual native signals first, then measurement/recovery, then
    # continuing local coverage. Independent fronts are never blocked.
    rank={"REVERT_AND_DIAGNOSE":-1,"INVESTIGATE":0,"REOPEN_AND_INVESTIGATE":0,
          "RECOVER_EVIDENCE":1,"RECOVER_EXISTING":1,
          "VERIFY_CANDIDATE":1,"VERIFY_CONSUMPTION":1,"APPLY_FEEDBACK":1,
          "INTERVENE":1,"CHANGE_METHOD":1,"REVIEW_AUTHORITY":1,
          "VERIFY_OUTCOME":1,"ESCALATE_RESERVED_DECISION":1,
          "INVESTIGATE_ALTERNATIVES":1,"ESCALATE_EXHAUSTED":1,
          "MEASURE_AND_CONTINUE":2,"CONTINUE":3}
    order=sorted(roles,key=lambda k:(rank.get(roles[k]["action"],1),k))
    return {"authority":authority,"roles":roles,"order":order,
            "native_projection_present":bool(adm.get("members",{}).get(REPOS["SIM"],{}).get("native_role_cohorts")),
            "global_deficit_verified":False}


# Reviewed scope-specific candidate recovery; a successor requires new review.
# PR #129 is the historical proposal; #131 contains it, not a second cohort.
CELL_RECOVERY={"pr":131,"predecessor_pr":129,
    "head":"2f8b3a931f46690c52e88015801b74971c8d68ac",
    "predecessor":"c15f6130afd1e34bdfc1f32042e1d905a2d05c12",
    "branch":"adm/celula-m2-witness-visible-binding",
    "base":"cbfb5b6f33d02cd75013c813a0aa48111ebdf85c",
    "checkout":"09efef51f4d0eacf35a0faf6c56abbfb2b3d901b",
    "play_checkout":"e6a618cc4880362b09589b3882ba45ff194e829d",
    "run":47285194666,"job":144880071046,"artifact":15817916088,
    "digest":"sha256:6d6ea078eded5ddf652d1c0ee92575ac04ba92a36e1a489d9208e802ba8071eb",
    "validation_run":47285194701,"repository_id":1459988341}


def cell_recovery_projection(data,pin=CELL_RECOVERY):
    need(data.get("authority")=="REPAIRED_CELL_MOMENT2_SUBCHECK_NO_PASS"
         and data.get("checkout")==pin["checkout"] and data.get("play_checkout")==pin["play_checkout"]
         and data.get("revision")=="CELL_R3_NATIVE_CANDIDATE","candidate artifact identity mismatch")
    rows=unique(data["records"]);summary=data["summary"]
    counts=Counter();pending=Counter()
    for i,r in rows.items():
        role=r["role"];level=r["level"]
        need(role in ("estudio","simulacro") and level in ("basico","intermedio","avanzado")
             and HEX.fullmatch(r["content_hash"]) and HEX.fullmatch(r["hash"])
             and r.get("decision")=="REVIEW" and type(r.get("new_pass")) is int and r["new_pass"]==0
             and r.get("witness_status") in ("PROPOSED_WITNESS_AGREES","PENDING_REVALIDATION"),
             "candidate record authority mismatch")
        counts[(role,level)]+=1
        if r["witness_status"]=="PENDING_REVALIDATION":
            need(isinstance(r.get("repair"),dict) and r["repair"].get("content_hash")==r["content_hash"]
                 and HEX.fullmatch(r["repair"].get("predecessor_hash",""))
                 and r["repair"]["predecessor_hash"]!=r["content_hash"],"candidate repair identity mismatch")
            pending[role]+=1
        else:
            need(r.get("repair") is None,"candidate repair status mismatch")
    need(len(rows)==168 and all(counts[(role,level)]==n for role,n in (("estudio",50),("simulacro",6))
         for level in ("basico","intermedio","avanzado"))
         and len({r["content_hash"] for r in rows.values()})==168
         and sum(pending.values())==26 and summary.get("study")==150 and summary.get("simulacro")==18
         and summary.get("witness_agrees")==142 and summary.get("witness_pending")==26
         and type(summary.get("new_pass")) is int and summary["new_pass"]==0,
         "candidate cohort totals mismatch")
    return {"scope":"NATURALES-01","candidate_counts":{"estudio":150,"simulacro":18},
            "pending_witness":dict(pending),"proposed_witness_agrees":142,
            "review_only":168,"new_pass":0,"admission_authorized":False}


def recover_cell_candidate(get,sim_head,fetch=get_bytes):
    """Recover existing work from exact reviewed provider evidence, never merge/dispatch.
    A stale checkout still requires recovery/review rather than new content.
    """
    pin=CELL_RECOVERY;repo=REPOS["SIM"]
    unknown={"authority":"CANDIDATE_RECOVERY_ONLY_NO_PASS_NO_DISPATCH","status":"UNKNOWN",
             "scope":"NATURALES-01","pr":pin["pr"],"admission_authorized":False}
    try:
        pr=get(repo,"pulls/"+str(pin["pr"]));old=get(repo,"pulls/"+str(pin["predecessor_pr"]))
        live_head=pr["head"]["sha"]
        need(pr.get("state")=="open" and SHA.fullmatch(live_head)
             and pr["head"]["ref"]==pin["branch"] and pr["head"]["repo"]["full_name"]==repo
             and pr["base"]["repo"]["full_name"]==repo and pr["base"]["ref"]=="main"
             and old["head"]["sha"]==pin["predecessor"],"candidate changed; recover successor explicitly")
        if live_head!=pin["head"]:
            successor=get(repo,"compare/"+pin["head"]+"..."+live_head)
            need(successor["merge_base_commit"]["sha"]==pin["head"] and successor["behind_by"]==0,
                 "unreviewed candidate lineage")
        cmp=get(repo,"compare/"+pin["predecessor"]+"..."+pin["head"])
        need(cmp["merge_base_commit"]["sha"]==pin["predecessor"] and cmp["behind_by"]==0,
             "candidate lineage not verified")
        # PR run head is not its effective checkout. Check merge parents.
        commit=get(repo,"git/commits/"+pin["checkout"])
        need(commit.get("sha")==pin["checkout"] and [p["sha"] for p in commit["parents"]]==[pin["base"],pin["head"]],
             "candidate effective checkout mismatch")
        run=get(repo,"actions/runs/"+str(pin["run"]))
        need(run.get("id")==pin["run"] and run.get("head_sha")==pin["head"]
             and run.get("head_branch")==pin["branch"] and run.get("workflow_id")==436621774
             and run.get("path")==".github/workflows/r54-bilateral.yml"
             and run.get("event")=="pull_request" and run.get("run_attempt")==1
             and run.get("status")=="completed" and run.get("conclusion")=="success"
             and run["repository"]["full_name"]==repo
             and any(p.get("number")==pin["pr"] and p["head"]["sha"]==pin["head"] for p in run["pull_requests"]),
             "candidate producer run mismatch")
        jobs=get(repo,"actions/runs/"+str(pin["run"])+"/attempts/1/jobs?per_page=100")
        need(jobs["total_count"]==len(jobs["jobs"]),"incomplete candidate job page")
        selected=[j for j in jobs["jobs"] if j.get("id")==pin["job"] and j.get("name")=="compare"]
        need(len(selected)==1 and selected[0]["conclusion"]=="success","candidate producer job mismatch")
        for name in ("Cell moment 2 R3 current pair comparison (candidate branch only)","Preserve Cell current pair evidence"):
            steps=[s for s in selected[0]["steps"] if s["name"]==name]
            need(len(steps)==1 and steps[0]["conclusion"]=="success","candidate producer step mismatch")
        page=get(repo,"actions/runs/"+str(pin["run"])+"/artifacts?name=cell-repaired-moment2&per_page=100")
        need(page["total_count"]==len(page["artifacts"])==1,"candidate artifact unavailable")
        a=page["artifacts"][0];w=a["workflow_run"]
        need(a.get("name")=="cell-repaired-moment2" and a.get("id")==pin["artifact"]
             and a.get("expired") is False and a.get("digest")==pin["digest"]
             and w["id"]==pin["run"] and w["head_sha"]==pin["head"]
             and w["repository_id"]==pin["repository_id"],"candidate artifact provenance mismatch")
        data=read_archive(fetch(repo,"actions/artifacts/"+str(pin["artifact"])+"/zip"),a["digest"],
                          ["cell-repaired-moment2.json"])["cell-repaired-moment2.json"]
        result=cell_recovery_projection(data,pin)
        validation=get(repo,"actions/runs/"+str(pin["validation_run"]))
        need(validation.get("head_sha")==pin["head"] and validation.get("workflow_id")==420101178
             and validation.get("event")=="pull_request" and validation.get("run_attempt")==1
             and validation["repository"]["full_name"]==repo,"candidate validation provenance mismatch")
        # Recheck mutable provider state after artifact read. No candidate
        # admission is inferred even when this exact validation becomes green.
        latest=get(repo,"pulls/"+str(pin["pr"]))
        need(head(get,repo,"main")==sim_head and latest.get("state")=="open" and latest["head"]["sha"]==live_head,
             "candidate or main moved during recovery")
        exact=live_head==pin["head"] and sim_head==pin["base"]
        return unknown|result|{"status":"RECOVER_EXISTING" if exact else "RECOVER_SUCCESSOR",
            "candidate_head":live_head,"receipt_head":pin["head"],"receipt_current":exact,
            "effective_checkout":pin["checkout"],"base_matches_current":sim_head==pin["base"],
            "predecessor_pr":pin["predecessor_pr"],"run":pin["run"],"artifact":pin["artifact"],
            "validation_run":pin["validation_run"],"validation_status":validation["status"],
            "validation_conclusion":validation.get("conclusion"),
            "next_action":("Reconciliar candidato existente y revisar testigos pendientes A–H/C09; no generar otra propuesta equivalente." if exact else
                "Recuperar evidencia exacta del sucesor/base vigente; conteos del recibo histórico no se transfieren ni justifican otra propuesta."),
            "dispatch_authorized":False}
    except Exception as exc:
        return unknown|{"reason":provider_error_reason(exc),"next_action":"Recuperar candidato o sucesor y evidencia vigente; no inferir vacante."}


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
        # The same envelope and member identity checks used for history also
        # govern the current observation. A matching SHA alone is not evidence.
        # Do not validate the sibling projection here: its failure is independent.
        try:
            capture_envelope(adm)
            if repo in adm["members"]:
                v=checked_projection(repo,adm["members"][repo])
                if v["checkout"]==sha:
                    m=v.get("macro",{})
                    need(isinstance(m,dict),"invalid ADM macro observation")
                    from adm_evidence import checked_criterion_batch
                    # Isolate criterion evidence failure from existing native product admissions.
                    try:criterion_batch=checked_criterion_batch(repo,v)
                    except (ValueError,KeyError,TypeError,AttributeError,IndexError):criterion_batch=None
                    return {"kind":"ADM_NATIVE_ARTIFACT","run_id":v["provenance"]["run_id"],"macro":{k:x for k,x in m.items() if k!="subtopics"},
                            "criterion_batch":criterion_batch,
                            "accepted_local":len(v["accepted_ids"]),
                            "sac_selection":adm_sac_selection(repo,sha,adm),
                            "native_role_selection":adm_native_role_selection(sha,adm) if member=="SIM" else None}
            else:
                from adm_evidence import checked_active_producer, checked_unsuccessful_producer
                error=adm["errors"][repo]
                pending=error.get("active_producer")
                if error.get("status")=="UNKNOWN" and checked_active_producer(repo,sha,pending):
                    return {"kind":"ADM_CURRENT_RUN_PENDING","active_producer":pending,"accepted_local":None}
                unsuccessful=error.get("unsuccessful_producer")
                if error.get("status")=="UNKNOWN" and checked_unsuccessful_producer(repo,sha,unsuccessful):
                    return {"kind":"ADM_CURRENT_RUN_UNSUCCESSFUL","unsuccessful_producer":unsuccessful,"accepted_local":None}
        except (ValueError,KeyError,TypeError,AttributeError,IndexError):
            return None
    if member=="AP":
        b=next((x for x in uni.get("branches",[]) if x.get("branch")=="main" and x.get("head")==sha),None)
        if b:
            result = {
                "kind": "BRANCH_OBSERVER",
                "checkpoint": b.get("checkpoint_state"),
                "uni_macro": {k: v for k, v in (uni.get("uni_macro") or {}).items()
                              if k not in ("modules", "unresolved_questions")},
            }
            selection = uni.get("uni_work_selection")
            curricular = any(row.get("branch") == "curriculum/mm110" and row.get("head") == uni_head
                             for row in uni.get("branches", []))
            if (uni_head and curricular and isinstance(selection, dict)
                    and selection.get("checkout") == uni_head and selection.get("course") == "unah-mm110"
                    and isinstance(selection.get("action"), str) and selection["action"] in UNI_WORK_ACTIONS
                    and selection.get("dispatch_authorized") is False):
                result["uni_work_selection"] = selection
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

PAGES_WORKFLOWS={"PLAY":445614231,"SIM":445611513}
PAGES_NATIVE_PATH={"PLAY":".github/workflows/ci.yml","SIM":".github/workflows/deploy.yml"}
PAGES_STEPS={"PLAY":("Preparar únicamente salida cliente","Prueba navegador sin servidor de aplicación","Run actions/deploy-pages@v4"),
             "SIM":("Verificar salida pública y registrar revisión","Verificar acceso docente directo e inspección por ID en Chromium","Publicar revisión docente")}

def read_pages_marker(member):
    """Read only the fixed public revision marker, without API credentials."""
    import urllib.request
    url="https://c2melendez.github.io/"+REPOS[member].split("/")[-1]+"/revision-docente.txt"
    request=urllib.request.Request(url,headers={"User-Agent":"stem-adm-pages-observer","Cache-Control":"no-cache"})
    with urllib.request.urlopen(request,timeout=15) as response:
        need(response.geturl()==url,"unexpected Pages marker URL")
        return response.read(81)

def observe_adm_pages(get,member,checkout,page,read_marker=read_pages_marker,*,document_head=None):
    """Current technical publication observation, not acceptance or a historical receipt."""
    from adm_evidence import WORKFLOWS
    base={"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","provider":"GITHUB_PAGES",
          "current_live_verified":False,"certification_transfer":False,"closure_authorized":False}
    try:
        need(member in PAGES_WORKFLOWS and isinstance(checkout,str) and SHA.fullmatch(checkout),"unknown Pages checkout")
        repo=REPOS[member]
        rows=page["workflow_runs"]
        need(page["total_count"]==len(rows),"incomplete Pages run inventory")
        def positive(value):
            return type(value) is int and value>0
        def exact(r,path,workflow,events):
            return (r.get("path")==path and r.get("workflow_id")==workflow
                    and r.get("event") in events and r.get("head_sha")==checkout and r.get("head_branch")=="main"
                    and r.get("repository",{}).get("full_name")==repo
                    and r.get("head_repository",{}).get("full_name")==repo)
        def latest(path,workflow,events):
            candidates=[r for r in rows if r.get("path")==path and r.get("event") in events]
            need(candidates and all(exact(r,path,workflow,events) and positive(r.get("id")) and positive(r.get("run_attempt")) for r in candidates),
                 "missing or inconsistent Pages producer identity")
            need(len({r["id"] for r in candidates})==len(candidates),"duplicate producer run")
            r=max(candidates,key=lambda r:r["id"])
            need(r.get("status")=="completed" and r.get("conclusion")=="success","latest producer not successful")
            return r
        ci=latest(PAGES_NATIVE_PATH[member],WORKFLOWS[repo],("push",))
        pages=latest(".github/workflows/pages-docente.yml",PAGES_WORKFLOWS[member],("workflow_run","workflow_dispatch"))
        need(ci["id"]!=pages["id"] and when(ci["updated_at"])<=when(pages["created_at"]),"publication precedes native CI")
        jobs=get(repo,f"actions/runs/{pages['id']}/attempts/{pages['run_attempt']}/jobs?per_page=100")
        need(jobs["total_count"]==len(jobs["jobs"])==2,"incomplete or unexpected Pages jobs")
        by_name={j["name"]:j for j in jobs["jobs"]}
        need(set(by_name)=={"build","deploy"} and len({j["id"] for j in jobs["jobs"]})==2,"ambiguous Pages jobs")
        for j in by_name.values():
            need(positive(j.get("id")) and j.get("run_id")==pages["id"] and j.get("run_attempt")==pages["run_attempt"]
                 and j.get("head_sha")==checkout and j.get("status")=="completed" and j.get("conclusion")=="success","Pages job identity or result mismatch")
        def step(job,name):
            matches=[x for x in job["steps"] if x["name"]==name]
            need(len(matches)==1 and matches[0].get("status")=="completed" and matches[0].get("conclusion")=="success","missing successful Pages step: "+name)
        marker_step,browser_step,deploy_step=PAGES_STEPS[member]
        for name in ("Verificar revisión exacta y CI de main",marker_step,browser_step,"Preparar artefacto Pages"):
            step(by_name["build"],name)
        for name in ("Reconfirmar main y CI antes de publicar",deploy_step):
            step(by_name["deploy"],name)
        need(read_marker(member)==(checkout+"\n").encode("ascii"),"public Pages marker differs from expected checkout")
        if document_head is not None:
            step(by_name["deploy"], "Verificar SHA servido por GitHub Pages")
            delta = adm09_documents(get, repo, checkout, document_head, diagnostic_member=member)
            need(head(get,repo,"main")==document_head, "main moved during documentation check")
            if ADM_MATRIX in delta:
                return base | dict(status="PUBLISHED_BEFORE_STEM15_DIAGNOSTIC", checkout=checkout,
                                   stem15_delta=delta, run_id=ci["id"], pages_run=pages["id"],
                                   pages_attempt=pages["run_attempt"], deploy_job=by_name["deploy"]["id"])
            return base | dict(status="PUBLISHED_BEFORE_DOCUMENT_UPDATE", checkout=checkout,
                               verified_document_successor=True, documentation_delta=delta,
                               run_id=ci["id"], pages_run=pages["id"], pages_attempt=pages["run_attempt"],
                               deploy_job=by_name["deploy"]["id"])
        need(head(get,repo,"main")==checkout,"main moved during Pages observation")
        return base|{"status":"PAGES_NATIVE_CI_AND_MARKER_SHA_MATCH","checkout":checkout,
                     "current_live_verified":True,"run_id":ci["id"],"pages_run":pages["id"],
                     "pages_attempt":pages["run_attempt"],"deploy_job":by_name["deploy"]["id"]}
    except Exception as exc:
        return base|{"status":"UNKNOWN","reason":provider_error_reason(exc)}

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
    pages_match=(publication.get("status")=="PAGES_NATIVE_CI_AND_MARKER_SHA_MATCH"
                 and publication.get("current_live_verified") is True
                 and publication.get("checkout")==native.get("checkout")
                 and publication.get("run_id")==native.get("run_id"))
    if publication.get("status")!="RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH" and not pages_match:gaps.append("matching recorded publication")
    return base|{"status":"QA_SCOPE_EVIDENCE_RECONCILED" if not gaps else "REVIEW_REQUIRED",
                 "gaps":gaps,"publication":publication,
                 "remaining_authority":"External publication record is not independently authenticated by this CI; no automatic cell closure."}



# Technical STEM-02 adjudication of the exact native pilot executions reviewed
# after #105. The external connector independently confirmed both deployments
# live at review; this is a frozen review, not a live historical Render assertion in CI. Current GitHub Pages publication is checked separately.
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
                     "limits":"No certification of the bank, whole engine, general domain, learning, teacher or empirical acceptance. Historical publication observed externally at review; fresh Render read not performed by this audit. Current GitHub Pages publication is verified separately."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}


def focused_export_action(s19):
    x=s19.get("focused_export_successor",{})
    pin=FOCUSED_EXPORT_SUCCESSOR
    if (x.get("authority")=="ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE"
        and x.get("status")=="EXACT_EXPORT_SUCCESSOR_OBSERVED" and x.get("head")==pin["head"]
        and x.get("pr")==pin["pr"] and x.get("run")==pin["run"] and x.get("dispatch_authorized") is False
        and x.get("full_inventory_verified") is False and x.get("action") in
        ("WAIT_EXISTING_FULL_EXPORT","REVIEW_FULL_EXPORT","RECOVER_FULL_EXPORT")):
        return f"{x['action']} PR #72 run {pin['run']} sin despacho equivalente"
    return ""


def focused_full_residual_action(s19,*,latest=None,pin=None):
    """Prefer the reviewed full export over the superseded partial listing."""
    try:
        f=s19["focused_comparison"]; x=s19["focused_full_comparison"] if latest is None else latest
        pin=FOCUSED_RECEIPT_PINS[0] if pin is None else pin
        need(x["authority"]=="DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
             and x["status"]=="FULL_TARGET_ID_COMPARISON" and x["acceptance"]=="REVIEW_REQUIRED"
             and x["baseline_comparable"] is None and x["head"]==pin["head"] and x["run"]==pin["run"]
             and all(x[k]==pin[k] for k in ("checkout","artifact","job","digest"))
             and x["target_identity_verified"] is True and type(x["environment_hash_matches_historical"]) is bool
             and x["full_inventory_count"]==f["historical_total"]==7769,"full export identity mismatch")
        need(set(x["families"])==set(FOCUSED_FAMILIES),"full family mismatch")
        killed=survived=other=0
        statuses={"killed","survived","no tests","timeout","caught by type check","not checked","skipped","suspicious","check was interrupted by user","segfault"}
        for family,expected in FOCUSED_FAMILIES.items():
            h=f["families"][family]; r=x["families"][family]; rows=r["individual_outcomes"]
            need(set(rows)==set(h["individual_outcomes"]) and len(rows)==expected==r["historical_survived"]
                 and digest_ids(rows)==h["historical_survivor_ids_sha256"]==r["historical_survivor_ids_sha256"]
                 and r["target_inventory"]==h["target_inventory"] and set(rows.values())<=statuses
                 and type(r["all_target_terminal"]) is bool,"full target mismatch")
            counts=dict(Counter(rows.values()))
            k=counts.get("killed",0); s=counts.get("survived",0); o=expected-k-s
            need(counts==r["outcomes"] and (k,s,o)==(r["same_id_killed"],r["still_survived"],r["other_or_unobserved"]),"full counts mismatch")
            killed+=k; survived+=s; other+=o
        environment="entorno coincide" if x["environment_hash_matches_historical"] else "entorno diferente"
        return (f"SCI-DEP-06: FULL_TARGET_ID_COMPARISON run {pin['run']}: {killed} killed confirmados, "
                f"{survived} supervivientes residuales, {other} otros resultados; {environment}; "
                "revisar oráculos residuales y resultados no concluyentes por ID, sin atribución causal, PASS, REUSE ni despacho; ")
    except (ValueError,KeyError,TypeError,AttributeError):
        return ""



def focused_chain_action(s19):
    """Use verified successors, retain regression IDs outside the old cohort."""
    try:
        c=s19["focused_successor_chain"]
        need(c["authority"]=="DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
             and c["status"]=="FOCUSED_SUCCESSORS_VERIFIED" and c["acceptance"]=="REVIEW_REQUIRED"
             and c["baseline_comparable"] is None and len(c["stages"])==len(FOCUSED_RECEIPT_PINS)-1,"unverified successor chain")
        regression_ids=set()
        for row,pin in zip(c["stages"],FOCUSED_RECEIPT_PINS[1:]):
            need(all(row[k]==pin[k] for k in ("head","run","checkout","artifact","digest","job"))
                 and row["same_environment"] is True and row["inventory_count"]==7769,"successor chain pin mismatch")
            transitions=row["transitions"]
            need(all(type(t["count"]) is int and t["count"]>0 for t in transitions)
                 and len({(t["before"],t["after"]) for t in transitions})==len(transitions)
                 and sum(t["count"] for t in transitions)==7769,"successor transition mismatch")
            counts={(t["before"],t["after"]):t["count"] for t in transitions}
            regressions=row["regressions"]
            need(row["survived_to_killed"]==counts.get(("survived","killed"),0)
                 and all(re.fullmatch(r"\S+__mutmut_[0-9]+",k) and r["before"]=="killed" and r["after"]!="killed"
                         for k,r in regressions.items())
                 and Counter((r["before"],r["after"]) for r in regressions.values())
                    =={k:v for k,v in counts.items() if k[0]=="killed" and k[1]!="killed"},
                 "successor regression mismatch")
            regression_ids.update(regressions)
        message=focused_full_residual_action(s19,latest=c["latest"],pin=FOCUSED_RECEIPT_PINS[-1])
        need(bool(message),"latest cohort invalid")
        tracked=c["tracked_regression_outcomes"]
        statuses={"killed","survived","no tests","timeout","caught by type check","not checked","skipped","suspicious","check was interrupted by user","segfault"}
        need(set(tracked)==regression_ids and set(tracked.values())<=statuses,"tracked regression identity mismatch")
        totals=c["final_inventory_counts"]
        last=Counter()
        for t in c["stages"][-1]["transitions"]:last[t["after"]]+=t["count"]
        need(dict(last)==totals and set(totals)<=statuses,"final inventory counts mismatch")
        need(all(n<=totals.get(k,0) for k,n in Counter(tracked.values()).items()),"tracked outcomes exceed inventory")
        cohort={k:v for row in c["latest"]["families"].values() for k,v in row["individual_outcomes"].items()}
        need(all(cohort[k]==v for k,v in tracked.items() if k in cohort),"tracked outcome conflicts with cohort")
        recovered=sum(v=="killed" for v in tracked.values())
        return (message+f"{len(regression_ids)} IDs con regresión observada en la cadena; "
                f"{recovered} recuperados, {len(tracked)-recovered} regresiones residuales; "
                f"inventario focal global: {totals.get('not checked',0)} no comprobados, {totals.get('timeout',0)} timeout; "
                "revisar residuales sin duplicar campaña ni transferir aceptación; ")
    except (ValueError,KeyError,TypeError,AttributeError):
        return ""


def focused_residual_action(s19):
    """Read historical observed survivors, never count omitted IDs as killed."""
    try:
        f=s19["focused_comparison"]
        need(f["authority"]=="DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
             and f["status"]=="TARGET_ID_COMPARISON" and f["report_kind"]=="LEGACY_NON_KILLED_LISTING"
             and f["acceptance"]=="REVIEW_REQUIRED" and f["baseline_comparable"] is None
             and f["old_checkout"]==FOCUSED_OLD["checkout"] and f["new_checkout"]==FOCUSED_NEW["checkout"],
             "focused comparison identity mismatch")
        need(set(f["families"])==set(FOCUSED_FAMILIES),"focused family mismatch")
        survivors=missing=0
        for family,expected in FOCUSED_FAMILIES.items():
            row=f["families"][family];outcomes=row["individual_outcomes"]
            need(len(outcomes)==expected==row["historical_survived"]
                 and all(re.fullmatch(re.escape(family)+r"__mutmut_[0-9]+",k) for k in outcomes)
                 and digest_ids(outcomes)==row["historical_survivor_ids_sha256"],"focused ID mismatch")
            counts=dict(Counter(outcomes.values()))
            need(counts==row["outcomes"] and row["same_id_killed"]==counts.get("killed",0)
                 and row["still_survived"]==counts.get("survived",0)
                 and row["other_or_unobserved"]==expected-row["same_id_killed"]-row["still_survived"],
                 "focused counts mismatch")
            survivors+=row["still_survived"];missing+=counts.get("missing",0)
        successor=focused_chain_action(s19)
        if successor:return successor
        full=focused_full_residual_action(s19)
        if full:
            return full+("reconciliar recibos sucesores #75/#76/#78 sin nuevo despacho; " if "focused_successor_chain" in s19 else "")
        message=(f"SCI-DEP-06: {survivors} supervivientes observados en recibo histórico focalizado; "
                 f"{missing} IDs ausentes NO acreditan killed; revisar diferencias de entorno y oráculos residuales")
        action=focused_export_action(s19)
        message+="; "+(action or "recuperar exportación completa del sucesor sin inferir vacante")
        return message+"; "
    except (ValueError,KeyError,TypeError,AttributeError):
        return ""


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
# Technical STEM-05 review of the exact native UNI receipt observation produced
# by CI run 50072283247 (head 7c22787b6dc9e05b652c52478eec91c1b2aeedef),
# artifact 17126611142
# (sha256:4633ba2fe21441a2fc8243662e00c924ae8e374a5711d952444d4bc6e67969c6).
# The receipt observes the pinned prior verified checkpoint; it grants no PASS.
# STEM-05 UNI 2026-12-31: coordinator review of the current pinned checkpoint.
# Both runs were independently read: push, curriculum/mm110, head 40a8067,
# conclusion success, attempt 1, artifact digests equal. Manifest and lab
# inventory blobs are unchanged. Previous pin: checkout a42069b, runs
# 50006080423/50006080335.
UNI_RECEIPT_REVIEW={
    "checkout":"40a80676d4c0eecd6379e3fbb09f0d306f85d589",
    "manifest_blob":"c0c5b016f4893ba487d0b6fda0f0f677d06bdb0b",
    "lab_inventory_blob":"d733b08b68e18eb719da4d2546d8d106d5a7db4d",
    "provenance":{
        "contracts":{"run_id":52875552328,"attempt":1,"job_id":163691331884,
                     "artifact_id":18293172509,
                     "digest":"sha256:11fad531af9d210f80f8c011aad0ece6e42c74063eb32bbd0fefa363629bc1c1",
                     "tests_run":1349},
        "browser":{"run_id":52875552430,"attempt":1,"job_id":163691332018,
                   "artifact_id":18292403855,
                   "digest":"sha256:93b75ac668ef773a184d8878b27df9c85e282533a5f06ce918b0dc4038f1ed18",
                   "tests_run":324},
    },
    "modules":10,"families":67,"scenarios":162,
}

UNI_RECEIPT_WORKFLOW=".github/workflows/academia-play-contracts.yml"

def import_consumer_uni_receipt(get,get_bytes,head_sha,page):
    """Read the consumer's own stem-uni-receipts artifact at its exact head.

    Coordinator runs have no local UNI receipt (H-03). This is the existing
    reader's input, not a second ledger: one exact-head push run, one artifact,
    digest-checked, and a pinned checkpoint that is an ancestor of the head.
    """
    out={"authority":"COORDINATOR_IMPORT_ONLY_NO_PASS_NO_REUSE","consumer_head":head_sha,
         "status":"REVIEW_REQUIRED","payload":None}
    try:
        need(isinstance(head_sha,str) and SHA.fullmatch(head_sha),"invalid UNI consumer head")
        runs=[r for r in (page or {}).get("workflow_runs") or []
              if r.get("path")==UNI_RECEIPT_WORKFLOW and r.get("event")=="push"
              and r.get("head_branch")=="curriculum/mm110" and r.get("head_sha")==head_sha]
        need(len(runs)==1,"UNI exact-head contract run missing or ambiguous")
        run=runs[0]
        if run.get("status")!="completed":
            return out|{"status":"CURRENT_RUN_PENDING","run_id":run.get("id"),
                        "reason":"UNI exact-head contract run not completed"}
        need(run.get("conclusion")=="success","UNI exact-head contract run unsuccessful")
        listed=get(REPOS["AP"],f"actions/runs/{run['id']}/artifacts?per_page=100")
        arts=[a for a in listed.get("artifacts") or [] if a.get("name")=="stem-uni-receipts"]
        need(listed.get("total_count")==len(listed.get("artifacts") or []) and len(arts)==1
             and arts[0].get("expired") is False,"UNI receipt artifact missing or ambiguous")
        art=arts[0]
        need((art.get("workflow_run") or {}).get("head_sha")==head_sha,
             "UNI receipt artifact identity mismatch")
        raw=get_bytes(REPOS["AP"],f"actions/artifacts/{art['id']}/zip")
        need(art.get("digest")=="sha256:"+hashlib.sha256(raw).hexdigest(),
             "UNI receipt artifact digest mismatch")
        import io,zipfile
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            need(z.namelist().count("stem-uni-receipts.json")==1,"UNI receipt member missing")
            body=z.read("stem-uni-receipts.json")
        payload=json.loads(body)
        checkout=payload.get("checkout") if isinstance(payload,dict) else None
        need(isinstance(checkout,str) and SHA.fullmatch(checkout),"UNI receipt checkout invalid")
        if checkout!=head_sha:
            cmp=get(REPOS["AP"],"compare/"+checkout+"..."+head_sha)
            need(cmp.get("status")=="ahead"
                 and (cmp.get("merge_base_commit") or {}).get("sha")==checkout,
                 "UNI pinned checkpoint is not an ancestor of the consumer head")
        live=verify_uni_receipt_provenance(get,payload)
        return out|{"status":"IMPORTED","payload":payload,"run_id":run["id"],
                    "provenance_verification":live,
                    "run_attempt":run.get("run_attempt"),"artifact_id":art["id"],
                    "digest":art["digest"],"member_sha256":hashlib.sha256(body).hexdigest(),
                    "pinned_checkout":checkout}
    except Exception as exc:
        return out|{"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}


UNI_PROVENANCE_WORKFLOWS={"contracts":(UNI_RECEIPT_WORKFLOW,"mm110-contract-receipt"),
                           "browser":(".github/workflows/f01-browser.yml","mm110-browser-receipt")}

def verify_uni_receipt_provenance(get,payload):
    """H-26: read the receipt's own runs instead of re-pinning every checkpoint.

    Each run must be a successful push of curriculum/mm110 at the receipt's
    checkpoint, with the declared attempt, job and artifact digest.
    """
    out={"authority":"COORDINATOR_PROVENANCE_READ_ONLY_NO_PASS_NO_REUSE","verified":False}
    try:
        checkout=payload.get("checkout")
        prov=payload.get("provenance")
        need(isinstance(checkout,str) and SHA.fullmatch(checkout) and isinstance(prov,dict)
             and set(prov)==set(UNI_PROVENANCE_WORKFLOWS),"UNI receipt provenance shape changed")
        for kind,(path,name) in UNI_PROVENANCE_WORKFLOWS.items():
            p=prov[kind]
            need(isinstance(p,dict) and all(isinstance(p.get(k),int) and p[k]>0 for k in
                 ("run_id","attempt","job_id","artifact_id","tests_run"))
                 and isinstance(p.get("digest"),str),"UNI "+kind+" provenance incomplete")
            run=get(REPOS["AP"],f"actions/runs/{p['run_id']}")
            need(run.get("id")==p["run_id"] and run.get("path")==path and run.get("event")=="push"
                 and run.get("head_branch")=="curriculum/mm110" and run.get("head_sha")==checkout
                 and run.get("status")=="completed" and run.get("conclusion")=="success"
                 and run.get("run_attempt")==p["attempt"],"UNI "+kind+" run identity mismatch")
            job=get(REPOS["AP"],f"actions/jobs/{p['job_id']}")
            need(job.get("run_id")==p["run_id"] and job.get("head_sha")==checkout
                 and job.get("conclusion")=="success" and job.get("run_attempt")==p["attempt"],
                 "UNI "+kind+" job identity mismatch")
            arts=get(REPOS["AP"],f"actions/runs/{p['run_id']}/artifacts?per_page=100")
            hit=[a for a in arts.get("artifacts") or [] if a.get("id")==p["artifact_id"]]
            need(len(hit)==1 and hit[0].get("name")==name and hit[0].get("digest")==p["digest"],
                 "UNI "+kind+" artifact identity mismatch")
        return out|{"verified":True,"checkout":checkout,"provenance":json.loads(json.dumps(prov))}
    except Exception as exc:
        return out|{"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}


def reviewed_uni_dependency_fingerprints(receipt):
    """Validate the native STEM-05 graph without granting impact reuse or PASS."""
    need(isinstance(receipt,dict) and receipt.get("schema_version")=="stem-uni-receipts/v2",
         "STEM-05 dependency receipt schema is not v2")
    need((receipt.get("raw_receipt_schemas") or {}).get("head")=="mm110-suite-receipt/v2",
         "STEM-05 raw suite receipts are not v2")
    dependency=receipt.get("dependency_fingerprints") or {}
    need(dependency.get("schema")=="stem-05-dependency-fingerprint/v2"
         and dependency.get("aggregation")=="SUITE_SPECIFIC_TYPED_DEPENDENCIES_V2"
         and dependency.get("authority")=="DEPENDENCY_FINGERPRINT_DIAGNOSTIC_ONLY_NO_PASS"
         and dependency.get("graph_complete") is True,
         "STEM-05 typed dependency graph is incomplete or uses an unreviewed aggregation")
    checkout=receipt.get("checkout")
    need(isinstance(checkout,str) and SHA.fullmatch(checkout),
         "STEM-05 receipt checkout is invalid")
    baseline=(dependency.get("baseline") or {}).get("last_verified_checkpoint_sha")
    need(isinstance(baseline,str) and SHA.fullmatch(baseline),
         "STEM-05 baseline pin is invalid")
    need((dependency.get("head") or {}).get("checkout_sha")==checkout
         and (dependency.get("candidate") or {}).get("checkout_sha")==checkout,
         "STEM-05 dependency graph is not bound to the receipt checkout")
    suites={"contracts","browser"}
    environments=dependency.get("suite_environments")
    shared_hashes=dependency.get("suite_shared_fingerprints")
    need(isinstance(environments,dict) and set(environments)==suites
         and all(isinstance(value,dict) and value for value in environments.values()),
         "STEM-05 suite environments are missing or ambiguous")
    need(isinstance(shared_hashes,dict) and set(shared_hashes)==suites
         and all(isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value)
                 for value in shared_hashes.values()),
         "STEM-05 shared fingerprints are missing or invalid")
    need(re.fullmatch(r"[0-9a-f]{64}",str(dependency.get("shared_fingerprint_sha256",""))) is not None,
         "STEM-05 aggregate shared fingerprint is invalid")
    shared=dependency.get("shared_dependencies")
    def valid_file_refs(items,required=True):
        if not isinstance(items,list) or (required and not items):
            return False
        return all(isinstance(item,dict) and isinstance(item.get("path"),str) and item.get("path")
                   and re.fullmatch(r"[0-9a-f]{64}",str(item.get("sha256","")))
                   and SHA.fullmatch(str(item.get("git_blob_sha",""))) for item in items)
    need(valid_file_refs(shared),"STEM-05 shared dependency inventory is incomplete")
    families=dependency.get("families")
    need(isinstance(families,list) and len(families)==67,
         "STEM-05 must contain exactly 67 dependency families")
    seen=set()
    lab_module_paths=set()
    lab_analytical_paths=set()
    math_adapter_paths=set()
    math_adapter_equivalence_paths=set()
    math_oracle_paths=set()
    math_oracle_test_paths=set()
    math_projection_paths=set()
    math_projection_test_paths=set()
    math_scope_paths=set()
    independent_oracle_test_paths=set()
    required_refs={"contract","oracle","fixtures","components","route","design","lab",
                   "math_adapter","probe","support","guide","source","prerequisites"}
    for family in families:
        need(isinstance(family,dict) and family.get("complete") is True and not family.get("missing"),
             "STEM-05 family dependency is incomplete")
        objective=family.get("objective_id")
        need(isinstance(objective,str) and objective and objective not in seen,
             "STEM-05 family identity is missing or duplicated")
        seen.add(objective)
        need(re.fullmatch(r"[0-9a-f]{64}",str(family.get("fingerprint_sha256",""))) is not None,
             "STEM-05 composite family fingerprint is invalid")
        suite_fingerprints=family.get("suite_fingerprints")
        suite_environment_fingerprints=family.get("suite_environment_fingerprints")
        need(isinstance(suite_fingerprints,dict) and set(suite_fingerprints)==suites
             and all(re.fullmatch(r"[0-9a-f]{64}",str(value)) for value in suite_fingerprints.values()),
             "STEM-05 per-suite family fingerprints are incomplete")
        need(isinstance(suite_environment_fingerprints,dict)
             and set(suite_environment_fingerprints)==suites
             and all(re.fullmatch(r"[0-9a-f]{64}",str(value))
                     for value in suite_environment_fingerprints.values()),
             "STEM-05 per-suite environment fingerprints are incomplete")
        refs=family.get("dependency_refs")
        need(isinstance(refs,dict) and required_refs<=set(refs),
             "STEM-05 typed dependency categories are incomplete")
        for key in required_refs:
            need(isinstance(refs.get(key),dict),"STEM-05 typed dependency category is invalid: "+key)
        contract=refs["contract"]
        contract_hashes=("objective_contract_sha256","module_contract_sha256",
                         "trace_contract_sha256","activity_contract_sha256","route_contract_sha256")
        need(contract.get("objective_id")==objective
             and isinstance(contract.get("module_id"),str)
             and isinstance(contract.get("activity_id"),str)
             and isinstance(contract.get("route_id"),str)
             and all(re.fullmatch(r"[0-9a-f]{64}",str(contract.get(key,""))) for key in contract_hashes)
             and isinstance(contract.get("acceptance_test_ids"),list)
             and valid_file_refs(contract.get("implementation_files")),
             "STEM-05 contract/module implementation references are incomplete")
        oracle=refs["oracle"]
        need(isinstance(oracle.get("oracle_id"),str) and oracle.get("oracle_id")
             and isinstance(oracle.get("diagnostic_oracle_id"),str) and oracle.get("diagnostic_oracle_id")
             and re.fullmatch(r"[0-9a-f]{64}",str(oracle.get("oracle_contract_sha256","")))
             and re.fullmatch(r"[0-9a-f]{64}",str(oracle.get("diagnostic_oracle_contract_sha256","")))
             and valid_file_refs(oracle.get("files"))
             and valid_file_refs(oracle.get("independent_test_files"),required=False),
             "STEM-05 oracle references are incomplete")
        fixtures=refs["fixtures"]
        need(isinstance(fixtures.get("fixture_ids"),list) and fixtures.get("fixture_ids")
             and isinstance(fixtures.get("scenario_ids"),list) and fixtures.get("scenario_ids")
             and isinstance(fixtures.get("item_ids"),list)
             and isinstance(fixtures.get("acceptance_test_ids"),list)
             and valid_file_refs(fixtures.get("files")),
             "STEM-05 fixture/scenario references are incomplete")
        need(isinstance(refs["components"].get("component_ids"),list)
             and refs["components"].get("component_ids")
             and valid_file_refs(refs["components"].get("files")),
             "STEM-05 component references are incomplete")
        need(isinstance(refs["route"].get("route_id"),str) and refs["route"].get("route_id")
             and isinstance(refs["route"].get("route_path"),str) and refs["route"].get("route_path")
             and valid_file_refs(refs["route"].get("files")),
             "STEM-05 route references are incomplete")
        need(re.fullmatch(r"[0-9a-f]{64}",str(refs["design"].get("design_reference_sha256","")))
             and valid_file_refs(refs["design"].get("files")),
             "STEM-05 design references are incomplete")
        lab=refs["lab"]
        applicability=lab.get("applicability")
        need(re.fullmatch(r"[0-9a-f]{64}",str(lab.get("family_sha256","")))
             and isinstance(lab.get("scenario_ids"),list) and lab.get("scenario_ids")
             and valid_file_refs(lab.get("analytical_modules"))
             and valid_file_refs(lab.get("analytical_oracle_files"))
             and isinstance(applicability,dict)
             and all(applicability.get(key) for key in
                     ("course_oracle_id","formative_oracle","scenario_test","status","external_lab"))
             and type(applicability.get("certification_transfer")) is bool,
             "STEM-05 lab family/applicability references are incomplete")
        adapter=refs["math_adapter"]
        need(valid_file_refs(adapter.get("files"),required=False)
             and valid_file_refs(adapter.get("equivalence_test_files"),required=False)
             and valid_file_refs(adapter.get("oracle_files"))
             and valid_file_refs(adapter.get("oracle_equivalence_test_files"))
             and valid_file_refs(adapter.get("receipt_projection_files"))
             and valid_file_refs(adapter.get("receipt_projection_test_files"))
             and valid_file_refs(adapter.get("scope_files"),required=False)
             and adapter.get("projection_function")=="mm110_acceptance_receipts.project_amsmath",
             "STEM-05 mathematical oracle/projection reference fields are incomplete")
        need(re.fullmatch(r"[0-9a-f]{64}",str(refs["probe"].get("group_sha256",""))),
             "STEM-05 probe group fingerprint is invalid")
        need(isinstance(refs["source"].get("source_refs"),list)
             and refs["source"].get("source_refs")
             and re.fullmatch(r"[0-9a-f]{64}",str(refs["source"].get("source_refs_sha256","")))
             and isinstance(refs["support"].get("support_links"),list)
             and re.fullmatch(r"[0-9a-f]{64}",str(refs["guide"].get("supplements_sha256","")))
             and isinstance(refs["prerequisites"].get("prerequisite_ids"),list)
             and isinstance(refs["prerequisites"].get("module_dependencies"),list)
             and isinstance(refs["prerequisites"].get("module_objective_ids"),list),
             "STEM-05 source/support/guide/prerequisite references are incomplete")
        lab_module_paths.update(item["path"] for item in lab.get("analytical_modules",[]))
        lab_analytical_paths.update(item["path"] for item in lab.get("analytical_oracle_files",[]))
        math_adapter_paths.update(item["path"] for item in adapter.get("files",[]))
        math_adapter_equivalence_paths.update(item["path"] for item in adapter.get("equivalence_test_files",[]))
        math_oracle_paths.update(item["path"] for item in adapter.get("oracle_files",[]))
        math_oracle_test_paths.update(item["path"] for item in adapter.get("oracle_equivalence_test_files",[]))
        math_projection_paths.update(item["path"] for item in adapter.get("receipt_projection_files",[]))
        math_projection_test_paths.update(item["path"] for item in adapter.get("receipt_projection_test_files",[]))
        math_scope_paths.update(item["path"] for item in adapter.get("scope_files",[]))
        independent_oracle_test_paths.update(item["path"] for item in oracle.get("independent_test_files",[]))
    comparison=dependency.get("comparison") or {}
    comparison_status=comparison.get("status")
    if comparison_status=="FIRST_NATIVE_TRACKED_BASELINE":
        need(comparison.get("complete") is False and not comparison.get("family_impacts"),
             "STEM-05 first baseline must not imply an impact comparison")
    else:
        need(comparison.get("complete") is True,
             "STEM-05 impact comparison is not complete")
    return {"schema":dependency["schema"],"aggregation":dependency["aggregation"],
            "graph_complete":True,"families":len(families),
            "baseline_sha":baseline,"comparison_status":comparison_status,
            "suite_environments":dict(environments),
            "lab_module_refs":len(lab_module_paths),
            "lab_analytical_test_refs":len(lab_analytical_paths),
            "math_adapter_implementation_refs":len(math_adapter_paths),
            "math_adapter_equivalence_test_refs":len(math_adapter_equivalence_paths),
            "math_oracle_refs":len(math_oracle_paths),
            "math_oracle_equivalence_test_refs":len(math_oracle_test_paths),
            "math_projection_refs":len(math_projection_paths),
            "math_projection_test_refs":len(math_projection_test_paths),
            "math_scope_refs":len(math_scope_paths),
            "independent_oracle_test_refs":len(independent_oracle_test_paths),
            "reuse_authorized":False}
def reviewed_uni_receipt_closure(receipt,live=None):
    base={"authority":"REVIEWED_STEM_05_IMPLEMENTATION_ONLY",
          "scope":"UNI_INCREMENTAL_RECEIPT_OBSERVATION_PINNED_PRIOR_CHECKPOINT",
          "certification_transfer":False,"reuse_authorized":False,
          "current_live_verified_by_ci":False,"closure_authorized":False}
    try:
        need(isinstance(receipt,dict) and receipt.get("status")=="OBSERVED"
             and receipt.get("authority")=="DIAGNOSTIC_ONLY_NO_PASS"
             and receipt.get("selection")=="PINNED_PRIOR_VERIFIED_CHECKPOINT",
             "receipt status or authority mismatch")
        dependency_review=reviewed_uni_dependency_fingerprints(receipt)
        # A live provenance read replaces the per-checkpoint pin; blobs stay pinned.
        live_ok=(isinstance(live,dict) and live.get("verified") is True
                 and live.get("checkout")==receipt.get("checkout")
                 and live.get("provenance")==receipt.get("provenance"))
        need((live_ok or receipt.get("checkout")==UNI_RECEIPT_REVIEW["checkout"])
             and receipt.get("manifest_blob")==UNI_RECEIPT_REVIEW["manifest_blob"],
             "receipt checkout or manifest changed")
        need(receipt.get("suite_observations")=={"contracts":"COMPLETE","browser":"COMPLETE"},
             "suite observations incomplete")
        need(receipt.get("registered_modules_observed")==UNI_RECEIPT_REVIEW["modules"]
             and receipt.get("registered_modules_total")==UNI_RECEIPT_REVIEW["modules"],
             "registered module observation incomplete")
        need(live_ok or receipt.get("provenance")==UNI_RECEIPT_REVIEW["provenance"],
             "receipt provenance changed")
        lab=receipt.get("lab") or {}
        need(lab.get("authority")=="DIAGNOSTIC_ONLY_NO_PASS"
             and lab.get("checkout")==receipt.get("checkout")
             and lab.get("inventory_blob")==UNI_RECEIPT_REVIEW["lab_inventory_blob"]
             and lab.get("families_total")==UNI_RECEIPT_REVIEW["families"]
             and lab.get("families_all_scenarios_observed_ok")==UNI_RECEIPT_REVIEW["families"]
             and lab.get("scenarios_total")==UNI_RECEIPT_REVIEW["scenarios"]
             and lab.get("scenarios_observed_ok")==UNI_RECEIPT_REVIEW["scenarios"]
             and lab.get("browser_receipt_complete") is True,
             "lab observation changed")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "reviewed_provenance":dict(receipt["provenance"]),
                     "dependency_fingerprints":dependency_review,
                     "provenance_source":"LIVE_PROVIDER_READ" if live_ok else "REVIEWED_PIN",
                     "limits":"Native STEM-05 dependency graph verified on the exact consumer checkout. FIRST_NATIVE_TRACKED_BASELINE establishes measurement only; no before/after impact, REUSE, product PASS, curriculum acceptance, publication, academic or empirical review. Revalidate on checkpoint, receipt, environment, family or mechanism change."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}

def apply_uni_receipt_closure(cell,receipt,live=None):
    review=reviewed_uni_receipt_closure(receipt,live)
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

# Reviewed static inventory execution on the exact curricular checkout.
# STEM-07 UNI 2027-01-01: exact receipt review on curriculum/mm110 3cfbe3f; the
# 19 inventory witnesses are OK in artifact 18376618450 and the reviewed blobs
# are unchanged.
# Previous: checkout 5edb6be, run 52907050737, artifact 18306306842.
UNI_STEM07_CURRENT={
    "checkout":"3cfbe3ff85795bfda1677f3506905eeaa901b604",
    "contracts":{"run_id":53077001035,"attempt":1,"job_id":164357614201,
                 "artifact_id":18376618450,
                 "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                 "tests_run":1516,"module_tests":19},
    "tests":[   'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_all_seven_families',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_duplicate_pinned_location_under_an_alias',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_external_pass_transfer',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_external_reuse_without_review',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_interface_consumer_mismatch',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_interface_id_cannot_be_reused_across_entries',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_invalid_interface_version',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_invalid_license_status',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_license_review_and_provenance_are_complete_without_redistribution',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_missing_family',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_missing_interface_version',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_missing_license_review_repository',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_missing_precision_lab_provenance',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_noncanonical_paths_cannot_alias_a_pinned_source',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_precision_lab_provenance_cannot_transfer_certification',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_precision_lab_provenance_commit_mismatch',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_redistribution_authorized_without_declared_license',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_unknown_source',
    'test_stem_mm110_inventory.MM110ReuseInventoryTests.test_unpinned_source'],
}


def reviewed_uni_stem07_current_receipt(tree,head,receipt,live,contract=None):
    base={"authority":"REVIEWED_STEM_07_IMPLEMENTATION_ONLY",
          "scope":"UNI_STATIC_REUSE_INVENTORY_LICENSE_INTERFACES_PRECISION_LAB_PROVENANCE",
          "certification_transfer":False,"reuse_authorized":False,
          "redistribution_authorized":False,"publication_authorized":False,
          "closure_authorized":False}
    try:
        need(isinstance(tree,dict) and isinstance(receipt,dict),"missing UNI tree or receipt")
        need(valid_sha(head) and receipt.get("checkout")==head,"receipt checkout differs from current consumer")
        need(isinstance(live,dict) and live.get("verified") is True and live.get("checkout")==head,
             "consumer receipt artifact provenance is not verified at current head")
        reuse=receipt.get("reuse_inventory") or {}
        need(reuse.get("schema_version")==2 and reuse.get("consumer_head_sha")==head
             and reuse.get("tested_checkout")==head and reuse.get("capability_count")==8,
             "capability inventory is legacy, incomplete or from another checkout")
        need(reuse.get("inventory_status")=="STATIC_SHARED_CAPABILITY_INVENTORY_REVIEW"
             and reuse.get("pass") is False and reuse.get("product_acceptance") is False
             and reuse.get("reuse_authorized") is False and reuse.get("redistribution_authorized") is False
             and reuse.get("certification_transfer") is False,
             "capability inventory authority or limits changed")
        inventory_path="sistema-maestro/stem/mm110-reuse-inventory.json"
        validator_path="sistema-maestro/stem/mm110_inventory.py"
        continuity_path="continuity.json"
        inventory_blob=reuse.get("inventory_blob")
        validator_blob=reuse.get("validator_blob")
        continuity_record=receipt.get("continuity_record") or {}
        continuity=receipt.get("continuity") or {}
        need(valid_sha(inventory_blob) and tree.get(inventory_path)==inventory_blob,
             "inventory blob differs from current consumer tree")
        need(valid_sha(validator_blob) and tree.get(validator_path)==validator_blob,
             "inventory validator blob differs from current consumer tree")
        need(valid_sha(continuity_record.get("blob")) and tree.get(continuity_path)==continuity_record.get("blob")
             and continuity_record.get("active_branch")=="curriculum/mm110"
             and continuity.get("actual_branch_head_sha")==head,
             "continuity record is not pinned to the observed consumer tree/head")
        alignment=receipt.get("continuity_alignment")
        if alignment=="ALIGNED":
            need(continuity_record.get("repo_head_sha")==head
                 and continuity.get("alignment")=="ALIGNED"
                 and continuity.get("stale_next_action_ignored") is False,
                 "continuity cursor is not aligned with consumer HEAD")
            continuity_reconciliation={"status":"ALIGNED","repo_head_sha":head,"head":head}
        elif alignment=="STALE_REPO_HEAD_SHA":
            equivalence=(contract or {}).get("stem07_record_equivalence") or {}
            need(equivalence.get("verified") is True
                 and equivalence.get("baseline")==continuity_record.get("repo_head_sha")
                 and equivalence.get("head")==head
                 and equivalence.get("authority")=="STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"
                 and continuity.get("stale_next_action_ignored") is True
                 and continuity.get("next_action") is None,
                 "stale continuity cursor lacks exact record-only reconciliation")
            continuity_reconciliation={"status":"RECONCILED","repo_head_sha":continuity_record.get("repo_head_sha"),
                                        "head":head,"authority":equivalence.get("authority")}
        else:
            raise ValueError("continuity alignment is unknown")
        graph=reuse.get("capability_graph") or {}
        need(graph.get("complete") is True and graph.get("status")=="CANDIDATE_GRAPH_COMPLETE"
             and type(graph.get("node_count")) is int and graph["node_count"]>=40
             and type(graph.get("edge_count")) is int and graph["edge_count"]>=80
             and len(graph.get("nodes") or [])==graph["node_count"]
             and len(graph.get("edges") or [])==graph["edge_count"]
             and set(reuse.get("capability_kinds") or []) >= {"renderer","editor","contextual_keyboard","lab","feedback","runtime","engine"}
             and isinstance(graph.get("sha256"),str) and re.fullmatch(r"[0-9a-f]{64}",graph["sha256"]),
             "capability dependency graph incomplete")
        precision=reuse.get("precision_lab_provenance") or {}
        need(precision.get("authority")=="PROVENANCE_ONLY_NO_PASS_NO_REDISTRIBUTION"
             and precision.get("certification_transfer") is False,
             "Precision Lab provenance authority changed")
        precision_rows=precision.get("repositories") or {}
        license_statuses=reuse.get("license_statuses") or {}
        reviewed_blobs={inventory_path:inventory_blob,validator_path:validator_blob,continuity_path:continuity_record["blob"]}
        external=[]
        for node in graph.get("nodes",[]):
            if node.get("kind")!="source":
                continue
            path=node.get("path")
            repository=node.get("repository")
            commit=node.get("commit")
            blob=node.get("blob")
            if repository=="c2melendez/Academia_Play":
                need(isinstance(path,str) and valid_sha(commit) and commit==head
                     and valid_sha(blob) and tree.get(path)==blob,
                     "capability source blob differs from current consumer tree: "+str(path))
                reviewed_blobs[path]=blob
            elif repository in ("c2melendez/precision-lab-lite","c2melendez/precision-lab-plus"):
                row=precision_rows.get(repository) or {}
                allowed=row.get("allowed_commits",[])
                need(node.get("usage")=="ADAPT_REFERENCE_ONLY" and commit in allowed
                     and row.get("license_status")=="UNDECLARED_RESTRICTED"
                     and license_statuses.get(repository)=="UNDECLARED_RESTRICTED",
                     "external reference license or provenance changed")
                external.append({"repository":repository,"commit":commit,"path":path,"blob":blob})
            else:
                raise ValueError("capability graph includes a source outside UNI and reviewed Precision Lab references")
        need(len(reviewed_blobs)>=30 and len(external)>=4,"capability graph omits reviewed local or external source refs")
        captests=receipt.get("capability_test_provenance") or {}
        need(captests.get("status")=="CURRENT_CONSUMER_E1_MATCHED"
             and captests.get("current_consumer_e1_matched") is True
             and captests.get("checkout")==head,
             "capability tests are not bound to the current consumer checkout")
        contracts=captests.get("contracts") or {}
        browser=captests.get("browser") or {}
        for suite in (contracts,browser):
            need(all(type(suite.get(k)) is int and suite[k]>0
                     for k in ("run_id","attempt","job_id","artifact_id","tests_run")),
                 "missing exact capability suite run/job/artifact provenance")
            digest=suite.get("digest")
            need(isinstance(digest,str) and digest.startswith("sha256:")
                 and re.fullmatch(r"[0-9a-f]{64}",digest[7:]),"invalid capability suite artifact digest")
        tests=captests.get("contracts",{}).get("inventory_test_names") or []
        need(len(tests)>=33 and len(set(tests))==len(tests)
             and all(isinstance(t,str) and "test_stem_mm110_inventory." in t for t in tests),
             "positive, negative and compatibility inventory tests are incomplete")
        required_test_names=("test_schema_v1_remains_readable_as_legacy",
            "test_v2_capability_graph_is_complete_and_pinned",
            "test_capability_dependency_cycle_is_rejected",
            "test_engine_remains_unregistered",
            "test_feedback_is_not_exam_help",
            "test_external_precision_lab_reference_is_not_redistributable",
            "test_capability_status_cannot_grant_pass",
            "test_capability_source_cannot_be_missing",
            "test_capability_source_must_match_consumer_head")
        need(all(any(name in test for test in tests) for name in required_test_names),
             "required negative and compatibility witnesses are missing")
        contract_counts=contracts.get("test_prefix_counts") or {}
        browser_counts=browser.get("test_prefix_counts") or {}
        need(contract_counts.get("inventory_validator",0)>=33
             and contract_counts.get("pilot_page",0)>=3
             and contract_counts.get("guided_bridges",0)>=40
             and contract_counts.get("lab_unit_tests",0)>=32
             and contract_counts.get("teacher_local",0)>=1
             and browser_counts.get("f01_area_grid",0)>=21
             and browser_counts.get("m1_area_grid",0)>=21
             and browser_counts.get("math_input_keyboard",0)>=7
             and browser_counts.get("retry_feedback",0)>=2
             and browser_counts.get("visual_labs",0)>=1
             and browser_counts.get("family_labs",0)>=162
             and browser_counts.get("individual_lab_pages",0)>=7,
             "consumer positive/negative test coverage fell below reviewed baseline")
        need(contracts["tests_run"]>=1516 and browser["tests_run"]>=324,
             "suite coverage count regressed from the reviewed baseline")
        coverage={"baseline":{"contracts_tests_run":1516,"browser_tests_run":324,"inventory_tests":19},
                  "current":{"contracts_tests_run":contracts["tests_run"],"browser_tests_run":browser["tests_run"],
                             "inventory_tests":len(tests)},
                  "preserved":True}
        provenance={"contracts":dict(contracts),"browser":dict(browser),
                    "receipt_import_verification":dict(live)}
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
            "checkout":head,"reviewed_checkout":head,"current_receipt_verified":True,
            "reviewed_provenance":provenance,"reviewed_blobs":reviewed_blobs,
            "reviewed_tests":list(tests),"reuse_inventory":reuse,
            "capability_test_provenance":captests,"capability_graph":graph,
            "external_reference_review":external,"coverage_equivalence":coverage,
            "continuity_reconciliation":continuity_reconciliation,
            "record_equivalence":None,
            "limits":"Exact current consumer capability inventory, graph, interfaces and raw suite receipts only. External sources remain ADAPT_REFERENCE_ONLY/UNDECLARED_RESTRICTED; no redistribution, reuse, product PASS, curriculum acceptance, publication, academic or empirical review."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}


def reviewed_uni_stem07_current(tree,head,contract=None,receipt=None,live=None):
    if isinstance(receipt,dict) and isinstance(receipt.get("reuse_inventory"),dict):
        return reviewed_uni_stem07_current_receipt(tree,head,receipt,live,contract)
    review=reviewed_uni_stem07_closure(tree)
    try:
        need(review.get("closure_authorized") is True,"historical inventory scope changed")
        spec=UNI_STEM07_CURRENT
        equivalence=None
        if head!=spec["checkout"]:
            equivalence=(contract or {}).get("stem07_record_equivalence") or {}
            need(equivalence.get("verified") is True
                 and equivalence.get("baseline")==spec["checkout"] and equivalence.get("head")==head
                 and equivalence.get("authority")=="STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE",
                 "UNI STEM-07 checkout differs without verified record-only equivalence")
        tests={t:"OK" for t in spec["tests"]}
        need(len(tests)==19
             and hashlib.sha256(json.dumps(tests,sort_keys=True,separators=(",",":")).encode()).hexdigest()
                 =="921474e5613840664ccbf4282467d10609af1bfe3800532cd410f1110c9683e6",
             "UNI STEM-07 test witnesses changed")
        need(spec["contracts"]=={
            "run_id":53077001035,"attempt":1,"job_id":164357614201,"artifact_id":18376618450,
            "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
            "tests_run":1516,"module_tests":19},"UNI STEM-07 receipt changed")
        return review|{"checkout":head,"reviewed_checkout":spec["checkout"],
                       "record_equivalence":equivalence,
                       "reviewed_provenance":dict(spec["contracts"]),
                       "reviewed_tests":list(spec["tests"]),
                       "limits":"Exact historical static inventory scope only; no redistribution, product PASS or reuse authorization."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return review|{"status":"REVIEW_REQUIRED","closure_authorized":False,"reason":str(exc)}


def apply_uni_stem07_closure(cell,tree,contract=None,receipt=None,live=None):
    review=reviewed_uni_stem07_current(tree,cell.get("head"),contract,receipt,live)
    cell["evidence"]=review
    if review["closure_authorized"]:
        cell["state"]="IMPLEMENTADO"
        cell["closure_authorized"]=True
        cell["missing_paths"]=[]
        cell["observed_blobs"]={f"UNI:{p}":b for p,b in review["reviewed_blobs"].items()}
        cell["next_action"]="Conservar recibo de capacidad vigente; revalidar grafo, licencias, interfaces, fuentes y consumidores ante cualquier cambio; sin PASS, REUSE ni redistribución"
    return review


# Technical STEM-09..15 review of the exact native UNI contract execution
# produced by CI run 53077001035 (head 3cfbe3ff85795bfda1677f3506905eeaa901b604),
# attempt 1, job 164357614201, artifact 18376618450
# (sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c).
# H-25 cell review 2027-01-01: mechanism, consumer and test blobs aligned to the
# reconciled consumer head; module test counts recounted in the same receipt
# (1516/1516 OK). The receipt grants no PASS.
# Previous scope: checkout 337bac4, run 50108340114, artifact 17143991709.
UNI_EXTENDED_MODULE_TESTS={"STEM-09":21,"STEM-10":27,"STEM-11":10,"STEM-12":13,
                          "STEM-13":18,"STEM-14":27,"STEM-15":49}
UNI_EXTENDED_REVIEW={
    "checkout":"3cfbe3ff85795bfda1677f3506905eeaa901b604",
    "provenance":{
        "contracts":{"run_id":53077001035,"attempt":1,"job_id":164357614201,
                     "artifact_id":18376618450,
                     "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                     "tests_run":1516},
    },
    "cells":{
        "STEM-09":{"scope":"UNI_RECIBO_EQUIVALENTE_CONSUMO_UNICO_Y_CONTEXTO","module_tests":21,"blobs":{
            "sistema-maestro/stem/uni_receipts.py":"0f50710f4a635f4ad6eec58ff500d50670b25daf",
            "sistema-maestro/scripts/mm110_acceptance_receipts.py":"47f9512c910a18a2a6e2576759ad5bdab14b6f30",
            "sistema-maestro/tests/test_stem_uni_receipts.py":"fde7ed188aafc4fa1f122eef0fe54b3f07233012",
            "sistema-maestro/tests/test_mm110_acceptance_receipts.py":"44e77937cb49f48dbe77ccd4121ce5ab0683119e"}},
        "STEM-10":{"scope":"UNI_REGRESION_POR_IMPACTO_FUENTES_PREREQUISITOS","module_tests":27,"blobs":{
            "sistema-maestro/scripts/mm110_closure_inventory.py":"79d14c6192ad9ee3169c331a1e6c635984a69049",
            "sistema-maestro/tests/test_mm110_closure_inventory.py":"074af1970f8a33a1a7ddd7b1476cb03fa6d8e95d",
            "sistema-maestro/docs/mm110/MM110_MANIFEST.json":"c0c5b016f4893ba487d0b6fda0f0f677d06bdb0b"}},
        "STEM-11":{"scope":"UNI_LOTES_POR_MODULO_DECISION_INDIVIDUAL_SIN_PUBLICAR_INCOMPLETOS","module_tests":10,"blobs":{
            "sistema-maestro/scripts/mm110_acceptance_receipts.py":"47f9512c910a18a2a6e2576759ad5bdab14b6f30",
            "sistema-maestro/tests/test_mm110_acceptance_receipts.py":"44e77937cb49f48dbe77ccd4121ce5ab0683119e",
            "sistema-maestro/docs/mm110/MM110_MANIFEST.json":"c0c5b016f4893ba487d0b6fda0f0f677d06bdb0b"}},
        "STEM-12":{"scope":"UNI_PARALELISMO_SEGURO_SESIONES_PISTAS_DESBLOQUEOS","module_tests":13,"blobs":{
            "sistema-maestro/scripts/mm110_f01_store.py":"e5f71ec33c7f43dbdbbdd9c599b8cf56cfd32f84",
            "sistema-maestro/scripts/mm110_f01_session.py":"aa8a4c3420f66b87813b8e80f0d4de1528e2b57d",
            "sistema-maestro/tests/test_mm110_f01_store.py":"fa8e93a025682486136c6987bc66661e45efe67e"}},
        "STEM-13":{"scope":"UNI_LINAJE_EXACTO_RAMA_DISENO_APROBACION","module_tests":18,"blobs":{
            "sistema-maestro/scripts/branch_continuity.py":"2b77c4f2e89ab20f6da558eca518f4a0f406ec55",
            "sistema-maestro/tests/test_stem_branch_continuity.py":"6c6bcfe937e3d817578467850b3bf72fdcf44421",
            "sistema-maestro/tests/test_mm110_design_trace.py":"28dd897883c9adf185b5b4955f706396493d77bb"}},
        "STEM-14":{"scope":"UNI_INTEGRIDAD_SUSTANTIVA_PREREQUISITOS_APROBACIONES_GATES_SEPARADOS","module_tests":27,"blobs":{
            "sistema-maestro/scripts/mm110_closure_inventory.py":"79d14c6192ad9ee3169c331a1e6c635984a69049",
            "sistema-maestro/tests/test_mm110_closure_inventory.py":"074af1970f8a33a1a7ddd7b1476cb03fa6d8e95d",
            "sistema-maestro/scripts/validate_academia_play.py":"1d3c2c75619fff75ff17536be29fc782946ebf1c"}},
        "STEM-15":{"scope":"UNI_RENDIMIENTO_SAC_UNIDAD_ACEPTADA_SIN_DUPLICAR_CIERRES","module_tests":49,"blobs":{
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
        need(UNI_EXTENDED_REVIEW.get("checkout")=="3cfbe3ff85795bfda1677f3506905eeaa901b604",
             "reviewed checkout changed")
        tree=trees.get("UNI",{}) if isinstance(trees,dict) else None
        need(isinstance(tree,dict),"missing UNI tree")
        blobs=spec["blobs"]
        need(all(tree.get(path)==blob for path,blob in blobs.items()),
             "reviewed mechanism or consumer blobs changed")
        receipt=UNI_EXTENDED_REVIEW["provenance"]["contracts"]
        need(receipt.get("run_id")==53077001035 and receipt.get("attempt")==1
             and receipt.get("job_id")==164357614201
             and receipt.get("artifact_id")==18376618450
             and receipt.get("digest")=="sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c"
             and receipt.get("tests_run")==1516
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
# contract execution produced by CI run 53077001035 (head
# 3cfbe3ff85795bfda1677f3506905eeaa901b604), attempt 1, job 164357614201,
# artifact 18376618450
# (sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c).
# H-25 cell review 2027-01-01: STEM-04 pins and module count and the reconciled
# main adm_evidence blob aligned; the receipt records 1516/1516 OK and grants
# no PASS. Previous scope: checkout 337bac4, run 50108340114, artifact 17143991709.
UNI_BASE_MODULE_TESTS={"STEM-01":5,"STEM-02":40,"STEM-03":6,
                        "STEM-04":27,"STEM-06":22,"STEM-08":41}
UNI_BASE_REVIEW={
    "checkout":"3cfbe3ff85795bfda1677f3506905eeaa901b604",
    "provenance":{
        "contracts":{"run_id":53077001035,"attempt":1,"job_id":164357614201,
                     "artifact_id":18376618450,
                     "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                     "tests_run":1516},
    },
    "cells":{
        "STEM-01":{"scope":"UNI_AUTORIDAD_PRECEDENCIA_LOCAL_SIN_ADM_NI_SCI","module_tests":5,"blobs":{
            "sistema-maestro/stem/policy_sentinel.py":"831ecc00f35cdf21025447b6f462cc3c7e7397f2",
            "sistema-maestro/tests/test_stem_policy_sentinel.py":"bc80e729f01378c5190fc9a14d3a45a0fd8fc6ab",
            "sistema-maestro/CONSTITUCION.md":"5f5f6352b97dc269071190424a623dcb92c7342c",
            "sistema-maestro/RUNBOOK.md":"026fd8b16bc70dcc54f1f751dd965583a84a1cc7",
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
        "STEM-04":{"scope":"UNI_EJECUCION_PROPORCIONAL_FALLBACK_AMPLIO","module_tests":27,"blobs":{
            "sistema-maestro/scripts/mm110_closure_inventory.py":"79d14c6192ad9ee3169c331a1e6c635984a69049",
            "sistema-maestro/docs/mm110/MM110_MANIFEST.json":"c0c5b016f4893ba487d0b6fda0f0f677d06bdb0b",
            "sistema-maestro/tests/test_mm110_closure_inventory.py":"074af1970f8a33a1a7ddd7b1476cb03fa6d8e95d"}},
        "STEM-06":{"scope":"UNI_CONTINUIDAD_RAMA_CHECKPOINT_SIN_PROMOCION","module_tests":22,"blobs":{
            "sistema-maestro/scripts/branch_continuity.py":"aa3eb000f3c145653afa3b6fd4fee8b3f6b634bc",
            "sistema-maestro/scripts/provider_evidence.py":"6293f4d4c6033ccb495d097eaa517f4189a55675",
            "sistema-maestro/tests/test_stem_branch_continuity.py":"11f95791a927c9fad8005ebec798fec51fae7469",
            "sistema-maestro/tests/test_continuity.py":"4261519b6b193d6ea1aa075b35809ab07b71a461"}},
        "STEM-08":{"scope":"UNI_PRODUCTIVIDAD_UNIDAD_ACEPTADA_SAC_DIAGNOSTICO","module_tests":41,"blobs":{
            "sistema-maestro/stem/pace.py":"b1f1ab0c195d565b355eccb407c5b22665915333",
            "sistema-maestro/stem/productivity.py":"a9697ba3c1cbc68a7278105a022a603501d692d1",
            "sistema-maestro/stem/adm_evidence.py":"eff3479341d9a5c48e6680707d8763ee85ae554a",
            "sistema-maestro/stem/sci_evidence.py":"fe17c668a9cce98ea3efe812ea831ddae8ea2128",
            "sistema-maestro/stem/cross_repo_productivity.py":"4574172adac1d0f54d2fd230355383603c21ee85",
            "sistema-maestro/tests/test_stem_productivity.py":"b26660549477e9e24d8570469b64982a8b860cbd",
            "sistema-maestro/tests/test_stem_pace.py":"28dce5770c87c59288b723547f31f54221f10b00",
            "sistema-maestro/tests/test_stem_sac.py":"133cac3d6323570931a156d3877609c6f7a7eabd"}},
    },
}

# Exact native contract receipt reviewed for the current STEM-01 authority scope.
# Other base mechanisms retain their original reviewed checkpoint.
# STEM-01 UNI 2027-01-01: exact receipt review on curriculum/mm110 3cfbe3f.
# 5edb6be..3cfbe3f reconciled the coordinator chain (H-14) and recorded
# H-16/H-17; the 13 scoped authority pins and the five sentinel witnesses (OK
# in artifact 18376618450) are unchanged.
# Previous scope: checkout 5edb6be, run 52907050737, artifact 18306306842.
UNI_BASE_REVIEW["cells"]["STEM-01"]["current_scope"] = {
    "checkout": "3cfbe3ff85795bfda1677f3506905eeaa901b604",
    "contracts": {"run_id": 53077001035, "attempt": 1, "job_id": 164357614201,
                  "artifact_id": 18376618450,
                  "digest": "sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                  "tests_run": 1516},
    "test_results_sha256": "5b512995507bccc680057942e16176f96c6addf5e067b293236a47f498c4f2de",
    "tests": (
        "test_stem_policy_sentinel.SentinelTests.test_alerts_without_promotion",
        "test_stem_policy_sentinel.SentinelTests.test_authority_precedence_local_only_and_foreign_change_inert",
        "test_stem_policy_sentinel.SentinelTests.test_comments_not_findings",
        "test_stem_policy_sentinel.SentinelTests.test_guarded_repair_idempotent",
        "test_stem_policy_sentinel.SentinelTests.test_unknown_build_not_repaired",
    ),
}

# Exact native contract receipt reviewed for the current STEM-06 continuity
# scope. Historical base pins and test count remain preserved above.
# STEM-06 UNI 2027-01-01: exact receipt review on curriculum/mm110 3cfbe3f;
# the 26 continuity witnesses are OK in artifact 18376618450.
# Previous: checkout 5edb6be, run 52907050737, artifact 18306306842.
UNI_STEM06_CURRENT = {
    "checkout": "3cfbe3ff85795bfda1677f3506905eeaa901b604",
    "contracts": {"run_id": 53077001035, "attempt": 1, "job_id": 164357614201,
                  "artifact_id": 18376618450,
                  "digest": "sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                  "tests_run": 1516, "module_tests": 26},
    "blobs": {
        "sistema-maestro/scripts/branch_continuity.py": "2b77c4f2e89ab20f6da558eca518f4a0f406ec55",
        "sistema-maestro/scripts/provider_evidence.py": "6293f4d4c6033ccb495d097eaa517f4189a55675",
        "sistema-maestro/tests/test_stem_branch_continuity.py": "6c6bcfe937e3d817578467850b3bf72fdcf44421",
        "sistema-maestro/tests/test_continuity.py": "acc2e8f2b727537e355597b84f7e1d3b680082ec",
    },
    "blob_map_sha256": "4ff89adb7699cd399d217d50aa2d650d9c46485785d276a3013ff002f7cc031f",
    "tests": (
        "test_continuity.TestV41Operational.test_checkpoint_rejects_missing_render_id",
        "test_continuity.TestV41Operational.test_design_approval_requires_revision",
        "test_continuity.TestV41Operational.test_human_certification_not_automatic",
        "test_continuity.TestV41Operational.test_invalid_event_level",
        "test_continuity.TestV41Operational.test_lab_not_applicable_needs_reason",
        "test_continuity.TestV41Operational.test_main_stem_vigence_checkpoint_is_accepted",
        "test_continuity.TestV41Operational.test_malformed_stem_vigence_checkpoint_is_rejected",
        "test_continuity.TestV41Operational.test_manual_a11y_pass_needs_reviewer",
        "test_continuity.TestV41Operational.test_oracle_not_applicable_disallowed",
        "test_continuity.TestV41Operational.test_valid_continuity",
        "test_continuity.TestV41Operational.test_valid_event",
        "test_stem_branch_continuity.BranchContinuityTests.test_aligned_history_distinct_checkpoints",
        "test_stem_branch_continuity.BranchContinuityTests.test_coordinator_stem_vigence_extension_is_compatible",
        "test_stem_branch_continuity.BranchContinuityTests.test_foreign_checkpoint_rejected",
        "test_stem_branch_continuity.BranchContinuityTests.test_incomplete_run_page_rejected",
        "test_stem_branch_continuity.BranchContinuityTests.test_latest_failure_not_hidden",
        "test_stem_branch_continuity.BranchContinuityTests.test_malformed_coordinator_stem_vigence_extension_fails_closed",
        "test_stem_branch_continuity.BranchContinuityTests.test_moving_head_not_certified",
        "test_stem_branch_continuity.BranchContinuityTests.test_one_missing_main_commit",
        "test_stem_branch_continuity.BranchContinuityTests.test_pr_success_not_exact_checkout",
        "test_stem_branch_continuity.UniMacroTests.test_current_revocation_changes_selection_without_promotion",
        "test_stem_branch_continuity.UniMacroTests.test_duplicate_scope_and_invalid_approval_fail_closed",
        "test_stem_branch_continuity.UniMacroTests.test_git_blob_against_independent_git_hash_object",
        "test_stem_branch_continuity.UniMacroTests.test_pinned_provider_blob_and_missing_evidence",
        "test_stem_branch_continuity.UniMacroTests.test_proposed_modules_are_not_approved_competency_denominator",
        "test_stem_branch_continuity.UniMacroTests.test_same_name_different_design_and_renamed_branch_do_not_inherit",
    ),
    "test_results_sha256": "00b5ca769851b48bdd41830a45e1a0928df2ce421734658768643f2f80b01e25",
}


# H-27 UNI 2027-01-02: consumer cut notes are also written as "Corte STEM UNI".
UNI_STEM_RECORD_NOTE=re.compile(r"(?:STEM-(0[1-9]|1[0-5]) UNI|Corte STEM UNI)\b")

def _uni_record_sections(text):
    """Split a fiche into its preamble and "## " sections, marking sync placement."""
    chunks=[[[],False]]; in_sync=False
    for line in text.splitlines(keepends=True):
        if line.startswith("## "):
            chunks.append([[],in_sync])
        chunks[-1][0].append(line)
        if line.startswith("<!-- stem-sync:v1"): in_sync=True
        elif line.startswith("<!-- /stem-sync:v1"): in_sync=False
    return [("".join(lines).rstrip(),sync) for lines,sync in chunks]


def uni_record_sections_added(old,new):
    """Only whole "## " sections were added; every previous section is intact.

    H-27 UNI 2027-01-02: writers append at the end or insert new cuts above the
    standing policy sections, and cumulative successors combine both. Each
    previous section must survive byte for byte (trailing blank lines aside)
    and in order; each added section must be whole, outside stem-sync:v1 and
    free of sync markers.
    """
    if not (isinstance(old,str) and isinstance(new,str)) or len(new)<=len(old):
        return False
    before,after=_uni_record_sections(old),_uni_record_sections(new)
    if before[0]!=after[0]:
        return False
    pos=1; added=0
    for section in before[1:]:
        while pos<len(after) and after[pos][0]!=section[0]:
            text,sync=after[pos]
            if sync or "<!-- stem-sync:v1" in text or "<!-- /stem-sync:v1" in text: return False
            pos+=1; added+=1
        if pos==len(after): return False
        pos+=1
    for text,sync in after[pos:]:
        if sync or "<!-- stem-sync:v1" in text or "<!-- /stem-sync:v1" in text: return False
        added+=1
    return added>0


def uni_stem01_record_equivalence(get, baseline, head, tree):
    """Prove a record-only successor; never authorize general evidence reuse."""
    result={"baseline":baseline,"head":head,"verified":False,
            "authority":"STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"}
    try:
        need(isinstance(baseline,str) and SHA.fullmatch(baseline)
             and isinstance(head,str) and SHA.fullmatch(head) and baseline!=head,
             "invalid UNI record comparison identity")
        diff=get(REPOS["AP"],"compare/"+baseline+"..."+head)
        commits=diff.get("commits") or []
        need(diff.get("status")=="ahead" and diff.get("base_commit",{}).get("sha")==baseline
             and diff.get("merge_base_commit",{}).get("sha")==baseline
             and diff.get("total_commits")==len(commits) and commits
             and commits[-1].get("sha")==head,"UNI record successor ancestry unverified")
        files=diff.get("files")
        allowed={"continuity.json"}|{f"sistema-maestro/stem/STEM-{n:02d}.md" for n in range(1,16)}
        need(isinstance(files,list) and 0<len(files)<300
             and all(f.get("status")=="modified" and f.get("filename") in allowed
                     and not f.get("previous_filename") for f in files)
             and len({f["filename"] for f in files})==len(files),
             "UNI successor includes non-record or incomplete changes")
        proofs={}
        for f in files:
            path=f["filename"]
            old,old_blob=read_text(get,REPOS["AP"],baseline,path)
            new,new_blob=read_text(get,REPOS["AP"],head,path)
            need(new_blob==tree.get(path)==f.get("sha"),"UNI record tree identity mismatch")
            if path=="continuity.json":
                before,after=json.loads(old),json.loads(new)
                prev=before.pop("last_verified_commands")
                current=after.pop("last_verified_commands")
                for field in ("repo_head_sha","qa_ci_verified_sha"):
                    if field in before or field in after:
                        need(isinstance(after.get(field),str)
                             and SHA.fullmatch(after[field]) is not None,
                             "UNI continuity pointer is not a commit identity")
                    before.pop(field,None); after.pop(field,None)
                for field in ("last_observed_at","next_action"):
                    if field in before or field in after:
                        need(isinstance(after.get(field),str),
                             "UNI continuity note field changed type")
                    before.pop(field,None); after.pop(field,None)
                extra=len(current)-len(prev)
                need(before==after and isinstance(prev,list) and isinstance(current,list)
                     and extra>0 and all(isinstance(x,str) for x in current),
                     "UNI continuity changed beyond STEM-01 notes")
                # H-27: two writers may add notes at the head and at the tail; the
                # previous list must survive intact as one contiguous block.
                inserted=next((current[:i]+current[i+len(prev):] for i in range(extra+1)
                               if current[i:i+len(prev)]==prev),None)
                need(inserted is not None
                     and all(UNI_STEM_RECORD_NOTE.match(x) for x in inserted),
                     "UNI continuity changed beyond STEM-01 notes")
            else:
                need(uni_record_sections_added(old,new),"UNI STEM history was modified")
            proofs[path]={"baseline_blob":old_blob,"head_blob":new_blob}
        return result|{"verified":True,"files":proofs}
    except Exception as exc:
        return result|{"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}


def reviewed_uni_stem01_current(trees,head,contract):
    spec=UNI_BASE_REVIEW["cells"]["STEM-01"]["current_scope"]
    base={"authority":"REVIEWED_STEM_BASE_IMPLEMENTATION_ONLY","stem":"STEM-01",
          "scope":"UNI_AUTORIDAD_PRECEDENCIA_LOCAL_SIN_ADM_NI_SCI",
          "closure_authorized":False,"reuse_authorized":False,
          "certification_transfer":False,"publication_authorized":False}
    try:
        need(isinstance(head,str) and SHA.fullmatch(head),"invalid UNI STEM-01 checkout")
        equivalence=None
        if head!=spec["checkout"]:
            equivalence=(contract or {}).get("stem01_record_equivalence") or {}
            need(equivalence.get("verified") is True
                 and equivalence.get("baseline")==spec["checkout"] and equivalence.get("head")==head
                 and equivalence.get("authority")=="STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE",
                 "UNI STEM-01 checkout differs without verified record-only equivalence")
        need(spec["contracts"]=={
            "run_id":53077001035,"attempt":1,"job_id":164357614201,
            "artifact_id":18376618450,
            "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
            "tests_run":1516}, "UNI STEM-01 receipt identity changed")
        test_results={t:"OK" for t in spec["tests"]}
        need(len(test_results)==5
             and hashlib.sha256(json.dumps(test_results,sort_keys=True,separators=(",",":")).encode()).hexdigest()
                 ==spec["test_results_sha256"]
                 =="5b512995507bccc680057942e16176f96c6addf5e067b293236a47f498c4f2de",
             "UNI STEM-01 reviewed test inventory changed")
        tree=trees.get("UNI",{})
        pins={**UNI_BASE_REVIEW["cells"]["STEM-01"]["blobs"],
              **UNI_V6_LOCAL, **UNI_V6_TRANSITIVE_BLOBS}
        need(all(tree.get(p)==b for p,b in pins.items()),"UNI STEM-01 scoped dependency changed")
        need(isinstance(contract,dict) and contract.get("status")=="INTEROPERABILITY_VERIFIED"
             and contract.get("reviewed_entry_blob")==UNI_V6_ENTRY
             and contract.get("local_authority_blobs")==UNI_V6_LOCAL,
             "UNI STEM-01 current authority not verified")
        transitive=contract.get("transitive_dependencies") or {}
        need(transitive.get("complete") is True
             and set(transitive.get("closure",()))==set(UNI_V6_TRANSITIVE_BLOBS),
             "UNI STEM-01 declared authority graph incomplete")
        links=contract.get("uni_v2_2_links") or {}
        need(set(links)==set(UNI_V6_URL_PINS) and all(
            links[p].get("revision")==revision and links[p].get("blob")==blob
            for p,(revision,blob) in UNI_V6_URL_PINS.items()),
            "UNI STEM-01 linked profiles differ")
        boundary=contract.get("dependency_boundary") or {}
        authority=boundary.get("authority_dependency_review") or {}
        need(boundary.get("consumer_head")==head and authority.get("requires_review") is False,
             "UNI STEM-01 consumer boundary requires review")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "checkout":head,"reviewed_checkout":spec["checkout"],
                     "record_equivalence":equivalence,"reviewed_provenance":dict(spec["contracts"]),
                     "reviewed_tests":list(spec["tests"]),"reviewed_blobs":pins,
                     "limits":"Exact reviewed authority scope only; full causal boundary, product PASS and reuse remain unverified."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}


def reviewed_uni_stem06_current(trees,head,contract=None):
    spec=UNI_STEM06_CURRENT
    base={"authority":"REVIEWED_STEM_BASE_IMPLEMENTATION_ONLY","stem":"STEM-06",
          "scope":"UNI_CONTINUIDAD_RAMA_CHECKPOINT_SIN_PROMOCION",
          "closure_authorized":False,"reuse_authorized":False,
          "certification_transfer":False,"publication_authorized":False}
    try:
        need(isinstance(head,str) and SHA.fullmatch(head),"invalid UNI STEM-06 checkout")
        equivalence=None
        if head!=spec["checkout"]:
            # A STEM record commit must not invalidate the continuity scope it records.
            equivalence=(contract or {}).get("stem06_record_equivalence") or {}
            need(equivalence.get("verified") is True
                 and equivalence.get("baseline")==spec["checkout"] and equivalence.get("head")==head
                 and equivalence.get("authority")=="STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE",
                 "UNI STEM-06 checkout requires review")
        tree=trees.get("UNI",{}) if isinstance(trees,dict) else None
        need(isinstance(tree,dict),"missing UNI tree")
        pins=spec["blobs"]
        required={"sistema-maestro/scripts/branch_continuity.py",
                  "sistema-maestro/scripts/provider_evidence.py",
                  "sistema-maestro/tests/test_stem_branch_continuity.py",
                  "sistema-maestro/tests/test_continuity.py"}
        need(isinstance(pins,dict) and set(pins)==required
             and all(isinstance(v,str) and SHA.fullmatch(v) for v in pins.values()),
             "UNI STEM-06 reviewed blob inventory changed")
        need(hashlib.sha256(json.dumps(pins,sort_keys=True,separators=(",",":")).encode()).hexdigest()
             ==spec["blob_map_sha256"]
             =="4ff89adb7699cd399d217d50aa2d650d9c46485785d276a3013ff002f7cc031f",
             "UNI STEM-06 reviewed blob fingerprint changed")
        need(all(tree.get(p)==b for p,b in pins.items()),
             "UNI STEM-06 continuity or consumer blobs changed")
        need(spec["contracts"]=={
            "run_id":53077001035,"attempt":1,"job_id":164357614201,"artifact_id":18376618450,
            "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
            "tests_run":1516,"module_tests":26},"UNI STEM-06 receipt identity changed")
        tests=spec["tests"]
        test_results={t:"OK" for t in tests}
        need(isinstance(tests,(list,tuple)) and len(test_results)==26
             and all(isinstance(t,str) and
                     t.startswith(("test_stem_branch_continuity.","test_continuity."))
                     for t in tests)
             and hashlib.sha256(json.dumps(test_results,sort_keys=True,separators=(",",":")).encode()).hexdigest()
                 ==spec["test_results_sha256"]
                 =="00b5ca769851b48bdd41830a45e1a0928df2ce421734658768643f2f80b01e25",
             "UNI STEM-06 reviewed test inventory changed")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "checkout":head,"reviewed_checkout":spec["checkout"],
                     "record_equivalence":equivalence,
                     "reviewed_provenance":dict(spec["contracts"]),
                     "reviewed_tests":list(tests),"reviewed_blobs":dict(pins),
                     "limits":"Exact branch and checkpoint continuity scope only; checkpoint, PR and publication reconciliation, full causal boundary, product PASS and reuse remain unverified. Revalidate on mechanism, consumer, test or receipt change."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}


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
        need(UNI_BASE_REVIEW.get("checkout")=="3cfbe3ff85795bfda1677f3506905eeaa901b604",
             "reviewed checkout changed")
        tree=trees.get("UNI",{}) if isinstance(trees,dict) else None
        need(isinstance(tree,dict),"missing UNI tree")
        blobs=spec["blobs"]
        need(all(tree.get(path)==blob for path,blob in blobs.items()),
             "reviewed mechanism or consumer blobs changed")
        receipt=UNI_BASE_REVIEW["provenance"]["contracts"]
        need(receipt.get("run_id")==53077001035 and receipt.get("attempt")==1
             and receipt.get("job_id")==164357614201
             and receipt.get("artifact_id")==18376618450
             and receipt.get("digest")=="sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c"
             and receipt.get("tests_run")==1516
             and spec.get("module_tests")==UNI_BASE_MODULE_TESTS.get(key),
             "reviewed receipt provenance changed")
        return base|{"status":"IMPLEMENTATION_SCOPE_VERIFIED","closure_authorized":True,
                     "reviewed_provenance":{**receipt,"module_tests":spec["module_tests"]},
                     "reviewed_blobs":dict(blobs),
                     "limits":"Technical UNI base scope review on exact checkout and contract receipt. Not product PASS, curriculum acceptance, publication, academic, empirical or manual accessibility approval. Revalidate on mechanism, consumer, test, UI or receipt change."}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return base|{"status":"REVIEW_REQUIRED","reason":str(exc)}

def apply_uni_base_closure(cell,index,trees,contract_review=None,coordinator_review=None):
    if index==1:
        review=reviewed_uni_stem01_current(trees,cell.get("head"),contract_review)
    elif index==6:
        review=reviewed_uni_stem06_current(trees,cell.get("head"),contract_review)
    else:
        review=reviewed_uni_base_closure(index,trees)
    if index==1 and review["closure_authorized"]:
        coordinator=coordinator_review if isinstance(coordinator_review,dict) else {}
        if not (coordinator.get("integrated") is True
                and isinstance(coordinator.get("head"),str) and SHA.fullmatch(coordinator["head"])):
            review={"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                    "status":"REVIEW_REQUIRED","closure_authorized":False,
                    "candidate_scope_review":review,"coordinator":coordinator,
                    "reason":"UNI STEM-01 coordinator instrument is not integrated"}
        else:
            review["coordinator"]=coordinator
    if index==1 and not review["closure_authorized"]:
        cell["state"]="PARCIAL"
        cell["closure_authorized"]=False
        cell["next_action"]="Revalidar autoridad y recibo del consumidor exacto; conservar el historial"
    if index==6 and not review["closure_authorized"]:
        cell["state"]="PARCIAL"
        cell["closure_authorized"]=False
        cell["next_action"]="Revalidar continuidad de rama y recibo del consumidor exacto; conservar el historial"
    cell["evidence"]=review
    if review["closure_authorized"]:
        cell["state"]="IMPLEMENTADO"
        cell["closure_authorized"]=True
        cell["missing_paths"]=[]
        cell["observed_blobs"]={f"UNI:{p}":b for p,b in review["reviewed_blobs"].items()}
        cell["next_action"]="Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación"
    return review


def summarize_matrix(cells):
    """Validate the 75-cell view while keeping the historical 40 series separate."""
    expected={(repo,f"STEM-{i:02d}") for repo in REPOS.values() for i in range(1,16)}
    keys={(x.get("repository"),x.get("stem")) for x in cells if isinstance(x,dict)}
    need(len(cells)==len(keys)==75 and keys==expected,"incomplete or duplicate 75-cell inventory")
    need(all(isinstance(x,dict) and x.get("repository") in REPOS.values() and x.get("state") in STATES for x in cells),"invalid or misattributed transversal cell")
    base=[x for x in cells if int(x["stem"].split("-")[1])<=8]
    extended=[x for x in cells if int(x["stem"].split("-")[1])>8]
    need(len(base)==40 and len(extended)==35,"matrix series partition mismatch")
    def counts(rows):
        c=Counter(x["state"] for x in rows)
        return {k:c[k] for k in STATES}
    return {"base_total":40,"extended_total":35,"total":75,
            "counts":counts(cells),"counts_base":counts(base),"counts_extended":counts(extended)}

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


# STEM-01 UN-01 audit 2026-12-28: consumer instruments outside the reviewed
# authority set. Observation only: a change here is surfaced as unreviewed and
# keeps the selective boundary incomplete. It never grants or revokes status.
UNI_BOUNDARY_OBSERVED = {
    "sistema-maestro/stem/uni_receipts.py":
        # 5913c210 -> 0f50710f reviewed 2026-12-31: adds the missing `import os` (H-23).
        ("UNI native receipt reader", "0f50710f4a635f4ad6eec58ff500d50670b25daf"),
    "sistema-maestro/scripts/mm110_acceptance_receipts.py":
        ("U09/U10 project_amsmath projection", "47f9512c910a18a2a6e2576759ad5bdab14b6f30"),
    "sistema-maestro/scripts/branch_continuity.py":
        ("MM-110 continuity and SAC work selection", "2b77c4f2e89ab20f6da558eca518f4a0f406ec55"),
    "sistema-maestro/stem/implementation_audit.py":
        # 3d27abd0 -> b94c4c38 -> ccfe3afb reviewed 2026-12-31 (H-14): the consumer
        # copy was reconciled to this coordinator auditor; H-14 rebaseline PR.
        ("reconciled local auditor copy", "ccfe3afb68a2d9ce09ed9131c609727ece24a2ba"),
    "sistema-maestro/stem/policy_sentinel.py":
        ("divergent local policy sentinel copy", "831ecc00f35cdf21025447b6f462cc3c7e7397f2"),
}


def uni_dependency_boundary(tree, coordinator, head_sha, tracked):
    """Make the UNI consumer boundary explicit without changing the review status."""
    need(SHA.fullmatch(head_sha or ""), "invalid UNI consumer checkout")
    rows = {}
    for path, (role, observed) in UNI_BOUNDARY_OBSERVED.items():
        current = tree.get(path)
        status = ("MISSING" if current is None else
                  "UNCHANGED_SINCE_OBSERVATION" if current == observed else "CHANGED_UNREVIEWED")
        rows[path] = {"role": role, "observed_baseline": observed, "current": current,
                      "coordinator": coordinator.get(path), "status": status}
    changed = sorted(p for p, r in rows.items() if r["status"] != "UNCHANGED_SINCE_OBSERVATION")
    # Compare the already declared authority dependencies as well as the fixed
    # instrument boundary. A matching pin is an observation, not a proof of
    # independence from other files or permission to reuse evidence.
    pins = {}
    for source in (UNI_V6_TRANSITIVE_BLOBS, UNI_V6_LOCAL, CURRENT_LOCAL["UNI"]):
        for path, blob in source.items():
            pins.setdefault(path, set()).add(blob)
    for path, (_, blob) in UNI_BOUNDARY_OBSERVED.items():
        pins.setdefault(path, set()).add(blob)
    authority_rows = {}
    for path in sorted(set(tracked)):
        expected = sorted(pins.get(path, ()))
        current = tree.get(path)
        status = ("PIN_CONFLICT" if len(expected) > 1 else
                  "MISSING" if current is None else
                  "UNPINNED" if not expected else
                  "UNCHANGED_SINCE_OBSERVATION" if current == expected[0] else
                  "CHANGED_UNREVIEWED")
        authority_rows[path] = {"expected": expected, "current": current,
                                "coordinator": coordinator.get(path), "status": status}
    authority_review = {
        "dependencies": authority_rows,
        "requires_review": any(r["status"] != "UNCHANGED_SINCE_OBSERVATION"
                               for r in authority_rows.values()),
        "authority": "OBSERVATION_ONLY_NO_PASS_NO_REUSE",
    }
    return {"authority": "OBSERVATION_ONLY_NO_PASS_NO_REUSE", "consumer_head": head_sha,
            "authority_dependency_review": authority_review,
            "tracked": sorted(set(tracked)), "untracked_pertinent": rows,
            "unreviewed_changes": changed, "boundary_complete": False,
            "impact": "UNKNOWN" if changed else "NO_INDEPENDENCE_PROOF",
            "reuse_authorized": False, "dispatch_authorized": False, "product_pass": False}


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
        # The reviewed SIM runner retains M0 and adds a separate --cell-scope mode.
        if (member == "SIM" and path == "scripts/qa-module.mjs"
                and adm01_revision(member, tree.get(ADM_MATRIX))
                and not adm_instrument_delta(member, 1, tree)):
            continue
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
    result = {"status": "INTEROPERABILITY_VERIFIED", "role": prior["role"], "license": prior["license"],
            "authority": "STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS",
            "review_profile": "STEM_22_" + member + "_SCOPED", "reviewed_entry_blob": actual,
            "canonical_revision": main, "local_revision": head_sha, "historical_review": prior,
            "reviewed_dependency_blobs": deps, "supplementary_links": witnesses,
            "local_authority_blobs": {p: tree[p] for p in sorted(set(LOCAL_AUTHORITY[member]) | set(CURRENT_LOCAL[member]))},
            "delta": CURRENT_DELTAS[member], "closure_authorized": False,
            "product_pass": False, "reuse_authorized": False, "dispatch_authorized": False,
            "publication_authorized": False, "changed_dependencies": [], "unverified_dependencies": []}
    if member == "UNI":
        tracked = (set(LOCAL_AUTHORITY[member]) | set(CURRENT_LOCAL[member]) | set(deps)
                   | {PROMPT, "sistema-maestro/PROMPT_MAESTRO.md",
                      "sistema-maestro/scripts/branch_continuity.py"})
        result["dependency_boundary"] = uni_dependency_boundary(tree, trees["AP"], head_sha, tracked)
    return result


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
    summarize_matrix(cells)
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
    if member=="PLUS" and index in (4,5,6,8):
        reviewed=s19.get("reviewed_campaigns",{})
        if reviewed.get("authority")=="ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE":
            labels=[]
            for row in reviewed.get("campaigns",[]):
                if (row.get("status")=="EXACT_CAMPAIGN_OBSERVED" and row.get("action") in
                    ("WAIT_EXISTING","REVIEW_RESULT","RECOVER_RESULT") and row.get("reuse_authorized") is False
                    and row.get("dispatch_authorized") is False and row.get("acceptance")=="REVIEW_REQUIRED"
                    and row.get("verified_completed_mutants") is None and row.get("aggregate_verified") is False
                    and row.get("pr") in (71,72) and row.get("scope")==("full" if row["pr"]==71 else "focused")):
                    labels.append(f"{row['action']} S19 PR #{row['pr']} ({row['scope']}, run {row['run']})")
            if labels:
                gap=("Campañas candidatas separadas: "+"; ".join(labels)+
                     "; conservar evidencia histórica #65 separada; no nuevo despacho equivalente ni transferencia de aceptación; "+gap)
    if member=="PLUS" and index in (5,6,8):
        residual=focused_residual_action(s19)
        action=focused_export_action(s19)
        gap=(residual or (action+"; " if action else ""))+gap
    # Explicitly report contract drift rather than granting closure from a
    # successful lookup. Full authority/license/compatibility review remains.
    if index==1 and policy and not policy.get("content_compatible"):
        gap="Reconciliar referencias locales con revisión coordinadora vigente; "+gap
    if member in ("PLAY","SIM") and index in (5,8) and obs:
        from adm_evidence import checked_active_producer
        pending=obs.get("active_producer")
        if checked_active_producer(REPOS[member],head_sha,pending):
            gap=("WAIT_EXISTING run "+str(pending["run_id"])+" attempt "+str(pending["attempt"])+
                 "; preservar productor exacto y recuperar su resultado, sin nuevo despacho equivalente; trabajo independiente continúa; "+gap)
    if member in ("PLAY","SIM") and index==8 and obs:
        selection=obs.get("sac_selection",{})
        diagnostic=selection.get("diagnostic") or {}
        if (selection.get("status")=="ADVISORY_SELECTED" and
                diagnostic.get("action") in ("INVESTIGATE","REOPEN_AND_INVESTIGATE")):
            gap=("SAC "+diagnostic["action"]+" "+diagnostic["scope"]+" / "+selection["cohort_kind"]+
                 ": investigar señales "+", ".join(diagnostic["signals"])+
                 "; contrastar admisiones nativas y candidatos existentes, sin extrapolar la cohorte ni repetir certificación; "+gap)
        elif (selection.get("status")=="ADVISORY_SELECTED" and
              diagnostic.get("action") in SAC_CAUSAL_FOLLOWUP):
            gap=("SAC REVISAR "+diagnostic["action"]+" "+diagnostic["scope"]+" / "+selection["cohort_kind"]+
                 ": recuperar la revisión causal y su decisión en continuidad nativa; sin despacho ni PASS; "+gap)
    if member=="SIM" and index==8 and obs:
        native=obs.get("native_role_selection") or {}
        if native.get("native_projection_present"):
            # Keep the legacy investigation visible, but do not let its 18
            # historical IDs govern the active role work queue.
            actions=[]
            for role in native["order"]:
                selected=native["roles"][role]
                action=selected["action"]
                label="SAC "+action+" "+selected["scope"]
                if action in ("INVESTIGATE","REOPEN_AND_INVESTIGATE"):
                    label+=": investigar "+", ".join(selected["diagnostic"]["signals"])
                elif action in SAC_CAUSAL_FOLLOWUP:
                    label+=": revisar decisión causal y fuentes en continuidad nativa, sin despacho ni PASS"
                elif action=="RECOVER_EVIDENCE":
                    label+=": recuperar evidencia nativa vigente"
                else:
                    label+=": ampliar cobertura elegible y medir sin repetir checkout"
                actions.append(label)
            gap=("Prioridad nativa (sin despacho): "+"; ".join(actions)+
                 "; recuperar brechas globales por modalidad sin inferir numerador exclusivo; "+
                 "diagnóstico histórico separado: "+gap)
    if member in ("PLAY","SIM") and index==5 and obs:
        batch=obs.get("criterion_batch") or {}
        counts=batch.get("counts",{})
        if batch.get("status")=="NATIVE_PLAY_PARTITION_RECONCILED":
            gap=(f"Conservar {counts['preserved']} decisiones nativas; "
                 f"reconciliar solo {counts['revalidation']} revalidaciones y {counts['review']} revisiones indexadas; "
                 "resolver dependencias por criterio sin transferir PASS; "+gap)
            ob=batch.get("operations_b_source_review") or {}
            if ob.get("status")=="NATIVE_B_OBSERVATIONS_BOUND":
                n=ob["counts"].get("VERIFIED",0)
                gap=(f"Conservar {n}/{ob['observed']} observaciones B de Operaciones ligadas a fuente, "
                     "productor y dependencias; revisar solo excepciones y autoridad de reutilización pendiente; "+gap)
            elif ob:
                gap="REVIEW localizado de observaciones B de Operaciones; no repetir admisiones nativas; "+gap
            ce=batch.get("ce01_source_review") or {}
            if ce.get("status")=="HISTORICAL_SOURCE_AUTHENTICATED_TRACKED_INPUTS_MATCH":
                gap="Conservar recibo CE01 autenticado de 9 IDs y 25 dependencias Git; revisar entorno y autoridad REUSE pendientes; "+gap
            elif ce.get("status")=="NODE_IDENTITY_ONLY_REVIEW_UI" and ce.get("component_m4"):
                ui=ce["component_m4"]
                gap=(f"CE01 M4 componente aislado: 144 recorridos de 9 modelos, artefacto {ui['artifact']}. "
                     "Revisar ruta real y publicación por separado, sin PASS ni REUSE. "+gap)
            elif ce.get("status")=="NODE_IDENTITY_ONLY_REVIEW_UI":
                gap=("CE01 conserva identidad Node de 9 modelos. Recuperar evidencia de interfaz por ID "
                     "y verificar publicación por separado, sin trasladar PASS ni REUSE. "+gap)
            elif ce:
                gap="REVIEW localizado del recibo CE01; conservar el resto del índice sin repetir certificación; "+gap
        elif batch.get("status")=="NATIVE_NUMERIC_RECEIPTS_RECONCILED":
            gap=(f"Conservar evidencia de {counts.get('PRESERVE_MATCHED_NUMERIC_SUBCHECK',0)} subchecks numéricos "
                 "reconciliados con logs reales; revisar únicamente los incompatibles y ampliar criterio semántico; "
                 "sin nuevo despacho ni autorización global REUSE; "+gap)
            nc=batch.get("native_consumer_review") or {}
            if nc.get("status")=="NATIVE_SOURCE_DOSSIER_TASK_RECONCILED":
                n=nc["counts"].get("PRESERVE_INDEPENDENT_B_COMPLETE_REMAINING",0)
                remain=", ".join(f"{k}={v}" for k,v in sorted(nc["remaining_criterion_counts"].items()))
                gap=f"Conservar {n} B independientes vinculados al expediente y tarea; completar criterios nativos restantes ({remain}); sin nueva aceptación. "+gap
            elif nc.get("status")=="REVIEW_REQUIRED":
                gap="REVIEW localizado de consumo nativo B; conservar recibos numéricos históricos sin duplicar ejecución; "+gap
        elif batch.get("status")=="REVIEW_REQUIRED":
            gap="Recuperar recibo de criterio no autenticado, sin repetir la certificación equivalente; "+gap
    if member=="SIM" and index in (6,8) and obs:
        recovery=obs.get("candidate_recovery") or {}
        if recovery.get("status") in ("RECOVER_EXISTING","RECOVER_SUCCESSOR"):
            label=" (recibo histórico; REVIEW): " if recovery["status"]=="RECOVER_SUCCESSOR" else " (150 Estudio, 18 Simulacro; REVIEW): "
            gap=(recovery["status"]+" NATURALES-01 PR #"+str(recovery["pr"])+label
                 +recovery["next_action"]+" Trabajo independiente continúa; "+gap)
    if member == "AP" and index == 8 and obs:
        gap = UNI_WORK_ACTIONS.get(obs.get("uni_work_selection", {}).get("action"), gap)
    return {"repository":REPOS[member],"stem":f"STEM-{index:02d}","scope":scope,"state":state,
            "head":head_sha,"observed_blobs":files,"missing_paths":missing,"evidence":obs if index in (5,6,8) else None,
            "policy":policy if index==1 else None,
            "historical_prs":[f"https://github.com/{REPOS[member]}/pull/{n}" for n in (PRS[member][index-1] if index<=8 else [])],
            "next_action":gap,"closure_authorized":False}

# Immutable reviews, keyed by the ADM revision actually tested after integration.
# Never apply a decision to another checkout merely because its matrix matches.
ADM_MATRIX="qa/certification/stem-adm-matrix-2026-12-16.json"
ADM_REVIEW={
    "PLAY":("e8cad8d4b395a7e5d80a0b593adcceb2e928635a","0479ccb9a95110bcdf7c6231a9d2406a9deaf42e",
            50042773981,154269052450,17110587323,"56966c8fa27a4bb75b2362ea25b49c1d965f7b976898e14581ab58843acd8266"),
    "SIM":("02889ab9461a21c9b8d11626ce65c41499982eb2","d375e6c4f2b211dd1c022fcb11044cb2a32bb031",
           50043447713,154271269335,17112045064,"668f3340fd20aefbe10fa48eb8de487c789152be5a5392aa04eb3e2e762de6c8")}
ADM_TESTS={
    "PLAY":{
        2:("native B executes visible keys independently and fails closed on ambiguous options or unsupported steps",),
        3:("STEM-03 Play: identity index blocks exact/permuted duplicate and allows parametric G consolidation",),
        5:("STEM-05 publishes the reviewed Operations graph against the exact checkout and attempt",
           "STEM-05 batches require the dependency snapshot observed by the native index"),
        6:("STEM-06: canonical RDG writer checks one real frozen selection before CAS",
           "STEM-06 Play: branch/SHA wait keeps attempt and M1/M2; concurrent writer claim fails closed"),
        7:("STEM-07: public Cell capabilities agree with live games and Repaso without item data",),
        8:("STEM-08: complete Cell selection is not a stalled open cohort; invalidate the scoped observation on drift",)},
    "SIM":{
        2:("STEM-02 scoring: independent eight-model oracle, threshold and remediation boundaries",
           "STEM-02 scoring: invalid input and soft skill separation"),
        3:("STEM-03 PAA: identity index blocks exact/permuted duplicate and allows parametric G consolidation",),
        5:("STEM-05 PAA: per-criterion evidence revalidates only affected criterion and rejects forged hashes",),
        6:("STEM-06: recover ownership and version from the same attempt history",
           "STEM-06 CAS: independent processes cannot both claim the same writer scope on a shared branch"),
        7:("STEM-07: even complete totals cannot hide a broken guided link or transfer",
           "STEM-07: absent and altered Play capabilities never propagate item data"),
        8:("STEM-08: bound Pages windows preserve the partial-build diagnosis and reject changed evidence",)}}

# Current 15-cell ADM matrices, revalidated after closure by their executors.
# Each pin binds the exact integrated checkout, the matrix-only successor of the
# E1 checkout, the authenticated CI archive, the exact-successor Pages run and
# the native positive/negative controls observed in that CI log. The historical
# ADM_REVIEW pins above keep their original meaning for their own checkouts.
ADM_CURRENT_CELLS=tuple(f"STEM-{n:02d}" for n in range(1,16))
ADM_CURRENT_REVIEW={
    "PLAY":{"head":"e8654f9a32fe50ebe7ea16e0ddea5059436fc4a4",
            "matrix_blob":"212bb079c08b78f2bdf5edd1ca1ab285571cd18d",
            "source_head":"96648ed3c9bcdef4857269dccfd9b963ba0e6bab",
            "closure_commit":"a35a2bd4507fac3675db99862a702093a79b6e62",
            "source_ci_run":51268381244,"source_pages_run":51269573669,
            "ci_run":51279752858,"job":"verificar","job_id":158404539617,
            "artifact":"phuma-rdg-incremental-work-queue","artifact_id":17640616892,
            "digest":"sha256:6df28bc3206ff0b3b77a828beed8fc6598c5e895c59557eec25ae42fb58881e8",
            "member_file":"qa-rdg-work-queue.json",
            "steps":("v7.8.1 - verificar integridad de PDF originales y guard G-ACTION",
                     "STEM-05 - conservar cola incremental por ID y hash"),
            "pages_run":51280996127,"pages_workflow":445614231},
    "SIM":{"head":"8401bc49baa8479e5a413b15fa37aa26b5166bbf",
           "matrix_blob":"2519bf97d1903268fa51e6d78490759a3f5c6549",
           "source_head":"ffdcc402a2a029443252fa798e874fdf034b780f",
           "closure_commit":"bafd723588cb50ee12c0247fac332b856c9f2336",
           "source_ci_run":51265233342,"source_pages_run":51267041058,
           "ci_run":51279764011,"job":"validate","job_id":158404292545,
           "artifact":"m0-verification","artifact_id":17640965215,
           "digest":"sha256:d90688cdb9ff4a67abc354a124508ed52d1e62edbf15c2da3f9e4224a2e9f041",
           "member_file":"phuma-certification-continuity.json",
           "steps":("Run actions/checkout@v4","Exercise fail-closed M0 QA runner",
                    "Upload M0 verification evidence",
                    "Measure PHUMA pair baseline without granting semantic PASS"),
           "pages_run":51281153715,"pages_workflow":445611513}}
ADM_CURRENT_TESTS={
    "PLAY":{
        1:("STEM-01: all current fronts use 7.11, historical adapters retain exact 7.10 context",
           "src/test/rdg-cell-ce01-classification.test.ts (12 tests) passed"),
        2:("native B executes visible keys independently and fails closed on ambiguous options or unsupported steps",),
        3:("STEM-03 Play: identity index blocks exact/permuted duplicate and allows parametric G consolidation",),
        4:("M0 PASS; informe: m0-evidence.json",),
        5:("STEM-05 publishes the reviewed Operations graph against the exact checkout and attempt",
           "STEM-05 batches require the dependency snapshot observed by the native index",
           "STEM-05 native evidence work consumers reject changed actions, repairs and partition counts"),
        6:("STEM-06: canonical RDG writer checks one real frozen selection before CAS",
           "STEM-06 Play: branch/SHA wait keeps attempt and M1/M2; concurrent writer claim fails closed"),
        7:("STEM-07: public Cell capabilities agree with live games and Repaso without item data",
           "STEM-07: reject broken Cell provider subdecisions and missing guided links"),
        8:("STEM-08 Play: productivity separates net/integrated/published and candidates or green CI never add",
           "STEM-08: complete Cell selection is not a stalled open cohort; invalidate the scoped observation on drift"),
        9:("STEM-09 to STEM-15: native ADM matrix has 15 unique cells and no PASS transfer",
           "src/test/wait-exact-ci.test.ts (14 tests) passed"),
        10:("ADM 7.11: a UI dependency change preserves exact B evidence, reopens only H",
            "DEP-04: dependency-only block identifies exact drift even without a prior PASS",
            "DEP-04: additional declared receipt inputs cannot be refreshed or dropped to evade impact"),
        11:("STEM-01/06 admission dispatch and work batching share the exact native eligibility predicate",
            "production routes incomplete criteria only and isolates repairs or obsolete candidates",
            "STEM-06: reject overlapping writers across scopes, files and repositories"),
        12:("same complete live cell shares the exact result, without sharing independent mutations",
            "M4 isolation preserves only the reviewed direction of the Node observation"),
        13:("STEM-06 Play: branch/SHA wait keeps attempt and M1/M2; concurrent writer claim fails closed",
            "STEM-06: canonical RDG writer checks one real frozen selection before CAS",
            "STEM-06: reject overlapping writers across scopes, files and repositories"),
        14:("STEM-14: ordinary structural validity cannot substitute for explicit UNI evidence",
            "ADM 7.11: historical full-contract receipts cannot silently shed dependencies"),
        15:("STEM-15: compare three positive windows, never count CI or duplicate time",
            "STEM-15: missing active time cannot silently select an older baseline"),
    },
    "SIM":{
        1:("STEM-01/05 current native consumer preserves actual bank evidence and routes every ID once",
           "STEM-01/05 recovers R219 current routing without historical cohort veto or inferred PASS"),
        2:("STEM-02 scoring: independent eight-model oracle, threshold and remediation boundaries",
           "STEM-02 scoring: invalid input and soft skill separation"),
        3:("STEM-03 PAA: identity index blocks exact/permuted duplicate and allows parametric G consolidation",),
        4:("STEM-04 preserves all seven obligations with one equivalent syntax invocation",
           "CI usa una sola invocacion del runner nativo y conserva los siete controles"),
        5:("STEM-05 PAA: per-criterion evidence revalidates only affected criterion and rejects forged hashes",
           "STEM-05: a 64-digit forgery or a swapped criterion cannot preserve evidence"),
        6:("STEM-06 PAA: branch/SHA wait keeps attempt and M1/M2; concurrent writer claim fails closed",
           "STEM-06 CAS: independent processes cannot both claim the same writer scope on a shared branch",
           "STEM-06: recover ownership and version from the same attempt history"),
        7:("STEM-07: even complete totals cannot hide a broken guided link or transfer",
           "STEM-07: absent and altered Play capabilities never propagate item data"),
        8:("STEM-08 PAA: productivity separates net/integrated/published and candidates or green CI never add",
           "STEM-08: bound Pages windows preserve the partial-build diagnosis and reject changed evidence"),
        9:("STEM-09 to STEM-15: native ADM PAA matrix has 15 unique cells and no PASS transfer",
           "STEM-09: require exact CI attempt, reviewed TAP inventory and runtime",
           "Pages waits through the bounded race and accepts only exact successful CI",
           "Pages fails closed as soon as exact CI completes red"),
        10:("DEP-04 routes explicitly stale criteria to localized revalidation without altering historical routing",
            "DEP-04: stale negative criterion requests revalidation rather than obsolete repair",
            "STEM-05 reviewed source does not erase current dependency drift or a changed receipt"),
        11:("STEM-11: continue all writer heads without starting a second moment",
            "STEM-06: first wave has one writer per curricular front even when admissions, families or levels split into several batches",
            "STEM-06/08 integrated writer lanes and active cursor preserve deferred same-front batches"),
        12:("150 isolated Genetics Study candidates: three levels, five finite families per level, independent numeric and conceptual reconstruction",
            "bounded syntax checks every path once, preserves deterministic failure order, and limits concurrency",
            "168 executed browser receipts bind exact repaired content and reject stale or missing observations"),
        13:("STEM-06 PAA: branch/SHA wait keeps attempt and M1/M2; concurrent writer claim fails closed",
            "STEM-06 CAS: independent processes cannot both claim the same writer scope on a shared branch"),
        14:("ADM rango PC/PF: 29 familias y 290 ID con soporte de Repaso y anclas de forma declaradas, sin PASS",
            "ADM rango PC/PF: rechaza deriva de hash, plan, estado PC/PF, pin o ancla",
            "C09 publication uses the reviewed 146 Study and six reserved identities"),
        15:("STEM-15: compare three positive windows, never count CI or duplicate time",
            "STEM-15: missing active time cannot silently select an older baseline",
            "STEM-08 PAA: productivity separates net/integrated/published and candidates or green CI never add"),
    }}


# Owner-authorized correction of 2026-12-23: the only reviewed successor of each
# 15-cell matrix blob declares STEM-03 and STEM-05 PARCIAL. Those two cells are
# reported as partial and never receive an adm_review; the other rows keep the
# strict checks. No PASS, REUSE or closure comes from this entry.
ADM_PARTIAL_SUCCESSOR={
    "PLAY":{"matrix_blob":"c557e7171b3009e3fffc3682f04a1935a51f772d","partial":(3,5)},
    "SIM":{"matrix_blob":"5fdcf93f70ef18106bb7b0e4a05d29330e2eed90","partial":(3,5)},
}



# Reviewed ADM matrices and post-merge archives. Evidence, never a closure override.
ADM_DEC26 = {
    "PLAY": {"checkout": "02e4a350fe360ee62db48bd468c30c699dabc18b",
             "matrix_blob": "b0f8fd3db5925f5ed98c58d46c1011fa935e34c2",
             "archives": {
                 "queue": (52056479073, 160959542395, 17955286028, "phuma-rdg-incremental-work-queue", "7ec9e57569e7f01fc52064d805fb24de332621446a7f9ade7e48c48882848e6e")}},
    "SIM": {"checkout": "3cf5fd09dac2c673f0544f500c70cb14afaf97ec",
            "matrix_blob": "c267881f4b7364206d66abe1a95a428142c33f7d",
            "archives": {
                "m0": (52052020756, 160945067250, 17953025855, "m0-verification", "b28978be0a948e0dc13476819401bb09c94ccaf3ee5ea3e20afaf00c55b6f61e"),
                "impact": (52052020776, 160945067466, 17952278183, "stem05-criterion-impact", "75e1f5cf9c5c438d7713c428a6f1edcfe3a82b4c74ad1690d724188f0d02e806"),
                "identity": (52052020772, 160945067235, 17953011340, "stem03-bilateral-identity", "690fdf583a699777529e2fca47a494160280a105edcb1af83f5d6d4afe8ac394")}},
}



# STEM-01 only. These exact sets bind the ADM consumer, its tests and its
# checkpoint. They do not extend the reviewed blob lists for other mechanisms.
ADM01_INPUTS = {
    "PLAY": {
        "PROMPT_EJECUTOR_REPOSITORIO.md": "f4c1299eeb98b81412be45413b5394442db64cbb",
        ".github/workflows/stem-audit.yml": "2f4d918082a0ab74daf7537f124ddf26e3c1acdc",
        "qa/certification/batch-state.json": "45b55cc310e1f21f3121f22c5fb89a2dbfb3d5dd",
        "qa/certification/rdg/continuity-v242.json": "3e571d86470957b40647e37a168f014a60ee10db",
        "qa/certification/rdg/incremental-index.mjs": "3206da09ba03fa1cbdc867c67be2cb346e03774d",
        "qa/certification/rdg/route-scope-compatibility.mjs": "b8e3a5b517bb6b02b3fbb4c450f847bcadd1a825",
        "qa/certification/rdg/criterion-impact.mjs": "4c0c6c60fa0f8baa006b63ae72ed41801e0d5075",
        "qa/certification/rdg/adjudication.mjs": "b3f71ec18b2299094229e87221bb2a2013380262",
        ".github/workflows/ci.yml": "1e72cab4f95179f7b9e89c27fb13458e2e293a95",
        "qa/certification/rdg/production-batches.mjs": "6fbf42256050a192ad4c60e847b9143521feaf02",
        "qa/certification/rdg/test-incremental-index.mjs": "067ffc8e28b68c03e5522eefbf4bd8b46782904d",
        "src/test/rdg-cell-ce01-classification.test.ts": "6e7e3a6b6de60dd5be189eeca9e605dd59389e26",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "44c41ee72599ba9319042e2bed3882e810fce51a",
        ".github/scripts/implementation_audit.py": "c5527e228e9ce5b1dca13de1659e0f67340ed0b2",
        ".github/scripts/test_implementation_audit.py": "327b2e0a2ecd931d1b822357e1506faeec910373"
    },
    "SIM": {
        "PROMPT_EJECUTOR_REPOSITORIO.md": "08d586dc2e4b5a7fb3d708a03ed5c5377db07151",
        ".github/workflows/stem-audit.yml": "3441a9aadfd6ab2595cfc674c3e023352f734fba",
        "scripts/phuma-pair-baseline.mjs": "9a2b9bbb8bf03bc9b5cae29a47b8db5b5b4e3265",
        "qa/certification/current-continuity-cursor.mjs": "c9f4cb22e3e090450765f3dbbd3be7a833e882f2",
        "qa/certification/criterion-impact.mjs": "6b590e74c9172de3bab5125edcbf065b406baf6f",
        "qa/certification/incremental-index.mjs": "0b6d06c15cc2df1c020044acb96ade23e994782f",
        ".github/workflows/deploy.yml": "f1661c3bcb7da8ef8d057b3ad70bec8eded31a79",
        "qa/certification/adjudication-current.mjs": "f5cbde7b86558ced85cd3c1a6762df785848bc80",
        "tests/adm-adjudication.test.js": "089a6967cbcb7d109f2b2ded057959a04aba022e",
        "tests/adm-operational-dispatch.test.js": "de55c2c81fd8416e1998672b4f5bc6d05a0c6e6b",
        "scripts/qa-module.mjs": "e2a2fc4e0274c7c4f8e40a37516f67e9deee1563",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "85fab73b15f943199e7df1f5ac5a394a01b3dc4d",
        ".github/scripts/stem_audit.py": "e499589c90ed3a408e7bb1b60ea6aa7375c47e3e",
        ".github/scripts/test_stem_audit.py": "82b955732fc698f692ed96f010bdba4434826a88",
        "tests/qa-module.test.js": "8380d387e68836a37b53cb705794395e21ba95a5"
    }
}


# Each matrix revision is immutable. The shared audit scripts and the Play
# test module changed, but the STEM-01 consumer and its checks are preserved.
ADM02_SHARED = {
    "PLAY": {
        "qa/certification/stem-adm-matrix-2026-12-16.json": "34210768d0aa1ba9de40190f50c3492a82dd87bc",
        ".github/scripts/implementation_audit.py": "43366f9a851b59fdfb092c625f96196cb2b5a40a",
        ".github/scripts/test_implementation_audit.py": "10698c22622c468906c7fa81921b7b649befb3a9",
        "qa/certification/rdg/test-incremental-index.mjs": "be12f36d4991f99425af23f60f021f355ab3b5dc"
    },
    "SIM": {
        "qa/certification/stem-adm-matrix-2026-12-16.json": "dc33397695cbd5303d9ad1862fdfb3885e1db2de",
        ".github/scripts/stem_audit.py": "e219efe0b0f78e55297a857b600315dd37bc4ccc",
        ".github/scripts/test_stem_audit.py": "c9eeabd5205ea66017d0e349da1fd4e71d99f415"
    }
}
ADM02_INPUTS = {
    "PLAY": {
        "qa/certification/rdg/visible-operation-oracle.mjs": "32e3a56a4f4fce2d96fbd9e0884e3547925c8a64",
        "qa/certification/rdg/operations-b-executor.mjs": "cce73426d05ceba2439c50f954668900eeb2b5ac",
        "qa/certification/rdg/criterion-impact.mjs": "4c0c6c60fa0f8baa006b63ae72ed41801e0d5075",
        "qa/certification/rdg/plan.schema.json": "136dd7005e0644ec4c66ac36af7115af022fd2ab",
        "src/lib/science-cell-r147-oracle.ts": "2a68330e9bab8115ab9bd2ff040bfb2e2c238e66",
        "src/lib/math-operations-r41-visible-oracle.ts": "ce93024701f028ef9f92486e3ecc042456224c59",
        "qa/certification/rdg/test-incremental-index.mjs": "be12f36d4991f99425af23f60f021f355ab3b5dc",
        ".github/workflows/ci.yml": "1e72cab4f95179f7b9e89c27fb13458e2e293a95",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "34210768d0aa1ba9de40190f50c3492a82dd87bc",
        ".github/scripts/implementation_audit.py": "43366f9a851b59fdfb092c625f96196cb2b5a40a",
        ".github/scripts/test_implementation_audit.py": "10698c22622c468906c7fa81921b7b649befb3a9"
    },
    "SIM": {
        "qa/certification/percentages-r207-oracle.mjs": "6343a45d0e98dcf14d1693885d8d611d6f0c32f0",
        "qa/certification/fractions-r208-oracle.mjs": "b5a8f65c4e3ebaa705534ca0b629beaaee411918",
        "qa/certification/operations-exam-oracle.mjs": "30ed5930d39164fadfa670fdeab724139f875b44",
        "qa/certification/genetics-study-oracle.mjs": "686b07db51134e3dfd481bcfd539760fa48a0cc0",
        "qa/certification/criterion-impact.mjs": "6b590e74c9172de3bab5125edcbf065b406baf6f",
        "tests/stem-scoring-oracle.test.js": "f620368d2b759d76f6ae4b4676ececcc56fff92a",
        "src/scoring/models.js": "9811f140ffb12217aa187d461b75f8118e412409",
        "qa/certification/production-batches.mjs": "586f4bf29052e2a2e516b7c1cd5fa1c27f5a5549",
        ".github/workflows/deploy.yml": "f1661c3bcb7da8ef8d057b3ad70bec8eded31a79",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "dc33397695cbd5303d9ad1862fdfb3885e1db2de",
        ".github/scripts/stem_audit.py": "e219efe0b0f78e55297a857b600315dd37bc4ccc",
        ".github/scripts/test_stem_audit.py": "c9eeabd5205ea66017d0e349da1fd4e71d99f415"
    }
}
ADM02_CONTROLS = {
    "PLAY": "STEM-02 visible B: novel stimuli, option permutations and stale keys",
    "SIM": "STEM-02 scoring: four visible families and eight models under paired permutations"
}



ADM03_CONTROL = "STEM-03: bind workflow obligations to checkout and inventory"
ADM03_INPUTS = {
    "PLAY": {
        ".github/scripts/test_implementation_audit.py": "d761b9a23a6d11e862ffd2975581a32d83f7b38c",
        ".github/scripts/implementation_audit.py": "0a4fac49b06b6e01a73fe2d3620d00d8504008f8",
        "qa/certification/rdg/test-incremental-index.mjs": "d3b3b55e03aed0b0db76bd7b492b35cacd1a448d",
        "qa/certification/rdg/incremental-index.mjs": "161d693b64c87b8092d88670ce76e7a744c1f2c7",
        "qa/certification/rdg/criterion-impact.mjs": "7382e080cc22bd5b50bb7b5c8ab20b748f8645b0",
        ".github/workflows/ci.yml": "1e72cab4f95179f7b9e89c27fb13458e2e293a95",
        ".github/workflows/pages-docente.yml": "191db837afebc5c1479679a5ac1f6ffc1bffcdb3",
        "scripts/phuma-pair-identity.mjs": "a15692e3f6168e2968173d0d9f58142a17523631",
        "scripts/phuma-pair-operations-index.mjs": "a91ce9f1ddc7f95a9a79aaeea64919bfd8213cc8",
        "scripts/audit_stem_m0_overlap.py": "6cad16cabeadb007472a6de84859e832e2a11e7b",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "76d5b98b75dacfd98b293885e73ac86c3deb1abd"
    },
    "SIM": {
        "tests/stem-adm-mechanisms.test.js": "ccf892e4893867afd83afc7c2cc33effa5732240",
        "scripts/phuma-pair-baseline.mjs": "611c91cb8436fee04b86d6e7fc29fae7fd4e882a",
        ".github/scripts/test_stem_audit.py": "72c1d33faefb66d2ec74e4e6b79c970818b9dcfa",
        ".github/scripts/stem_audit.py": "dcef633a7c7765e11a2077dadd058d269791aa8e",
        "qa/certification/criterion-impact.mjs": "94ffac5ba3054c566cd19cfb208e8617b373da0f",
        ".github/workflows/deploy.yml": "f1661c3bcb7da8ef8d057b3ad70bec8eded31a79",
        ".github/workflows/stem-audit.yml": "3441a9aadfd6ab2595cfc674c3e023352f734fba",
        "qa/certification/preventive-originality.mjs": "7b584c2c871be116553079d04ba2fdc1ee9c7abb",
        ".github/workflows/stem03-bilateral.yml": "7b9bd26e8150530b0ed2a497d7723a6e754f9970",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "c622f0ddb171a13e37fc00c56d4f65c33fd37024"
    }
}
ADM03_JOBS = {
    "PLAY": [
        {
            "workflow": ".github/workflows/ci.yml",
            "job": "verificar",
            "obligation": "CI",
            "effect": "isolated node_modules",
            "inputs": "lockfile + CI"
        },
        {
            "workflow": ".github/workflows/pages-docente.yml",
            "job": "build",
            "obligation": "Pages",
            "effect": "isolated node_modules",
            "inputs": "lockfile + Pages"
        }
    ],
    "SIM": [
        {
            "workflow": ".github/workflows/deploy.yml",
            "job": "validate",
            "obligation": "M0",
            "effect": "publication inputs",
            "inputs": "bank + deployment"
        },
        {
            "workflow": ".github/workflows/stem-audit.yml",
            "job": "stem05",
            "obligation": "7.11",
            "effect": "impact manifest",
            "inputs": "bank + reviewed baseline"
        }
    ]
}



ADM04_CONTROL = "STEM-04: bind native M0 and reject stale, partial or substituted obligations"
ADM04_INPUTS = {
    "PLAY": {
        ".github/scripts/implementation_audit.py": "fc4e9adfd6ecd07fd590a5dcb27758a6601d1ceb",
        ".github/scripts/test_implementation_audit.py": "c702743b4ba343e5c409a47a00e60478bff93145",
        ".github/workflows/ci.yml": "1e72cab4f95179f7b9e89c27fb13458e2e293a95",
        "qa/certification/rdg/continuity-v242.json": "3e571d86470957b40647e37a168f014a60ee10db",
        "qa/certification/rdg/criterion-impact.mjs": "373801bf5ea791131fe7c4b583e4ef88c5d07799",
        "qa/certification/rdg/incremental-index.mjs": "5f141c825255ad2dc0775cf940ce9832bffb8bdd",
        "qa/certification/rdg/plan.schema.json": "136dd7005e0644ec4c66ac36af7115af022fd2ab",
        "qa/certification/rdg/test-incremental-index.mjs": "c6a628f8cadeb5ed8668f85d41da826cafbb2459",
        "scripts/m0-checked-inputs.mjs": "568b945faf58b94da020e409e9b745405cf23b60",
        "scripts/qa_m0.py": "03532a5bfa15789aab7f4f58c00ec8a091a42c65",
        "scripts/test_qa_m0.py": "dc8c842e35794d3cfd1ed2b85aa6921b9411fcbf",
        "scripts/test_verify_m0_report.py": "30d86498b616c027d552bd3860edb79d9455ab5b",
        "scripts/verify_m0_report.py": "0a622e36234657aa3b82161676d832f0f84da13f",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "9f004f4b846f1b925bd12bdbd79366317923f382"
    },
    "SIM": {
        ".github/scripts/stem_audit.py": "a4cfbc2420d8d247f3ca0ba19cbb3d81d05b043a",
        ".github/scripts/test_stem_audit.py": "87d8ebf8361787daa059b47da3308d1690b329a6",
        ".github/workflows/deploy.yml": "f1661c3bcb7da8ef8d057b3ad70bec8eded31a79",
        "package.json": "63f5bb3d8791a3095baea212f66e2f25afb67018",
        "qa/certification/criterion-impact.mjs": "c5b0999af657dcb14af68108b278d9099a0ee7e1",
        "scripts/check-syntax.mjs": "f2ccb5aef69c8923b2d4f545b0e7dd26e9dbf512",
        "scripts/phuma-pair-baseline.mjs": "f59f0589a2977d214f737dc302ed9d33061e40f3",
        "scripts/qa-module.mjs": "e2a2fc4e0274c7c4f8e40a37516f67e9deee1563",
        "tests/check-syntax.test.js": "05cbb2477d647eb8fb45cc6fdf9d8b1b40a37e43",
        "tests/qa-module.test.js": "8380d387e68836a37b53cb705794395e21ba95a5",
        "tests/stem-adm-mechanisms.test.js": "c293197941a5d5fa483113fcd5f897d1b237b77b",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "922d7f9628eb5dcc219b575d99d6f56d100266d4"
    }
}


ADM05_CONTROL = "STEM-05: compare sources and dependencies without granting reuse"
# Only these reviewed successor matrices admit the new 7.11 observations.
ADM05_INPUTS = {'PLAY': {'.github/scripts/implementation_audit.py': '0724db617ea6246cd8d57751650af1f3e2dc0dda',
          '.github/scripts/test_implementation_audit.py': '31f37ebd06c433ba6427ad76ce1a00213139663e',
          '.github/workflows/ci.yml': '1e72cab4f95179f7b9e89c27fb13458e2e293a95',
          'qa/certification/rdg/cell-ce01-dependency-evidence.mjs': '26da6dd7cac1f99d0bf2f6f01c889856f779b36e',
          'qa/certification/rdg/criterion-impact.mjs': '6e2f397753f422a3062496b74be2df94fb57a181',
          'qa/certification/rdg/incremental-index.mjs': '00c38a849007f717f37bc7d2cd378870edbd9f6d',
          'qa/certification/rdg/production-batches.mjs': '6fbf42256050a192ad4c60e847b9143521feaf02',
          'qa/certification/rdg/test-criterion-source-binding.mjs': '76579f665eca6a2cd2f518b78a2b1c62ebd58d0c',
          'qa/certification/rdg/test-incremental-index.mjs': '7736634ee33364284273142840fd9be070676ef4',
          'qa/certification/stem-adm-matrix-2026-12-16.json': '4dbd440a47a6a8d385453787bef36ce629f1d5d9'},
 'SIM': {'.github/scripts/stem_audit.py': 'd88731e5fc32d10e7e008974ba43bd0c06fe39e8',
         '.github/scripts/test_stem_audit.py': '59b1d5bf944b7dae5e41315497200f7d17f86668',
         '.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
         'qa/certification/criterion-impact.mjs': '3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866',
         'qa/certification/incremental-index.mjs': '0b6d06c15cc2df1c020044acb96ade23e994782f',
         'qa/certification/production-batches.mjs': '586f4bf29052e2a2e516b7c1cd5fa1c27f5a5549',
         'qa/certification/stem-adm-matrix-2026-12-16.json': 'edd329d44ec729cb9ebeb63522f565a6d28c38fc',
         'scripts/phuma-pair-baseline.mjs': 'acabd38041d6ddffe0d5222af0ba74b0774eaeeb',
         'tests/stem-adm-mechanisms.test.js': '247addfe3198666950efcad13334398cf7c700b5'}}
# Canonical full A-H rows (including per-criterion dependency and source hashes)
# from the two integrated receipts, in native front and ID order.
ADM05_INDEX = {'PLAY': '759dba5841d418094f9f9d717c459a885a959680957971856509d206e7e711d7',
 'SIM': 'a1bd896ac97378a4e25a3a33bcf6fdc6018089c1904000ac5a65219f06f4c6c9'}


# STEM-06: the same reviewed continuity producers and native CAS controls.
# Only the specific matrices below bind the receipt projections to 7.11.
ADM06_INPUTS = {'PLAY': {'.github/scripts/implementation_audit.py': '05fe6236f68149befb9be4a8edd5e7d10295abbf',
          '.github/scripts/test_implementation_audit.py': '7604c84fe7821bc313c64c11a68e9b31644f0eda',
          '.github/workflows/ci.yml': '1e72cab4f95179f7b9e89c27fb13458e2e293a95',
          'qa/certification/batch-state.json': '45b55cc310e1f21f3121f22c5fb89a2dbfb3d5dd',
          'qa/certification/rdg/continuity-cas.mjs': '3c5c659b43eefed4ef6085336c68e422c1900583',
          'qa/certification/rdg/continuity-v242.json': '3e571d86470957b40647e37a168f014a60ee10db',
          'qa/certification/rdg/criterion-impact.mjs': '6e2f397753f422a3062496b74be2df94fb57a181',
          'qa/certification/rdg/incremental-index.mjs': '00c38a849007f717f37bc7d2cd378870edbd9f6d',
          'qa/certification/rdg/production-batches.mjs': '6fbf42256050a192ad4c60e847b9143521feaf02',
          'qa/certification/rdg/test-incremental-index.mjs': '7736634ee33364284273142840fd9be070676ef4',
          'qa/certification/stem-adm-matrix-2026-12-16.json': '3ee141d71ef1575c3ef4700e7fc642591529acff'},
 'SIM': {'.github/scripts/stem_audit.py': 'b487929a4a80ab398fb794f679466a4c6a26a1f5',
         '.github/scripts/test_stem_audit.py': 'b34cc6ddb4f80aac2d4844608a91008f21cacb50',
         '.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
         '.github/workflows/stem-audit.yml': '3441a9aadfd6ab2595cfc674c3e023352f734fba',
         'qa/certification/continuity-cas.mjs': 'dc2368b9702d9e386dd4bb5dd3d8875d76990644',
         'qa/certification/criterion-impact.mjs': '3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866',
         'qa/certification/current-continuity-cursor.mjs': 'c9f4cb22e3e090450765f3dbbd3be7a833e882f2',
         'qa/certification/incremental-index.mjs': '0b6d06c15cc2df1c020044acb96ade23e994782f',
         'qa/certification/production-batches.mjs': '586f4bf29052e2a2e516b7c1cd5fa1c27f5a5549',
         'qa/certification/stem-adm-matrix-2026-12-16.json': 'd2c7e0d3b77a281afcd4b8013f41427e7664a23b',
         'scripts/phuma-pair-baseline.mjs': 'acabd38041d6ddffe0d5222af0ba74b0774eaeeb',
         'tests/adm-current-continuity-cursor.test.js': 'bd1b5204a79ba9eb86577c3ccbfdec6fdfda6cf4',
         'tests/stem-adm-mechanisms.test.js': '247addfe3198666950efcad13334398cf7c700b5'}}
ADM06_CONTROLS = {
    "PLAY": ("STEM-06 CAS: independent processes cannot both claim the same writer scope on a shared branch",
             "STEM-06: read a shared RDG attempt without treating the diagnostic as ownership",
             "STEM-06: recover ownership and version from the same attempt history"),
    "SIM": ("STEM-06: cursor rejects omitted fronts, later same-writer batches and forged lane partitions",
            "STEM-06 DC: native continuity snapshot rejects changed HEAD, dependencies or ledger before receipt",
            "STEM-06: a large native report binds the writer to one current batch and one branch tip"),
}


# Reviewed v3 metadata only. The exact provider and plan blobs belong to
# Play. PAA must consume the same bytes in its own authenticated archive.
ADM07_INPUTS = {'PLAY': {'.github/scripts/implementation_audit.py': '604dca126863fc1447cebc996efb1fd709de567a',
          '.github/scripts/test_implementation_audit.py': 'b1a4575349a9871b58600cef8c6778fe0f007c06',
          '.github/workflows/ci.yml': '1e72cab4f95179f7b9e89c27fb13458e2e293a95',
          'qa/certification/rdg/criterion-impact.mjs': '6e2f397753f422a3062496b74be2df94fb57a181',
          'qa/certification/rdg/evidence/NATURALES-01-CE01-current-revalidation.json': '36f0230a15929da1dd7e7e3219ed303edf43a1bf',
          'qa/certification/rdg/incremental-index.mjs': '00c38a849007f717f37bc7d2cd378870edbd9f6d',
          'qa/certification/rdg/plans/NATURALES-01-Celula.json': '37840c8f9b1a3ce9317c487acdbdab7684d1cf80',
          'qa/certification/rdg/test-incremental-index.mjs': '7736634ee33364284273142840fd9be070676ef4',
          'qa/certification/rdg/test-validate.mjs': '2e17a7f0b037dee6a65565d4e9de6d8ab30b70a0',
          'qa/certification/stem-adm-matrix-2026-12-16.json': '9cf5dcf818542967f9af21e54c85b4b85916171b',
          'qa/stem/cell-provider.json': '959d13be047c94f6d9319ce49f75aea86b942f35',
          'src/lib/science-cell-ce01-classification.ts': '4a6d605d0fb8003267b1e1c47c84668da063872d',
          'src/lib/science-cell-ce01-provider.ts': '38c9af2da62f8bb883494a5900445483899eed66',
          'src/lib/science-cell-r147-oracle.ts': '2a68330e9bab8115ab9bd2ff040bfb2e2c238e66',
          'src/lib/science-cell-r229-provider.ts': 'b31702c3e445ab13558c6c4586ffacd084be93a8'},
 'SIM': {'.github/scripts/stem_audit.py': '8c2c3fc706d01854b737b4a4301930966c8e3c5c',
         '.github/scripts/test_stem_audit.py': '5ca1c2ffa8fe18edbd56d54f91741351386bb974',
         '.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
         'qa/certification/cell-current-parity.mjs': 'da4ca1901fd6fc6a0888af5528a334b96e31c7f1',
         'qa/certification/cell-study-cohort-recovery.mjs': 'd29fbebb6a69c103fcf965ca3b56cddfc91dce65',
         'qa/certification/criterion-impact.mjs': '3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866',
         'qa/certification/stem-adm-matrix-2026-12-16.json': '670a88a4cb059965558e2d5b04e09d2ffb0e2fdf',
         'scripts/phuma-pair-baseline.mjs': 'acabd38041d6ddffe0d5222af0ba74b0774eaeeb',
         'tests/adm-cell-uni-procedure-links.test.js': '99b307dc3d66bea9e12e49f74b8e101ae2b169df',
         'tests/stem-adm-mechanisms.test.js': '247addfe3198666950efcad13334398cf7c700b5'}}
ADM07_OBSERVATION = {'authority': 'CAPABILITY_OBSERVATION_ONLY',
 'byObjective': [{'matched': 30, 'objective': 'CE-01'},
                 {'matched': 30, 'objective': 'CE-02'},
                 {'matched': 60, 'objective': 'CE-03'},
                 {'matched': 30, 'objective': 'CE-04'}],
 'c09_authorized': False,
 'checkout': '9ee7b0b19aaa6baed0860779de3b1fb356e2ba9c',
 'checks': {'classification_feedback': 150,
            'classification_statements': 450,
            'construction_choices': 1200,
            'quiz_options': 600},
 'digest': '9a18e20a0c23dd097394be6953e261698349f3eeff10dd3aa31b49078ea7982f',
 'families': 105,
 'feedback': 450,
 'matched': 150,
 'modes': 3,
 'new_pass': 0,
 'objectives': 4,
 'plan_sha256': '654b6ffca81205c23d50b422207c29728f0451590286143ddf0c4d37ae322dfa',
 'publication_authorized': False,
 'repository': 'c2melendez/desafio-gramatical',
 'scope': 'CELL_STUDY_GUIDED_LINKS_ONLY',
 'status': 'OBSERVED'}


ADM10_INPUTS = {'PLAY': {'.github/scripts/implementation_audit.py': '36538a53b7af1c10c3f335a4aa73ae4daa40382d',
          '.github/scripts/test_implementation_audit.py': '92041e4996314969a8ac03a0e633b95cac3a1d50',
          '.github/workflows/ci.yml': '1e72cab4f95179f7b9e89c27fb13458e2e293a95',
          'qa/certification/rdg/criterion-impact.mjs': '6e2f397753f422a3062496b74be2df94fb57a181',
          'qa/certification/rdg/incremental-index.mjs': '00c38a849007f717f37bc7d2cd378870edbd9f6d',
          'qa/certification/rdg/test-incremental-index.mjs': '7736634ee33364284273142840fd9be070676ef4',
          'qa/certification/stem-adm-matrix-2026-12-16.json': '7a62740795592ba926c6b2edbc18bc336b52ee96',
          'scripts/preflight-changed-lint.sh': '9fc51cf5e88fb5927fd6e67ded0d41c2d187fd26',
          'scripts/qa_m0.py': '03532a5bfa15789aab7f4f58c00ec8a091a42c65',
          'scripts/test-preflight-changed-lint.sh': '9e689004f4eeca67c2be482c9379d8dffc747f64',
          'scripts/test_qa_m0.py': 'b73d826e997582621bc47bf49dbe7692bb3fd5b5'},
 'SIM': {'.github/scripts/stem_audit.py': 'd2a29f9852cefe55f35d4ca6d4896612927862fb',
         '.github/scripts/test_stem_audit.py': '6ba0dbc98424e32b038c11fcdb057c98f1de841d',
         '.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
         'qa/certification/criterion-impact.mjs': '3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866',
         'qa/certification/incremental-index.mjs': '0b6d06c15cc2df1c020044acb96ade23e994782f',
         'qa/certification/stem-adm-matrix-2026-12-16.json': '4b462982525b7acd16682196c6a0f5d7422f01ad',
         'scripts/check-syntax.mjs': 'f2ccb5aef69c8923b2d4f545b0e7dd26e9dbf512',
         'scripts/qa-module.mjs': '97dc6353922cb5ee1c4bfde6d10b68c7c89587fd',
         'scripts/run-adm-browser-cohorts.mjs': 'ae615ca59ac4482269c0a786802d68a26490f541',
         'tests/adm-operational-dispatch.test.js': 'de55c2c81fd8416e1998672b4f5bc6d05a0c6e6b',
         'tests/stem-10-cell-scope.test.js': '328f6becb7d6e3b05152cf15f474f200c6bdfd9d'}}


ADM11_INPUTS = {
    "PLAY": {
        "qa/certification/rdg/production-batches.mjs": "22207ce3c9694580081c6950e81056db17e4c727",
        "qa/certification/rdg/continuity-cas.mjs": "3c5c659b43eefed4ef6085336c68e422c1900583",
        "qa/certification/rdg/criterion-impact.mjs": "6e2f397753f422a3062496b74be2df94fb57a181",
        "qa/certification/rdg/incremental-index.mjs": "5d9c602cafa759207277aa279797f8b7e1ccd44d",
        ".github/workflows/ci.yml": "1e72cab4f95179f7b9e89c27fb13458e2e293a95",
        "qa/certification/rdg/test-validate.mjs": "9f6961358a37145eb89f341dcddb83f8d11e43bd",
        "qa/certification/rdg/test-incremental-index.mjs": "7736634ee33364284273142840fd9be070676ef4",
        "qa/certification/rdg/continuity-v242.json": "3e571d86470957b40647e37a168f014a60ee10db",
        "qa/certification/rdg/adjudication.mjs": "b3f71ec18b2299094229e87221bb2a2013380262",
        "qa/certification/batch-state.json": "45b55cc310e1f21f3121f22c5fb89a2dbfb3d5dd",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "ff84c5728ec516b8b262236a7a370ae763504d31",
        ".github/scripts/implementation_audit.py": "fbd2a598b4be2fff6fd60dcb3f58b10eb7a95610",
        ".github/scripts/test_implementation_audit.py": "6a8d15c979141e155326af170b417f9142496fcc"
    },
    "SIM": {
        "qa/certification/production-batches.mjs": "0154761fe75b4c40324ff7ca4bffc920617a3874",
        "qa/certification/continuity-cas.mjs": "dc2368b9702d9e386dd4bb5dd3d8875d76990644",
        "qa/certification/criterion-impact.mjs": "3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866",
        "qa/certification/incremental-index.mjs": "0b6d06c15cc2df1c020044acb96ade23e994782f",
        ".github/workflows/deploy.yml": "f1661c3bcb7da8ef8d057b3ad70bec8eded31a79",
        "scripts/phuma-pair-baseline.mjs": "bf71a61b2034c63431441a47112548f2f65b182c",
        "qa/certification/current-continuity-cursor.mjs": "c9f4cb22e3e090450765f3dbbd3be7a833e882f2",
        "tests/adm-current-continuity-cursor.test.js": "398f99d0b371c91c9544dd821abd3fa068b38270",
        "tests/stem-adm-mechanisms.test.js": "247addfe3198666950efcad13334398cf7c700b5",
        "tests/phuma-pair-certification.test.js": "4ee0c5433905713be928a959db432ee0c6c44d62",
        "qa/certification/macro-coverage.mjs": "e226048d9a2bd30bf28a349025f3ecd0887108b2",
        "qa/certification/native-dossier-gate-current.mjs": "48cdd76f48ac3444777ecf2356c76a16f2e9a495",
        "qa/certification/native-dossier-gate.mjs": "c0d21d330514eeae4da1e9c559e5504b2794df6b",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "68530d7a7c5e8db0aee39e37fcfde0710af448ec",
        ".github/scripts/stem_audit.py": "af365133cc9dbc18bc8c17f28137d61c9e50fdc2",
        ".github/scripts/test_stem_audit.py": "262b72a0bd41b56e077199eaa28b93cf56421bf5"
    }
}
ADM11_CONTROLS = {
    "PLAY": "STEM-11: reconcile separate decisions and resume without duplicate work",
    "SIM": "current cursor derives admission priority and independent work from actual native batches, not historical index priorities",
}


ADM12_INPUTS = {
    "PLAY": {
        ".github/workflows/ci.yml": "1e72cab4f95179f7b9e89c27fb13458e2e293a95",
        ".github/workflows/adm-e2e-matrix.yml": "e85d884eecb39404085601bae07d5f40c1b2e270",
        "scripts/qa_m0.py": "03532a5bfa15789aab7f4f58c00ec8a091a42c65",
        "scripts/test_qa_m0.py": "b73d826e997582621bc47bf49dbe7692bb3fd5b5",
        "qa/certification/rdg/production-batches.mjs": "22207ce3c9694580081c6950e81056db17e4c727",
        "qa/certification/rdg/test-incremental-index.mjs": "7736634ee33364284273142840fd9be070676ef4",
        "qa/certification/rdg/continuity-v242.json": "3e571d86470957b40647e37a168f014a60ee10db",
        "qa/certification/rdg/plan.schema.json": "136dd7005e0644ec4c66ac36af7115af022fd2ab",
        "scripts/test-shared-social-cells.mjs": "e9c6cb9856264ea00f6c8b2c3cc4e535a0ee26b7",
        "scripts/audit-cell-r2-browser.mjs": "9aea626d1cf041a9454293cc393620c1c93b3571",
        "scripts/audit-uni-successors-browser.mjs": "dc28c9a53d6dcae8e982ee17e4fe9388dcec4441",
        "scripts/audit-shared-review-browser.mjs": "c8c47d0204c7c026b5037be14f3a4b083221954b",
        "scripts/audit-m4-browser-r5.mjs": "037ff95f53424547356a0154f5948db00427ea92",
        "scripts/audit-game-progression.mjs": "5dccaf36b8f1f20bacfa024e914a2e6fe1807ab2",
        "scripts/audit-spanish-navigation.mjs": "ca702a95ef3e2aa5a67eb9464b4d0dd3131045e7",
        "scripts/audit-rdg-candidates-browser.mjs": "171dd41b03f36c5f5516c99583e73421d1b36cc2",
        "scripts/audit-operations-r5-browser.mjs": "34be87374bc33ffa7658be67aa81dcf3ca8700b7",
        "qa/certification/rdg/criterion-impact.mjs": "6e2f397753f422a3062496b74be2df94fb57a181",
        ".github/scripts/test_implementation_audit.py": "650813af8e884b21cc45287cc6b0f93c224a15ad",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "7d678c226e27fa8dca6206fcfb5ba8ca3b9cc331",
        ".github/scripts/implementation_audit.py": "84a9925da78a3b595377c063b7d7a7b3d29ea213"
    },
    "SIM": {
        ".github/workflows/deploy.yml": "f1661c3bcb7da8ef8d057b3ad70bec8eded31a79",
        "scripts/run-adm-browser-cohorts.mjs": "ae615ca59ac4482269c0a786802d68a26490f541",
        "tests/adm-browser-cohort-receipts.test.js": "8c72cd92526706bfeeb74d9c3c7629a9e0d63e88",
        "tests/adm-cell-reconciled-dossiers.test.js": "0d30272c591d755ba0b275969a31bfc31dc07cfb",
        "tests/adm-genetics-study.test.js": "19ff170f330cb86e2d56e8ac7ace7f0a3971604e",
        "tests/check-syntax.test.js": "05cbb2477d647eb8fb45cc6fdf9d8b1b40a37e43",
        "qa/certification/criterion-impact.mjs": "3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866",
        "package.json": "63f5bb3d8791a3095baea212f66e2f25afb67018",
        "scripts/audit-adm-r146-published-browser.mjs": "9615e7999dc21307aef0de8c12427d45eb49f135",
        "scripts/audit-adm-r184-published-browser.mjs": "61193ecd422382ed547a02793750a4af4b1b059b",
        "scripts/audit-adm-r88-browser.mjs": "5e25ac9d75b36e1402306840d0ec759f534b9060",
        "scripts/audit-adm-r92-browser.mjs": "26096df44ba3714934818832e9defb23b02088e3",
        "scripts/audit-adm-r94-browser.mjs": "da19de7511c2a733da58a882c3e49995eaa67282",
        "qa/certification/production-batches.mjs": "0154761fe75b4c40324ff7ca4bffc920617a3874",
        ".github/scripts/test_stem_audit.py": "c6ca6b7ee1a229bb03ab183c232f7a87631f7c24",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "8cada17b72999d01186aceba4c7cf2f6c2dae583",
        ".github/scripts/stem_audit.py": "0921a1124452ba8d9f6f10a8fc0e5a2d71fe1df1"
    }
}
ADM12_M4 = {"privacy", "gameplay", "spanish", "reading", "operations", "cell_fixture",
            "cell_public", "uni_successors", "shared_review_candidates"}


ADM13_INPUTS = {
    "PLAY": {
        ".github/workflows/ci.yml": "1e72cab4f95179f7b9e89c27fb13458e2e293a95",
        "scripts/preflight-changed-lint.sh": "9fc51cf5e88fb5927fd6e67ded0d41c2d187fd26",
        "scripts/test-preflight-changed-lint.sh": "9e689004f4eeca67c2be482c9379d8dffc747f64",
        "src/test/wait-exact-ci.test.ts": "e59c024499daf261a71a5963afb5a26cf5f1888b",
        "qa/certification/rdg/continuity-cas.mjs": "3c5c659b43eefed4ef6085336c68e422c1900583",
        "qa/certification/rdg/incremental-index.mjs": "5d9c602cafa759207277aa279797f8b7e1ccd44d",
        "qa/certification/rdg/production-batches.mjs": "22207ce3c9694580081c6950e81056db17e4c727",
        "qa/certification/rdg/test-incremental-index.mjs": "7736634ee33364284273142840fd9be070676ef4",
        "qa/certification/rdg/criterion-impact.mjs": "6e2f397753f422a3062496b74be2df94fb57a181",
        "qa/certification/rdg/continuity-v242.json": "3e571d86470957b40647e37a168f014a60ee10db",
        "qa/certification/rdg/plan.schema.json": "136dd7005e0644ec4c66ac36af7115af022fd2ab",
        ".github/workflows/pages-docente.yml": "191db837afebc5c1479679a5ac1f6ffc1bffcdb3",
        "scripts/wait-exact-ci.mjs": "68a60a85fc1c1cf50f88f754109d1092f0edee27",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "f7039364e8dbba1eaa6dbbc6819eb26b0fd8041a",
        ".github/scripts/test_implementation_audit.py": "81e4c856dabaf576d3c31a836c5780c88ed4980b",
        ".github/scripts/implementation_audit.py": "269ff9238afaae54fed907120688ccefce89ebc6"
    },
    "SIM": {
        ".github/workflows/deploy.yml": "f1661c3bcb7da8ef8d057b3ad70bec8eded31a79",
        "scripts/qa-module.mjs": "97dc6353922cb5ee1c4bfde6d10b68c7c89587fd",
        "scripts/check-syntax.mjs": "f2ccb5aef69c8923b2d4f545b0e7dd26e9dbf512",
        "scripts/audit-cell-repaired-exclusive-browser.mjs": "cea37cbc41ff7a2e43fd968aadd402c374531c16",
        "scripts/audit-cell-study-repaired-browser.mjs": "d968f700686f993d9f972e411e525a61e75b3069",
        "scripts/publish-cell-exclusive-pending.mjs": "3c0bf0d81a576b29a9c0b0cdaeb81433a334ebfe",
        "scripts/adm-cell-ce03-study-g.mjs": "9b20d237e1dc0366bfcdb3a14622eac93adcdee0",
        "tests/stem-10-cell-scope.test.js": "328f6becb7d6e3b05152cf15f474f200c6bdfd9d",
        "tests/stem-adm-mechanisms.test.js": "247addfe3198666950efcad13334398cf7c700b5",
        "package.json": "63f5bb3d8791a3095baea212f66e2f25afb67018",
        "qa/certification/cell-family-reconciliation.mjs": "94667730b363f3369d3655c31ebbfa5168bb896d",
        "qa/certification/cell-focus-dossiers.mjs": "03e98fe590f91b44ecd74d44d03d61e9521d9e30",
        "qa/certification/cell-publication-e1.mjs": "bb2860ca583107d9c3a4198353dda3a38d97f266",
        "qa/certification/cell-study-current-evidence.mjs": "5c930d7a9d0375cb88c8d47a75159e5494626b5c",
        "qa/certification/criterion-impact.mjs": "3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866",
        "qa/certification/current-continuity-cursor.mjs": "c9f4cb22e3e090450765f3dbbd3be7a833e882f2",
        ".github/workflows/r54-bilateral.yml": "c48697f8c59b10a0119cf10483f28a31d103e3f0",
        ".github/workflows/adm-r238-cell-local-witness.yml": "ee819606f4806e4e5dba6fdeedb6a5fb5aa85993",
        ".github/workflows/adm-r239-cell-pair-witness.yml": "f4a3f9976590a5476194a659c383de45f10d793e",
        ".github/workflows/adm-r240-cell-level-witness.yml": "f7f85fc370cc00e5cedd75ab4410117d42c6e7f6",
        ".github/workflows/adm-r241-cell-remaining-witness.yml": "d76d32d7a1f85d753ead591f6890fb56589bbabc",
        ".github/workflows/adm-r242-cell-reserved-witness.yml": "84a8db23c7dc44cd86ab6c754d44ff03b922850e",
        ".github/workflows/adm-r246-cell-bilateral.yml": "1cbc77bc7f0335ad313b89c453e231243d927968",
        ".github/workflows/adm-r247-cell-coverage.yml": "ce73ab697ef0063bd130e9a4a00beb7ece504c30",
        ".github/workflows/adm-r249-cell-composition.yml": "6f9f13621aca778f65cb2d4f3544c64870d2c5ff",
        ".github/workflows/pages-docente.yml": "2920dfb4830f730097af1e400c8ac16312c5a77b",
        "scripts/wait-exact-ci.mjs": "3e74e78ed254f75b167b69f7a2eb3e4f9fe44f77",
        "scripts/audit-cell-exclusive-browser.mjs": "753ad702bb5f771b5aab31fea6a8960a31ab6172",
        "qa/certification/cell-repaired-projection.mjs": "3f168f0eb887099988aaf50c9f212674420d6659",
        "qa/certification/check-provenance.mjs": "701367b23b67bdd238b4742f302c1bf6cfe3b0de",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "6c3c676e029e1bcd757490bc69163f44a96e9ee0",
        ".github/scripts/test_stem_audit.py": "0552efbe78a066afd3b37557d6aa640fccbf0b6d",
        ".github/scripts/stem_audit.py": "b5a3774ee9c178f2f2c30993afb7535f4c2165b7"
    }
}
ADM13_SUCCESSORS = {
    "PLAY": (601, 52244417205, 419377167, "3c8a56c88f686a3abbd3fad813ec5710fe20f94e"),
    "SIM": (414, 52246669817, 420101178, "14433c5ab63c277e72322d3a8cf70ab33c119e27"),
}


# STEM-09 successor. No historical revision accepts these blobs by default.
ADM09_STRICT = {
    "PLAY": {
        "scripts/wait-exact-ci.mjs": "3a26e8ee9dd489adc1fc7481a610432a23b22ae0",
        "src/test/wait-exact-ci.test.ts": "11fdf138a8e624dd858a0c7732831a28c0008d08",
        ".github/scripts/implementation_audit.py": "034d67addb60321fd8f83667c966856c51ae3c1f",
        ".github/scripts/test_implementation_audit.py": "e4b709863065c3bcf1ee5a6efc03f8f1e7f895a5",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "84d5170df8ed4eb7269016bbc5a1b3462f6d7d45"
    },
    "SIM": {
        "scripts/wait-exact-ci.mjs": "aaa7164986abb58c36e6bc1ac85dbea0832c0201",
        "tests/wait-exact-ci.test.js": "b79e66e6607e0f412c767c0dc9469a401d852252",
        ".github/scripts/stem_audit.py": "c4dedd4c8b98c55f44e7d9a072bdca953044123c",
        ".github/scripts/test_stem_audit.py": "34e996f52527f65bd3b896bd5f615b9554effef4",
        "qa/certification/stem-adm-matrix-2026-12-16.json": "9e710b373a50fdb7ac79bef6d3ae130c0f52a82d"
    }
}


ADM14_INPUTS = {
    "PLAY": {
        "qa/certification/stem-adm-matrix-2026-12-16.json": "aef2e5ea4f444b71f412e00b85dd8851a4ec08ca",
        ".github/workflows/ci.yml": "1e72cab4f95179f7b9e89c27fb13458e2e293a95",
        "qa/certification/rdg/incremental-index.mjs": "c732b92c8b64310dd67e1b744b7a7983dc293f13",
        "qa/certification/rdg/test-incremental-index.mjs": "7736634ee33364284273142840fd9be070676ef4",
        "qa/certification/rdg/test-validate.mjs": "1a5d6aac15aec514195f4b29a2294256656eea56",
        "qa/certification/rdg/validate.mjs": "edb17ed102ca22d2b93520e669c9918f0f14fd6d",
        "qa/certification/batch-state.json": "45b55cc310e1f21f3121f22c5fb89a2dbfb3d5dd",
        "qa/certification/rdg/continuity-v242.json": "3e571d86470957b40647e37a168f014a60ee10db",
        "src/test/rdg-uni-bridge-successors.test.tsx": "ac99c5f89d564229fccdb4eb996d70b6c4749933",
        ".github/workflows/pages-docente.yml": "191db837afebc5c1479679a5ac1f6ffc1bffcdb3",
        "src/routes/index.tsx": "6f0e0e0252ca8dde8a3247efa90bddeb4f340d1d",
        "qa/certification/rdg/plans/NATURALES-01-Celula-R4-UNI-candidate.json": "050003476ae9962c112ae007a735c72e9538d80e",
        "qa/certification/rdg/contracts/NATURALES-01-Celula-R4.json": "26d382d49b250efb8a390d8403b754cf629f71ce",
        "src/components/review/CellReviewR4.tsx": "4182993bec4080966690b450c4b08d67577949fa",
        "qa/certification/rdg/evidence/ADM-Celula-R4-Pages-publicacion.json": "92db0723e784695a138f68d0b2b77ce7bfc61e11",
        "qa/certification/rdg/plans/MAT-ARIT-01-R6-UNI-candidate.json": "b95a73a7d4020c3a2144b3f8e58dc9344697ad90",
        "qa/certification/rdg/contracts/MAT-ARIT-01-R5.json": "c61a07c3236028ab441151b2a788f571c3a97e05",
        "src/components/review/OperationsReviewR6.tsx": "5b5faf69eba3a7681154a680d98a30ef676fede4",
        "src/components/review/OperationsReviewR5.tsx": "2126c5c5aec8293eb44c1bfaacc3b9fdbce9d259",
        "qa/certification/rdg/evidence/MAT-ARIT-01-R5-publication.json": "a042333736dd51189b276de774ae1ad316d2ea78",
        ".github/scripts/implementation_audit.py": "3ed4218fd8183873a5dd1ce01c7fd2d1c051e0fd",
        ".github/scripts/test_implementation_audit.py": "f5f3a89fe66898a0f9b7cb1179992c6342ad38ad"
    },
    "SIM": {
        "qa/certification/stem-adm-matrix-2026-12-16.json": "8d54fcf0dd8125efb5d3f753347902d70aa1b21f",
        ".github/workflows/deploy.yml": "f1661c3bcb7da8ef8d057b3ad70bec8eded31a79",
        "qa/certification/cell-current-parity.mjs": "5925db9805b3bd30b3cfb80c7276d886968390f0",
        "qa/certification/cell-study-local-g-review.mjs": "60bed15b1fbd0df1a28947c092784e07eead97f1",
        "scripts/adm-cell-ce03-study-g.mjs": "7b2960c2e11ec0625e8c6cdb4984e5bebdaf02ce",
        "scripts/adm-cell-current-route.mjs": "73f10454eec08e5020cb1d24d0f9d028d1cd9adf",
        "tests/adm-arithmetic-rank-pc-pf.test.js": "bfb5e41931ed2827d1ad0ecad93fa8eb450d6156",
        "tests/adm-cell-c09-adjudication.test.js": "ba081d28e5f71e1b32e81b953aa0559605d657c9",
        "scripts/phuma-pair-baseline.mjs": "bf71a61b2034c63431441a47112548f2f65b182c",
        "tests/stem-adm-mechanisms.test.js": "bcc0a8f7573ee0d2dc799974d2044cf5aac707eb",
        ".github/workflows/pages-docente.yml": "2920dfb4830f730097af1e400c8ac16312c5a77b",
        ".github/workflows/adm-cell-ce03-study-g.yml": "efb3a7cb65e197db8ce9e420fb83c936e1e7fe31",
        ".github/scripts/stem_audit.py": "ffd794724fc0a1c7177cb0aaa020c136f7c708f3",
        ".github/scripts/test_stem_audit.py": "f1bc99e2e244212eebe5195abfb846c7d70da51f"
    }
}
ADM14_RECORDS = {
    "PLAY": "749a9eccfa04c8bb40f36867e95381e1b8e57756f671dffb8365dcc8ef829140",
    "SIM": "23cae63da70640a7712e64d70d5a3c1e8fbb622e3b966e9195ac52a6c66abf83"
}
# Independently reviewed route identities, including the actual dispatch, historical
# evidence, PHUMA pages and dependency differences. Never derive from today's CI.
ADM14_ROUTE_DIGEST = "30d8bba592e5de8dea946facc127710c29fb2964efd90514857a6a35619b1a5a"
ADM14_PROVIDER = "3d99d26d642ede0f92fe1755ab1b37275b4b088d"


def adm14_revision(member, blob):
    return blob == ADM14_INPUTS[member][ADM_MATRIX] or adm_stem15.revision(member, blob)


def adm14_observe(member, q, record, blob=None):
    from closure_vigence import digest
    records = adm_stem15.PROFILES if adm_stem15.revision(member, blob) else ADM14_RECORDS
    need(digest(record) == records[member], "unreviewed profile scope")
    if member == "PLAY":
        rows = q["continuity"]["stem14"]
        need([r["predecessor"] for r in rows] == [
            "qa/certification/rdg/contracts/NATURALES-01-R205.json",
            "qa/certification/rdg/contracts/MAT-ARIT-01-R4.json"], "wrong historical selection")
        local = "predecessor"
    else:
        observation = q["uni_profile_observation"]
        rows = observation["profiles"]
        need(observation["new_pass"] == 0 and observation["authority"] == "OBSERVATION_ONLY_NO_PASS_NO_REUSE"
             and all(r["checkout"] == ADM14_PROVIDER for r in rows), "foreign Play provider")
        local = "checkout"
    shared = [{k: v for k, v in r.items() if k != local} for r in rows]
    need(digest(shared) == ADM14_ROUTE_DIGEST, "unreviewed UNI routes or publication evidence")
    return {"profiles": rows, "route_digest": ADM14_ROUTE_DIGEST, "new_pass": 0,
            "product": "REVIEW", "promotion_authorized": False}


def adm09_strict(member, blob):
    return blob == ADM09_STRICT[member][ADM_MATRIX] or adm14_revision(member, blob)


def adm09_inputs(member, blob, inputs):
    if not adm09_strict(member, blob):
        return inputs
    reviewed = ADM09_STRICT[member]
    if adm14_revision(member, blob):
        reviewed = reviewed | ADM14_INPUTS[member]
    if adm_stem15.revision(member, blob):
        reviewed = reviewed | adm_stem15.INPUTS[member]
    return {p: reviewed.get(p, h) for p, h in inputs.items()}


def adm09_documents(get, repo, published, current, *, diagnostic_member=None):
    """Report bytes by default. STEM-15 has a separate exact diagnostic diff."""
    need(published != current and SHA.fullmatch(published) and SHA.fullmatch(current), "document lineage")
    cmp = get(repo, f"compare/{published}...{current}")
    need(cmp["status"] == "ahead" and cmp["behind_by"] == 0
         and cmp["merge_base_commit"]["sha"] == published, "unrelated publication")

    def inventory(sha):
        commit = get(repo, "git/commits/" + sha)
        tree = commit["tree"]["sha"]
        need(commit["sha"] == sha and SHA.fullmatch(tree), "Git commit or root tree mismatch")
        manifest = get(repo, "git/trees/" + tree + "?recursive=1")
        need(manifest["sha"] == tree and manifest["truncated"] is False, "truncated or mismatched Git inventory")
        leaves = [r for r in manifest["tree"] if r["type"] != "tree"]
        index = {r["path"]: (r["mode"], r["type"], r["sha"]) for r in leaves}
        need(len(leaves) == len(index) and ADM_MATRIX in index, "ambiguous tree")
        return index

    before, after = inventory(published), inventory(current)
    need(before.keys() == after.keys(), "file set changed")
    changes = sorted(p for p in before if before[p] != after[p])
    if diagnostic_member and adm_stem15.revision(diagnostic_member, after[ADM_MATRIX][2]):
        need(REPOS[diagnostic_member] == repo, "wrong diagnostic repository")
        return adm_stem15.diagnostic_delta(diagnostic_member, published, before, after)
    allowed = {"qa/stem/STEM-09.md"}
    if repo == REPOS["PLAY"]:
        allowed.add("qa/stem/Auditoria-STEM-UNI-ADM-SCI.html")
    need(changes and set(changes) <= allowed and
         all(before[p][:2] == after[p][:2] == ("100644", "blob") for p in changes),
         "not an isolated STEM-09 report change")
    return changes


def adm09_release(get, member, pin, stage, current):
    """Report the actual deployed SHA separately. Never mark skipped jobs successful."""
    repo = REPOS[member]
    need(stage["consumption"].get("json_contract") == "UNIQUE_KEYS_FINITE_V1",
         "unverified M0 decoder")
    if stage["live_verified"]:
        release = current
        need(release["checkout"] == pin["head"], "release mismatch")
        changed = []
    else:
        need(stage["deploy"] == "skipped", "deploy failed or cancelled")
        marker = read_pages_marker(member)
        need(re.fullmatch(rb"[0-9a-f]{40}\n", marker), "invalid served marker")
        sha = marker[:-1].decode("ascii")
        page = get(repo, "actions/runs?" + urlencode({"head_sha": sha, "branch": "main", "per_page": 100}))
        release = observe_adm_pages(get, member, sha, page, read_marker=read_pages_marker, document_head=pin["head"])
        if adm_stem15.revision(member, pin.get("matrix_blob")):
            need(release.get("status") == "PUBLISHED_BEFORE_STEM15_DIAGNOSTIC"
                 and release["checkout"] == sha and release["current_live_verified"] is False
                 and release["stem15_delta"], "missing prior release for SAC diagnostics")
            changed = []
        else:
            need(release.get("verified_document_successor") is True and release.get("checkout") == sha,
                 "missing verified publication for document successor")
            changed = release["documentation_delta"]
    ci = get(repo, f"actions/runs/{release['run_id']}")
    pages = get(repo, f"actions/runs/{release['pages_run']}")
    need(ci["id"] == release["run_id"] and pages["id"] == release["pages_run"]
         and ci["head_sha"] == pages["head_sha"] == release["checkout"]
         and ci["event"] == "push" and pages["event"] == "workflow_run"
         and ci["run_attempt"] == pages["run_attempt"] == 1
         and ci["conclusion"] == pages["conclusion"] == "success"
         and ci["repository"]["full_name"] == pages["repository"]["full_name"] == repo,
         "different publication attempt")
    elapsed = (when(pages["updated_at"]) - when(ci["created_at"])).total_seconds()
    need(elapsed >= 0, "invalid stage duration")
    return dict(checkout=release["checkout"], ci_run=ci["id"], pages_run=pages["id"],
                deploy_job=release["deploy_job"], publication_seconds=elapsed,
                documentation_delta=changed, verified=True,
                **({"stem15_delta": release["stem15_delta"], "current_live_verified": False}
                   if "stem15_delta" in release else {}))


def adm13_revision(member, blob):
    return blob == ADM13_INPUTS[member][ADM_MATRIX] or adm09_strict(member, blob)


def adm13_lineage(repo, pr, run, head, workflow, job, lines, ref):
    """Trust the same-repository PR and actual merge parents, never the branch label."""
    need(pr["merged"] is True and pr["base"]["ref"] == "main" and pr["head"]["sha"] == head
         and pr["head"]["repo"]["full_name"] == pr["base"]["repo"]["full_name"] == repo
         and run["event"] == "pull_request" and run["head_sha"] == head
         and run["repository"]["full_name"] == run["head_repository"]["full_name"] == repo
         and run["workflow_id"] == workflow and run["run_attempt"] == 1
         and run["status"] == "completed" and run["conclusion"] == "success",
         "untrusted successor")
    heads = [lines[i+1] for i, line in enumerate(lines[:-1]) if "git log -1 --format=%H" in line]
    merges = [m.groups() for line in lines if (m := re.fullmatch(
        r"HEAD is now at ([0-9a-f]+) Merge ([0-9a-f]{40}) into ([0-9a-f]{40})", line))]
    base = ref["observed_head"]
    need(len(heads) == len(merges) == 1 and SHA.fullmatch(heads[0])
         and heads[0].startswith(merges[0][0]) and merges[0][1:] == (head, base) and head != base
         and lines.count("Syncing repository: " + repo) == 1 and "BASE_SHA: " + base in lines
         and lines.count(ref["controls"]) == 1 and job["run_id"] == run["id"],
         "missing or conflicting selector proof")
    return heads[0]


def adm13_browser(raw, name, sha, expected):
    import io
    import zipfile
    from adm_evidence import decode_adm_receipt
    from closure_vigence import digest
    path = name[:-2] + ".json"
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        need(archive.namelist() == [path] and archive.getinfo(path).file_size <= 2000000,
             "unexpected Cell receipt")
        data = decode_adm_receipt(archive.read(path))
    need(data.pop("checkout") == sha, "wrong Cell checkout")
    if name == "adm-cell-repaired-study-browser-h":
        data["records"].sort(key=lambda row: row["id"])
    count = 150 if name == "adm-cell-repaired-study-browser-h" else 18
    need(len(data["records"]) == len({r["id"] for r in data["records"]}) == count
         and digest(data) == expected, "different Cell coverage")
    return count


def adm13_observe(member, pin, ref, get, fetch):
    repo = REPOS[member]
    number, run_id, workflow, head = ADM13_SUCCESSORS[member]
    play = member == "PLAY"
    expected = set() if play else {"adm-cell-repaired-exclusive-browser-h", "adm-cell-repaired-study-browser-h"}
    need(ref["repository"] == repo and ref["mechanism"] == "STEM-13" and ref["branch"] == "main"
         and ref["source_blobs"] == {p: b for p, b in adm09_inputs(
             member, pin.get("matrix_blob"), ADM13_INPUTS[member]).items()
                                     if p != ADM_MATRIX and not p.startswith(".github/scripts/")}
         and ref["criteria_revision"] == "7.11" and ref["planner"] == "REVIEW_FULL_NATIVE_SCOPE"
         and set(ref["expected"]) == expected and ref["new_pass"] == 0
         and ref["reuse_authorized"] is False and ref["publication_authorized"] is False,
         "wrong lineage contract")
    pr = get(repo, f"pulls/{number}")
    run = get(repo, f"actions/runs/{run_id}")
    need(run["id"] == run_id and pr["number"] == number, "different PR or producer")
    names = (["preflight", "verificar", "M4 - navegadores reales y privacidad de solicitudes"]
             if play else ["validate", "browser-adm"])
    job = adm_stem09.jobs_for(get, repo, run_id, head, names)["preflight" if play else "browser-adm"]
    steps = (["Test early lint planning without dependencies",
              "Determine early lint scope before installing dependencies",
              "Reject source errors before expensive certification and browser jobs"] if play else
             ["Resolve Cell candidate controls on the tested PR tree",
              "Verify repaired Cell exclusive controller in real browser (isolated candidate)",
              "Verify repaired Cell Study through actual UI (isolated candidate)"])
    for title in steps:
        adm_stem09.step(job, title)
    log = fetch(repo, f"actions/jobs/{job['id']}/logs")
    lines = [s.strip() for s in adm_stem09.lines(log.decode())]
    tested = adm13_lineage(repo, pr, run, head, workflow, job, lines, ref)
    merged = pr["merge_commit_sha"]
    trees = []
    for sha in (tested, merged):
        commit = get(repo, f"git/commits/{sha}")
        need(commit["sha"] == sha and [p["sha"] for p in commit["parents"]] == [ref["observed_head"], head],
             "wrong merge parents")
        trees.append(commit["tree"]["sha"])
    need(trees[0] == trees[1] and SHA.fullmatch(trees[0]), "untested merge tree")
    if pin["head"] != merged:
        lineage = get(repo, f"compare/{merged}...{pin['head']}")
        need(lineage["merge_base_commit"]["sha"] == merged and lineage["behind_by"] == 0, "unrelated main")
    receipts = {}
    for name, signature in ref["expected"].items():
        page = get(repo, f"actions/runs/{run_id}/artifacts?name={name}&per_page=100")
        need(len(page["artifacts"]) == page["total_count"] == 1, "missing or ambiguous Cell artifact")
        item = page["artifacts"][0]
        aid = item["id"]
        need(item["name"] == name and item["expired"] is False
             and item["workflow_run"]["id"] == run_id and item["workflow_run"]["head_sha"] == head
             and lines.count(f"Artifact {name}.zip successfully finalized. Artifact ID {aid}") == 1,
             "wrong Cell producer")
        raw = fetch(repo, f"actions/artifacts/{aid}/zip")
        sha = hashlib.sha256(raw).hexdigest()
        need("sha256:" + sha == item["digest"] and
             lines.count("SHA256 digest of uploaded artifact zip is " + sha) == 1, "wrong Cell digest")
        receipts[name] = dict(artifact_id=aid, digest=item["digest"],
                              records=adm13_browser(raw, name, tested, signature))
    return dict(checkout=pin["head"], pr=number, tested=tested, tree=trees[0], merged=merged,
                head=head, base=ref["observed_head"], run_id=run_id, job_id=job["id"], attempt=1,
                log_sha256=hashlib.sha256(log).hexdigest(), artifacts=receipts, control=ref["controls"],
                new_pass=0, reuse_authorized=False, dispatch_authorized=False, publication_authorized=False)


def adm12_revision(member, blob):
    return blob == ADM12_INPUTS[member][ADM_MATRIX] or adm13_revision(member, blob)


def adm12_workers(play, lines):
    if play:
        results = [s for s in lines if s.startswith("M4_AUDIT_RESULT ")]
        need(sorted(results) == sorted(f"M4_AUDIT_RESULT {k} exit=0" for k in ADM12_M4)
             and not any(s.startswith("Missing isolated M4 receipt") for s in lines),
             "failed, missing or duplicate M4 worker")
        return {"audits": len(results)}
    def records(prefix):
        return [json.loads(s[len(prefix):]) for s in lines if s.startswith(prefix)]
    need(not records("ADM_R98_FAILURE "), "failed R98 worker")
    lanes, summaries = records("ADM_R98_LANE "), records("ADM_R98_SUMMARY ")
    need(len(lanes) == 3 and len(summaries) == 1 and summaries[0]["results"] == lanes
         and summaries[0]["errors"] == [] and summaries[0]["semantic_pass"] == 0
         and summaries[0]["paths"] == 400 and summaries[0]["installations"] == 1
         and {x["lane"]: (x["ids"], x["paths"]) for x in lanes} ==
         {"matematicas": (18, 144), "espanol": (20, 160), "naturales": (12, 96)}, "R98 drift")
    for n in (146, 184):
        need(records(f"ADM_R{n}_PUBLISHED ") == [{"ids": 150, "paths": 1200, "new_pass": 0}],
             "incomplete published browser cohort")
    return {"r98_seconds": summaries[0]["seconds"], "lane_seconds": sum(x["seconds"] for x in lanes),
            "paths": 2800}


def adm12_compare(parts, observed, sha, run, play):
    from closure_vigence import digest
    need(len(parts) == (9 if play else 5) and observed.keys() == parts.keys(), "partition union")
    total = 0
    for path, (_, size, fingerprint) in parts.items():
        row = observed[path]
        items = row.get("results", row.get("records"))
        need(isinstance(items, list) and len(items) == size > 0 and digest(items) == fingerprint
             and not row.get("issues") and not row.get("failures") and row.get("status", "PASS") == "PASS"
             and row.get("new_pass", 0) == 0 and row.get("summary", {}).get("new_pass", 0) == 0
             and all(row[k] == sha for k in ("sha", "checkout_sha", "checkout") if k in row),
             "changed browser evidence: " + path)
        if not play:
            need(row["checkout"] == sha and str(row["run_id"]) == str(run)
                 and len({item["id"] for item in items}) == size
                 and all(item["study_paths"] == item["exam_review_paths"] == 4
                         and item["semantic_status"] == "REVIEW" and len(item["checks"]) == 8
                         for item in items), "PAA identity or coverage mismatch")
        total += size
    need(total == (81 if play else 350), "browser inventory mismatch")
    return total


def adm12_observe(member, pin, native, ref, get, fetch):
    import io
    import zipfile
    from adm_evidence import decode_adm_receipt, MAX_BYTES
    from runner_evidence import verify_archive_checkout
    from closure_vigence import exact_native_receipt
    play, repo = member == "PLAY", REPOS[member]
    sha, run = pin["head"], pin["ci_run"]
    proof = native["receipt"]
    sources = {p: h for p, h in ADM12_INPUTS[member].items()
               if p != ADM_MATRIX and not p.startswith(".github/scripts/")}
    if adm_stem15.revision(member, pin.get("matrix_blob")):
        sources = adm09_inputs(member, pin["matrix_blob"], sources)
    need(ref["source_blobs"] == sources and ref["repository"] == repo and ref["branch"] == "main"
         and ref["mechanism"] == "STEM-12" and ref["criteria_revision"] == "7.11"
         and ref["new_pass"] == 0 and ref["reuse_authorized"] is False
         and ref["publication_authorized"] is False, "wrong browser contract")
    need(native["decision"] == "OBSERVED_NATIVE_M0" and native["checkout"] == sha
         and exact_native_receipt(proof, sha) and proof["run_id"] == run
         and proof["job_id"] == pin["job_id"] and native["obligations"] == (31 if play else 7),
         "wrong browser M0")
    names = (["preflight", "verificar", "M4 - navegadores reales y privacidad de solicitudes"]
             if play else ["validate", "browser-adm"])
    jobs = adm_stem09.jobs_for(get, repo, run, sha, names)
    job = jobs[names[-1]]
    need(job["conclusion"] == "success" and jobs[names[-2]]["id"] == pin["job_id"], "browser job")
    log = fetch(repo, f"actions/jobs/{job['id']}/logs").decode()
    verify_archive_checkout(log, repo, sha)
    result = adm12_workers(play, adm_stem09.lines(log))
    observed, receipts = {}, []
    parts = ref["partitions"]
    for archive in ref["archives"]:
        name = archive["name"]
        page = get(repo, f"actions/runs/{run}/artifacts?name={name}&per_page=100")
        need(page["total_count"] == len(page["artifacts"]) == 1, "ambiguous browser archive")
        a = page["artifacts"][0]
        origin = a["workflow_run"]
        need(a["name"] == name and not a["expired"] and origin["id"] == run and origin["head_sha"] == sha
             and f"Artifact {name}.zip successfully finalized. Artifact ID {a['id']}" in log
             and "SHA256 digest of uploaded artifact zip is " + a["digest"].removeprefix("sha256:") in log,
             "browser archive origin")
        raw = fetch(repo, f"actions/artifacts/{a['id']}/zip")
        need(a["digest"] == "sha256:" + hashlib.sha256(raw).hexdigest(), "wrong browser digest")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            need(sum(x.file_size for x in z.infolist()) <= MAX_BYTES, "oversized browser receipt")
            for path, item in parts.items():
                if item[0] == archive["id"]:
                    need(path not in observed and z.namelist().count(path) == 1, "browser output collision")
                    observed[path] = decode_adm_receipt(z.read(path))
        receipts.append(dict(name=name, artifact_id=a["id"], digest=a["digest"]))
    records = adm12_compare(parts, observed, sha, run, play)
    producer = get(repo, f"actions/runs/{run}")
    need(producer["id"] == run and producer["head_sha"] == sha and producer["run_attempt"] == 1
         and producer["repository"]["full_name"] == repo and producer["event"] == "push"
         and producer["head_branch"] == "main" and producer["conclusion"] == "success", "run drift")
    start = datetime.fromisoformat(producer["created_at"].replace("Z", "+00:00"))
    starts = [datetime.fromisoformat(x["started_at"].replace("Z", "+00:00")) for x in jobs.values()]
    stops = [datetime.fromisoformat(x["completed_at"].replace("Z", "+00:00")) for x in jobs.values()]
    need(start <= min(starts) <= max(stops), "invalid CI timeline")
    return dict(result, records=records, partitions=len(parts), checkout=sha, ci_run=run,
                queue_seconds=(min(starts)-start).total_seconds(),
                job_span_seconds=(max(stops)-min(starts)).total_seconds(), attempts=1,
                browser_job=job["id"], archives=receipts, browser_seconds=adm_stem09.duration(job),
                runner_seconds=sum(adm_stem09.duration(j) for j in jobs.values()),
                new_pass=0, reuse_authorized=False, saved_seconds=None)


def adm11_revision(member, blob):
    return blob == ADM11_INPUTS[member][ADM_MATRIX] or adm12_revision(member, blob)


def adm11_front(front, play):
    """Rebuild the native decision stream in batch order, never partition order."""
    plan, receipt = front["production_batches"], front["stem11"]
    adj = front["adjudication"]
    entries = {e["id"]: e for e in front["entries"]}
    records = {r["id"]: r for r in adj["records"]}
    need(len(entries) == len(front["entries"]) == len(records) == len(adj["records"])
         and entries.keys() == records.keys() and adj["new_pass"] == 0
         and adj["criteria_revision"] == "7.11", "invalid STEM-11 inventory")
    key = "content_sha256" if play else "content_hash"
    active = set()
    for ident, e in entries.items():
        r = records[ident]
        need(HEX.fullmatch(e[key]) and e[key] == r[key] and r["decision"], "foreign dossier")
        if play and e["queue"] == "EVIDENCIA_VIGENTE":
            need(r["decision"] == "PRESERVE_NATIVE_LEDGER", "ledger drift")
        else:
            active.add(ident)
    if play:
        need(plan["preserved"] == len(entries) - len(active), "preservation count")
    need(receipt["authority"] == "PREPARATION_ONLY_NO_PASS_NO_REUSE"
         and receipt["shared_decisions"] is False and receipt["new_pass"] == 0
         and receipt["recovered"] == 0 and receipt["unique_ids"] == plan["unique_ids"] == len(active)
         and plan["authority"] == "WORK_BATCHES_ONLY_NO_PASS_NO_REUSE"
         and plan["new_pass"] == 0 and plan["batch_limit"] == 450, "batch authority")
    parts = {}
    for part in receipt["partitions"]:
        need(0 < part["size"] == len(part["ids"]) <= 450 and part["mode"] and part["level"],
             "partition bounds")
        for ident in part["ids"]:
            need(ident not in parts, "repeated partition")
            parts[ident] = part
    need(parts.keys() == active, "partition union")
    decisions, lanes, seen = [], {}, set()
    for index, batch in enumerate(plan["batches"]):
        criteria = batch["criteria"]
        need(0 < len(batch["items"]) <= 450 and criteria == sorted(set(criteria))
             and set(criteria) <= set("ABCDEFGH"), "invalid batch")
        for item in batch["items"]:
            ident = item["id"]
            need(ident in active and ident not in seen, "duplicate or foreign item")
            seen.add(ident)
            part, e = parts[ident], entries[ident]
            need(item["content_sha256"] == e[key] and part["criteria"] == criteria, "stale item")
            if play:
                need(batch["scope"] == front["block_id"], "wrong front")
            else:
                scope = [e[k] for k in ("area", "topic", "subtopic", "level")]
                need(json.loads(batch["scope"]) == scope and part["mode"] == "simulacro"
                     and part["level"] == e["level"], "wrong writer scope")
            decisions.append([ident, e[key], batch["scope"], batch["stage"], batch["family"],
                              criteria, part["mode"], part["level"], records[ident]["decision"]])
        if not play:
            lanes.setdefault(tuple(scope[:3]), []).append(index)
    if not play:
        writers = plan["adm_operational"]["writer_lanes"]
        need(len(writers) == len(lanes) and
             {tuple(json.loads(w["writer_scope"])): w["serial_batch_indices"] for w in writers} == lanes,
             "incomplete writer lanes")
    checksum = hashlib.sha256(json.dumps(decisions, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    need(active == seen and checksum == receipt["decisions_sha256"], "decision drift")
    return dict(inventory=len(entries), active=len(active), preserved=len(entries)-len(active),
                batches=len(plan["batches"]), partitions=len(receipt["partitions"]),
                writers=len(lanes) if not play else None, decisions_sha256=checksum)


def adm11_observe(member, pin, q, ref):
    from closure_vigence import exact_native_receipt
    sha = pin["head"]
    native = q["_verified_m0"]
    proof = native["receipt"]
    sources = {p: b for p, b in ADM11_INPUTS[member].items()
               if p != ADM_MATRIX and not p.startswith(".github/scripts/")}
    if adm14_revision(member, pin.get("matrix_blob")):
        sources = adm09_inputs(member, pin["matrix_blob"], sources)
    need(ref["source_blobs"] == sources and ref["repository"] == REPOS[member]
         and ref["mechanism"] == "STEM-11" and ref["criteria_revision"] == "7.11"
         and ref["new_pass"] == 0 and ref["reuse_authorized"] is False
         and ref["publication_authorized"] is False, "wrong STEM-11 scope")
    need(native["decision"] == "OBSERVED_NATIVE_M0" and native["checkout"] == sha
         and exact_native_receipt(proof, sha) and proof["run_id"] == pin["ci_run"]
         and proof["job_id"] == pin["job_id"] and native["obligations"] == (31 if member == "PLAY" else 7),
         "wrong STEM-11 M0")
    adm01_consumer(member, q, sha)
    fronts = q["fronts"] if member == "PLAY" else [q]
    ids = [e["id"] for f in fronts for e in f["entries"]]
    need(len(ids) == len(set(ids)), "cross-front duplicate")
    return dict(checkout=sha, m0=proof, shared_decisions=False, new_pass=0, reuse_authorized=False,
                fronts=[adm11_front(f, member == "PLAY") for f in fronts])


def adm10_revision(member, blob):
    return blob == ADM10_INPUTS[member][ADM_MATRIX] or adm11_revision(member, blob)


def adm09_revision(member, blob):
    return adm_stem09.revision(member, blob) or adm10_revision(member, blob)


def adm10_observe(member, pin, native, ref, passed, get, fetch):
    """One current native run. No dispatch and no historical product acceptance."""
    from closure_vigence import exact_native_receipt
    from runner_evidence import verify_archive_checkout
    repo = REPOS[member]
    sha, run = pin["head"], pin["ci_run"]
    proof = native["receipt"]
    sources = {p: b for p, b in ADM10_INPUTS[member].items()
               if p != ADM_MATRIX and not p.startswith(".github/scripts/")}
    if adm11_revision(member, pin.get("matrix_blob")):
        sources = {p: ADM11_INPUTS[member].get(p, old) for p, old in sources.items()}
    if adm14_revision(member, pin.get("matrix_blob")):
        sources = adm09_inputs(member, pin["matrix_blob"], sources)
    need(ref["source_blobs"] == sources and ref["repository"] == repo
         and ref["mechanism"] == "STEM-10" and ref["criteria_revision"] == "7.11"
         and ref["new_pass"] == 0 and ref["reuse_authorized"] is False
         and ref["publication_authorized"] is False, "impact scope mismatch")
    need(native["decision"] == "OBSERVED_NATIVE_M0" and native["checkout"] == sha
         and exact_native_receipt(proof, sha) and proof["run_id"] == run
         and proof["job_id"] == pin["job_id"], "impact M0 mismatch")
    play = member == "PLAY"
    need(native["obligations"] == (31 if play else 7), "incomplete M0")
    result = dict(checkout=sha, ci_run=run, m0=proof, obligations=native["obligations"],
                  new_pass=0, reuse_authorized=False, dispatch_authorized=False)
    if play:
        jobs = adm_stem09.jobs_for(get, repo, run, sha,
            ["preflight", "verificar", "M4 - navegadores reales y privacidad de solicitudes"])
        job = jobs["preflight"]
        need(jobs["verificar"]["id"] == proof["job_id"], "different producer")
        for title in ("Test early lint planning without dependencies",
                      "Determine early lint scope before installing dependencies",
                      "Reject source errors before expensive certification and browser jobs"):
            adm_stem09.step(job, title)
        log = fetch(repo, f"actions/jobs/{job['id']}/logs").decode()
        verify_archive_checkout(log, repo, sha)
        need(adm_stem09.lines(log).count("STEM-10: lineage, shared inputs and both lint failures verified") == 1,
             "missing or repeated impact test")
        result.update(scope="PLAY_EARLY_LINT", selector_job=job["id"])
    else:
        need(set(ADM10_SIM_TESTS) <= passed, "missing Cell selector controls")
        result.update(scope="SIM_CELL_PR_SELECTOR_CLI", selector_job=proof["job_id"])
    return result


ADM10_SIM_TESTS = ('STEM-10 PAA: only exact editorial README-only PR may omit the two Cell-specific browser controls', 'STEM-10 PAA: unknown base, wrong checkout lineage and incomplete diff keep controls required', 'STEM-10 PAA: workflow resolver derives the editorial exception from the exact Git diff')


def adm08_revision(member, blob):
    return adm_stem08.revision(member, blob) or adm09_revision(member, blob)


def adm07_revision(member, blob):
    return blob == ADM07_INPUTS[member][ADM_MATRIX] or adm08_revision(member, blob)


def adm07_result(member, q, checkout, ref, observation):
    from closure_vigence import digest
    expected = ADM07_OBSERVATION
    need(ref["repository"] == REPOS[member] and ref["scope"] == expected["scope"]
         and ref["source_blobs"] == {p: h for p, h in ADM07_INPUTS[member].items() if p != ADM_MATRIX}
         and ref["provider_revision"] == expected["checkout"]
         and ref["provider_sha256"] == expected["digest"] and ref["plan_sha256"] == expected["plan_sha256"]
         and ref["authority"] == expected["authority"] and ref["new_pass"] == 0
         and ref["reuse_authorized"] is ref["dispatch_authorized"] is False
         and ref["planner"]["revision"] == "7.11"
         and ref["planner"]["decision"] == "EXCLUDED_FROM_ACADEMIC_REUSE"
         and ref["planner"]["fallback"] == "REVIEW_FULL_NATIVE_SCOPE", "capability reference drift")
    planner = q["stem05"]
    need(planner["checkout"] == checkout and planner["revision"] == "7.11"
         and planner["decision"] == ref["planner"]["fallback"]
         and planner["reuse_authorized"] is planner["dispatch_authorized"] is False
         and planner["new_pass"] == 0, "capability planner drift")
    # Exact shape and types also reject added payloads or redistributed links
    # with an unchanged total. Keep the result identical on both sides.
    need(digest(observation) == digest(expected), "unreviewed provider metadata")
    if member == "SIM":
        need(q["checkout"] == checkout and digest(q.get("play_cell_provider")) == digest(expected),
             "missing or different provider consumption")
    else:
        need(q["continuity"]["checkout"] == checkout, "foreign provider queue")
    return dict(expected, provider_blob=ADM07_INPUTS["PLAY"]["qa/stem/cell-provider.json"],
                contract_revision=3, reuse_authorized=False)


def adm06_revision(member, blob):
    return blob == ADM06_INPUTS[member][ADM_MATRIX] or adm07_revision(member, blob)


def adm06_attempt(play, matrix, q, allow_isolated_errors):
    from closure_vigence import digest
    if play:
        c=q["continuity"]
        if allow_isolated_errors:
            need(c["queue_checked"] is True and c["registered"]==len(c["results"])+len(c["errors"])>0
                 and all(isinstance(x,dict) for x in list(c["results"])+list(c["errors"]))
                 and all(isinstance(e.get("block_id"),str) and e["block_id"].strip()
                         and isinstance(e.get("reason"),str) and e["reason"].strip()
                         for e in c["errors"]),"queue")
            out={"registered":c["registered"],"results":len(c["results"]),
                 "checkout":c["checkout"]}
            if c["errors"]:out["isolated_errors"]=c["errors"]
            return out
        need(c["queue_checked"] is True and not c["errors"] and len(c["results"])==c["registered"]>0,"queue")
        return {"registered":c["registered"],"checkout":c["checkout"]}
    old=matrix["continuity_attempt"]
    a=q["continuity_attempt"]
    need(a["history"][:-1]==old["history"] and a["history"][-1]==dict(event="OBSERVED",
         checkout=q["checkout"],branch="main",attempt=old["attempt"],restarted=False) and
         all(a[k]==old[k] for k in ("repository","scope","attempt","moments","writers","version")),"attempt drift")
    return {"attempt":a["attempt"],"history_sha256":digest(a["history"])}


def adm06_projection(member, q):
    """Keep writer lanes and complete native work, not just the initial cursor."""
    from closure_vigence import digest
    play = member == "PLAY"
    fronts = q["fronts"] if play else [q]
    key = "content_sha256" if play else "content_hash"
    parts = {"inventory": [[[r["id"], r[key]] for r in f["entries"]] for f in fronts],
             "work": [f["production_batches"]["batches"] for f in fronts]}
    if play:
        parts.update(dispatch=q["dispatch"], registered=q["continuity"]["results"],
                     unknown=q["continuity"]["unregistered_scopes"])
    else:
        # SAC is measured separately and does not assign writers.
        parts.update(cursor={k: v for k, v in q["next"].items() if k != "sac"},
                     lanes=q["production_batches"]["adm_operational"])
    return {k: digest(v) for k, v in parts.items()}


def adm06_review(member, q, checkout, ref):
    play = member == "PLAY"
    need(ref["repository"] == REPOS[member] and ref["revision"] == "7.11"
         and ref["source_blobs"] == {p: h for p, h in ADM06_INPUTS[member].items() if p != ADM_MATRIX}
         and ref["decision"] == "RECOVER_EXISTING" and ref["new_pass"] == 0
         and ref["reuse_authorized"] is ref["dispatch_authorized"] is False, "continuity reference")
    projection = adm06_projection(member, q)
    need(projection == ref["projection"], "continuity inventory, batches or writer drift")
    if play:
        c = q["continuity"]
        need(c["authority"] == "OBSERVATION_ONLY_NO_PASS_NO_REUSE" and c["new_pass"] == 0
             and c["checkout"] == checkout and c["queue_checked"] is True and not c["errors"]
             and c["registered"] == len(c["results"]) == len(q["dispatch"]["lanes"])
             and c["unregistered"] == len(c["unregistered_scopes"])
             and c["catalog"] == c["registered"] + c["unregistered"], "continuity scope")
    else:
        a = q["continuity_attempt"]
        need(a["authority"] == "CONTINUITY_ATTEMPT_ONLY_NO_PASS" and a["branch"] == "main"
             and a["checkout"] == checkout and a["repository"] == REPOS[member]
             and a["scope"] == "ADM-PAA-BANK", "continuity owner")
    return dict(projection=projection, reference=ref["reference"], new_pass=0,
                reuse_authorized=False, dispatch_authorized=False)


def adm05_revision(member, blob):
    return blob == ADM05_INPUTS[member][ADM_MATRIX] or adm06_revision(member, blob)


def adm05_observation(member, q, checkout, ref, *, successor11=False, successor14=False, successor15=False):
    from closure_vigence import digest
    play = member == "PLAY"
    fronts = q["fronts"] if play else [q]
    indexes = [front["criterion_evidence_index"] for front in fronts]
    # PAA #412 changed exactly two input files. Keep the native drift and the
    # broad review decision. Never accept this pair on a different matrix.
    index_pin, dep_pin = ADM05_INDEX[member], ref["dependency_sha256"]
    if successor11:
        need(member == "SIM" and dep_pin == "533920f47f02e69c7e95a73ceba2bfdc23bfe77512a6569b190e9799fb0e0bad",
             "different STEM-05 reference")
        index_pin = "192e2a517f2310c1035471c3cf8aaee6d21b51e8cbb7629714ade2c06d422a74"
        dep_pin = "d2abaa6df8980a8ea77e1457f2948013a65c0ca7a001b35e32d39e5a29d1cd08"
    if successor14:
        # PAA #416 only changed tests/stem-adm-mechanisms.test.js within
        # the conservative dependency set. Retain native drift and all 8,336 A-H checks.
        need(successor11 and q["criterion_dependency_snapshot"]["hashes"]["tests/stem-adm-mechanisms.test.js"]
             == "ed680e663b5071258b250e6f61fcb7e3e0617ae129b74c20229e517377da6e06",
             "unexpected profile test dependency")
        index_pin = "0c83c5b671bc027d3d133f0fdbc0a0f64e031c0fd65b10f1aa5d8525e9a38cbf"
        dep_pin = "577a8129647ef0d1b114cf674c0cd8215ce8880c457d047f342d9d6a4edeed16"
    if successor15:
        index_pin, dep_pin = adm_stem15.paa_dependencies(q, successor14)
    need(digest(indexes) == index_pin, "unreviewed A-H evidence")
    states, sources, dependencies, ids = Counter(), set(), [], set()
    for front, rows in zip(fronts, indexes):
        snapshot = (front["current_dependency_hashes"] if play else
                    front["criterion_dependency_snapshot"]["hashes"])
        dependencies.append(sorted(snapshot.items()))
        need(rows and len(rows) == len(front["entries"]), "criterion inventory")
        for row, live in zip(rows, front["entries"]):
            content = "content_sha256" if play else "content_hash"
            need(row["id"] == live["id"] and row["id"] not in ids and
                 row[content] == live[content] and
                 (live["live_content_sha256"] == row[content] if play else
                  live["check_hash"] == row["check_hash"]), "criterion identity")
            ids.add(row["id"])
            criteria = row["criteria" if play else "criterion_evidence"]
            need(set(criteria) == set("ABCDEFGH"), "incomplete criteria")
            for item in criteria.values():
                states[item["status" if play else "source_status"]] += 1
                sources.update(f["source_ref"] for f in item["source_hashes" if play else "source_files"])
    need(ref["repository"] == REPOS[member] and digest(dependencies) == dep_pin,
         "criterion dependency drift")
    expected = dict(checkout=checkout, revision="7.11", authority="OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                    new_pass=0, reuse_authorized=False, dispatch_authorized=False, graph_complete=False,
                    decision="REVIEW_FULL_NATIVE_SCOPE", reference=ref["reference"]["artifact"],
                    records=len(ids), states=dict(states), source_files=len(sources),
                    dependency_sha256=dep_pin, changed=[], dependency_drift=successor11,
                    reason="DEPENDENCY_CHANGED" if successor11 else "MATCHED_WITH_RESIDUALS")
    need(digest(q.get("stem05")) == digest(expected), "unverified STEM-05 observation")
    return dict(expected, index_sha256=index_pin)


def adm04_revision(member, blob):
    return blob == ADM04_INPUTS[member][ADM_MATRIX] or adm05_revision(member, blob)


def adm04_native(member, checkout, files, log, raw, observation):
    """Cross-check the queue against the independently authenticated M0 output."""
    import io
    import zipfile
    from runner_evidence import inspect_primary, inspect_sim_primary
    play = member == "PLAY"
    name = "m0-evidence.json" if play else "qa-m0.json"
    report = files[name]
    if play:
        result = inspect_primary(report, files["m0-verification.json"], checkout, True)
        need(result["actual_executions"] == 29 and result["report_version"] == 3,
             "different M0 sharing contract")
        shape = [[x["name"], x.get("shared_execution_from"), x["command"]] for x in report["stages"]]
        count = {"actual_executions": result["actual_executions"]}
    else:
        result = inspect_sim_primary(report, log, checkout, True)
        shape = [[x["stage"], x.get("sharedSyntaxFrom"), x.get("buildCommands")] for x in report["results"]]
        count = {"syntax_invocations": result["syntax_invocations"]}
    # checked_archive already validated ZIP digest, provenance and unique members.
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        matches = [f for f in archive.namelist() if f.split("/")[-1] == name]
        need(len(matches) == 1, "ambiguous M0 receipt")
        report_sha = hashlib.sha256(archive.read(matches[0])).hexdigest()
    contract = hashlib.sha256(json.dumps(shape, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    expected = dict(revision="7.11", checkout=checkout, authority="OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                    new_pass=0, dispatch_authorized=False, reuse_authorized=False,
                    decision="OBSERVED_NATIVE_M0", contract=contract, report_sha256=report_sha,
                    obligations=result["obligations"], **count)
    need(json.dumps(observation, sort_keys=True) == json.dumps(expected, sort_keys=True),
         "STEM-04 M0 binding mismatch")
    return expected


def adm04_capture(member, get, fetch, pin, log, proof, observation, original):
    """Reuse SIM's verified ZIP and Play's job log. Only Play needs a second artifact."""
    from runner_evidence import checked_archive, CURRENT_STEPS, WORKFLOWS
    repo = REPOS[member]
    if member == "SIM":
        from runner_evidence import inspect_sim_controls
        inspect_sim_controls(log)
        raw = original["zip"]
        files = read_archive(raw, proof["digest"], ["qa-m0.json"], strict_adm_json=True)
        native = proof
    else:
        need("test_verify_m0_report.py" in log, "missing native negative verifier")
        def same_job(repository, path):
            if repository == repo and path == f"actions/jobs/{proof['job_id']}/logs":
                return log.encode()
            data = fetch(repository, path)
            if path.endswith("/zip"):
                original["zip"] = data
            return data
        files, _, native = checked_archive(get, same_job, repo, pin["ci_run"], pin["head"],
                                          WORKFLOWS[repo], pin["job"], CURRENT_STEPS,
                                          "m0-auditoria", ["m0-evidence.json", "m0-verification.json"])
        need(native["job_id"] == proof["job_id"], "different M0 job")
        raw = original["zip"]
    result = adm04_native(member, pin["head"], files, log, raw, observation)
    return dict(result, receipt=native)


def adm03_revision(member, blob):
    return blob == ADM03_INPUTS[member][ADM_MATRIX] or adm04_revision(member, blob)


def adm03_observation(member, q, checkout):
    play = member == "PLAY"
    proof = q["stem03"]
    rows = [r for f in q["fronts"] for r in f["entries"]] if play else q["entries"]
    pairs = [[r["id"], r["content_sha256" if play else "content_hash"]] for r in rows]
    need(len(pairs) == len({p[0] for p in pairs}) > 0 and
         all(isinstance(k, str) and k and HEX.fullmatch(v) for k, v in pairs),
         "invalid STEM-03 inventory")
    raw = json.dumps(pairs, ensure_ascii=False, separators=(",", ":")).encode()
    groups = Counter(v for _, v in pairs)
    need(proof == dict(checkout=checkout, revision="7.11",
         authority="OBSERVATION_ONLY_NO_PASS_NO_REUSE", records=len(rows),
         inventory_sha256=hashlib.sha256(raw).hexdigest(),
         repeated_content_groups=sum(n > 1 for n in groups.values()),
         command="bun install --frozen-lockfile" if play else "node scripts/phuma-pair-baseline.mjs",
         environment="ubuntu-latest / Node 24 / Bun" if play else "ubuntu-latest / Node 22",
         jobs=ADM03_JOBS[member], result="DECLARATIONS_ONLY", changed=[],
         decision="KEEP_DISTINCT_OBLIGATIONS", new_pass=0, reuse_authorized=False, saved_seconds=0)
         and proof["reuse_authorized"] is False and type(proof["new_pass"]) is int
         and type(proof["saved_seconds"]) is int, "STEM-03 evidence drift")
    return proof


def adm02_revision(member, blob):
    return blob == ADM02_INPUTS[member][ADM_MATRIX] or adm03_revision(member, blob)


def adm01_revision(member, blob):
    return blob == ADM01_INPUTS[member][ADM_MATRIX] or adm02_revision(member, blob)


def adm02_play_inventory(q, rows):
    """Match the verified B records to the actual Operations front, one to one."""
    fronts = [f for f in q["fronts"] if f["block_id"] == "MAT-ARIT-01"]
    need(len(fronts) == 1 and fronts[0]["scope"] == {
        "area": "matematicas", "topic": "Aritmética", "subtopic": "Operaciones"},
        "wrong Operations scope")
    entries = fronts[0]["entries"]
    expected = {x["id"]: x["content_sha256"] for x in entries}
    observed = {x["id"]: x["content_sha256"] for x in rows}
    need(len(entries) == len(expected) == len(observed) == len(rows) == 450
         and expected == observed, "STEM-02 B inventory drift")


def adm01_matrix(member, blob):
    return blob == ADM_DEC26[member]["matrix_blob"] or adm01_revision(member, blob)


def adm_instrument_delta(member, number, tree):
    table = ADM_INSTRUMENTS[member]
    current07 = adm07_revision(member, tree.get(ADM_MATRIX))
    current06 = adm06_revision(member, tree.get(ADM_MATRIX))
    current05 = adm05_revision(member, tree.get(ADM_MATRIX))
    current08 = adm08_revision(member, tree.get(ADM_MATRIX))
    current09 = adm09_revision(member, tree.get(ADM_MATRIX))
    current10 = adm10_revision(member, tree.get(ADM_MATRIX))
    current11 = adm11_revision(member, tree.get(ADM_MATRIX))
    current12 = adm12_revision(member, tree.get(ADM_MATRIX))
    current13 = adm13_revision(member, tree.get(ADM_MATRIX))
    if number == 15 and adm_stem15.revision(member, tree.get(ADM_MATRIX)):
        return [p for p, expected in adm_stem15.INPUTS[member].items() if tree.get(p) != expected]
    if number == 14 and adm14_revision(member, tree.get(ADM_MATRIX)):
        shared = adm09_inputs(member, tree[ADM_MATRIX], ADM14_INPUTS[member])
        return [p for p, expected in shared.items() if tree.get(p) != expected]
    if current13 and number == 13:
        shared = adm09_inputs(member, tree[ADM_MATRIX], ADM13_INPUTS[member])
        return [p for p, expected in shared.items() if tree.get(p) != expected]
    if current12 and not current13 and number == 12:
        return [p for p, expected in ADM12_INPUTS[member].items() if tree.get(p) != expected]
    if current11 and not current12 and number == 11:
        return [p for p, expected in ADM11_INPUTS[member].items() if tree.get(p) != expected]
    if current10 and not current11 and number == 10:
        return [p for p, expected in ADM10_INPUTS[member].items() if tree.get(p) != expected]
    if current09 and not current10 and number == 9:
        return [p for p, expected in adm_stem09.INPUTS[member].items() if tree.get(p) != expected]
    def reviewed_inputs(inputs):
        updates = ADM05_INPUTS[member] if current05 else {}
        if current06:
            updates = updates | ADM06_INPUTS[member]
        if current07:
            updates = updates | ADM07_INPUTS[member]
        if current08:
            updates = updates | adm_stem08.INPUTS[member]
        if current09:
            updates = updates | adm_stem09.INPUTS[member]
        if current10:
            updates = updates | ADM10_INPUTS[member]
        if current11:
            updates = updates | ADM11_INPUTS[member]
        if current12:
            updates = updates | ADM12_INPUTS[member]
        if current13:
            updates = updates | ADM13_INPUTS[member]
        if adm09_strict(member, tree.get(ADM_MATRIX)):
            updates = updates | ADM09_STRICT[member]
        if adm14_revision(member, tree.get(ADM_MATRIX)):
            updates = updates | ADM14_INPUTS[member]
        if adm_stem15.revision(member, tree.get(ADM_MATRIX)):
            updates = updates | adm_stem15.INPUTS[member]
        return [p for p, old in inputs.items() if tree.get(p) != updates.get(p, old)]
    if current13 and number == 12:
        return reviewed_inputs(ADM12_INPUTS[member])
    if current12 and number == 11:
        return reviewed_inputs(ADM11_INPUTS[member])
    if current11 and number == 10:
        return reviewed_inputs(ADM10_INPUTS[member])
    if number == 9 and current10:
        return reviewed_inputs(adm_stem09.INPUTS[member])
    if number == 8 and current08:
        return reviewed_inputs(adm_stem08.INPUTS[member])
    if number == 7 and current07:
        return reviewed_inputs(ADM07_INPUTS[member])
    if number == 6 and current06:
        return reviewed_inputs(ADM06_INPUTS[member])
    if number == 5 and current05:
        return reviewed_inputs(ADM05_INPUTS[member])
    if number == 4 and adm04_revision(member, tree.get(ADM_MATRIX)):
        return reviewed_inputs(ADM04_INPUTS[member])
    if number in (1, 2, 3) and adm03_revision(member, tree.get(ADM_MATRIX)):
        inputs = ADM03_INPUTS[member]
        if number != 3:
            base = (ADM01_INPUTS[member] | ADM02_SHARED[member] if number == 1
                    else ADM02_INPUTS[member])
            inputs = {path: inputs.get(path, old) for path, old in base.items()}
        if adm04_revision(member, tree.get(ADM_MATRIX)):
            reviewed = ADM04_INPUTS[member]
            inputs = {p: reviewed.get(p, old) for p, old in inputs.items()}
        return reviewed_inputs(inputs)
    if number in (1, 2) and adm02_revision(member, tree.get(ADM_MATRIX)):
        inputs = (ADM01_INPUTS[member] | ADM02_SHARED[member] if number == 1
                  else ADM02_INPUTS[member])
        return [p for p, expected in inputs.items() if tree.get(p) != expected]
    if number == 1 and tree.get(ADM_MATRIX) == ADM01_INPUTS[member][ADM_MATRIX]:
        return [p for p, expected in ADM01_INPUTS[member].items() if tree.get(p) != expected]
    return [p for p in table["cells"][number] if tree.get(p) not in table["blobs"][p]]


def adm_matrix_observation(member, heads, trees, get, fetch):
    """Keep local decisions distinct from the live controls required by adm_capture."""
    repo, cut = REPOS[member], ADM_DEC26[member]
    sha, tree = heads[member], trees[member]
    need(adm01_matrix(member, tree[ADM_MATRIX]), "different ADM matrix")
    raw, blob = read_text(get, repo, sha, ADM_MATRIX)
    matrix = json.loads(raw)
    adm_identity(member, matrix, blob, ADM_CURRENT_REVIEW[member] |
                 {"matrix_blob": tree[ADM_MATRIX], "partial": (3, 5)})
    rows = {}
    for n, row in enumerate(matrix["cells"], 1):
        delta = adm_instrument_delta(member, n, tree)
        rows[row["mechanism"]] = {"local_vigence": row["estado_vigencia"],
                                  "unreviewed_inputs": delta}
    receipts = {}
    for role, pin in cut["archives"].items():
        try:
            run = get(repo, f"actions/runs/{pin[0]}")
            need(run["id"] == pin[0] and run["head_sha"] == cut["checkout"]
                 and run["head_branch"] == "main" and run["event"] == "push"
                 and run["repository"]["full_name"] == repo and run["run_attempt"] == 1
                 and run["status"] == "completed" and run["conclusion"] == "success",
                 "different ADM producer")
            receipts[role] = adm_reviewed_archive(get, fetch, repo, cut["checkout"], pin)
        except Exception as exc:
            receipts[role] = {"review": type(exc).__name__}
    if "identity" in receipts and "review" not in receipts["identity"]:
        receipts["identity"].update(play_checkout="d7752290712349c88c48d266cc5e3bc9d251f003",
                                    scope="MAT-ARIT-01", exact_expressions=1, structural_expressions=77)
    return {"matrix_blob": blob, "head": sha, "rows": rows, "receipts": receipts,
            "archive_scope": "EXACT_CHECKOUT" if sha == cut["checkout"] else "HISTORICAL_ONLY",
            "authority": "OBSERVATION_ONLY_NO_PASS_NO_REUSE", "closure_authorized": False}


def adm_controls(log):
    """Keep only successful native test titles, never raw logs or skipped tests."""
    passed=set()
    for line in log.splitlines():
        line=re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]","",line)
        line=re.sub(r"^\ufeff?\d{4}-\d\d-\d\dT\S+Z\s+","",line)
        match=re.fullmatch(r"(?:ok [0-9]+ - |✔ )(.+?)(?: \([0-9.]+ms\))?",line.strip())
        if match and " # " not in line:
            passed.add(match[1]);continue
        summary=re.fullmatch(r"✓\s+(?:\S+\s+)?(\S+\.test\.[cm]?[jt]sx?)\s+\((\d+) tests?\)\s+[0-9.]+m?s",line.strip())
        if summary:passed.add(f"{summary[1]} ({summary[2]} tests) passed")
    return passed


def adm_current_pin(member,heads,trees):
    """Only the exact reviewed checkout and matrix blob select the 15-cell pin."""
    pin=ADM_CURRENT_REVIEW.get(member)
    if (pin and heads.get(member)==pin["head"]
            and (trees.get(member) or {}).get(ADM_MATRIX)==pin["matrix_blob"]):
        return pin
    return None


def adm_identity(member,matrix,actual,pin=None):
    repo=REPOS[member]
    sha,blob=(pin["head"],pin["matrix_blob"]) if pin else (ADM_REVIEW[member][0],ADM_REVIEW[member][1])
    count=15 if pin else 8
    need(actual==blob and matrix.get("repository")==repo and matrix.get("schema")==1 and
         matrix.get("authority")=="STEM_V22_COORDINATION_OBSERVATION_ONLY_NO_PASS" and
         [r.get("mechanism") for r in matrix.get("cells",[])]==[f"STEM-{n:02d}" for n in range(1,count+1)],
         "matrix identity")
    if not pin:return
    partial={f"STEM-{n:02d}" for n in pin.get("partial",())}
    # December 23 is immutable history. Its partial set predates the 03 receipt.
    current_partial = partial
    if adm03_revision(member, actual):
        current_partial = set() if adm05_revision(member, actual) else {"STEM-05"}
        partial = {"STEM-03", "STEM-05"}
    counts=({"V":15,"N":0,"U":0,"P":0,"base_01_08":"8/8","extension_09_15":"7/7"} if not partial else
            {"V":13,"N":0,"U":0,"P":2,"base_01_08":"6/8","extension_09_15":"7/7"})
    block=matrix.get("stem_revalidation_20261223")
    need(isinstance(block,dict) and block.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
         and block.get("closure_commit")==pin["closure_commit"] and block.get("observed_head")==pin["source_head"]
         and block.get("counts")==counts
         and set(block.get("cells",{}))==set(ADM_CURRENT_CELLS)
         and isinstance(block.get("coordinator_gap"),str) and block["coordinator_gap"].strip(),
         "matrix revalidation identity")
    for name in ADM_CURRENT_CELLS:
        row=block["cells"][name]
        need(isinstance(row,dict) and row.get("estado_legacy_previo")=="IMPLEMENTADO"
             and row.get("estado_vigencia_previo")=="VIGENTE"
             and row.get("decision")==("PARCIAL" if name in partial else "IMPLEMENTADO — VIGENTE")
             and all(isinstance(row.get(k),str) and row[k].strip()
                     for k in ("basis","residual","next_action"))
             and isinstance(row.get("changed_instruments"),list),"incomplete revalidation row")
    try:
        ci=json.loads(block["ci"]);pages=json.loads(block["pages"])
    except (KeyError,TypeError,ValueError):
        raise ValueError("matrix provenance unreadable")
    need(ci.get("ci_run")==pin["source_ci_run"] and ci.get("conclusion")=="success"
         and pages.get("pages_run")==pin["source_pages_run"] and pages.get("conclusion")=="success"
         and pages.get("revision_docente_served")==pin["source_head"],"matrix provenance mismatch")
    e1=block.get("local_e1")
    need(isinstance(e1,dict) and e1.get("checkout")==pin["source_head"]
         and isinstance(e1.get("commands"),list) and e1["commands"]
         and all(isinstance(c,dict) and c.get("exit")==0 for c in e1["commands"]),
         "matrix local E1 incomplete")
    for row in matrix["cells"]:
        need(isinstance(row,dict) and row.get("estado_legacy")=="IMPLEMENTADO"
             and row.get("estado_vigencia")==("PARCIAL" if row.get("mechanism") in current_partial else "VIGENTE")
             and all(isinstance(row.get(k),str) and row[k].strip()
                     for k in ("instrument","consumer","evidence","gap","next_action"))
             and isinstance(row.get("receipts"),dict) and row["receipts"],"incomplete ADM cell row")


def adm_matrix_only(comparison,pin):
    need(isinstance(comparison,dict) and comparison.get("status")=="ahead"
         and comparison.get("ahead_by")==1 and comparison.get("behind_by")==0
         and (comparison.get("base_commit") or {}).get("sha")==pin["source_head"]
         and (comparison.get("merge_base_commit") or {}).get("sha")==pin["source_head"],
         "matrix successor lineage mismatch")
    files=comparison.get("files")
    need(isinstance(files,list) and len(files)==1 and files[0].get("filename")==ADM_MATRIX
         and files[0].get("status")=="modified","matrix-only change not verified")


def adm_proof(pin):
    return {"checkout":pin["head"],"run_id":pin["ci_run"],"job_id":pin["job_id"],
            "artifact_id":pin["artifact_id"],"digest":pin["digest"]}


def adm_proof_matches(pin,proof):
    return proof==adm_proof(pin)


def adm_pages_proof(repo,pages,pin):
    need(isinstance(pages,dict) and pages.get("id")==pin["pages_run"]
         and pages.get("workflow_id")==pin["pages_workflow"] and pages.get("event")=="workflow_run"
         and pages.get("head_sha")==pin["head"] and pages.get("head_branch")=="main"
         and pages.get("status")=="completed" and pages.get("conclusion")=="success"
         and pages.get("run_attempt")==1
         and (pages.get("repository") or {}).get("full_name")==repo,
         "current Pages provenance mismatch")


# Successor heads keep the reviewed 15-cell scope only while the matrix and each
# cell's instruments keep a reviewed blob. Evidence is never carried across
# revisions: the successor must supply its own exact native CI, artifact, job log
# and Pages run. Second blobs for the Play incremental index and its tests were
# revalidated at f5971dc6 (CI 51315729987, Pages 51316923211, 160/160 local).
ADM_INSTRUMENTS={
    "PLAY":{
        "cells":{
            1:('.github/workflows/ci.yml','qa/certification/rdg/adjudication.mjs','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/production-batches.mjs','qa/certification/rdg/test-incremental-index.mjs','src/test/rdg-cell-ce01-classification.test.ts',),
            2:('.github/workflows/ci.yml','qa/certification/rdg/operations-b-executor.mjs','qa/certification/rdg/test-incremental-index.mjs','qa/certification/rdg/visible-operation-oracle.mjs','src/lib/science-cell-r147-oracle.ts',),
            3:('.github/workflows/ci.yml','qa/certification/rdg/test-incremental-index.mjs','scripts/phuma-pair-identity.mjs','scripts/phuma-pair-operations-index.mjs',),
            4:('.github/workflows/ci.yml','scripts/qa_m0.py','scripts/test_qa_m0.py',),
            5:('.github/workflows/ci.yml','qa/certification/rdg/cell-ce01-dependency-evidence.mjs','qa/certification/rdg/criterion-impact.mjs','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/production-batches.mjs','qa/certification/rdg/test-incremental-index.mjs',),
            6:('.github/workflows/ci.yml','qa/certification/rdg/continuity-cas.mjs','qa/certification/rdg/production-batches.mjs','qa/certification/rdg/test-incremental-index.mjs',),
            7:('.github/workflows/ci.yml','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/test-incremental-index.mjs',),
            8:('.github/workflows/ci.yml','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/test-incremental-index.mjs',),
            9:('.github/workflows/ci.yml','.github/workflows/pages-docente.yml','qa/certification/rdg/test-incremental-index.mjs','scripts/wait-exact-ci.mjs','src/test/wait-exact-ci.test.ts',),
            10:('.github/workflows/ci.yml','qa/certification/rdg/criterion-impact.mjs','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/test-incremental-index.mjs','scripts/preflight-changed-lint.sh','scripts/test-preflight-changed-lint.sh',),
            11:('.github/workflows/ci.yml','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/production-batches.mjs','qa/certification/rdg/test-incremental-index.mjs',),
            12:('.github/workflows/ci.yml','qa/certification/rdg/test-incremental-index.mjs','scripts/test-shared-social-cells.mjs','scripts/test_qa_m0.py',),
            13:('.github/workflows/ci.yml','.github/workflows/pages-docente.yml','qa/certification/rdg/continuity-cas.mjs','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/production-batches.mjs','qa/certification/rdg/test-incremental-index.mjs',),
            14:('.github/workflows/ci.yml','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/test-incremental-index.mjs','qa/certification/rdg/test-validate.mjs','qa/certification/rdg/validate.mjs',),
            15:('.github/workflows/ci.yml','qa/certification/rdg/incremental-index.mjs','qa/certification/rdg/production-batches.mjs','qa/certification/rdg/test-incremental-index.mjs',),
        },
        "blobs":{
            '.github/workflows/ci.yml':('2788f03d2fc490f76745221bf70bf90c2e1d65b1',),
            '.github/workflows/pages-docente.yml':('b51ac8af2b1c5e8a8eee1535a739c1d0307b4aa8',),
            'qa/certification/rdg/adjudication.mjs':('b3f71ec18b2299094229e87221bb2a2013380262',),
            'qa/certification/rdg/cell-ce01-dependency-evidence.mjs':('95ac7e55c3feb53a0a20bcd3ad18baa0d5e9f8b4',),
            'qa/certification/rdg/continuity-cas.mjs':('3c5c659b43eefed4ef6085336c68e422c1900583',),
            'qa/certification/rdg/criterion-impact.mjs':('67de372dab850e56ce5413886c6afe62a59114e3',),
            'qa/certification/rdg/incremental-index.mjs':('db343750f57c7792ef9b3f9503db48c4463173e3','d508fe8a6d70f13caeca52019296e5410ef20742',),
            'qa/certification/rdg/operations-b-executor.mjs':('cce73426d05ceba2439c50f954668900eeb2b5ac',),
            'qa/certification/rdg/production-batches.mjs':('ad55fa4bfdd7c704e1700f5648ad73435d6d1104',),
            'qa/certification/rdg/test-incremental-index.mjs':('aee0265141853d1af504b5428f63f794ed809611','1f570ce26b94e985e2948e6df42ccf5e10112af8',),
            'qa/certification/rdg/test-validate.mjs':('2e17a7f0b037dee6a65565d4e9de6d8ab30b70a0',),
            'qa/certification/rdg/validate.mjs':('edb17ed102ca22d2b93520e669c9918f0f14fd6d',),
            'qa/certification/rdg/visible-operation-oracle.mjs':('32e3a56a4f4fce2d96fbd9e0884e3547925c8a64',),
            'scripts/phuma-pair-identity.mjs':('a15692e3f6168e2968173d0d9f58142a17523631',),
            'scripts/phuma-pair-operations-index.mjs':('a91ce9f1ddc7f95a9a79aaeea64919bfd8213cc8',),
            'scripts/preflight-changed-lint.sh':('afee2e13bfc892e099d4a583f1468df061e49051',),
            'scripts/qa_m0.py':('03532a5bfa15789aab7f4f58c00ec8a091a42c65',),
            'scripts/test-preflight-changed-lint.sh':('88a5ae0be178e748fd21ddc1acc62c04bce7c21c',),
            'scripts/test-shared-social-cells.mjs':('e9c6cb9856264ea00f6c8b2c3cc4e535a0ee26b7',),
            'scripts/test_qa_m0.py':('dc8c842e35794d3cfd1ed2b85aa6921b9411fcbf',),
            'scripts/wait-exact-ci.mjs':('8b12e9ce41a49ed3a673bfcd0154f2b92e084604',),
            'src/lib/science-cell-r147-oracle.ts':('2a68330e9bab8115ab9bd2ff040bfb2e2c238e66',),
            'src/test/rdg-cell-ce01-classification.test.ts':('6e7e3a6b6de60dd5be189eeca9e605dd59389e26',),
            'src/test/wait-exact-ci.test.ts':('47a7e571545880ecf5064c64d7688a738381a547',),
        }},
    "SIM":{
        "cells":{
            1:('.github/workflows/deploy.yml','qa/certification/adjudication-current.mjs','qa/certification/current-continuity-cursor.mjs','qa/certification/incremental-index.mjs','scripts/phuma-pair-baseline.mjs','tests/adm-adjudication.test.js','tests/adm-operational-dispatch.test.js',),
            2:('.github/workflows/deploy.yml','qa/certification/fractions-r208-oracle.mjs','qa/certification/genetics-study-oracle.mjs','qa/certification/operations-exam-oracle.mjs','qa/certification/percentages-r207-oracle.mjs','tests/stem-scoring-oracle.test.js',),
            3:('.github/workflows/deploy.yml','qa/certification/preventive-originality.mjs','scripts/phuma-pair-baseline.mjs','tests/stem-adm-mechanisms.test.js',),
            4:('.github/workflows/deploy.yml','scripts/qa-module.mjs','tests/qa-module.test.js',),
            5:('.github/workflows/deploy.yml','qa/certification/criterion-impact.mjs','qa/certification/production-batches.mjs','scripts/phuma-pair-baseline.mjs','tests/stem-adm-mechanisms.test.js',),
            6:('.github/workflows/deploy.yml','qa/certification/continuity-cas.mjs','qa/certification/production-batches.mjs','scripts/phuma-pair-baseline.mjs','tests/stem-adm-mechanisms.test.js',),
            7:('.github/workflows/deploy.yml','qa/certification/cell-current-parity.mjs','scripts/phuma-pair-baseline.mjs','tests/adm-cell-uni-procedure-links.test.js','tests/stem-adm-mechanisms.test.js',),
            8:('.github/workflows/deploy.yml','qa/certification/macro-coverage.mjs','scripts/phuma-pair-baseline.mjs','tests/stem-adm-mechanisms.test.js',),
            9:('.github/workflows/deploy.yml','.github/workflows/pages-docente.yml','scripts/qa-module.mjs','scripts/wait-exact-ci.mjs','tests/stem-adm-mechanisms.test.js','tests/wait-exact-ci.test.js',),
            10:('.github/workflows/deploy.yml','qa/certification/criterion-impact.mjs','scripts/run-adm-browser-cohorts.mjs','tests/adm-operational-dispatch.test.js',),
            11:('.github/workflows/deploy.yml','qa/certification/continuity-cas.mjs','qa/certification/current-continuity-cursor.mjs','qa/certification/macro-coverage.mjs','qa/certification/production-batches.mjs','tests/phuma-pair-certification.test.js','tests/stem-adm-mechanisms.test.js',),
            12:('.github/workflows/deploy.yml','scripts/run-adm-browser-cohorts.mjs','tests/adm-browser-cohort-receipts.test.js','tests/adm-cell-reconciled-dossiers.test.js','tests/adm-genetics-study.test.js','tests/check-syntax.test.js',),
            13:('.github/workflows/deploy.yml','qa/certification/cell-family-reconciliation.mjs','qa/certification/cell-focus-dossiers.mjs','qa/certification/cell-publication-e1.mjs','qa/certification/cell-study-current-evidence.mjs','scripts/adm-cell-ce03-study-g.mjs','tests/stem-adm-mechanisms.test.js',),
            14:('.github/workflows/deploy.yml','qa/certification/cell-current-parity.mjs','qa/certification/cell-study-local-g-review.mjs','scripts/adm-cell-ce03-study-g.mjs','scripts/adm-cell-current-route.mjs','tests/adm-arithmetic-rank-pc-pf.test.js','tests/adm-cell-c09-adjudication.test.js',),
            15:('.github/workflows/deploy.yml','qa/certification/current-continuity-cursor.mjs','qa/certification/macro-coverage.mjs','tests/phuma-pair-certification.test.js','tests/stem-adm-mechanisms.test.js',),
        },
        "blobs":{
            '.github/workflows/deploy.yml':('eea4e829a5dfe1bef5384bb4b088beb450c6e6f8',),
            '.github/workflows/pages-docente.yml':('0a867592dd0756d1a4fd4c3690f342a59392198a',),
            'qa/certification/adjudication-current.mjs':('f5cbde7b86558ced85cd3c1a6762df785848bc80',),
            'qa/certification/cell-current-parity.mjs':('532a45fb34779beec12904a7d2b8ec5ca20985c4',),
            'qa/certification/cell-family-reconciliation.mjs':('94667730b363f3369d3655c31ebbfa5168bb896d',),
            'qa/certification/cell-focus-dossiers.mjs':('03e98fe590f91b44ecd74d44d03d61e9521d9e30',),
            'qa/certification/cell-publication-e1.mjs':('e30cd84efc6da71b35c01368681baa11d3facf98',),
            'qa/certification/cell-study-current-evidence.mjs':('5c930d7a9d0375cb88c8d47a75159e5494626b5c',),
            'qa/certification/cell-study-local-g-review.mjs':('3ce13aebda719ee50f3be68fe8e1c5f8c04b388e',),
            'qa/certification/continuity-cas.mjs':('dc2368b9702d9e386dd4bb5dd3d8875d76990644',),
            'qa/certification/criterion-impact.mjs':('d098bb621a7e7ca62e1b08d9e705a5e47993ce79',),
            'qa/certification/current-continuity-cursor.mjs':('f8be109b307a9281630b5a2ba145c8e1fc965125',),
            'qa/certification/fractions-r208-oracle.mjs':('b5a8f65c4e3ebaa705534ca0b629beaaee411918',),
            'qa/certification/genetics-study-oracle.mjs':('686b07db51134e3dfd481bcfd539760fa48a0cc0',),
            'qa/certification/incremental-index.mjs':('0b6d06c15cc2df1c020044acb96ade23e994782f',),
            'qa/certification/macro-coverage.mjs':('e226048d9a2bd30bf28a349025f3ecd0887108b2',),
            'qa/certification/operations-exam-oracle.mjs':('30ed5930d39164fadfa670fdeab724139f875b44',),
            'qa/certification/percentages-r207-oracle.mjs':('6343a45d0e98dcf14d1693885d8d611d6f0c32f0',),
            'qa/certification/preventive-originality.mjs':('a545424cf813358a5d7578d9c7e3f2af1f58b0eb',),
            'qa/certification/production-batches.mjs':('586f4bf29052e2a2e516b7c1cd5fa1c27f5a5549',),
            'scripts/adm-cell-ce03-study-g.mjs':('9b20d237e1dc0366bfcdb3a14622eac93adcdee0',),
            'scripts/adm-cell-current-route.mjs':('f9e810c5b00841f4ff6289eaa290c1122d96e5f6',),
            'scripts/phuma-pair-baseline.mjs':('2c2284075d50fbb1206150e926264b5755490cde',),
            'scripts/qa-module.mjs':('0f0a1c255b0230b823329784e1bf024e2a84211f',),
            'scripts/run-adm-browser-cohorts.mjs':('ae615ca59ac4482269c0a786802d68a26490f541',),
            'scripts/wait-exact-ci.mjs':('9742d4cef7c0c7babb1fc69b4dfa2d066de5d804',),
            'tests/adm-adjudication.test.js':('089a6967cbcb7d109f2b2ded057959a04aba022e',),
            'tests/adm-arithmetic-rank-pc-pf.test.js':('bfb5e41931ed2827d1ad0ecad93fa8eb450d6156',),
            'tests/adm-browser-cohort-receipts.test.js':('8c72cd92526706bfeeb74d9c3c7629a9e0d63e88',),
            'tests/adm-cell-c09-adjudication.test.js':('ba081d28e5f71e1b32e81b953aa0559605d657c9',),
            'tests/adm-cell-reconciled-dossiers.test.js':('0d30272c591d755ba0b275969a31bfc31dc07cfb',),
            'tests/adm-cell-uni-procedure-links.test.js':('99b307dc3d66bea9e12e49f74b8e101ae2b169df',),
            'tests/adm-genetics-study.test.js':('19ff170f330cb86e2d56e8ac7ace7f0a3971604e',),
            'tests/adm-operational-dispatch.test.js':('de55c2c81fd8416e1998672b4f5bc6d05a0c6e6b',),
            'tests/check-syntax.test.js':('05cbb2477d647eb8fb45cc6fdf9d8b1b40a37e43',),
            'tests/phuma-pair-certification.test.js':('4ee0c5433905713be928a959db432ee0c6c44d62',),
            'tests/qa-module.test.js':('8380d387e68836a37b53cb705794395e21ba95a5',),
            'tests/stem-adm-mechanisms.test.js':('3952f7610054427bbf70200e74c067e5127af513',),
            'tests/stem-scoring-oracle.test.js':('05da7df8706216f6aa591f706dc8e75b2bffda8b',),
            'tests/wait-exact-ci.test.js':('f09bf214e1fb4769e7b709d80c747492297d17c8',),
        }},
}


def adm_successor_pin(member,heads,trees,get):
    """Pin-shaped description of a successor head; None when not a candidate."""
    from runner_evidence import WORKFLOWS
    base=ADM_CURRENT_REVIEW.get(member)
    sha=heads.get(member);tree=trees.get(member) or {}
    if not base or not sha or sha==base["head"]:
        return None
    successor=ADM_PARTIAL_SUCCESSOR.get(member) or {}
    if adm01_matrix(member, tree.get(ADM_MATRIX)):
        blob = tree[ADM_MATRIX]
        partial = () if adm05_revision(member, blob) else (5,) if adm03_revision(member, blob) else (3, 5)
        base = base | {"matrix_blob": blob, "partial": partial}
    elif tree.get(ADM_MATRIX)==successor.get("matrix_blob"):
        base=base|successor
    elif tree.get(ADM_MATRIX)!=base["matrix_blob"]:
        return None
    repo=REPOS[member]
    lineage=get(repo,f"compare/{base['head']}...{sha}")
    need(lineage.get("status")=="ahead" and lineage.get("behind_by")==0
         and (lineage.get("merge_base_commit") or {}).get("sha")==base["head"],"successor lineage mismatch")
    def latest(workflow,event):
        page=get(repo,f"actions/workflows/{workflow}/runs?head_sha={sha}&event={event}&branch=main&per_page=50")
        rows=[r for r in page["workflow_runs"] if r.get("head_sha")==sha and r.get("status")=="completed"
              and r.get("conclusion")=="success" and r.get("run_attempt")==1]
        need(rows,"successor native run unavailable")
        return max(rows,key=lambda r:r["id"])["id"]
    run=latest(WORKFLOWS[repo],"push")
    jobs=[j for j in get(repo,f"actions/runs/{run}/attempts/1/jobs?per_page=100")["jobs"] if j.get("name")==base["job"]]
    need(len(jobs)==1,"successor producer job unavailable")
    archives=get(repo,f"actions/runs/{run}/artifacts?name={base['artifact']}&per_page=100")["artifacts"]
    need(len(archives)==1,"successor producer archive unavailable")
    table=ADM_INSTRUMENTS[member]
    changed={n:adm_instrument_delta(member,n,tree) for n in table["cells"]}
    return base|{"head":sha,"base_head":base["head"],"ci_run":run,"job_id":jobs[0]["id"],
                 "artifact_id":archives[0]["id"],"digest":archives[0]["digest"],
                 "pages_run":latest(base["pages_workflow"],"workflow_run"),
                 "changed":{n:p for n,p in changed.items() if p}}


def adm_capture(member,heads,trees,get,fetch,pin=None):
    from runner_evidence import checked_archive,WORKFLOWS,SIM_STEPS
    repo=REPOS[member]
    play=member=="PLAY"
    if pin:
        sha=pin["head"]
        text,actual=read_text(get,repo,sha,ADM_MATRIX)
        matrix=json.loads(text)
        adm_identity(member,matrix,actual,pin)
        adm_matrix_only(get(repo,f"compare/{pin['source_head']}...{pin.get('base_head',sha)}"),pin)
        current04 = adm04_revision(member, pin.get("matrix_blob"))
        original = {}
        def retain_sim(repo_name, path):
            body = fetch(repo_name, path)
            if path.endswith("/zip"):
                original["zip"] = body
            return body
        reader = retain_sim if current04 and not play else fetch
        data,log,proof=checked_archive(get,reader,repo,pin["ci_run"],sha,WORKFLOWS[repo],
                                       pin["job"],pin["steps"],pin["artifact"],[pin["member_file"]])
        need(adm_proof_matches(pin,proof),"unreviewed ADM artifact")
        q=data[pin["member_file"]]
        need((q["continuity"] if play else q)["checkout"]==sha and head(get,repo,"main")==sha,
             "changed ADM checkout")
        adm_pages_proof(repo,get(repo,f"actions/runs/{pin['pages_run']}"),pin)
        if current04:
            # Keep a failed 04 check isolated from the other native cells.
            q = q.copy()
            q.pop("_verified_m0", None)
            try:
                q["_verified_m0"] = adm04_capture(member, get, fetch, pin, log, proof,
                                                  q.get("stem04"), original)
            except Exception as exc:
                q["_verified_m0"] = {"review": str(exc)[:90] if isinstance(exc, ValueError)
                                     else type(exc).__name__}
        if adm09_revision(member, pin.get("matrix_blob")):
            q["_stem09_producer_log"] = log
        passed=adm_controls(log)
        if play and "M0 PASS; informe: m0-evidence.json" in log:
            passed.add("M0 PASS; informe: m0-evidence.json")
        return matrix,q,proof,passed
    sha,blob,run,job,artifact,checksum=ADM_REVIEW[member]
    need(heads.get(member)==sha and trees[member].get(ADM_MATRIX)==blob,"unreviewed revision or matrix")
    text,actual=read_text(get,repo,sha,ADM_MATRIX)
    matrix=json.loads(text)
    adm_identity(member,matrix,actual)
    steps=("v7.8.1 - verificar integridad de PDF originales y guard G-ACTION",
           "STEM-05 - conservar cola incremental por ID y hash") if play else (
           *SIM_STEPS,"Measure PHUMA pair baseline without granting semantic PASS")
    name="phuma-rdg-incremental-work-queue" if play else "m0-verification"
    filename="qa-rdg-work-queue.json" if play else "phuma-certification-continuity.json"
    data,log,proof=checked_archive(get,fetch,repo,run,sha,WORKFLOWS[repo],
                                   "verificar" if play else "validate",steps,name,[filename])
    need(proof==dict(checkout=sha,run_id=run,job_id=job,artifact_id=artifact,digest="sha256:"+checksum),
         "unreviewed ADM artifact")
    q=data[filename]
    need((q["continuity"] if play else q)["checkout"]==sha and head(get,repo,"main")==sha,
         "changed ADM checkout")
    return matrix,q,proof,adm_controls(log)


def adm01_consumer(member, q, checkout):
    """Validate the native 7.11 queue, not just the presence of its CI step."""
    from closure_vigence import digest
    play = member == "PLAY"
    need((q["continuity"] if play else q)["checkout"] == checkout, "foreign ADM checkout")
    fronts = q["fronts"] if play else [q]
    need(fronts and (not play or len(fronts) == len({digest(f["scope"]) for f in fronts}) == 7),
         "incomplete Play fronts")
    counts = []
    for front in fronts:
        plan = front["production_batches"]
        ids = [row["id"] for row in front["entries"]]
        need(len(ids) == len(set(ids)) == front["counts"]["selected"] > 0
             and all(isinstance(x, str) and x for x in ids), "invalid ADM inventory")
        need(plan["authority"] == "WORK_BATCHES_ONLY_NO_PASS_NO_REUSE"
             and plan["batch_limit"] == 450 and plan["new_pass"] == 0
             and all(0 < len(b["items"]) <= 450 for b in plan["batches"]), "ADM batch authority")
        work = [item["id"] for b in plan["batches"] for item in b["items"]]
        need(len(work) == len(set(work)) == plan["unique_ids"] and set(work) <= set(ids),
             "duplicate or foreign work")
        if play:
            adj, queue = front["adjudication"], front["work_queue"]
            need(adj["repository"] == REPOS[member] and adj["criteria_revision"] == "7.11"
                 and adj["authority"] == "DOSSIER_ASSEMBLY_ONLY_NO_PASS_NO_REUSE"
                 and adj["new_pass"] == queue["new_pass"] == 0
                 and adj["publication_authorized"] is False and queue["publication_authorized"] is False
                 and [row["id"] for row in queue["entries"]] == ids, "Play routing drift")
        else:
            cursor = q["next"]
            need(cursor["authority"] == "CURRENT_NATIVE_CURSOR_ONLY_NO_PASS_NO_REUSE"
                 and q["semanticPromotionAuthorized"] is False
                 and len(work) == cursor["remaining_native_ids"] == len(ids)
                 and 0 < len(cursor["ids"]) == len(set(cursor["ids"])) <= 80
                 and set(cursor["ids"]) <= set(work), "SIM cursor drift")
        counts.append({"inventory": len(ids), "work": len(work), "ids_sha256": digest(ids)})
    return counts


def adm_check(member,n,matrix,q,check=None,*,allow_isolated_errors=False):
    from closure_vigence import digest
    play=member=="PLAY"
    checkout=check["head"] if check else ADM_REVIEW[member][0]
    if n == 5 and check and adm05_revision(member, check.get("matrix_blob")):
        adm01_consumer(member, q, checkout)
        if play:
            adm_check(member, 2, matrix, q, check)
        return adm05_observation(member, q, checkout, matrix["stem_revalidation_20261227_05"],
                                 successor11=not play and adm11_revision(member, check.get("matrix_blob")),
                                 successor14=not play and adm14_revision(member, check.get("matrix_blob")),
                                 successor15=not play and adm_stem15.revision(member, check.get("matrix_blob")))
    if n in (2,5) and play:
        graph=q["criterion_dependency_evidence"]
        rows=graph["individual_b_recheck"]["records"]
        need(graph["checkout_status"]=="CI_CHECKOUT_MATCH" and graph["checkout"]==checkout
             and len(rows)==len({x["id"] for x in rows})==450 and all(x["status"]=="VERIFIED"
             and HEX.fullmatch(x["content_sha256"]) and HEX.fullmatch(x["observation_sha256"]) for x in rows),
             "incomplete independent Operations observations")
        if n == 2 and check and adm02_revision(member, check.get("matrix_blob")):
            adm02_play_inventory(q, rows)
        return {"criterion":"B","observations":len(rows),"records_sha256":digest(rows)}
    if n==5:
        rows=q["criterion_evidence_index"]
        need(len(rows)==len({r["id"] for r in rows})>0,"invalid criterion IDs")
        for row in rows:
            need(set(row["criterion_evidence"])==set("ABCDEFGH") and HEX.fullmatch(row["content_hash"]),"criterion set")
            for item in row["criterion_evidence"].values():
                inputs={k:item[k] for k in ("content_sha256","source_sha256","dependencies")}
                need(all(HEX.fullmatch(v) for v in inputs.values()) and inputs["content_sha256"]==row["check_hash"]
                     and digest(inputs)==item["hash"],"criterion preimage")
        return {"indexed":len(rows),"records_sha256":digest(rows)}
    if n == 3 and check and adm03_revision(member, check.get("matrix_blob")):
        adm01_consumer(member, q, checkout)
        obs = adm03_observation(member, q, checkout)
        if not play:
            summary = q["stimulus_index_summary"]
            need(summary["authority"] == "IDENTITY_INDEX_ONLY_NO_PASS" and summary["new_pass"] == 0
                 and summary["records"] == len(q["criterion_evidence_index"]) == obs["records"],
                 "STEM-03 identity scope")
        return obs
    if n==3 and not play:
        s=q["stimulus_index_summary"]
        need(s["authority"]=="IDENTITY_INDEX_ONLY_NO_PASS" and s["new_pass"]==0 and
             s["records"]==len(q["criterion_evidence_index"])>0,"identity scope")
        return s
    if n==6:
        if check and adm06_revision(member, check.get("matrix_blob")):
            counts = adm01_consumer(member, q, checkout)
            result = adm06_review(member, q, checkout, matrix["stem_revalidation_20261227_06"])
            # Retain the original mandatory checks, including exact history,
            # attempt, moments, owners and version. No partial queue on this path.
            legacy = adm06_attempt(play, matrix, q, False)
            return legacy | result | {"fronts": counts}
        return adm06_attempt(play, matrix, q, allow_isolated_errors)
    if n==7:
        obs=matrix["cells"][6]["receipts"]["review_v3"]["observation"]
        if check and adm07_revision(member, check.get("matrix_blob")):
            return adm07_result(member, q, checkout, matrix["stem_revalidation_20261227_07"], obs)
        need((play or q["play_cell_provider"]==obs) and obs["status"]=="OBSERVED" and
             obs["scope"]=="CELL_STUDY_GUIDED_LINKS_ONLY" and obs["matched"]==sum(x["matched"] for x in obs["byObjective"])==150
             and obs["checks"]["classification_feedback"]==150 and obs["new_pass"]==0 and
             obs["c09_authorized"] is False and obs["publication_authorized"] is False,"guided link drift")
        return obs
    if n==8:
        if check and adm08_revision(member, check.get("matrix_blob")):
            return adm_stem08.review(member, q, checkout, matrix["stem_revalidation_20261227_08"])
        p=q["productivity"]["cell_games" if play else "cell_sim"]
        need(p["windows_observed"]>=2 and p["integrated"]==p["published"]==p["denominator"]==(450 if play else 18)
             and p["eligible_to_published"]==1 and p["live_verified_now"] is False and p["new_pass"]==0,
             "historical productivity scope")
        return {k:p[k] for k in ("scope","windows_observed","net_semantic_pass","integrated","published",
                                 "eligible_to_published","active_hours","wall_hours","live_verified_now")}
    if n == 4 and check and adm04_revision(member, check.get("matrix_blob")):
        native = q.get("_verified_m0", {})
        need(native.get("decision") == "OBSERVED_NATIVE_M0"
             and native["receipt"]["checkout"] == checkout
             and native["receipt"]["run_id"] == check["ci_run"]
             and native["receipt"]["job_id"] == check["job_id"],
             "M0 review: " + native.get("review", "missing proof"))
        return native
    if n in (1,4) or n>=9:
        row=matrix["cells"][n-1]
        result={"instrument":row["instrument"],"consumer":row["consumer"],"new_pass":0}
        if check:
            result["ci_run"]=check["ci_run"]
            if n == 1 and adm01_revision(member, check.get("matrix_blob")):
                result["queue_observation"] = adm01_consumer(member, q, checkout)
            if n==9:
                result.update(pages_run=check["pages_run"],pages_workflow=check["pages_workflow"],
                              pages_checkout=check["head"])
        return result
    # SIM scoring and Play identity are runtime assertions in the native test suite.
    need((member,n) in (("SIM",2),("PLAY",3)),"unknown review")
    return {"scope":"eight scoring models" if n==2 else "material identity vs consolidation"}


# Reviewed native outputs, independent of the older matrix/closure pins.
# Values describe the exact archives only. Never use them as a new gate.
ADM_DEC23 = {
    "PLAY": {
        "checkout": "c174f978e12b5db6a96597c8c9fb95c5cf0951f7",
        "inputs": "f9f707e3326483c6347abd45c1194128ab1fa79086476fc09f51148deff5e413",
        "m0": (51444371861, 158969963364, 17708538893, "m0-auditoria",
               "e0d9c26f98df76769c98972eb8d7629d93e19ba0ec6daddbaa8f421f9d4f2c7e"),
        "index": (51444371861, 158969963364, 17710830397, "phuma-rdg-incremental-work-queue",
                  "b2738883db1f0a0af306e92897ced563acf380461857f7bf502eb51f62fde802"),
        "observations": {
            1: {"revision": "7.11", "fronts": 7, "historical_adapter": "7.10"},
            4: {"obligations": 31, "executed": 29, "shared": 2},
            5: {"ids": 2329, "bound": 10800, "missing": 6858, "historical_only": 902,
                "incomplete_policy": 72, "native_ledger": 2303, "complete_criteria": 26,
                "revalidation_candidates": 18632, "compatible_candidates": 0},
        },
    },
    "SIM": {
        "checkout": "1072b4748aab71a0a8e7dfd884155e3b2c5e4dfe",
        "inputs": "ce8c2cb8885d061f42c71f7248bccc7c1ee3cdaca9420267bd9188ee34712935",
        "m0": (51437380009, 158945610229, 17705278732, "m0-verification",
               "0ced276ebcd861fd993cb4c9feb60d0f9055b881c46ae9426771565d7e1067cc"),
        "index": (51437380028, 158945610669, 17705578438, "stem05-criterion-impact",
                  "01cdd185025d8ffebba6df9a9ade1b12eb4eb40507bc3a86a764f949ece7c8bb"),
        "observations": {
            1: {"revision": "7.11", "inventory": 1042, "baseline": 989},
            4: {"obligations": 7, "ordinary_index": "RECOVER_BASELINE"},
            5: {"ids": 1042, "bound": 0, "missing": 8336, "dependencies": 29,
                "complete_policy": False, "reviewed_index": "COMPARED",
                "new_ids": 53, "revalidate": 866, "resolve_blockers": 176},
        },
    },
}
ADM_IDENTITY_PR = (51444068094, 158968610860, 17709891019, "stem03-bilateral-identity",
                   "79b1c20dca4d620c0110ef188c378129f652284435e34b3d4ca29c59caa611d0")
ADM_IDENTITY_HEAD = "72c439284606e72bb7df38dfc836b221bfe5c059"


def adm_reviewed_archive(get, fetch, repo, checkout, pin):
    """Identify previously inspected bytes without expanding the large RDG queue."""
    run, job, artifact, name, sha256 = pin
    a = get(repo, f"actions/artifacts/{artifact}")
    origin = a["workflow_run"]
    need(a["id"] == artifact and a["name"] == name and a["expired"] is False
         and origin["id"] == run and origin["head_sha"] == checkout
         and a["digest"] == "sha256:" + sha256, "ADM artifact identity changed")
    j = get(repo, f"actions/jobs/{job}")
    need(j["id"] == job and j["run_id"] == run and j["head_sha"] == checkout
         and j["status"] == "completed" and j["conclusion"] == "success",
         "ADM producer job mismatch")
    raw = fetch(repo, f"actions/artifacts/{artifact}/zip")
    need(hashlib.sha256(raw).hexdigest() == sha256, "ADM archive digest mismatch")
    return {"repository": repo, "checkout": checkout, "run": run, "job": job,
            "artifact": artifact, "digest": a["digest"]}


def adm_input_identity(tree):
    from closure_vigence import digest
    for member,successor in ADM_PARTIAL_SUCCESSOR.items():
        if tree.get(ADM_MATRIX)==successor["matrix_blob"]:
            tree=tree|{ADM_MATRIX:ADM_CURRENT_REVIEW[member]["matrix_blob"]}
    reports = {"qa/stem/Auditoria-STEM-UNI-ADM-SCI.html",
               *(f"qa/stem/STEM-{n:02}.md" for n in (1, 3, 4, 5))}
    return digest({p: blob for p, blob in tree.items() if p not in reports})


def annotate_adm_receipts(cells, heads, trees, get, fetch):
    """Attach scoped observations only. Failure is local to dependent cells."""
    available = {}
    for member, cut in ADM_DEC23.items():
        for role in ("m0", "index"):
            try:
                available[member, role] = adm_reviewed_archive(
                    get, fetch, REPOS[member], cut["checkout"], cut[role])
            except Exception as exc:
                available[member, role] = {"review": type(exc).__name__}
    try:
        available["SIM", "candidate"] = adm_reviewed_archive(
            get, fetch, REPOS["SIM"], ADM_IDENTITY_HEAD, ADM_IDENTITY_PR)
    except Exception as exc:
        available["SIM", "candidate"] = {"review": type(exc).__name__}

    for member, cut in ADM_DEC23.items():
        inputs = adm_input_identity(trees.get(member, {}))
        for cell in cells:
            if cell["repository"] != REPOS[member] or cell["stem"] not in (
                    "STEM-01", "STEM-03", "STEM-04", "STEM-05"):
                continue
            n = int(cell["stem"][-2:])
            refs = ([available["SIM", "candidate"]] if n == 3 else
                    [available[member, "m0"]] if n == 4 else
                    [available[member, "index"]] if n == 5 else
                    [available[member, "m0"], available[member, "index"]])
            entry = {"receipts": refs, "authority": "OBSERVATION_ONLY_NO_PASS_NO_REUSE",
                     "product_pass": False, "reuse_authorized": False,
                     "publication_authorized": False, "closure_authorized": False}
            cell["adm_receipt_review"] = entry
            if any("review" in ref for ref in refs):
                entry["status"] = "REVIEW"
            elif n == 3:
                entry.update(status="PR_EVIDENCE_ONLY", pr=387,
                             play_checkout="d7752290712349c88c48d266cc5e3bc9d251f003",
                             sim_merge_checkout="ca11028a4abaec22bf6e71e91d3b7e98bdda79cb",
                             exact_expression=1, structural_expressions=77, pending_pairs=172)
            else:
                same = (heads.get(member) == cut["checkout"] == cell.get("head")
                        and trees.get(member, {}).get(PROMPT) == PROFILE_ENTRIES[member])
                equivalent = (heads.get(member) and heads[member] == cell.get("head")
                              and inputs == cut["inputs"])
                entry.update(status="EXACT_CHECKOUT" if same else
                             "SAME_INPUT_BLOBS" if equivalent else "HISTORICAL_ONLY",
                             observed=deepcopy(cut["observations"][n]))


def reconcile_adm(cells,heads,trees,get,fetch,current_pages=None):
    from closure_vigence import digest
    reviews={}
    by={(c["repository"],c["stem"]):c for c in cells}
    for member in ADM_REVIEW:
        repo=REPOS[member]
        pin=adm_current_pin(member,heads,trees)
        try:
            pin=pin or adm_successor_pin(member,heads,trees,get)
            matrix,q,proof,passed=adm_capture(member,heads,trees,get,fetch,pin)
        except Exception as exc:
            reviews[member]={"status":"REVIEW","reason":str(exc)[:160] if isinstance(exc,ValueError) else type(exc).__name__}
            continue
        reviews[member]={"status":"CAPTURED","receipt":proof,"pending":[]}
        tests=ADM_CURRENT_TESTS[member] if pin else ADM_TESTS[member]
        if pin and adm02_revision(member, pin.get("matrix_blob")):
            tests = tests | {2: (*tests[2], ADM02_CONTROLS[member])}
        if pin and adm03_revision(member, pin.get("matrix_blob")):
            tests = tests | {3: (*tests[3], ADM03_CONTROL)}
        if pin and adm04_revision(member, pin.get("matrix_blob")):
            tests = tests | {4: (*tests[4], ADM04_CONTROL)}
        if pin and adm05_revision(member, pin.get("matrix_blob")):
            tests = tests | {5: (*tests[5], ADM05_CONTROL)}
        if pin and adm06_revision(member, pin.get("matrix_blob")):
            tests = tests | {6: (*tests[6], *ADM06_CONTROLS[member])}
        if pin and adm11_revision(member, pin.get("matrix_blob")):
            tests = tests | {11: (*tests[11], ADM11_CONTROLS[member])}
        if member == "SIM" and pin and adm14_revision(member, pin.get("matrix_blob")):
            tests = tests | {14: (*tests[14], "STEM-14 PAA: current Play --uni profiles are consumed without granting PASS")}
        # Report successful native controls separately from reviewed source identity.
        # A control may have run even when a new input prevents carrying over closure.
        reviews[member]["control_observations"] = {}
        for n,titles in sorted(tests.items()):
            row=matrix["cells"][n-1]
            reviews[member]["control_observations"][row["mechanism"]] = {
                "observed": sorted(set(titles) & passed),
                "missing": sorted(set(titles) - passed),
                "authority": "OBSERVATION_ONLY_NO_PASS_NO_REUSE"}
            c=by[repo,row["mechanism"]]
            if pin and n in pin.get("partial",()):
                reviews[member].setdefault("partial",[]).append(c["stem"])
                continue
            try:
                need(c["state"] in ("PARCIAL","EN_VALIDACION") and c["head"]==proof["checkout"]
                     and not c["missing_paths"] and c["observed_blobs"] and row["estado_legacy"]=="IMPLEMENTADO"
                     and row["estado_vigencia"]=="VIGENTE" and all(row[k] for k in
                     ("instrument","consumer","evidence","receipts","gap","next_action")),"local scope unavailable")
                changed=(pin or {}).get("changed",{}).get(n)
                need(not changed,"REVALIDACION_PENDIENTE instrument changed: "+", ".join(changed or []))
                need(set(titles)<=passed,"positive/negative control unavailable")
                if n == 15 and pin and adm_stem15.revision(member, pin.get("matrix_blob")):
                    need(all(by[repo, f"STEM-{k:02}"].get("adm_review", {}).get("receipt") == proof
                             for k in (3, 5, 6, 8)), "missing SAC prerequisites")
                    result = adm_stem15.review(member, q, pin["head"], matrix["stem15_performance"])
                elif n == 14 and pin and adm14_revision(member, pin.get("matrix_blob")):
                    need(all(by[repo, f"STEM-{k:02}"].get("adm_review", {}).get("receipt") == proof
                             for k in (1, 2, 5, 6, 7)), "missing profile prerequisites")
                    result = adm14_observe(member, q, matrix["stem14_profiles"], pin["matrix_blob"])
                elif n == 13 and pin and adm13_revision(member, pin.get("matrix_blob")):
                    need(all(by[repo, f"STEM-{k:02}"].get("adm_review", {}).get("receipt") == proof
                             for k in (1, 4, 5, 6)), "missing current lineage prerequisites")
                    try:
                        result = adm13_observe(member, pin, matrix["stem13_lineage"], get, fetch)
                    except Exception as exc:
                        raise ValueError("STEM-13: " + (str(exc)[:75] if isinstance(exc, ValueError)
                                                       else provider_error_reason(exc))) from exc
                elif n == 12 and pin and adm12_revision(member, pin.get("matrix_blob")):
                    try:
                        result = adm12_observe(member, pin, q["_verified_m0"], matrix["stem12_browser"], get, fetch)
                    except Exception as exc:
                        raise ValueError("STEM-12: " + (str(exc)[:75] if isinstance(exc, ValueError) else provider_error_reason(exc))) from exc
                elif n == 11 and pin and adm11_revision(member, pin.get("matrix_blob")):
                    result = adm11_observe(member, pin, q, matrix["stem_revalidation_20261227_11"])
                elif n == 10 and pin and adm10_revision(member, pin.get("matrix_blob")):
                    try:
                        result = adm10_observe(member, pin, q["_verified_m0"],
                            matrix["stem_revalidation_20261227_10"], passed, get, fetch)
                    except Exception as exc:
                        raise ValueError("STEM-10: " + provider_error_reason(exc)) from exc
                elif n == 9 and pin and adm09_revision(member, pin.get("matrix_blob")):
                    try:
                        strict = adm09_strict(member, pin["matrix_blob"])
                        ref = matrix["stem_revalidation_20261228_09" if strict else "stem_revalidation_20261227_09"]
                        if strict:
                            need(all(by[repo, f"STEM-{k:02}"].get("adm_review", {}).get("receipt") == proof
                                     for k in (1, 3, 4, 5)), "missing STEM-09 prerequisites")
                        result = adm_stem09.observe(
                            member, repo, pin, q["_verified_m0"], ref,
                            q["_stem09_producer_log"], get, fetch, (current_pages or {}).get(member, {}))
                    except Exception as exc:
                        raise ValueError("STEM-09: " + provider_error_reason(exc)) from exc
                    reviews[member]["stage_observation"] = result
                    if strict:
                        result["release"] = adm09_release(get, member, pin, result, (current_pages or {})[member])
                    else:
                        need(result["live_verified"], "STEM-09: deploy skipped, public marker pending")
                else:
                    result=adm_check(member,n,matrix,q,pin,allow_isolated_errors=bool(pin))
                entry={"receipt":proof,"matrix_blob":pin["matrix_blob"] if pin else ADM_REVIEW[member][1],
                    "decision_sha256":digest(row),"instrument":row["instrument"],"consumer":row["consumer"],
                    "controls":list(titles),"result":result,"residual":row["gap"],"next_action":row["next_action"],
                    "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}
                if pin:
                    entry["source_receipt"]={"checkout":pin["source_head"],"ci_run":pin["source_ci_run"],
                        "pages_run":pin["source_pages_run"],"closure_commit":pin["closure_commit"]}
                if pin and pin.get("base_head"):
                    entry["successor_of"]=pin["base_head"]
                if pin and n==9:
                    release = result.get("release", {})
                    entry["pages_receipt"]={"run_id":release.get("pages_run", pin["pages_run"]),
                        "workflow_id":pin["pages_workflow"], "checkout":release.get("checkout", pin["head"]),
                        "conclusion":"success"}
                c["adm_review"]=entry
            except (KeyError,TypeError,ValueError,AttributeError,IndexError) as exc:
                reviews[member]["pending"].append([c["stem"],str(exc)[:100]])
        if reviews[member]["pending"]:reviews[member]["status"]="REVIEW"
    for member, cut in ADM_DEC26.items():
        if adm01_matrix(member, (trees.get(member) or {}).get(ADM_MATRIX)):
            try:
                reviews[member]["native_matrix"] = adm_matrix_observation(member, heads, trees, get, fetch)
            except Exception as exc:
                reviews[member]["native_matrix"] = {"review": type(exc).__name__}
    pair=[by[REPOS[m],"STEM-07"] for m in ADM_REVIEW]
    if not all("adm_review" in c for c in pair) or pair[0]["adm_review"]["result"]!=pair[1]["adm_review"]["result"]:
        for c in pair:c.pop("adm_review",None)
        reviews["bilateral"]="REVIEW"
    else:
        for c,other in zip(pair,reversed(pair)):
            c["adm_review"]["peer_receipt"]=other["adm_review"]["receipt"]
        reviews["bilateral"]="CELL_STUDY_GUIDED_LINKS_ONLY"
    profiles = [by[REPOS[m], "STEM-14"] for m in ADM_REVIEW]
    if any(adm14_revision(m, (trees.get(m) or {}).get(ADM_MATRIX)) for m in ADM_REVIEW):
        if reviews["bilateral"] != "REVIEW" and all(
                c.get("adm_review", {}).get("result", {}).get("route_digest") == ADM14_ROUTE_DIGEST
                for c in profiles):
            for cell, peer in zip(profiles, reversed(profiles)):
                cell["adm_review"]["peer_receipt"] = peer["adm_review"]["receipt"]
        else:
            for member, cell in zip(ADM_REVIEW, profiles):
                if cell.pop("adm_review", None):
                    reviews[member]["status"] = "REVIEW"
                    reviews[member]["pending"].append(["STEM-14", "missing bilateral profile evidence"])
    return reviews


def summarize_cells(cells):
    expected={(repo,f"STEM-{i:02d}") for repo in REPOS.values() for i in range(1,9)}
    keys={(x["repository"],x["stem"]) for x in cells}
    need(len(cells)==len(keys)==40 and keys==expected,"incomplete or duplicate 40-cell inventory")
    need(all(x["state"] in STATES for x in cells),"invalid transversal state")
    counts=Counter(x["state"] for x in cells)
    return {k:counts[k] for k in STATES}

SAC_CAUSAL_FOLLOWUP=frozenset({
    "INTERVENE","RECOVER_EXISTING","VERIFY_CANDIDATE","VERIFY_CONSUMPTION",
    "APPLY_FEEDBACK","REVERT_AND_DIAGNOSE","CHANGE_METHOD","VERIFY_OUTCOME",
    "REVIEW_AUTHORITY","ESCALATE_RESERVED_DECISION","INVESTIGATE_ALTERNATIVES",
    "ESCALATE_EXHAUSTED",
})

# Reviewed campaign identity from the owner's concentrated ADM correction
# request. The native PR is the continuity record, not a second ledger.
# A merged PR does not close STEM-05; only the existing cell closure can.
PLAY_EVIDENCE_CAMPAIGN={"pr":369,"branch":"stem/play-05-evidence-closure-batch-20261209",
                        "initial_head":"98e46f108927c9d0a61bf095829f858a34b25efd",
                        "repository":REPOS["PLAY"],"stem":"STEM-05"}

def campaign_commits_behind(get, repository, base, candidate):
    comparison = get(repository, f"compare/{base}...{candidate}")
    merge_base = comparison["merge_base_commit"]["sha"]
    behind = comparison["behind_by"]
    need(comparison["base_commit"]["sha"] == base and SHA.fullmatch(merge_base)
         and type(behind) is int and behind >= 0 and (behind == 0) == (merge_base == base),
         "campaign commit comparison inconsistent")
    return behind

def recover_play_evidence_campaign(get,head):
    pin=PLAY_EVIDENCE_CAMPAIGN
    result={**pin,"head":head,"authority":"ADVISORY_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
            "status":"RECOVER_REFERENCE","dispatch_authorized":False}
    try:
        need(isinstance(head,str) and SHA.fullmatch(head),"unknown campaign producer HEAD")
        pr=get(pin["repository"],"pulls/"+str(pin["pr"]))
        live=pr["head"]["sha"]
        need(pr["number"]==pin["pr"] and pr["head"]["ref"]==pin["branch"] and SHA.fullmatch(live)
             and pr["head"]["repo"]["full_name"]==pin["repository"]
             and pr["base"]["repo"]["full_name"]==pin["repository"] and pr["base"]["ref"]=="main",
             "campaign identity mismatch")
        if live!=pin["initial_head"]:
            need(campaign_commits_behind(get, pin["repository"], pin["initial_head"], live) == 0,
                 "campaign successor lineage not verified")
        if pr["state"]=="open":
            need(pr.get("merged") is False,"inconsistent open campaign")
            # The PR's base metadata does not establish candidate ancestry.
            behind = campaign_commits_behind(get, pin["repository"], head, live)
            status="RECOVER_EXISTING" if behind==0 else "RECONCILE_HEAD"
        else:
            need(pr["state"]=="closed" and pr.get("merged") is True,"campaign closed without integration; review residual")
            merged=pr["merge_commit_sha"]
            need(isinstance(merged,str) and SHA.fullmatch(merged),"invalid campaign integration")
            if merged!=head:
                need(campaign_commits_behind(get, pin["repository"], merged, head) == 0,
                     "campaign integration not present in current main")
            status="CONTINUE_RESIDUAL"
            # The reviewed residual candidate is part of the same campaign.
            # Keep the original campaign identity and never infer dispatch.
            residual_pr=376
            residual_branch="stem/play05-dependency-snapshot-20261210"
            try:
                residual=get(pin["repository"],"pulls/"+str(residual_pr))
                successor=residual["head"]["sha"]
                need(residual["number"]==residual_pr and residual["head"]["ref"]==residual_branch
                     and SHA.fullmatch(successor)
                     and residual["head"]["repo"]["full_name"]==pin["repository"]
                     and residual["base"]["repo"]["full_name"]==pin["repository"]
                     and residual["base"]["ref"]=="main","residual identity mismatch")
                need(campaign_commits_behind(get,pin["repository"],merged,successor)==0,
                     "residual lineage not verified")
                if residual["state"]=="closed" and residual.get("merged") is True:
                    residual_merge=residual.get("merge_commit_sha")
                    need(isinstance(residual_merge,str) and SHA.fullmatch(residual_merge),"invalid residual integration")
                    if residual_merge!=head:
                        need(campaign_commits_behind(get,pin["repository"],residual_merge,head)==0,
                             "residual integration not present in current main")
                    return {**result,"status":status,"candidate_head":live,
                            "residual":{"pr":residual_pr,"branch":residual_branch,"head":successor,
                                        "status":"INTEGRATED","merge_commit":residual_merge}}
                need(residual["state"]=="open" and residual.get("merged") is False,
                     "residual lifecycle requires review")
                behind=campaign_commits_behind(get,pin["repository"],head,successor)
                return {**result,"status":status,"candidate_head":live,
                        "residual":{"pr":residual_pr,"branch":residual_branch,"head":successor,
                                    "status":"RECOVER_EXISTING" if behind==0 else "RECONCILE_HEAD"}}
            except Exception as exc:
                return {**result,"status":status,"candidate_head":live,
                        "residual":{"pr":residual_pr,"branch":residual_branch,
                                    "status":"RECOVER_REFERENCE","reason":provider_error_reason(exc)}}
        return {**result,"status":status,"candidate_head":live}
    except Exception as exc:
        return {**result,"reason":provider_error_reason(exc)}

def prioritize_transversal(cells,dominant=None):
    """Owner decision 2026-12-05: ADM first for transversal intervention.
    Consume the existing matrix, without creating a ledger or dispatching work.
    Native security, regressions and active campaigns retain precedence locally.
    """
    summarize_cells(cells)
    member_by_repo={repo:member for member,repo in REPOS.items()}
    primary=[];independent=[];active=[];unobserved=[]
    urgent_sac=set()
    for cell in cells:
        member=member_by_repo[cell["repository"]]
        state=cell["state"]
        if state in ("IMPLEMENTADO","NO_APLICA") and cell.get("closure_authorized") is True:
            continue
        row={k:cell.get(k) for k in ("repository","stem","scope","state","head","next_action")}
        row["line"]="ADM" if member in ("PLAY","SIM") else "SCI" if member in ("LITE","PLUS") else "UNI_STEM"
        row["dispatch_authorized"]=False
        if not isinstance(row["head"],str) or not SHA.fullmatch(row["head"]):
            row["action"]="RECOVER_HEAD"
            row["next_action"]="Recuperar HEAD y evidencia actual antes de seleccionar intervención"
            unobserved.append(row)
            continue
        if state=="EN_VALIDACION":
            row["action"]="PRESERVE_ACTIVE"
            active.append(row)
            continue
        evidence=cell.get("evidence") or {}
        from adm_evidence import checked_active_producer, checked_unsuccessful_producer
        pending=evidence.get("active_producer")
        if (row["line"]=="ADM" and cell["stem"] in ("STEM-05","STEM-08") and state!="BLOQUEADO"
                and checked_active_producer(row["repository"],row["head"],pending)):
            row["action"]="PRESERVE_ACTIVE"
            row["active_producer"]=pending
            active.append(row)
            continue
        failed=evidence.get("unsuccessful_producer")
        if row["line"]=="ADM" and cell["stem"]=="STEM-05" and state!="BLOQUEADO" and checked_unsuccessful_producer(row["repository"],row["head"],failed):
            row["action"]="DIAGNOSE_PRODUCER"
            row["unsuccessful_producer"]=failed
            row["next_action"]=(f"DIAGNOSE ejecución {failed['run_id']}, intento {failed['attempt']} "
                                f"({failed['conclusion']}); recuperar el diagnóstico antes de repetir; "+row["next_action"])
            primary.append(row)
            continue
        recovery=evidence.get("candidate_recovery") or {}
        sac=evidence.get("sac_selection") or {}
        roles=evidence.get("native_role_selection") or {}
        advice=[]
        for selected in (sac, *(roles.get("roles") or {}).values()):
            if selected.get("status")=="ADVISORY_SELECTED":
                diagnostic=selected.get("diagnostic") or {}
                action=diagnostic.get("action")
                if selected is not sac or selected.get("baseline_only") is True:
                    action=selected.get("action")
                advice.append((action, diagnostic.get("signals") or []))
        investigations=("INVESTIGATE","REOPEN_AND_INVESTIGATE")
        regression=any(action=="REVERT_AND_DIAGNOSE" for action,_ in advice)
        # A different scope's investigation cannot inherit this revocation.
        revocation=any(action in investigations and "REVOCATION" in signals for action,signals in advice)
        adm_sac=row["line"]=="ADM" and cell["stem"]=="STEM-08"
        if state=="BLOQUEADO":
            row["action"]="REVIEW_BLOCKER"
        elif row["line"]=="ADM" and cell["stem"]=="STEM-06" and recovery.get("status") in ("RECOVER_EXISTING","RECOVER_SUCCESSOR"):
            row["action"]="RECOVER_CANDIDATE"
        elif adm_sac and regression:
            row["action"]="REVIEW_SAC_CAUSAL"
            urgent_sac.add(row["repository"])
        elif adm_sac and any(action in investigations for action,_ in advice):
            row["action"]="INVESTIGATE_SIGNAL"
            if revocation:
                urgent_sac.add(row["repository"])
        elif adm_sac and any(action in SAC_CAUSAL_FOLLOWUP for action,_ in advice):
            # A reviewed causal recommendation changes advisory ordering;
            # no operator action, authority or native PASS is inferred.
            row["action"]="REVIEW_SAC_CAUSAL"
        elif adm_sac and (
                sac.get("status")=="MEASURE_OR_REVIEW" or
                any(role.get("action")=="RECOVER_EVIDENCE"
                    for role in (roles.get("roles") or {}).values())):
            # Missing comparable evidence is a concrete recovery task, not
            # a generic native next action or a zero-progress observation.
            row["action"]="RECOVER_PACE_EVIDENCE"
            row["next_action"]="Recuperar ventanas comparables y evidencia nativa faltante; mantener trabajo independiente elegible; "+row["next_action"]
        elif adm_sac and any(action=="MEASURE_AND_CONTINUE" for action,_ in advice):
            # A verified baseline requires new productive observations, not
            # repeated recovery of the same snapshot. Keep measurement visible.
            row["action"]="MEASURE_WITH_WORK"
            row["next_action"]="Medir junto al trabajo correctivo elegible, sin repetir la recuperación del mismo baseline; "+row["next_action"]
        else:
            row["action"]="REVIEW_NATIVE_NEXT_ACTION"
        (primary if row["line"]=="ADM" else independent).append(row)
    # Prefer demonstrated signals and candidate recovery, then the native
    # continuity/evidence bottlenecks; no ranking by synthetic PASS counts.
    actions={"INVESTIGATE_SIGNAL":0,"REVIEW_SAC_CAUSAL":1,"RECOVER_CANDIDATE":2,"DIAGNOSE_PRODUCER":2,
             "RECOVER_PACE_EVIDENCE":3,"REVIEW_NATIVE_NEXT_ACTION":4,"MEASURE_WITH_WORK":5,"REVIEW_BLOCKER":6}
    stem_order={f"STEM-{i:02d}":n for n,i in enumerate((6,5,8,4,3,2,1,7))}
    def is_urgent(row):
        return row["stem"]=="STEM-08" and row["repository"] in urgent_sac

    def order(row):
        # The owner prioritizes PHUMA Play within equally urgent ADM work;
        # a measured SIM signal or recoverable candidate still takes precedence.
        return (not is_urgent(row),actions.get(row["action"],4),stem_order[row["stem"]],
                row["repository"]!=REPOS["PLAY"],row["repository"])
    primary.sort(key=order)
    independent.sort(key=order)
    active.sort(key=lambda row:(row["repository"],row["stem"]))
    unobserved.sort(key=lambda row:(row["line"]!="ADM",
                                    row["repository"]!=REPOS["PLAY"],
                                    row["repository"],row["stem"]))
    # Keep blockers visible for review, but never present a blocked front as
    # the next intervention. Recover missing ADM observations if no observed
    # nonblocked action remains. This is advisory, not native eligibility.
    next_primary=next((row for row in primary if row["action"]!="REVIEW_BLOCKER"),None)
    if next_primary is None:
        next_primary=next((row for row in unobserved if row["line"]=="ADM"),None)
    campaign=None
    if isinstance(dominant,dict) and all(dominant.get(k)==v for k,v in PLAY_EVIDENCE_CAMPAIGN.items()) and dominant.get("authority")=="ADVISORY_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH" and dominant.get("dispatch_authorized") is False and dominant.get("status") in ("RECOVER_REFERENCE","RECOVER_EXISTING","RECONCILE_HEAD","CONTINUE_RESIDUAL"):
        target=next(c for c in cells if c["repository"]==dominant["repository"] and c["stem"]==dominant["stem"])
        if target.get("head")==dominant.get("head") and not (target["state"] in ("IMPLEMENTADO","NO_APLICA") and target.get("closure_authorized") is True):
            campaign={**dominant,"state":"OPEN"}
            row=next((x for x in primary if x["repository"]==target["repository"] and x["stem"]==target["stem"]),None)
            if target["state"]=="BLOQUEADO":
                campaign["state"]="BLOCKER_REVIEW_REQUIRED"
            elif next_primary and is_urgent(next_primary):
                campaign["state"]="TEMPORARY_REGRESSION_PRIORITY"
            elif row:
                labels={"RECOVER_REFERENCE":"Recuperar identidad y continuidad del PR #369",
                        "RECOVER_EXISTING":"Recuperar y verificar candidato vigente PR #369 sin duplicarlo",
                        "RECONCILE_HEAD":"Reconciliar PR #369 con HEAD vigente sin sustituirlo",
                        "CONTINUE_RESIDUAL":"Completar obligaciones residuales STEM-05 tras integración del PR #369"}
                row["action"]="CONTINUE_DOMINANT"
                label=labels[dominant["status"]]
                residual=dominant.get("residual")
                if dominant["status"]=="CONTINUE_RESIDUAL" and isinstance(residual,dict) and residual.get("pr")==376 and residual.get("branch")=="stem/play05-dependency-snapshot-20261210":
                    residual_status=residual.get("status")
                    if residual_status in ("RECOVER_EXISTING","RECONCILE_HEAD") and isinstance(residual.get("head"),str) and SHA.fullmatch(residual["head"]):
                        verb="Recuperar y verificar" if residual_status=="RECOVER_EXISTING" else "Reconciliar con HEAD vigente"
                        label=f"{verb} candidato residual PR #376 ({residual['head']}) sin duplicarlo"
                    elif residual_status=="INTEGRATED" and isinstance(residual.get("merge_commit"),str) and SHA.fullmatch(residual["merge_commit"]):
                        label=f"Completar obligaciones residuales STEM-05 tras integrar #376 ({residual['merge_commit']})"
                    else:
                        label="Recuperar referencia verificable del candidato residual PR #376 sin crear campaña equivalente"
                row["next_action"]=label+"; "+row["next_action"]
                next_primary=row
                primary.remove(row);primary.insert(0,row)
            else:
                campaign["state"]="PRESERVE_OR_RECOVER_CURRENT"
    return {"authority":"ADVISORY_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
            "dominant_campaign":campaign,
            "owner_decision":"ADM_PRIORITY_2026-12-05",
            "primary_line":"ADM","primary":primary,
            "next_primary":next_primary,
            "independent":independent,"preserve_active":active,
            "recover_unobserved":unobserved,
            "independent_work_blocked":False,"dispatch_authorized":False,
            "limits":"Ordering of observed transversal obligations only; native eligibility, safety, regression, active campaigns and authority govern execution. No inferred product acceptance or closure."}


def uni_coordinator_integration(trees,head):
    # A PR checkout can run the candidate auditor. Its results do not establish
    # that the same instrument and tests are integrated in the coordinator.
    paths=("sistema-maestro/stem/implementation_audit.py",
           "sistema-maestro/tests/test_stem_implementation_audit.py")
    root=Path(__file__).resolve().parents[2]
    observed={}
    for path in paths:
        try:
            data=(root/path).read_bytes()
            blob=hashlib.sha1(b"blob "+str(len(data)).encode()+bytes(1)+data).hexdigest()
        except OSError:
            blob=None
        observed[path]={"checkout_blob":blob,"coordinator_blob":trees.get("AP",{}).get(path)}
    integrated=(isinstance(head,str) and bool(SHA.fullmatch(head))
                and all(r["checkout_blob"] and r["checkout_blob"]==r["coordinator_blob"]
                        for r in observed.values()))
    return {"head":head,"integrated":bool(integrated),"files":observed}

def validate_consumer_matrix_identity(cells, heads, branches):
    """Require the Academia_Play row to identify curriculum/mm110, never coordinator main."""
    need(branches.get("AP") == "main", "wrong UNI coordinator branch")
    need(branches.get("UNI") == "curriculum/mm110", "wrong UNI consumer branch")
    rows = [cell for cell in cells if cell.get("repository") == REPOS["AP"]]
    need(len(rows) == 15, "UNI consumer row must contain exactly 15 cells")
    consumer_head = heads.get("UNI")
    need(isinstance(consumer_head, str) and SHA.fullmatch(consumer_head),
         "missing UNI consumer HEAD")
    need(all(cell.get("head") == consumer_head and cell.get("branch") == "curriculum/mm110"
             for cell in rows),
         "UNI matrix row is not bound to the exact curricular checkout")
    return {"repository": REPOS["AP"], "branch": "curriculum/mm110",
            "head": consumer_head, "cells": len(rows)}

def matrix_cell_head(member, heads, branches):
    """Bind the Academia_Play matrix row to its curricular consumer, not main."""
    if member == "AP":
        need(branches.get("AP") == "main", "wrong UNI coordinator branch")
        need(branches.get("UNI") == "curriculum/mm110", "wrong UNI consumer branch")
        return heads.get("UNI")
    return heads.get(member)


def audit(get=get_json,adm=None,sci=None,uni=None,s19=None,uni_receipts=None):
    live_vigence = get is get_json
    get=AuditReads(get)
    adm=adm or {};sci=sci or {};uni=uni or {};s19=s19 or {}
    heads={};branches={};trees={};policies={};errors={};runs={};metadata={};contracts={};run_pages={}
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
            run_pages[member]=page
            runs[member]=[{k:r.get(k) for k in ("id","path","event","status","conclusion","run_attempt")} for r in page["workflow_runs"] if r.get("head_sha")==h and r.get("head_branch")==branch]
        except Exception as exc:
            # Unknown executions are not an empty run list.
            errors[member+"_RUNS"]=provider_error_reason(exc)
    if "AP" in heads:
        canonical={}
        for dest in dict.fromkeys((*REVIEWED_CANONICAL, *UNI_V6_DEPS, *ADM_SIM_CANDIDATE_DEPS)):
            try:
                _,blob=read_text(get,REPOS["AP"],heads["AP"],dest)
                need(trees["AP"].get(dest)==blob,"canonical contract tree identity drift")
                canonical[dest]=blob
            except Exception as exc:
                errors["CANONICAL_POLICY:"+dest]=provider_error_reason(exc)
        if canonical.get(MASTER)==ADM_V22_MASTER:
            for dest in ADM_V22_DEPS:
                try:
                    _,blob=read_text(get,REPOS["AP"],heads["AP"],dest)
                    need(trees["AP"].get(dest)==blob,"canonical owner cut tree identity drift")
                    canonical[dest]=blob
                except Exception as exc:
                    errors["CANONICAL_POLICY:"+dest]=provider_error_reason(exc)
        # Do not erase independent contracts when one canonical file is
        # unavailable. Each member still requires its complete scoped set.
        for member,h in heads.items():
            try:
                policies[member]=policy_check(get,member,REPOS["AP" if member=="UNI" else member],h,heads["AP"],canonical)
                contracts[member]=contract_review(get,member,h,heads["AP"],trees[member],canonical,policies[member],metadata["AP" if member=="UNI" else member],trees.get("AP",{}))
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
    sim_runner=observe_sim(heads["SIM"],get,tree=trees["SIM"]) if "SIM" in heads else {"status":"UNKNOWN"}
    runner["sim"]=sim_runner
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
    historical_publication={m:publication_match(publication_data,m,heads.get(m),pilot_execution.get(m,{})) for m in ("PLAY","SIM")}
    current_pages={m:observe_adm_pages(get,m,heads.get(m),run_pages.get(m,{})) for m in ("PLAY","SIM")}
    # Preserve the exact reviewed historical pilot; never report Render as current Pages.
    publication={m:(historical_publication[m] if historical_publication[m]["status"]=="RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH"
                    else current_pages[m]) for m in ("PLAY","SIM")}
    if scoring and scoring.get("status")=="NATIVE_SCORING_ORACLE_VERIFIED":
        scoring["publication_status"]=publication["SIM"]["status"]
    candidate_recovery=recover_cell_candidate(get,heads["SIM"]) if "SIM" in heads else None
    uni_receipt_import=None
    if not uni_receipts and live_vigence and "UNI" in heads:
        uni_receipt_import=import_consumer_uni_receipt(get,get_bytes,heads["UNI"],run_pages.get("UNI"))
        uni_receipts=uni_receipt_import.get("payload")
    elif uni_receipts and live_vigence and "UNI" in heads:
        try:
            provenance_verification=verify_uni_receipt_provenance(get,uni_receipts)
            uni_receipt_import={
                "status":"LOCAL_PAYLOAD_VERIFIED" if provenance_verification.get("verified") is True else "LOCAL_PAYLOAD_REVIEW_REQUIRED",
                "source":"workflow_local_payload",
                "checkout":uni_receipts.get("checkout"),
                "consumer_head":heads["UNI"],
                "current_head_match":uni_receipts.get("checkout")==heads["UNI"],
                "provenance_verification":provenance_verification,
            }
        except Exception as exc:
            uni_receipt_import={
                "status":"LOCAL_PAYLOAD_REVIEW_REQUIRED",
                "source":"workflow_local_payload",
                "checkout":uni_receipts.get("checkout"),
                "consumer_head":heads["UNI"],
                "current_head_match":False,
                "provenance_verification":{"verified":False,"reason":str(exc)[:240]},
            }
    cells=[]
    extended_cells=[]
    if "UNI" in heads and "UNI" in contracts:
        for key,baseline in (
                ("stem01_record_equivalence",UNI_BASE_REVIEW["cells"]["STEM-01"]["current_scope"]["checkout"]),
                ("stem07_record_equivalence",UNI_STEM07_CURRENT["checkout"]),
                ("stem06_record_equivalence",UNI_STEM06_CURRENT["checkout"])):
            if heads["UNI"]!=baseline:
                contracts["UNI"][key]=uni_stem01_record_equivalence(
                    get,baseline,heads["UNI"],trees["UNI"])
    for member in REPOS:
        obs=observation(member,heads[member],adm,sci,uni,s19,uni_head=heads.get("UNI")) if member in heads else None
        if member=="SIM" and (obs is not None or (candidate_recovery or {}).get("status") in ("RECOVER_EXISTING","RECOVER_SUCCESSOR")):
            obs=(obs or {"kind":"ADM_CANDIDATE_RECOVERY_ONLY"})|{"candidate_recovery":candidate_recovery}
        for index in range(1,16):
            cell_head=matrix_cell_head(member,heads,branches)
            cell=derive_cell(member,index,(),trees,policies.get(member),obs,s19,cell_head)
            cell["branch"] = branches["UNI"] if member == "AP" else branches.get(member)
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
            if member=="SIM" and index==4:
                cell["evidence"]=sim_runner
                if sim_runner.get("status")=="PRIMARY_EXECUTION_VERIFIED" and sim_runner.get("head")==heads.get("SIM") and not cell["missing_paths"]:
                    cell["state"]="IMPLEMENTADO"
                    cell["closure_authorized"]=True
                    cell["next_action"]="Conservar recibos M0 de sintaxis y fallback por huella; otras suites independientes"
                elif sim_runner.get("status")=="CURRENT_RUN_PENDING":
                    cell["next_action"]="Recuperar ejecución nativa existente, no relanzar: "+str(sim_runner["run_id"])
            if member=="AP" and index==5:
                apply_uni_receipt_closure(cell,uni_receipts,
                                          (uni_receipt_import or {}).get("provenance_verification"))
            if member=="AP" and index in (1,2,3,4,6,8):
                apply_uni_base_closure(cell,index,trees,contracts.get("UNI")
                                        if (index==1 and contracts.get("AP",{}).get("status")=="INTEROPERABILITY_VERIFIED")
                                           or index==6
                                        else None,
                                       uni_coordinator_integration(trees,heads.get("AP")) if index==1 else None)
            if member=="AP" and index==7:
                apply_uni_stem07_closure(cell,trees.get("UNI",{}),contracts.get("UNI"),uni_receipts,(uni_receipt_import or {}).get("provenance_verification"))
            if member=="AP" and index>8:
                apply_uni_extended_closure(cell,index,trees)
            (extended_cells if index>8 else cells).append(cell)
    dominant=recover_play_evidence_campaign(get,heads.get("PLAY"))
    report = {"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","observed_at":datetime.now(timezone.utc).isoformat(),
            "heads":heads,"branches":branches,"current_runs_reported":runs,"policy_checks":policies,"errors":errors,
            "provider_reads":get.metrics(),
            "adm_pages_publication":current_pages,"adm_historical_publication":historical_publication,
            "runner_evidence":runner,"contract_reviews":contracts,"pilot_lineage":pilot_lineage,"pilot_copies":pilot_copies,"pilot_execution":pilot_execution,"cells":cells,"extended_cells":extended_cells,"counts":summarize_cells(cells),"priority_selection":prioritize_transversal(cells,dominant),"closure":"OPEN",
            "limits":"Live blobs, policy identity, provider run metadata and reused native captures; not proof of all local acceptance, license, checkout/log or publication obligations. Historical PR pointers do not confer closure."}

    from closure_vigence import annotate
    if live_vigence:
        report["adm_reconciliation"]=reconcile_adm(cells+extended_cells,heads,trees,get,get_bytes,current_pages)
    annotate(report, trees, REPOS, get if live_vigence else None, get_bytes if live_vigence else None,
             reviewed_adm=live_vigence)
    if live_vigence:
        annotate_adm_receipts(cells, heads, trees, get, get_bytes)
    report["matrix_75"]=summarize_matrix(cells+extended_cells) | {"uni_consumer":validate_consumer_matrix_identity(cells+extended_cells,heads,branches)}
    report["reconciliation"]=reconcile_profiles(get, heads, branches, trees, cells+extended_cells)
    report["uni_receipt_import"]=(None if uni_receipt_import is None else
                                  {k:v for k,v in uni_receipt_import.items() if k!="payload"})
    report["provider_reads"]=get.metrics()
    return report

if __name__=="__main__":
    result=audit(uni_receipts=observed_payload("stem-uni-receipts.json"),adm=observed_payload("stem-adm-observation.json"),sci=observed_payload("stem-sci-observation.json"),
                 uni=observed_payload("stem-branch-observation.json"),s19=observed_payload("stem-s19-recovery.json"))
    # stderr: visible in the job log without changing the JSON artifact on stdout.
    import sys
    print("STEM_ADM_RECONCILIATION "+json.dumps(result.get("adm_reconciliation"),ensure_ascii=False),file=sys.stderr)
    print(json.dumps(result,ensure_ascii=False,indent=2))
