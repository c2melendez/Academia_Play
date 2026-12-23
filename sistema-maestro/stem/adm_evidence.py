"""STEM-05/06/08: observe existing ADM CI artifacts; no dispatch, PASS or REUSE.
Requires read access to public GitHub Actions artifacts. Never substitutes a PR
merge checkout for the current main push. Output contains only IDs and hashes.
"""
import argparse
import base64
import hashlib
import io
import json
import os
import re
import urllib.request
import zipfile
import tarfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from pace import summarize, sac_from_pace, when

PLAY="c2melendez/desafio-gramatical"
SIM="c2melendez/academia-paa-phuma"
SCOPE="MAT-ARIT-01"
PLAY_SCOPE=("matematicas","Aritmética","Operaciones")
IDENTITY="d85040f0457a6411b3e1e9e44b42ed78d11ad4b6"
WORKFLOWS={PLAY:419377167,SIM:420101178}
JOBS={PLAY:("verificar",("STEM-05 - conservar cola incremental por ID y hash","STEM PHUMA Pair - exportar huellas MAT-ARIT-01","Conservar índice PHUMA Pair sin claves")),SIM:("validate",("Measure PHUMA pair baseline without granting semantic PASS",))}
FILES={PLAY:{"phuma-rdg-incremental-work-queue":["qa-rdg-work-queue.json"],"phuma-pair-operations-index":["phuma-pair-operations-index.json"]},SIM:{"m0-verification":["phuma-certification-continuity.json","phuma-pair-operations-index.json","phuma-pair-baseline.json"]}}
SHA=re.compile(r"[0-9a-f]{40}")
HEX=re.compile(r"[0-9a-f]{64}")
MAX_BYTES=24*1024*1024
PLAY_QUEUE_ARTIFACT="phuma-rdg-incremental-work-queue"
PLAY_QUEUE_MAX_UNCOMPRESSED=180*1024*1024

def artifact_uncompressed_limit(repo,artifact_name):
    # Only this authenticated Play queue is 149 MB uncompressed; all other
    # artifacts retain the default 24 MB decompression ceiling.
    if repo==PLAY and artifact_name==PLAY_QUEUE_ARTIFACT:
        return PLAY_QUEUE_MAX_UNCOMPRESSED
    return MAX_BYTES
PROPORTIONS_RECEIPT_PATH="qa/certification/evidence/ADM-R183-proportions-AGH-observed.json"
PROPORTIONS_RECEIPT_BLOB="9825a203b5a63031e8af2465a412bef1caf32c6e"
ADM_CONTRACT_PATH="qa/certification/contracts/ADM-SIM-EXAM-001_v1.0.json"
ADM_CONTRACT_SHA256="e6b1e22a5329cd21c1c2bdf74db6ed9bbbb68ab7682fb51b0ed6f874d7db3d3e"
ADM_TARGETS={"play":40500,"estudio":13500,"simulacro":1800,"repaso":90}
ADM_LEVELS=("basico","intermedio","avanzado")

def need(ok,message):
    if not ok: raise ValueError(message)

ACTIVE_PRODUCER_STATES=frozenset(("queued","in_progress","requested","waiting","pending"))
UNSUCCESSFUL_PRODUCER_CONCLUSIONS=("failure","cancelled","timed_out","startup_failure","action_required")

class ActiveProducerRun(ValueError):
    """Exact active run identity, not accepted or reusable evidence."""
    def __init__(self,repo,sha,run):
        super().__init__("current producer run pending")
        self.campaign={"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","repository":repo,
            "checkout":sha,"workflow_id":WORKFLOWS[repo],"run_id":run["id"],
            "attempt":run["run_attempt"],"run_status":run["status"],"action":"WAIT_EXISTING"}

class UnsuccessfulProducerRun(ValueError):
    """Current native run metadata for diagnosis only."""
    def __init__(self,repo,sha,run):
        super().__init__("current run not successful")
        self.observation={"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","repository":repo,
            "checkout":sha,"workflow_id":WORKFLOWS[repo],"run_id":run["id"],
            "attempt":run["run_attempt"],"conclusion":run["conclusion"],"action":"DIAGNOSE"}

def checked_active_producer(repo,sha,value):
    return (isinstance(value,dict) and repo in WORKFLOWS and isinstance(sha,str)
        and SHA.fullmatch(sha) is not None and value.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE"
        and value.get("repository")==repo and value.get("checkout")==sha
        and type(value.get("workflow_id")) is int and value["workflow_id"]==WORKFLOWS[repo]
        and type(value.get("run_id")) is int and value["run_id"]>0
        and type(value.get("attempt")) is int and value["attempt"]>0
        and isinstance(value.get("run_status"),str) and value["run_status"] in ACTIVE_PRODUCER_STATES
        and value.get("action")=="WAIT_EXISTING")

def checked_unsuccessful_producer(repo,sha,value):
    return (isinstance(value,dict) and repo in WORKFLOWS and isinstance(sha,str)
        and SHA.fullmatch(sha) is not None and value.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE"
        and value.get("repository")==repo and value.get("checkout")==sha
        and type(value.get("workflow_id")) is int and value["workflow_id"]==WORKFLOWS[repo]
        and type(value.get("run_id")) is int and value["run_id"]>0
        and type(value.get("attempt")) is int and value["attempt"]>0
        and value.get("conclusion") in UNSUCCESSFUL_PRODUCER_CONCLUSIONS and value.get("action")=="DIAGNOSE")

def hash_json(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

SCI_REPOS=("c2melendez/precision-lab-lite","c2melendez/precision-lab-plus")

def provider_error_reason(exc):
    """Classify provider failures using safe HTTP metadata only."""
    if isinstance(exc,ValueError):
        return str(exc)
    code=getattr(exc,"code",None)
    if type(code) is not int:
        return type(exc).__name__
    headers=getattr(exc,"headers",None) or {}
    if code in (403,429):
        if headers.get("X-RateLimit-Remaining")=="0":
            return f"HTTP {code}: RATE_LIMIT_EXHAUSTED"
        if headers.get("Retry-After") is not None or code==429:
            return f"HTTP {code}: THROTTLED"
        return f"HTTP {code}: FORBIDDEN_UNCLASSIFIED"
    if code==401:return "HTTP 401: AUTHENTICATION_REQUIRED"
    if code==404:return "HTTP 404: NOT_FOUND_OR_INACCESSIBLE"
    if 500<=code<=599:return f"HTTP {code}: PROVIDER_ERROR"
    return f"HTTP {code}"


def get_bytes(repo,path):
    need(repo in WORKFLOWS or repo in SCI_REPOS or repo=="c2melendez/Academia_Play","unknown repository")
    request=urllib.request.Request("https://api.github.com/repos/"+repo+("/"+path if path else ""),headers={"Accept":"application/vnd.github+json","User-Agent":"stem-adm-observer","X-GitHub-Api-Version":"2022-11-28"})
    token=os.environ.get("GITHUB_TOKEN")
    if token:
        # Do not forward credentials to signed artifact redirect hosts.
        request.add_unredirected_header("Authorization","Bearer "+token)
    with urllib.request.urlopen(request,timeout=20) as response:
        raw=response.read(MAX_BYTES+1)
    need(len(raw)<=MAX_BYTES,"response too large")
    return raw

def get_json(repo,path):
    return json.loads(get_bytes(repo,path))

def decode_adm_receipt(raw):
    """Reject ambiguous JSON before interpreting an authenticated ADM receipt."""
    from math import isfinite
    def object_pairs(pairs):
        row={}
        for key,value in pairs:
            need(key not in row,"duplicate JSON object key in ADM receipt")
            row[key]=value
        return row
    def nonfinite(_value):
        raise ValueError("non-finite number in ADM receipt")
    def finite_float(value):
        number=float(value)
        need(isfinite(number),"non-finite number in ADM receipt")
        return number
    return json.loads(raw,object_pairs_hook=object_pairs,parse_constant=nonfinite,
                      parse_float=finite_float)

def read_archive(raw,digest,wanted,*,optional_errors=None,strict_adm_json=False,max_uncompressed=MAX_BYTES):
    need(isinstance(digest,str) and digest=="sha256:"+hashlib.sha256(raw).hexdigest(),"artifact digest mismatch")
    result={}
    decode=decode_adm_receipt if strict_adm_json else json.loads
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files=z.infolist()
        need(isinstance(max_uncompressed,int) and not isinstance(max_uncompressed,bool)
             and 0<max_uncompressed<=200*1024*1024,
             "invalid archive uncompressed-size limit")
        need(sum(f.file_size for f in files)<=max_uncompressed,"archive too large")
        for name in wanted:
            matches=[f for f in files if not f.is_dir() and f.filename.split("/")[-1]==name]
            need(len(matches)==1,"missing or ambiguous artifact member "+name)
            result[name]=decode(z.read(matches[0]))
        # R152 adds a native build projection to the same authenticated archive.
        # Older archives remain readable; native admissions require the member.
        if "phuma-certification-continuity.json" in wanted:
            for name in ("adm-r146-live-projection.json","adm-r184-live-projection.json"):
                matches=[f for f in files if not f.is_dir() and f.filename.split("/")[-1]==name]
                try:
                    need(len(matches)<=1,"ambiguous native build projection")
                    if matches:result[name]=decode(z.read(matches[0]))
                except (ValueError,UnicodeError,zipfile.BadZipFile) as exc:
                    # Strict callers still reject. The authenticated producer observer
                    # can preserve required legacy receipts, never the bad projection.
                    if optional_errors is None:raise
                    optional_errors[name]="invalid optional native projection: "+name
    return result

def unique(rows):
    result={}
    need(isinstance(rows,list),"invalid rows")
    for r in rows:
        i=r.get("id")
        need(isinstance(i,str) and bool(i.strip()) and i not in result,"duplicate or invalid ID")
        result[i]=r
    need(bool(result),"empty cohort")
    return result

def identity_index(data,repo,sha):
    need(data.get("repository")==repo and data.get("checkout")==sha and data.get("scope")==SCOPE and data.get("schema")==1 and data.get("status")=="SCREEN_ONLY" and data.get("identity_revision")==IDENTITY,"identity scope/checkout mismatch")
    records=unique(data["records"])
    for r in records.values():
        need(all(isinstance(r.get(k),str) and HEX.fullmatch(r[k]) for k in ("prompt_sha256","stimulus_sha256")),"invalid identity hash")
    return {i:{k:r[k] for k in ("id","prompt_sha256","stimulus_sha256")} for i,r in records.items()}


def play_macro(queue,accepted,checkout=None):
    """Project current producer coverage by full curriculum scope, never by block ID."""
    raw=queue.get("macro")
    if raw is None:
        return {"status":"UNKNOWN","denominator":40500,"certified":None,
                "confirmed_minimum":len(accepted),"percentage":None,
                "remaining":None,"remaining_upper_bound":40500-len(accepted),
                "reason":"macro producer not available; MAT-ARIT-01 only"}
    need(raw.get("schema")==1 and raw.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE"
         and raw.get("denominator")==40500 and raw.get("subtopic_target")==90,"invalid macro producer contract")
    minimum=0;observed=0;technical_positions=0
    quotas={"principiante":30,"intermedio":50,"avanzado":70}
    expected={(mode,level) for mode in ("clasificar","quiz","construir") for level in quotas}
    need(isinstance(raw.get("subtopics"),list) and len(raw["subtopics"])==90,
         "macro inventory not 90 subtopics")
    macro_scopes={}
    for sub in raw["subtopics"]:
        scope=tuple(sub.get(k) for k in ("area","topic","subtopic"))
        need(all(isinstance(k,str) and k.strip() for k in scope)
             and scope not in macro_scopes and sub.get("target")==450,
             "invalid or duplicate macro scope")
        macro_scopes[scope]=sub

    # A block may contain several subtopics. Its ID is descriptive metadata,
    # not a primary key for either the producer front or the macro projection.
    fronts={};ids=set()
    for front in queue["fronts"]:
        scope_data=front.get("scope")
        need(isinstance(scope_data,dict),"missing macro producer front scope")
        scope=tuple(scope_data.get(k) for k in ("area","topic","subtopic"))
        need(all(isinstance(k,str) and k.strip() for k in scope),
             "invalid macro producer front scope")
        need(scope in macro_scopes,"unknown macro producer front scope")
        need(scope not in fronts,"duplicate macro producer front scope")
        block=front.get("block_id")
        need(isinstance(block,str) and block.strip()
             and macro_scopes[scope].get("block_id")==block,
             "macro producer front block/scope mismatch")
        rows=unique(front["entries"])
        need(not ids.intersection(rows),"duplicate macro producer ID")
        ids.update(rows)
        valid=[]
        for item in rows.values():
            need(item["queue"] in ("EVIDENCIA_VIGENTE","REVALIDACION","REVISION_SEMANTICA"),
                 "unknown macro queue state")
            if item["queue"]=="EVIDENCIA_VIGENTE":
                need(isinstance(item["content_sha256"],str) and HEX.fullmatch(item["content_sha256"])
                     and item["content_sha256"]==item["live_content_sha256"]
                     and item["reasons"]==[] and item["ledger"],
                     "invalid macro current evidence")
                valid.append(item["id"])
        need(front["counts"]["selected"]==len(rows)
             and front["counts"]["reusable"]==len(valid)
             and front["counts"]["new_pass"]==0,"macro producer count mismatch")
        fronts[scope]=(block,len(rows),len(valid))

    # The live producer distinguishes frozen selection from current positions.
    # Older unbound receipts may lack this field; they retain their historical
    # lower bound, never proof of complete current coverage.
    all_cells=[cell for sub in raw["subtopics"] for cell in sub["cells"]]
    position_fields=sum("current_positions" in cell for cell in all_cells)
    need(position_fields in (0,len(all_cells)),"incomplete macro position inventory")
    positions_verified=bool(position_fields)
    if "checkout" in raw:
        need(positions_verified,"missing current positions in checkout-bound macro")
    for s in raw["subtopics"]:
        scope=tuple(s[k] for k in ("area","topic","subtopic"))
        block=s.get("block_id")
        if block is not None:
            need(isinstance(block,str) and block.strip(),"invalid macro scope block")
        cells=set();confirmed=0;selected=0;complete=True
        need(isinstance(s["cells"],list),"invalid macro cells")
        for cell in s["cells"]:
            key=(cell["mode"],cell["level"])
            need(key in expected and key not in cells,"invalid or duplicate macro cell")
            cells.add(key);target=quotas[key[1]];n=cell["confirmed_minimum"];count=cell["selected"]
            need(cell["target"]==target and type(n) is int and type(count) is int and 0<=n<=count<=target
                 and type(cell["technical_records"]) is int and cell["technical_records"]>=count,
                 "invalid macro cell count")
            technical_positions+=cell["technical_records"]
            seen=cell["status"]=="OBSERVED"
            need(cell["status"] in ("OBSERVED","UNKNOWN") and (not seen or count==target),
                 "invalid macro cell status")
            if positions_verified:
                live=cell["current_positions"]
                need(type(live) is int and n<=live<=count,"invalid current macro positions")
                need(seen==(count==live==cell["technical_records"]==target),
                     "macro cell status contradicts current coverage")
            else:
                need(not seen or cell["technical_records"]==target,
                     "legacy observed cell has incompatible technical count")
            complete=complete and seen;confirmed+=n;selected+=count
        need(cells==expected and s["confirmed_minimum"]==confirmed,
             "macro stratum count mismatch")
        need(s["status"]==("OBSERVED" if complete else "UNKNOWN")
             and s["certified"]==(confirmed if complete else None),"macro subtopic status mismatch")
        front=fronts.get(scope)
        if front is not None:
            front_block,total,current=front
            need(front_block==block and selected<=total and confirmed==current
                 and s["phase"]=="P2" and s["rdg_status"]=="RDG_READY",
                 "macro front evidence mismatch")
            if complete:need(selected==total,"macro complete cohort mismatch")
        else:
            need(selected==confirmed==0 and not complete,
                 "macro acceptance outside indexed front")
        minimum+=confirmed;observed+=int(complete)
    local_front=fronts.get(PLAY_SCOPE)
    need(set(fronts)<=set(macro_scopes) and local_front is not None
         and local_front[0]==SCOPE and local_front[2]==len(accepted),
         "macro local projection mismatch")
    known=observed==90
    need(raw["confirmed_minimum"]==minimum and raw["subtopics_observed"]==observed
         and raw["status"]==("OBSERVED" if known else "UNKNOWN")
         and raw["certified"]==(minimum if known else None)
         and raw["remaining"]==(40500-minimum if known else None)
         and raw["remaining_upper_bound"]==40500-minimum,"macro aggregate mismatch")
    # The current producer supplies global ownership metadata from its native
    # inventory. Check arithmetic and bind it to the observed checkout; this
    # is not an independent reconstruction of all native IDs.
    inventory_fields={"checkout","inventory_positions","unique_inventory_ids","shared_inventory_ids"}
    present=inventory_fields.intersection(raw)
    technical={"status":"UNKNOWN","reason":"legacy macro without global inventory receipt"}
    if present:
        need(present==inventory_fields and isinstance(checkout,str) and SHA.fullmatch(checkout)
             and raw["checkout"]==checkout,"macro inventory checkout/receipt mismatch")
        positions,distinct,shared=(raw[k] for k in ("inventory_positions","unique_inventory_ids","shared_inventory_ids"))
        need(all(type(n) is int and n>=0 for n in (positions,distinct,shared))
             and positions==technical_positions and shared<=distinct<=positions
             and shared<=positions-distinct<=809*shared
             and minimum<=distinct-shared,"macro global inventory counts disagree")
        technical={"status":"PRODUCER_COUNTS_RECONCILED","checkout":checkout,
                   "inventory_positions":positions,"unique_inventory_ids":distinct,
                   "shared_inventory_ids":shared,"duplicate_positions":positions-distinct,
                   "independent_id_ownership_verified":False}
    for field,expected_value in (("minimum_percentage",minimum/40500*100),
                                 ("percentage",minimum/40500*100 if known else None)):
        if field in raw:
            value=raw[field]
            need((expected_value is None and value is None) or
                 (expected_value is not None and type(value) in (int,float)
                  and abs(value-expected_value)<1e-9),"macro percentage mismatch")
    # Return only the reconciled producer summary and safe stratification, not any keys.
    current_known=known and positions_verified
    return {"status":"OBSERVED" if current_known else "UNKNOWN","denominator":40500,
            "technical_inventory":technical,"minimum_percentage":minimum/40500*100,
            "current_position_coverage":"VERIFIED_PRODUCER_COUNTS" if positions_verified else "LEGACY_UNVERIFIED",
            "certified":minimum if current_known else None,"confirmed_minimum":minimum,
            "percentage":minimum/40500*100 if current_known else None,
            "remaining":40500-minimum if current_known else None,"remaining_upper_bound":40500-minimum,
            "subtopics_observed":observed if positions_verified else 0,
            "producer_reported_subtopics_observed":observed,
            "subtopics":[{k:s[k] for k in ("area","topic","subtopic","block_id","phase","rdg_status","target","status","confirmed_minimum","certified")}
                         | ({} if positions_verified else {"status":"UNKNOWN","certified":None})
                         | {"cells":[{k:c[k] for k in ("mode","level","target","technical_records","selected","confirmed_minimum","status")}
                                     | ({"current_positions":c["current_positions"]} if positions_verified else {"status":"UNKNOWN"})
                                     for c in s["cells"]]}
                         for s in raw["subtopics"]],
            "reason":"Observation only; C09, teacher, empirical and publication closure separate."}


def adm_contract_source(checkout,get):
    need(isinstance(checkout,str) and SHA.fullmatch(checkout),"invalid ADM contract checkout")
    meta=get(SIM,"contents/"+ADM_CONTRACT_PATH+"?"+urlencode({"ref":checkout}))
    need(meta.get("encoding")=="base64","missing ADM contract bytes")
    raw=base64.b64decode("".join(meta["content"].split()),validate=True)
    need(hashlib.sha256(raw).hexdigest()==ADM_CONTRACT_SHA256,"ADM contract SHA256 mismatch")
    return json.loads(raw)


def adm_contract_strata(contract):
    """Read canonical quotas, never synthesize a production quota table."""
    fixed={"contract_id":"ADM-SIM-EXAM-001","version":"1.0","bank_role":"simulacro",
           "subtopic_count":90,"per_level":600,"total":1800,"study_total":13500,
           "play_total":40500,"combined_unique_target":55800,"forms_per_level":5,
           "questions_per_form":120,"duration_minutes":170,"alternatives":4,"correct_answers":1}
    need(all(contract.get(k)==v and type(contract.get(k)) is type(v) for k,v in fixed.items())
         and contract.get("levels")==list(ADM_LEVELS) and
         set(contract.get("excluded_roles",[]))=={"play","estudio","repaso"},
         "ADM contract dimensions mismatch")
    expected={"matematicas":(22,30),"espanol":(21,30),"naturales":(19,20),
              "sociales":(20,20),"blandas":(8,20)}
    scopes={};seen=set()
    for area in contract["areas"]:
        aid=area["id"]
        need(aid in expected and aid not in seen,"unknown or repeated contract area")
        seen.add(aid);count,per_form=expected[aid]
        need(len(area["subtopics"])==count and area["per_form"]==per_form and
             area["per_level"]==5*per_form and area["total"]==15*per_form,
             "ADM area totals mismatch")
        witness=[0]*5;total=0
        for sub in area["subtopics"]:
            key=(aid,sub["topic"],sub["subtopic"]);quota=sub["per_level"];forms=sub["reference_forms"]
            need(key not in scopes and all(isinstance(k,str) and k.strip() for k in key)
                 and type(quota) is int and quota>0 and sub["total"]==3*quota and
                 isinstance(forms,list) and len(forms)==5 and all(type(x) is int and x>=0 for x in forms)
                 and sum(forms)==quota,"ADM stratum or witness mismatch")
            scopes[key]=quota;total+=quota
            witness=[a+b for a,b in zip(witness,forms)]
        need(total==5*per_form and witness==[per_form]*5,"ADM witness area sum mismatch")
    need(seen==set(expected) and len(scopes)==90 and sum(scopes.values())==600,"ADM catalog mismatch")
    return {scope+(level,):quota for scope,quota in scopes.items() for level in ADM_LEVELS}


EXCLUSIVE_RECEIPT_PATH="qa/certification/evidence/ADM-MAT-ARIT-01-simulacro-native-admissions.json"
EXCLUSIVE_RECEIPT_BLOB="43f27cf55facaee53c206d275075120b2f904c35"


def exclusive_receipt_source(checkout,get):
    # Known reviewed native receipt, not a new adjudication. A successor needs
    # explicit source-contract reconciliation; absence does not erase history.
    need(SHA.fullmatch(checkout),"invalid exclusive receipt checkout")
    meta=get(SIM,"contents/"+EXCLUSIVE_RECEIPT_PATH+"?"+urlencode({"ref":checkout}))
    need(meta.get("sha")==EXCLUSIVE_RECEIPT_BLOB and meta.get("encoding")=="base64",
         "unrecognized exclusive native receipt")
    raw=base64.b64decode("".join(meta["content"].split()),validate=True)
    need(len(raw)<=MAX_BYTES and hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==EXCLUSIVE_RECEIPT_BLOB,
         "exclusive receipt blob mismatch")
    return json.loads(raw)


def exclusive_publication_observation(queue,quotas,candidates,checkout,receipt):
    """Observe native admitted subset, not bilateral exclusive-union authority."""
    p=queue["exclusive_publication"]
    need(p.get("schema")==1 and p.get("authority")=="NATIVE_EXCLUSIVE_BUILD_OBSERVATION_NO_NEW_PASS"
         and p.get("repository")==SIM and p.get("checkout")==checkout and SHA.fullmatch(checkout)
         and p.get("scope")=="MAT-ARIT-01" and p.get("new_pass")==0 and p.get("full_exam_enabled") is False,
         "invalid exclusive build authority")
    need(isinstance(receipt,dict) and receipt.get("schema")==1 and
         receipt.get("authority")=="NATIVE_EXCLUSIVE_ACTIVATION_PENDING_PUBLICATION" and
         receipt.get("repository")==SIM and receipt.get("scope")==p["scope"] and
         receipt.get("criteria_revision")=="7.10" and receipt.get("new_pass")==0,
         "missing native exclusive receipt")
    proof=receipt["publication"];ci=proof["ci"];render=proof["render"];origin=proof["checkout"]
    need(proof.get("authority")=="E1_NATIVE_EXCLUSIVE_PARTIAL_PUBLICATION" and proof.get("repository")==SIM
         and SHA.fullmatch(origin) and ci.get("checkout")==render.get("checkout")==origin
         and ci.get("event")=="push" and ci.get("conclusion")=="success" and render.get("status")=="live"
         and all(type(ci.get(k)) is int and ci[k]>0 for k in ("run","validate_job","browser_job"))
         and re.fullmatch(r"dep-[a-z0-9]+",render.get("id","")),
         "exclusive native publication provenance")
    decisions=unique(receipt["records"]);published=unique(proof["records"]);records=unique(p["records"])
    need(set(records)==set(published)==set(decisions)==set(candidates) and
         p.get("inventory")==p.get("semantic_pass")==len(records) and len(records)==24,
         "exclusive native cohort mismatch")
    legacy=unique(queue.get("entries",[]))
    other=unique(queue.get("published_native_admissions",{}).get("records",[]))
    need(not set(records).intersection(set(legacy)|set(other)),"exclusive ID overlaps legacy bank")
    legacy_hashes={r.get("content_hash") for r in [*legacy.values(),*other.values()]}
    hashes=set();counts={}
    for i,r in records.items():
        c=candidates[i];o=published[i];d=decisions[i]
        scope=r["scope"];key=tuple(scope.get(k) for k in ("area","topic","subtopic","level"))
        need(key in quotas and scope==c["scope"] and r.get("reviewed_content_hash")==c["content_hash"]
             and r.get("content_hash")==o.get("content_hash") and HEX.fullmatch(r["content_hash"])
             and r["content_hash"] not in hashes|legacy_hashes
             and o.get("level")==scope["level"] and o.get("bank_role")==d.get("bank_role")==r.get("bank_role")=="simulacro"
             and d.get("decision")=="ACTIVATION_APPROVED_PENDING_PUBLICATION"
             and d.get("oracle_status")==r.get("oracle_status")=="VERIFIED"
             and r.get("criteria_revision")=="7.10" and r.get("semantic_status")=="PASS_SEMANTIC"
             and r.get("teacher_status")=="PENDING" and r.get("empirical_status")=="NOT_RUN",
             "exclusive admitted identity mismatch")
        scores=r["scores"]
        need(set(scores)==set("ABCDEFGH") and all(type(v) is int and 3<=v<=4 for v in scores.values())
             and r.get("publication")=={"checkout":origin,"ci_run":ci["run"],"render_deploy":render["id"]},
             "exclusive admitted criteria or provenance mismatch")
        hashes.add(r["content_hash"]);counts[key]=counts.get(key,0)+1
    need(all(n<=quotas[k] for k,n in counts.items()),"exclusive admission exceeds quota")
    return {"authority":"NATIVE_EXCLUSIVE_ADMISSIONS_OBSERVED_NOT_UNION_CERTIFIED",
            "checkout":checkout,"publication_checkout":origin,"publication_ci":ci["run"],
            "publication_render":render["id"],"observed_native_admissions":len(records),
            "full_exam_enabled":False,"new_pass":0,
            "strata":[dict(zip(("area","topic","subtopic","level"),k))|{"target":quotas[k],"native_admitted":n}
                      for k,n in sorted(counts.items())],
            "limitations":"Native admission receipt and exact build observed; current global exclusivity and all forms not verified."}


STUDY_RECEIPT_PATH="qa/certification/evidence/ADM-MAT-ARIT-01-estudio-native-admissions.json"
STUDY_RECEIPT_BLOB="8f6e04bbe0df08a0638b3b4668ee7f9d0f987c99"


def study_receipt_source(checkout,get):
    need(SHA.fullmatch(checkout),"invalid Study checkout")
    meta=get(SIM,"contents/"+STUDY_RECEIPT_PATH+"?"+urlencode({"ref":checkout}))
    need(meta.get("sha")==STUDY_RECEIPT_BLOB and meta.get("encoding")=="base64",
         "unrecognized Study native receipt")
    raw=base64.b64decode("".join(meta["content"].split()),validate=True)
    need(len(raw)<=MAX_BYTES and hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==STUDY_RECEIPT_BLOB,
         "Study receipt blob mismatch")
    return json.loads(raw)


def study_publication_observation(queue,checkout,receipt,operations,native,exam):
    """Observe the current Study selector, not a second ledger or exclusive union.
    The producer's exact build and native adjudication are checked by its CI.
    This consumer reconciles the compact projection against reviewed sources.
    """
    p=queue["study_publication"]
    need(p.get("schema")==1 and p.get("authority")=="NATIVE_STUDY_SELECTOR_OBSERVATION_NO_NEW_PASS"
         and p.get("repository")==SIM and p.get("checkout")==checkout and SHA.fullmatch(checkout)
         and p.get("scope")==SCOPE and type(p.get("new_pass")) is int and p["new_pass"]==0
         and p.get("exclusive_union_verified") is False,"invalid Study selector authority")
    need(native.get("authority")=="PRODUCER_NATIVE_PUBLICATION_RECONCILED"
         and exam.get("authority")=="NATIVE_EXCLUSIVE_ADMISSIONS_OBSERVED_NOT_UNION_CERTIFIED"
         and exam.get("checkout")==checkout,"Study dependencies not reconciled")
    need(receipt.get("schema")==1 and receipt.get("authority")=="NATIVE_STUDY_C09_ACTIVATION_PENDING_PUBLICATION"
         and receipt.get("repository")==SIM and receipt.get("scope")==SCOPE
         and receipt.get("criteria_revision")=="7.10" and type(receipt.get("new_pass")) is int and receipt["new_pass"]==0,
         "invalid Study native receipt")
    proof=receipt["publication"];ci=proof["ci"];render=proof["render"];origin=proof["checkout"]
    need(proof.get("authority")=="E1_NATIVE_STUDY_C09_PUBLICATION" and proof.get("repository")==SIM
         and SHA.fullmatch(origin) and ci.get("checkout")==render.get("checkout")==origin
         and ci.get("event")=="push" and ci.get("conclusion")=="success" and render.get("status")=="live"
         and all(type(ci.get(k)) is int and ci[k]>0 for k in ("run","validate_job","browser_job"))
         and re.fullmatch(r"dep-[a-z0-9]+",render.get("id","")),"Study publication provenance")
    decisions=unique(receipt["records"]);published=unique(proof["records"])
    old=unique(operations["ids"])
    legacy=unique(queue["published_native_admissions"]["records"])
    native_ids=unique(native["records"])
    rows=unique(p["records"]);sim=unique(queue["exclusive_publication"]["records"])
    base=unique(queue["entries"])
    held=p["held_ids"]
    need(isinstance(held,list) and all(isinstance(i,str) and i for i in held) and len(set(held))==len(held),
         "invalid Study held IDs")
    held=set(held)
    need(len(old)==150 and set(old)<=set(legacy)&set(native_ids)
         and set(decisions)==set(published) and len(decisions)==45
         and not set(decisions)&(set(legacy)|set(base)|set(sim))
         and not set(rows)&(held|set(sim)|set(base)),"Study partition or Sim overlap")
    retained={i for i,v in rows.items() if v.get("origin")=="HISTORICAL_RETAINED"}
    successors={i for i,v in rows.items() if v.get("origin")=="NATIVE_SUCCESSOR"}
    need(len(retained)==105 and len(held)==45 and retained|held==set(old)
         and not retained&held and successors==set(decisions) and set(rows)==retained|successors
         and all(type(p.get(k)) is int and p[k]==v for k,v in
                 (("inventory",len(rows)),("retained",len(retained)),("successors",len(successors)),("held",len(held)))),
         "Study partition totals mismatch")
    counts={level:0 for level in ADM_LEVELS};hashes=set()
    forbidden_hashes={v.get("content_hash") for v in [*base.values(),*sim.values()]}
    legacy_hashes={v.get("content_hash") for v in legacy.values()}
    for i,v in rows.items():
        scope=v["scope"];level=scope.get("level");digest=v.get("content_hash","")
        need(scope=={"area":"matematicas","topic":"Aritmética","subtopic":"Operaciones","level":level}
             and level in counts and HEX.fullmatch(digest) and digest not in hashes|forbidden_hashes
             and v.get("bank_role")=="estudio" and v.get("semantic_status")=="PASS_SEMANTIC"
             and v.get("oracle_status")=="VERIFIED","Study active identity or status mismatch")
        hashes.add(digest);counts[level]+=1
        if i in retained:
            h=legacy[i]
            need(h.get("content_hash")==native_ids[i].get("content_hash")==old[i].get("live_content_hash")==digest
                 and h.get("semantic_status")=="PASS_SEMANTIC" and h.get("oracle_status")=="VERIFIED"
                 and v.get("publication")==h.get("publication"),"Study retained identity mismatch")
        else:
            d=decisions[i];o=published[i]
            need(d.get("bank_role")==o.get("bank_role")=="estudio" and d.get("decision")=="ACTIVATION_APPROVED_PENDING_PUBLICATION"
                 and d.get("oracle_status")=="VERIFIED" and o.get("content_hash")==digest
                 and digest not in legacy_hashes and o.get("level")==level
                 and type(o.get("study_paths")) is int and o["study_paths"]==1 and o.get("fixture_only") is False
                 and v.get("publication")=={"checkout":origin,"ci_run":ci["run"],"render_deploy":render["id"]},
                 "Study successor receipt mismatch")
    need(all(n==50 for n in counts.values()) and type(p.get("semantic_pass")) is int
         and p["semantic_pass"]==len(rows)==150,"Study quota or acceptance mismatch")
    return {"authority":"NATIVE_STUDY_SELECTOR_OBSERVED_NOT_UNION_CERTIFIED","checkout":checkout,
            "scope":SCOPE,"observed_native_admissions":len(rows),"retained":len(retained),
            "successors":len(successors),"held":len(held),"new_pass":0,
            "publication_checkout":origin,"publication_ci":ci["run"],"publication_render":render["id"],
            "exclusive_union_verified":False,"strata":[{"level":k,"target":50,"native_admitted":v} for k,v in counts.items()],
            "limitations":"Active selector count overlaps historical admissions; never add retained records or held IDs. No global exclusive identity or new PASS."}


CELL_RECEIPTS={
    "qa/certification/evidence/ADM-NATURALES-01-simulacro-native-admissions.json":"6fced9c1197e27e18b0aec86be098d2f5fc053c8",
    "qa/certification/evidence/ADM-NATURALES-01-simulacro-publication-e1.json":"bc2da5fd8975422e8112461fe836174edf047920",
}


def cell_receipt_sources(checkout,get):
    result=[]
    for path,blob in CELL_RECEIPTS.items():
        meta=get(SIM,"contents/"+path+"?"+urlencode({"ref":checkout}))
        need(meta.get("sha")==blob and meta.get("encoding")=="base64","unknown Cell receipt revision")
        raw=base64.b64decode("".join(meta["content"].split()),validate=True)
        need(len(raw)<=MAX_BYTES and hashlib.sha1(("blob "+str(len(raw))+chr(0)).encode()+raw).hexdigest()==blob,
             "Cell receipt blob mismatch")
        result.append(json.loads(raw))
    drift=[]
    for path,blob in result[1]["git_blob_dependencies"].items():
        meta=get(SIM,"contents/"+path+"?"+urlencode({"ref":checkout}))
        if meta.get("sha")!=blob:
            drift.append(path)
    need(not drift,"Cell publication material dependency drift: "+", ".join(sorted(drift)))
    return result


def cell_native_observation(queue,quotas,checkout,decisions,proof):
    p=queue["exclusive_publication"];cell=queue["exclusive_cell_publication"]
    need(cell.get("authority")=="NATIVE_CELL_PARTIAL_BUILD_OBSERVATION_NO_PASS"
         and cell.get("inventory")==33 and cell.get("operations_certified")==24
         and cell.get("cell_pending")==0 and cell.get("cell_semantic_pass")==9
         and cell.get("full_exam_enabled") is False and type(cell.get("new_pass")) is int and cell["new_pass"]==0,
         "invalid Cell build observation")
    need(decisions.get("authority")=="NATIVE_CELL_ADJUDICATION_ACCEPTED_PENDING_CURRENT_PAIR_PUBLICATION"
         and decisions.get("schema")==proof.get("schema")==1
         and decisions.get("repository")==proof.get("repository")==SIM
         and decisions.get("scope")==proof.get("scope")=="NATURALES-01"
         and decisions.get("criteria_revision")==proof.get("criteria_revision")=="7.11"
         and decisions.get("full_exam_enabled") is proof.get("full_exam_enabled") is False
         and decisions.get("publication") is None and decisions.get("new_pass")==0
         and proof.get("authority")=="E1_NATIVE_EXCLUSIVE_CELL_PARTIAL_PUBLICATION"
         and proof.get("bank_role")=="simulacro","invalid Cell native authority")
    origin=proof["checkout"];ci=proof["ci"];render=proof["render"]
    need(origin=="a0342aab415e28ee38fcc7325e757be4fea2fa44"
         and ci["checkout"]==render["checkout"]==origin and ci["event"]=="push"
         and ci["conclusion"]==ci["bilateral_conclusion"]=="success" and ci["failed"]==0
         and ci["run"]==47306630856 and ci["bilateral_run"]==47306630869
         and render["status"]=="live" and render["id"]=="dep-dc98iqk9v7es739iv5d0",
         "Cell publication provenance mismatch")
    rows=unique(cell["records"]);d=unique(decisions["records"]);o=unique(proof["records"]);held=unique(decisions["held"])
    combined=unique(p["records"])
    need(set(rows)==set(d)==set(o) and len(rows)==len(held)==9
         and not set(held)&set(combined) and set(rows)<=set(combined),"Cell identity or held partition mismatch")
    counts=Counter()
    for i,v in rows.items():
        x=combined[i];a=d[i];b=o[i];dossier=a["dossier"];scope=x["scope"];level=v["level"]
        key=("naturales","Biología","Célula",level)
        need(key in quotas and scope==dict(zip(("area","topic","subtopic","level"),key))
             and dossier["scope"]==scope and dossier["id"]==i and dossier["bank_role"]=="simulacro"
             and a["decision"]=="ADJUDICATION_ACCEPTED_PENDING_CURRENT_PAIR_PUBLICATION"
             and dossier["decision"]=="SUBMIT_NATIVE_ADJUDICATION" and dossier["pending"]==dossier["insufficient"]==[]
             and a["reviewed_content_hash"]==dossier["content_hash"]==b["reviewed_content_hash"]==v["reviewed_content_hash"]==x["reviewed_content_hash"]
             and HEX.fullmatch(v["reviewed_content_hash"])
             and b["content_hash"]==v["content_hash"]==x["content_hash"] and HEX.fullmatch(v["content_hash"])
             and b["level"]==level and b["semantic_status"]=="REVIEW" and b["publication_pending"] is True
             and v["publication_pending"] is False,"Cell record identity mismatch")
        for row in (a,v,x):
            need(row["bank_role"]=="simulacro" and row["oracle_status"]=="VERIFIED"
                 and row["teacher_status"]=="PENDING" and row["empirical_status"]=="NOT_RUN","Cell decision mismatch")
        need(b["bank_role"]=="simulacro" and v["semantic_status"]==x["semantic_status"]=="PASS_SEMANTIC"
             and v["criteria_revision"]==x["criteria_revision"]=="7.11"
             and v["publication"]==x["publication"]=={"checkout":origin,"ci_run":ci["run"],"render_deploy":render["id"]},
             "Cell current publication mismatch")
        criteria=dossier["criteria"]
        need(set(criteria)==set("ABCDEFGH") and criteria["B"]["oracle_status"]=="VERIFIED"
             and all(criteria[k]["status"]=="ASSESSED_SUFFICIENT" and type(criteria[k]["score"]) is int
                     and 3<=criteria[k]["score"]<=4 for k in criteria)
             and x["scores"]=={k:criteria[k]["score"] for k in criteria},"Cell criteria mismatch")
        counts[key]+=1
    need(set(counts)=={("naturales","Biología","Célula",level) for level in ADM_LEVELS}
         and all(n==3 and n<=quotas[k] for k,n in counts.items()),"Cell stratum mismatch")
    return {"scope":"NATURALES-01","observed_native_admissions":9,"publication_checkout":origin,
            "publication_ci":ci["run"],"publication_render":render["id"],"new_pass":0,
            "strata":[dict(zip(("area","topic","subtopic","level"),k))|{"target":quotas[k],"native_admitted":n}
                      for k,n in sorted(counts.items())]}



# Final Pages is a distinct publication layer from historical M0. Reuse the
# reviewed C09 receipt and authenticate the current projection, never rewrite
# its historical checkout or treat generated capacity as an admission.
CELL_C09_PROOF_PATH="qa/certification/evidence/ADM-NATURALES-01-c09-pages-e1.json"
CELL_C09_PROOF_BLOB="6a85ea56d44951787d8440d2d5c3475de8a4becd"
CELL_C09_DECISION_PATH="qa/certification/evidence/ADM-NATURALES-01-c09-adjudication.json"
CELL_C09_DECISION_BLOB="7986d466dfd4250301d20bbbd7cbd71b83c60915"
SIM_PAGES_WORKFLOW=445611513
CELL_PAGES_AUTHORITY="NATIVE_CELL_C09_PAGES_OBSERVED_NO_NEW_PASS_NO_REUSE"
CELL_PAGES_MEMBERS=("revision-docente.txt","data/cellStudyPublished.js","data/contractualPublished.js")

def read_cell_pages_assets(raw,digest,*,optional=()):
    """Read only the exact files inside GitHub's ZIP/TAR, never extract paths."""
    need(len(raw)<=MAX_BYTES and digest=="sha256:"+hashlib.sha256(raw).hexdigest(),"Pages ZIP digest or size mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        need(len(entries)==1 and entries[0].filename=="artifact.tar" and entries[0].file_size<=MAX_BYTES,
             "unexpected Pages archive")
        tar_bytes=z.read(entries[0])
    result={}
    with tarfile.open(fileobj=io.BytesIO(tar_bytes),mode="r:") as t:
        files=t.getmembers()
        need(sum(f.size for f in files)<=MAX_BYTES,"Pages TAR too large")
        for name in CELL_PAGES_MEMBERS:
            matches=[f for f in files if f.name in (name,"./"+name)]
            need(len(matches)==1 and matches[0].isfile(),"missing or ambiguous Pages member "+name)
            result[name]=t.extractfile(matches[0]).read()
        # Optional sibling assets never erase a valid Cell observation.
        for name in optional:
            matches=[f for f in files if f.name in (name,"./"+name)]
            if len(matches)==1 and matches[0].isfile():
                result[name]=t.extractfile(matches[0]).read()
    return result

def pages_json_export(raw,name):
    # Native publisher writes one JSON export per line. Do not execute JS.
    prefix="export const "+name+"="
    rows=[line[len(prefix):] for line in raw.decode("utf-8").splitlines() if line.startswith(prefix)]
    need(len(rows)==1 and rows[0].endswith(";"),"missing or ambiguous Pages export "+name)
    return decode_adm_receipt(rows[0][:-1])

def reconcile_cell_pages_assets(assets,checkout,proof,adjudication):
    need(SHA.fullmatch(checkout) and assets["revision-docente.txt"].decode("ascii").strip()==checkout,
         "Pages marker mismatch")
    need(proof.get("schema")==adjudication.get("schema")==1 and proof.get("scope")==adjudication.get("scope")=="NATURALES-01"
         and proof.get("repository")==SIM and proof.get("authority")=="E1_NATIVE_CELL_C09_GITHUB_PAGES"
         and adjudication.get("authority")=="NATIVE_CELL_ADJUDICATION_PENDING_PAGES"
         and proof.get("adjudication_sha256")==hash_json(adjudication)
         and proof.get("full_exam_enabled") is adjudication.get("full_exam_enabled") is False,
         "Cell C09 historical authority mismatch")
    origin=proof["checkout"]
    need(SHA.fullmatch(origin) and proof["ci"]["checkout"]==origin and proof["ci"]["event"]=="push"
         and proof["ci"]["conclusion"]=="success" and proof["pages"]["marker"]==origin
         and proof["pages"]["conclusion"]=="success" and proof["pages"]["destination"]=="github-pages",
         "historical Cell publication mismatch")
    historical=unique(proof["rows"]);decisions=unique(adjudication["decisions"]);prior=unique(adjudication["published"])
    need(len(historical)==168 and len(decisions)==152 and len(prior)==4 and not set(decisions)&set(prior),
         "Cell C09 historical partitions mismatch")
    study=unique(pages_json_export(assets["data/cellStudyPublished.js"],"CELL_STUDY_PUBLISHED"))
    exam_all=unique(pages_json_export(assets["data/contractualPublished.js"],"EXCLUSIVE_BANK"))
    all_admissions=unique(pages_json_export(assets["data/contractualPublished.js"],"EXCLUSIVE_ADMISSIONS"))
    exam={i:q for i,q in exam_all.items() if q.get("area")=="naturales" and q.get("topic")=="Biología" and q.get("subtopic")=="Célula"}
    need(len(study)==150 and len(exam)==18 and not set(study)&set(exam_all)
         and set(historical)==set(study)|set(exam) and set(decisions)|set(prior)<=set(historical),
         "Cell final publication cohort mismatch")
    records=[];counts=Counter()
    for role,items in (("estudio",study),("simulacro",exam)):
        for i,q in sorted(items.items()):
            row=historical[i];level=q.get("level");fingerprint=hash_json(q)
            need(level in ADM_LEVELS and q.get("bankRole")==role and q.get("area")=="naturales"
                 and q.get("topic")=="Biología" and q.get("subtopic")=="Célula"
                 and row.get("bank_role")==role and row.get("level")==level
                 and row.get("content_hash")==fingerprint and HEX.fullmatch(row.get("reviewed_content_hash","")),
                 "Cell final publication identity mismatch "+i)
            if i in decisions:
                d=decisions[i]
                need(d.get("reviewed_content_hash")==row["reviewed_content_hash"] and d.get("bank_role")==role
                     and d.get("level")==level and d.get("oracle_status")=="VERIFIED"
                     and re.fullmatch(r"[34]{8}",d.get("criteria_scores",""))
                     and d.get("decision")=="ADJUDICATION_ACCEPTED_PENDING_CURRENT_PAIR_PUBLICATION",
                     "Cell decision mismatch "+i)
            if i in prior:
                need(role=="estudio" and prior[i].get("hash")==row["reviewed_content_hash"],"Cell prior mismatch "+i)
            if role=="estudio":
                need(i in decisions or i in prior,"Cell Study lacks adjudication "+i)
            else:
                a=all_admissions.get(i) or {};criteria=a.get("criteria") or {}
                need(a.get("bank_role")==role and a.get("content_hash")==fingerprint
                     and a.get("semantic_status")=="PASS_SEMANTIC" and a.get("oracle_status")=="VERIFIED"
                     and a.get("teacher_status")=="PENDING" and a.get("empirical_status")=="NOT_RUN"
                     and set(criteria)==set("ABCDEFGH")
                     and all(type(v.get("score")) is int and 3<=v["score"]<=4 for v in criteria.values()),
                     "Cell final exclusive admission mismatch "+i)
            counts[role,level]+=1
            records.append({"id":i,"bank_role":role,"level":level,"content_hash":fingerprint,
                            "reviewed_content_hash":row["reviewed_content_hash"]})
    need(all(counts["estudio",level]==50 and counts["simulacro",level]==6 for level in ADM_LEVELS),"Cell final publication quota mismatch")
    return {"authority":CELL_PAGES_AUTHORITY,"status":"OBSERVED","checkout":checkout,
            "scope":"NATURALES-01","historical_checkout":origin,"estudio":150,"simulacro":18,
            "records":records,"new_pass":0,"exclusive_union_verified":False,"full_exam_enabled":False,
            "reuse_authorized":False,"historical_study_bytes_equal":
                hashlib.sha256(assets["data/cellStudyPublished.js"]).hexdigest()==proof["pages"]["assets"]["cellStudyPublished"]}


PROPORTIONS_STUDY_RECEIPT_PATH="qa/certification/evidence/ADM-MATEMATICAS-01-PROPORCIONES-estudio-native-admissions.json"
PROPORTIONS_STUDY_RECEIPT_BLOB="d4696aaf15d95edcf93aa3e155d0052342529d31"
PROPORTIONS_STUDY_AUTHORITY="NATIVE_PROPORTIONS_STUDY_SELECTOR_OBSERVED_NO_NEW_PASS"
PROPORTIONS_STUDY_ASSETS=("data/approvedProportions.js","data/questionBank.js")
PROPORTIONS_SCOPE="MATEMATICAS-01-PROPORCIONES"
PROPORTIONS_PRIOR_ID=re.compile(r"adm-r169-proporciones-(basico|intermedio|avanzado)-[0-4]-[0-9]")

# Reviewed native E1 output from SIM 49647676930 / 16930193962. Bind the
# scoped result, not the full ZIP or a moving HEAD. Never upgrade legacy rows.
PROPORTIONS_E1_DIGEST="c8b73927a1e1fc22b88d2396e92c7fdf037547b75db0bd66a60325c95cfc1049"
PROPORTIONS_E1_PATH="qa/certification/evidence/ADM-MATEMATICAS-01-PROPORCIONES-estudio-publication-e1.json"
PROPORTIONS_E1_BLOB="63a9e5d328f6c4d6ac38a5ee414e672de0d69052"

def reconcile_proportions_study_pages(assets,checkout,receipt,native,*,e1=None,proof=None):
    """Reconcile active selector vs previously adjudicated native IDs, not total BANK."""
    need(SHA.fullmatch(checkout) and assets["revision-docente.txt"].decode("ascii").strip()==checkout,
         "Proporciones Pages marker mismatch")
    need(receipt.get("schema")==1 and receipt.get("repository")==SIM and receipt.get("scope")==PROPORTIONS_SCOPE
         and receipt.get("authority")=="NATIVE_ADJUDICATION_WITH_STUDY_SELECTOR_PAGES_OBSERVATION"
         and receipt.get("criteria_revision")=="7.11" and receipt.get("publication_pending") is False
         and receipt.get("activation") is False and receipt.get("full_exam_enabled") is False
         and type(receipt.get("new_pass")) is int and receipt["new_pass"]==0,
         "Proporciones successor authority mismatch")
    p=receipt["publication"]
    need(p.get("destination")=="github-pages" and p.get("status")=="OBSERVED" and p.get("surface")=="PROPORCIONES_STUDY"
         and SHA.fullmatch(p.get("checkout","")) and p.get("deployment")==p["checkout"]
         and HEX.fullmatch(p.get("pages_artifact_sha256",""))
         and all(type(p.get(k)) is int and p[k]>0 for k in ("ci_push_run","pages_run","pages_deploy_job","pages_artifact")),
         "Proporciones historical Pages provenance mismatch")
    hashes=p["observed_bytes_sha256"]
    required=PROPORTIONS_STUDY_ASSETS
    if e1 is not None:
        need(hash_json(e1)==PROPORTIONS_E1_DIGEST and e1["authority"]=="NATIVE_PROPORTIONS_STUDY_E1_RECONCILED"
             and e1["scope"]==PROPORTIONS_SCOPE and e1["repository"]==SIM
             and e1["new_pass"]==0 and e1["exclusive_union_verified"] is False
             and e1["full_exam_enabled"] is False and proof["pages"]==e1["publication"]
             and proof["checkout"]==e1["checkout"]==e1["publication"]["marker"],"unreviewed Proporciones E1")
        hashes=e1["publication"]["assets"]
        required=(*required,"src/main.js","data/contractualPublished.js")
    for name in required:
        need(name in assets and hashlib.sha256(assets[name]).hexdigest()==hashes.get(name),
             "Proporciones selector dependency drift "+name)
    need(native.get("authority")=="PRODUCER_NATIVE_PUBLICATION_RECONCILED",
         "Proporciones native individual admissions unavailable")
    old={i:v for i,v in unique(native["records"]).items() if PROPORTIONS_PRIOR_ID.fullmatch(i)}
    need(len(old)==150 and all(HEX.fullmatch(v.get("content_hash","")) for v in old.values()),
         "Proporciones historical native cohort mismatch")
    active=unique(pages_json_export(assets["data/approvedProportions.js"],"PROPORTIONS_STUDY"))
    exclusive=unique(pages_json_export(assets["data/contractualPublished.js"],"EXCLUSIVE_BANK"))
    successors=unique(receipt["records"]);published=unique(p["records"])
    need(len(active)==150 and len(successors)==3 and set(successors)==set(published)
         and not set(successors)&set(old) and not set(active)&set(exclusive),
         "Proporciones active cohort mismatch")
    replaced={v["proposed_replacement_id"] for v in successors.values()}
    need(len(replaced)==3 and replaced<=set(old) and set(active)==(set(old)-replaced)|set(successors),
         "Proporciones selector substitution mismatch")
    counts=Counter();retained=Counter();pending=Counter();rows=[]
    for i,q in sorted(active.items()):
        level=q.get("level");fingerprint=hash_json(q)
        need(level in ADM_LEVELS and q.get("area")=="matematicas" and q.get("topic")=="Aritmética"
             and q.get("subtopic")=="Proporciones" and not q.get("candidateOnly") and not q.get("reviewStatus"),
             "Proporciones live scope mismatch "+i)
        counts[level]+=1
        if i in old:
            need(PROPORTIONS_PRIOR_ID.fullmatch(i).group(1)==level and fingerprint==old[i]["content_hash"],
                 "Proporciones retained hash mismatch "+i)
            retained[level]+=1
            rows.append({"id":i,"level":level,"content_hash":fingerprint,"status":"HISTORICAL_ADMISSION_RETAINED"})
            continue
        d=successors[i];v=published[i];prior=d["proposed_replacement_id"]
        need(q.get("bankRole")=="estudio" and d.get("bank_role")=="estudio" and d.get("level")==v.get("level")==level
             and PROPORTIONS_PRIOR_ID.fullmatch(prior).group(1)==level
             and d.get("semantic_status")=="REVIEW" and d.get("decision")=="ADJUDICATION_ACCEPTED_PENDING_CURRENT_PAIR_PUBLICATION"
             and d.get("oracle_status")=="VERIFIED" and d.get("teacher_status")=="PENDING" and d.get("empirical_status")=="NOT_RUN"
             and d.get("retirement_authorized") is False and re.fullmatch(r"[34]{8}",d.get("criteria_scores",""))
             and HEX.fullmatch(d.get("reviewed_content_hash",""))
             and d.get("proposed_live_content_hash")==v.get("content_hash")==fingerprint
             and v.get("previous_selector_id")==prior and v.get("positions")==50 and v.get("retained")==49,
             "Proporciones successor evidence mismatch "+i)
        pending[level]+=1
        rows.append({"id":i,"level":level,"content_hash":fingerprint,"status":"REVIEW",
                     "previous_selector_id":prior,"reviewed_content_hash":d["reviewed_content_hash"]})
    need(all(counts[l]==50 and retained[l]==49 and pending[l]==1 for l in ADM_LEVELS),
         "Proporciones selector strata mismatch")
    if e1 is not None:
        observed=unique(e1["records"])
        need(set(observed)==set(active) and all(observed[i]["content_hash"]==hash_json(q)
             and observed[i]["semantic_status"]=="PASS_SEMANTIC" for i,q in active.items())
             and set(unique(e1["admissions"]))==set(successors)
             and sorted(e1["retired_from_study_only"])==sorted(replaced),"Proporciones E1 selector mismatch")
        return {"authority":PROPORTIONS_STUDY_AUTHORITY,"status":"OBSERVED","checkout":checkout,
                "scope":PROPORTIONS_SCOPE,"active":150,"historical_admissions_retained":147,
                "successors_review":0,"native_successors_observed":3,"reported_e1":e1,
                "previous_selector_ids_inactive":sorted(replaced),"retirement_authorized":False,
                "records":e1["records"],"new_pass":0,"reuse_authorized":False,
                "exclusive_union_verified":False,"full_exam_enabled":False}
    return {"authority":PROPORTIONS_STUDY_AUTHORITY,"status":"OBSERVED","checkout":checkout,
            "scope":PROPORTIONS_SCOPE,"active":150,"historical_admissions_retained":147,
            "successors_review":3,"previous_selector_ids_inactive":sorted(replaced),
            "retirement_authorized":False,"records":rows,"new_pass":0,"reuse_authorized":False,
            "exclusive_union_verified":False,"full_exam_enabled":False,
            "historical_selector_publication":{"checkout":p["checkout"],"run":p["pages_run"],
                "artifact":p["pages_artifact"],"digest":p["pages_artifact_sha256"]},
            "limitations":"147 previously admitted identities still active; three observed successors remain REVIEW. No retirement, new PASS or certified union."}

def read_pages_pinned(checkout,get,path,blob):
    meta=get(SIM,"contents/"+path+"?"+urlencode({"ref":checkout}))
    need(meta.get("sha")==blob and meta.get("encoding")=="base64","unknown native Pages receipt revision")
    raw=base64.b64decode("".join(meta["content"].split()),validate=True)
    need(len(raw)<=MAX_BYTES and hashlib.sha1(("blob "+str(len(raw))+chr(0)).encode()+raw).hexdigest()==blob,
         "native Pages receipt blob mismatch")
    return decode_adm_receipt(raw)

def observe_exact_final_pages(checkout,ci_run,repo_id,get,fetch):
    """Authenticate the common current Pages artifact once for all consumers."""
    p=get(SIM,"actions/workflows/"+str(SIM_PAGES_WORKFLOW)+"/runs?"+urlencode(
        {"head_sha":checkout,"event":"workflow_run","branch":"main","per_page":100}))
    rows=[r for r in p["workflow_runs"] if r.get("head_sha")==checkout and r.get("head_branch")=="main"
          and r.get("workflow_id")==SIM_PAGES_WORKFLOW and r.get("event")=="workflow_run"
          and (r.get("repository") or {}).get("full_name")==SIM]
    need(p["total_count"]<=len(p["workflow_runs"]) and rows,"exact Pages run unavailable")
    run=max(rows,key=lambda r:(r["created_at"],r["id"]))
    need(run.get("status")=="completed" and run.get("conclusion")=="success" and run.get("run_attempt")==1,
         "exact Pages run pending or not successful")
    run_id=run["id"]
    need(type(run_id) is int and run_id>0,"invalid Pages run ID")
    jobs=get(SIM,f"actions/runs/{run_id}/attempts/1/jobs?per_page=100")
    need(jobs["total_count"]==len(jobs["jobs"]),"incomplete Pages jobs")
    def checked_job(name,steps):
        hits=[j for j in jobs["jobs"] if j.get("name")==name]
        need(len(hits)==1,"missing or ambiguous Pages job")
        j=hits[0]
        need(j.get("head_sha")==checkout and j.get("run_id")==run_id and j.get("run_attempt")==1
             and j.get("status")=="completed" and j.get("conclusion")=="success"
             and type(j.get("id")) is int and j["id"]>0,"Pages job provenance mismatch")
        for step in steps:
            s=[x for x in j["steps"] if x["name"]==step]
            need(len(s)==1 and s[0]["conclusion"]=="success","missing successful Pages step")
        return j["id"]
    build=checked_job("build",("Verificar revisión exacta y CI de main",
        "Proyectar Estudio de Célula con la evidencia de Repaso publicada","Verificar salida pública y registrar revisión","Preparar artefacto Pages"))
    deploy=checked_job("deploy",("Reconfirmar main y CI antes de publicar","Publicar revisión docente","Verificar SHA servido por GitHub Pages"))
    log=fetch(SIM,f"actions/jobs/{deploy}/logs").decode("utf-8")
    need(re.search(r"(?m)^.*Z Exact CI succeeded: deploy\.yml run "+str(ci_run)+" at "+checkout+r"\s*$",log)
         and re.search(r"(?m)^.*Z PAGES_SHA_VERIFICADO "+checkout+r" intento=[1-9][0-9]*\s*$",log),
         "exact Pages CI or served-marker log missing")
    p=get(SIM,f"actions/runs/{run_id}/artifacts?"+urlencode({"name":"github-pages","per_page":100}))
    need(p["total_count"]==len(p["artifacts"])==1,"missing or ambiguous Pages artifact")
    a=p["artifacts"][0];w=a["workflow_run"];artifact_id=a["id"]
    need(a.get("name")=="github-pages" and a.get("expired") is False and w.get("id")==run_id
         and w.get("head_sha")==checkout and w.get("repository_id")==repo_id
         and type(artifact_id) is int and artifact_id>0,"Pages artifact provenance mismatch")
    assets=read_cell_pages_assets(fetch(SIM,f"actions/artifacts/{artifact_id}/zip"),a["digest"],optional=(*PROPORTIONS_STUDY_ASSETS,"src/main.js"))
    need(get(SIM,"git/ref/heads/main")["object"]["sha"]==checkout,"head moved during Pages observation")
    return assets,{"ci_run":ci_run,"pages_run":run_id,"build_job":build,
        "deploy_job":deploy,"artifact_id":artifact_id,"digest":a["digest"],"attempt":1}

def observe_final_pages_scopes(checkout,ci_run,repo_id,get,fetch,native,*,e1=None):
    """One provider/ZIP read; independent material validation of each scope."""
    assets,provenance=observe_exact_final_pages(checkout,ci_run,repo_id,get,fetch)
    result={}
    specs=(
        ("cell_final_pages",CELL_PAGES_AUTHORITY,"NATURALES-01",
         lambda:reconcile_cell_pages_assets(assets,checkout,
             read_pages_pinned(checkout,get,CELL_C09_PROOF_PATH,CELL_C09_PROOF_BLOB),
             read_pages_pinned(checkout,get,CELL_C09_DECISION_PATH,CELL_C09_DECISION_BLOB))),
        ("proportions_study_pages",PROPORTIONS_STUDY_AUTHORITY,PROPORTIONS_SCOPE,
         lambda:reconcile_proportions_study_pages(assets,checkout,
             read_pages_pinned(checkout,get,PROPORTIONS_STUDY_RECEIPT_PATH,PROPORTIONS_STUDY_RECEIPT_BLOB),native,e1=e1,
             proof=read_pages_pinned(checkout,get,PROPORTIONS_E1_PATH,PROPORTIONS_E1_BLOB) if e1 is not None else None)),
    )
    for key,authority,scope,observe in specs:
        try:
            result[key]={**observe(),"provenance":provenance}
        except Exception as exc:
            result[key]={"authority":authority,"scope":scope,"checkout":checkout,
                "status":"REVIEW_REQUIRED","reason":provider_error_reason(exc),"new_pass":0}
    return result

def observe_final_cell_pages(checkout,ci_run,repo_id,get,fetch):
    # Backward-compatible direct Cell reader. Native batch uses shared observation.
    assets,provenance=observe_exact_final_pages(checkout,ci_run,repo_id,get,fetch)
    proof=read_pages_pinned(checkout,get,CELL_C09_PROOF_PATH,CELL_C09_PROOF_BLOB)
    decisions=read_pages_pinned(checkout,get,CELL_C09_DECISION_PATH,CELL_C09_DECISION_BLOB)
    return {**reconcile_cell_pages_assets(assets,checkout,proof,decisions),"provenance":provenance}


def cell_receipt_failure(reason=None):
    return {"status":"UNKNOWN","reason":reason or "Cell receipt sources unavailable",
            "product_pass":False,"new_pass":0,"reuse_authorized":False,"dispatch_authorized":False}


def multi_scope_exclusive_observation(queue,quotas,candidates,checkout,receipt,cell_sources,cell_sources_error=None):
    p=queue["exclusive_publication"]
    counts=p.get("by_scope")
    need(p.get("scope")=="MULTI_SCOPE" and isinstance(counts,dict)
         and set(counts)=={SCOPE,"NATURALES-01"}
         and counts[SCOPE]==24 and type(counts["NATURALES-01"]) is int
         and counts["NATURALES-01"]>=9
         and p.get("inventory")==p.get("semantic_pass")==sum(counts.values()),
         "unknown multi-scope projection")
    rows=unique(p["records"]);legacy=unique(queue["entries"]);other=unique(queue["published_native_admissions"]["records"])
    need(len(rows)==sum(counts.values()) and not set(rows)&(set(legacy)|set(other))
         and len({v["content_hash"] for v in rows.values()})==len(rows)
         and not {v["content_hash"] for v in rows.values()}&{v.get("content_hash") for v in [*legacy.values(),*other.values()]},
         "multi-scope overlap")
    ops=[v for v in rows.values() if v["id"] in candidates]
    need(len(ops)==24,"Operations subset missing")
    sub={**p,"scope":SCOPE,"inventory":24,"semantic_pass":24,"records":ops}
    old=exclusive_publication_observation({**queue,"exclusive_publication":sub},quotas,candidates,checkout,receipt)
    cell_rows=unique(queue["exclusive_cell_publication"]["records"])
    need(len(cell_rows)==counts["NATURALES-01"]
         and set(rows)==set(candidates)|set(cell_rows) and not set(candidates)&set(cell_rows),
         "exclusive scopes overlap or missing")
    if cell_sources is None:
        failure=cell_receipt_failure(cell_sources_error)
        return {**old,"by_scope":{SCOPE:old},"scope_complete":False,
                "cell_observation_status":failure,
                "additional_observation_status":{**failure,"unverified_records":len(cell_rows)},
                "limitations":"Operations only verified; Cell source receipt is unavailable or has dependency drift. No Cell PASS, no global bilateral exclusivity, no full form and no new PASS."}
    try:
        # Historical receipt proves only its own IDs. An appended native
        # cohort must not invalidate those IDs or inherit their acceptance.
        if counts["NATURALES-01"]>9:
            decisions,proof=cell_sources
            historical=set(unique(decisions["records"]))
            need(len(historical)==9 and historical<=set(cell_rows),"historical Cell subset missing")
            cell_projection=queue["exclusive_cell_publication"]
            need(cell_projection.get("inventory")==len(rows)
                 and cell_projection.get("operations_certified")==24
                 and cell_projection.get("cell_semantic_pass")==len(cell_rows)
                 and cell_projection.get("cell_pending")==0,"current Cell aggregate mismatch")
            historical_queue={**queue,
                "exclusive_publication":{**p,"records":ops+[rows[i] for i in sorted(historical)]},
                "exclusive_cell_publication":{**cell_projection,"inventory":33,"cell_semantic_pass":9,
                    "records":[cell_rows[i] for i in sorted(historical)]}}
            cell=cell_native_observation(historical_queue,quotas,checkout,decisions,proof)
            return {**old,"observed_native_admissions":24+cell["observed_native_admissions"],
                    "by_scope":{SCOPE:old,"NATURALES-01":cell},"scope_complete":False,
                    "additional_observation_status":{"status":"UNKNOWN","unverified_records":len(cell_rows)-9},
                    "strata":old["strata"]+cell["strata"],
                    "limitations":"Historical receipt subsets only; appended Cell records require independent receipt verification. No global bilateral exclusivity, full form or new PASS."}
        cell=cell_native_observation(queue,quotas,checkout,*cell_sources)
    except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        return {**old,"by_scope":{SCOPE:old},"scope_complete":False,
                "cell_observation_status":{"status":"UNKNOWN","reason":provider_error_reason(exc)},
                "limitations":"Operations only verified; Cell unavailable. No global bilateral exclusivity, full form or new PASS."}
    return {**old,"observed_native_admissions":33,"by_scope":{SCOPE:old,"NATURALES-01":cell},
            "scope_complete":True,"strata":old["strata"]+cell["strata"],
            "limitations":"Two verified native subsets; no global bilateral exclusivity, full form or new PASS."}


def adm_contract_observation(contract,queue,checkout=None,exclusive_receipt=None,cell_sources=None,cell_sources_error=None):
    """Separate contractual roles from shared legacy evidence. No new admissions."""
    quotas=adm_contract_strata(contract)
    result={"authority":"CONTRACTUAL_TARGETS_OBSERVATION_ONLY","contract":"ADM-SIM-EXAM-001@1.0",
            "contract_sha256":ADM_CONTRACT_SHA256,"strata":len(quotas),
            "targets":dict(ADM_TARGETS),"combined_target":55800,
            "estudio":{"target":13500,"certified":None,"confirmed_minimum":None},
            "simulacro":{"target":1800,"certified":None,"confirmed_minimum":None,
                         "forms_per_level":5,"questions_per_form":120,"duration_minutes":170,
                         "published_forms_verified":False},
            "combined_certified":None,"combined_percentage":None,"exclusive_identity_verified":False,
            "legacy_admissions_not_counted":queue.get("macro",{}).get("published_semantic_pass"),
            "limitations":"Shared historical publication is not an exclusive contractual bank. No transfer of PASS."}
    candidate=queue.get("exclusive_exam")
    if candidate is None:return result
    need(candidate.get("authority")=="NATIVE_EXCLUSIVE_DOSSIERS_NO_PASS" and
         candidate.get("repository")==SIM and candidate.get("new_pass")==0 and
         candidate.get("activation_authorized") is False,"unsupported exclusive exam evidence")
    rows=unique(candidate["records"])
    need(candidate.get("inventory")==candidate.get("review")==len(rows),"exclusive review inventory mismatch")
    counts={};seen=set()
    for i,row in rows.items():
        scope=row["scope"];key=tuple(scope.get(k) for k in ("area","topic","subtopic","level"))
        need(key in quotas and row.get("bank_role")=="simulacro" and
             row.get("semantic_status")=="REVIEW" and HEX.fullmatch(row.get("content_hash","")),
             "invalid exclusive candidate identity or status")
        c=row["criteria"]
        need(set(c)==set("ABCDEFGH") and c["B"].get("oracle_status")=="VERIFIED"
             and all(c[k].get("status")=="ASSESSED_SUFFICIENT" and type(c[k].get("score")) is int
                     and 3<=c[k]["score"]<=4 for k in "ABCDEFG")
             and c["H"].get("status")=="PARTIAL" and row.get("pending")==["H"],
             "exclusive candidate criteria mismatch")
        counts[key]=counts.get(key,0)+1
    need(candidate.get("verified_B")==candidate.get("criteria_A_G")==candidate.get("partial_H")==len(rows),
         "exclusive candidate aggregate mismatch")
    for d in candidate["distributions"]:
        level=d["level"];forms=d["forms"]
        need(level in ADM_LEVELS and isinstance(forms,list) and len(forms)==5,"invalid candidate reservations")
        ids=[i for form in forms for i in form]
        need(len(ids)==len(set(ids))==d["distinct"] and not seen.intersection(ids)
             and all(i in rows and rows[i]["scope"]["level"]==level for i in ids),"candidate reservation mismatch")
        seen.update(ids)
    need(seen==set(rows),"unreserved exclusive candidate")
    need(all(n<=quotas[key] for key,n in counts.items()),"candidate stratum over contract")
    result["simulacro"]["candidate_review"]={"inventory":len(rows),"verified_B":len(rows),"partial_H":len(rows),
        "reserved_candidate_positions":len(seen),"scope":"CANDIDATE_ONLY_NOT_COMPLETE_FORMS",
        "strata":[dict(zip(("area","topic","subtopic","level"),k))|{"target":quotas[k],"review":n}
                  for k,n in sorted(counts.items())]}
    if "exclusive_publication" in queue:
        result["simulacro"]["native_publication"]=(multi_scope_exclusive_observation(queue,quotas,rows,checkout,exclusive_receipt,cell_sources,cell_sources_error)
            if queue["exclusive_publication"].get("scope")=="MULTI_SCOPE" else
            exclusive_publication_observation(queue,quotas,rows,checkout,exclusive_receipt))
    return result


def proportions_source(repo,checkout,get):
    """Read the exact, producer-pinned individual A-G receipt at the observed checkout."""
    need(repo==SIM and SHA.fullmatch(checkout),"invalid proportions source checkout")
    meta=get(repo,"contents/"+PROPORTIONS_RECEIPT_PATH+"?"+urlencode({"ref":checkout}))
    need(meta.get("sha")==PROPORTIONS_RECEIPT_BLOB and meta.get("encoding")=="base64",
         "unrecognized proportions source receipt")
    raw=base64.b64decode("".join(meta["content"].split()),validate=True)
    need(len(raw)<=MAX_BYTES and hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==PROPORTIONS_RECEIPT_BLOB,
         "proportions source blob mismatch")
    return json.loads(raw)


def native_sim_publication(queue,all_rows,projection,proportions_projection=None,proportions_receipt=None):
    """Reconcile producer-native published IDs with the exact build projection.
    Advisory: trusts authenticated successful producer CI, does not grant PASS.
    Preserve source-bank identity scope for bilateral screen and pace history.
    """
    p=queue.get("published_native_admissions")
    if p is None:
        return None
    need(isinstance(p,dict) and p.get("authority") in ("NATIVE_PUBLICATION_PENDING","NATIVE_PUBLISHED_SEMANTIC_ADMISSION"),"unsupported native publication authority")
    need(isinstance(projection,dict) and projection.get("authority")=="REVIEWED_ACTIVATION_BUILD_NO_SEMANTIC_PASS" and projection.get("new_pass")==0,"missing exact native build projection")
    operations=unique(projection["ids"])
    need(projection.get("source_inventory")==len(all_rows) and
         projection.get("live_inventory")==len(all_rows)+len(operations),
         "native first projection inventory mismatch")
    proportions={}
    if proportions_projection is not None:
        need(isinstance(proportions_projection,dict) and
             proportions_projection.get("authority")=="REVIEWED_ACTIVATION_BUILD_NO_SEMANTIC_PASS" and
             proportions_projection.get("scope")=="Proporciones" and
             proportions_projection.get("new_pass")==0,
             "invalid second native build projection")
        proportions=unique(proportions_projection["ids"])
        need(not set(operations).intersection(proportions),"overlapping native build cohorts")
    source={}
    if proportions:
        need(isinstance(proportions_receipt,dict) and
             proportions_receipt.get("authority")=="OBSERVED_INDIVIDUAL_PROPORTIONS_AG_H_NO_PASS" and
             proportions_receipt.get("repository")==SIM and proportions_receipt.get("scope")=="Proporciones" and
             proportions_receipt.get("criteria_revision")=="7.10" and proportions_receipt.get("new_pass")==0,
             "missing or incompatible proportions individual receipt")
        source=unique(proportions_receipt["records"])
        need(set(source)==set(proportions),"proportions source cohort mismatch")
    build=operations | proportions
    records=unique(p["records"])
    need(set(build)==set(records) and not set(records).intersection(all_rows),"native publication ID mismatch")
    n=len(build);active=len(all_rows)+n
    need(p.get("inventory")==active and p.get("activated")==n,"native publication inventory mismatch")
    macro=queue["macro"];accepted=[]
    for i,r in records.items():
        b=build[i]
        need(HEX.fullmatch(b["live_content_hash"]) and HEX.fullmatch(b["reviewed_content_hash"]) and r.get("content_hash")==b["live_content_hash"],"native content hash mismatch")
        need(r["semantic_status"] in ("REVIEW","PASS_SEMANTIC"),"unsupported native row status")
        if r["semantic_status"]=="REVIEW":
            need(p["authority"]=="NATIVE_PUBLICATION_PENDING","unresolved native publication")
            continue
        need(p["authority"]=="NATIVE_PUBLISHED_SEMANTIC_ADMISSION" and r.get("reviewed_content_hash")==b["reviewed_content_hash"] and r.get("criteria_revision")=="7.10" and r.get("oracle_status")=="VERIFIED" and r.get("teacher_status")=="PENDING" and r.get("empirical_status")=="NOT_RUN","native admission status mismatch")
        criteria=r.get("criteria",{})
        need(set(criteria)==set("ABCDEFGH") and all(x.get("status")=="ASSESSED_SUFFICIENT" and type(x.get("score")) is int and 3<=x["score"]<=4 and isinstance(x.get("reason"),str) and x["reason"].strip() for x in criteria.values()) and criteria["B"].get("oracle_status")=="VERIFIED","native admission criteria incomplete")
        if i in proportions:
            # Native R183 stores A/D/F as individual reasoned adjudications in the
            # pinned receipt (not embedded evidence arrays); G is a structured map.
            original=source[i]
            need(original.get("content_hash")==b["reviewed_content_hash"] and
                 original.get("criteria")=={k:criteria[k] for k in "ABCDEFG"},
                 "proportions individual criteria/source mismatch")
            need(all(isinstance(criteria[k].get("evidence"),list) and criteria[k]["evidence"] for k in "BCEH"),
                 "proportions criterion evidence incomplete")
            g=criteria["G"].get("evidence")
            need(isinstance(g,dict) and all(g.get(k)==[] for k in
                 ("local_exact","local_compound","bilateral_exact","bilateral_compound","bilateral_near")),
                 "proportions G evidence incomplete")
            d=g.get("distribution",{})
            need(d.get("level") in ("basico","intermedio","avanzado") and
                 all(d.get(k)==v for k,v in (("forms",5),("distinct",50),("families",5),("per_session_family",2))),
                 "proportions G distribution mismatch")
        else:
            need(all(x.get("evidence") for x in criteria.values()),"native admission criterion evidence incomplete")
        pub=r.get("publication",{})
        need(SHA.fullmatch(pub.get("checkout","")) and all(type(pub.get(k)) is int and pub[k]>0 for k in ("run","job")) and re.fullmatch(r"dep-[a-z0-9]+",pub.get("deploy","")),"native publication provenance missing")
        accepted.append({"id":i,"content_hash":b["live_content_hash"],"publication":pub})
    n_pass=len(accepted)
    if proportions_projection is not None:
        ids={r["id"] for r in accepted}
        by_scope=p.get("by_scope")
        need(isinstance(by_scope,dict) and set(by_scope)=={"Operaciones","Proporciones"} and
             all(type(v) is int for v in by_scope.values()) and
             by_scope=={"Operaciones":len(ids.intersection(operations)),
                        "Proporciones":len(ids.intersection(proportions))},
             "native publication scope totals mismatch")
    else:
        need("by_scope" not in p or p["by_scope"]=={"Operaciones":n_pass},
             "native publication scopes require their build projections")
    need(n_pass==p.get("semantic_pass")==macro.get("published_semantic_pass") and macro.get("active_inventory")==active and macro.get("published_pending_admission")==n-n_pass,"native admission totals mismatch")
    return {"authority":"PRODUCER_NATIVE_PUBLICATION_RECONCILED","source_inventory":len(all_rows),"active_inventory":active,"activated":n,"semantic_pass":n_pass,"review":active-n_pass,"records":sorted(accepted,key=lambda r:r["id"]),"identity_scope":"PUBLISHED_NATIVE_ADMISSIONS_ONLY; LEGACY_BILATERAL_SCREEN_UNCHANGED"}

def sim_macro(queue,all_rows,baseline,checkout,projection=None,proportions_projection=None,proportions_receipt=None,*,isolate_native=False,native_source_error=None):
    """Reconcile native strata and candidate capacity; no independent exam replay."""
    base={"status":"UNKNOWN","denominator":None,"inventory_observed":len(all_rows),
          "certified_in_observed_inventory":0,"review_in_observed_inventory":len(all_rows),
          "scope":"LEGACY_SHARED_INVENTORY_NOT_CONTRACTUAL_BANK",
          "reason":"Legacy inventory has no single contractual denominator; Estudio and Simulacro targets are reported separately."}
    raw=queue.get("macro")
    if raw is None:
        return base | {"native_macro_status":"UNKNOWN","candidate_capacity":None}
    need(raw.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE"
         and all(k in raw and raw[k] is None for k in ("approved_bank_target","global_completion","remaining_to_target"))
         and raw.get("official_form")=={"questions":120,"minutes":170},"unsupported Sim macro contract")
    need(baseline.get("schema")==1 and baseline.get("checkout")==checkout
         and baseline.get("status")=="BASELINE_REVIEW" and baseline.get("certificationTransfer") is False
         and type(baseline.get("semanticPass")) is int and baseline["semanticPass"]==0
         and baseline.get("records")==len(all_rows) and baseline.get("duplicateIds")==[],
         "Sim baseline identity/authority mismatch")
    need(all(type(raw.get(k)) is int and raw[k]==v for k,v in
             (("inventory",len(all_rows)),("review",len(all_rows)),("semantic_pass",0))),
         "Sim macro totals mismatch")
    keys=("area","topic","subtopic","level")
    signals={"collision_ids":"STIMULUS_COLLISION","structural_ids":"STRUCTURAL_REVIEW",
             "cosmetic_ids":"COSMETIC_REFRAME"}
    strata={};unmapped=0
    for item in all_rows.values():
        scope=tuple(item.get(k) for k in keys)
        need(all(k is None or isinstance(k,str) for k in scope),"invalid Sim scope")
        unmapped+=int(any(not isinstance(k,str) or not k.strip() for k in scope))
        reasons=item.get("reasons")
        need(isinstance(reasons,list) and all(isinstance(r,str) for r in reasons),"invalid Sim reason list")
        row=strata.setdefault(scope,dict(zip(keys,scope)) |
            {"inventory":0,"review":0,"semantic_pass":0,"collision_ids":0,
             "structural_ids":0,"cosmetic_ids":0,"numeric_reuse":0})
        row["inventory"]+=1;row["review"]+=1
        for k,signal in signals.items():row[k]+=int(signal in reasons)
        row["numeric_reuse"]+=int(item["technical_check"]=="REUSE_VERIFIED_CHECK")
    need(type(raw.get("unmapped_ids")) is int and raw["unmapped_ids"]==unmapped,
         "Sim macro unmapped mismatch")
    native=raw["strata"];need(isinstance(native,list) and len(native)==len(strata),"Sim strata count mismatch")
    seen=set()
    for row in native:
        scope=tuple(row[k] for k in keys)
        need(scope in strata and scope not in seen and row==strata[scope]
             and all(type(row[k]) is int for k in row if k not in keys),"Sim stratum mismatch")
        seen.add(scope)
    need(seen==set(strata),"Sim strata incomplete")
    def groups(field,signal):
        source=baseline[field];need(isinstance(source,list),"invalid Sim identity groups")
        members=set()
        for group in source:
            ids=group["ids"]
            need(isinstance(ids,list) and len(ids)>=2 and all(isinstance(i,str) for i in ids)
                 and len(set(ids))==len(ids) and set(ids)<=set(all_rows)
                 and not members.intersection(ids),"invalid or overlapping Sim identity group")
            members.update(ids)
        need(members=={i for i,r in all_rows.items() if signal in r["reasons"]},"Sim identity reason mismatch")
        return len(source),len(members)
    collisions,collision_ids=groups("stimulusCollisions","STIMULUS_COLLISION")
    structural,structural_ids=groups("structuralReview","STRUCTURAL_REVIEW")
    distinct=baseline["distinctStimuli"]
    need(type(distinct) is int and distinct==len(all_rows)-collision_ids+collisions,
         "Sim distinct stimulus count mismatch")
    counts=queue["counts"]
    need(counts.get("collision_ids")==collision_ids and counts.get("structural_ids")==structural_ids
         and counts.get("reuse_checks")==sum(r["numeric_reuse"] for r in strata.values()),
         "Sim diagnostic totals mismatch")
    capacity=raw["candidate_capacity"]
    quotas={"espanol":30,"matematicas":30,"naturales":20,"sociales":20,"blandas":20}
    levels={"basico","intermedio","avanzado"}
    need(isinstance(capacity,list) and capacity==baseline["capacity"] and len(capacity)==len(levels),
         "Sim native capacity mismatch")
    seen=set();safe=[]
    for row in capacity:
        level=row["level"];forms=row["forms"];n=row["distinctQuestions"];block=row["block"]
        need(level in levels and level not in seen and type(forms) is int and 0<=forms<=20
             and type(n) is int and n==120*forms and n<=distinct,"invalid Sim capacity record")
        seen.add(level)
        for area,quota in quotas.items():
            need(forms*quota<=sum(r["inventory"] for r in strata.values() if r["area"]==area and r["level"]==level),
                 "Sim candidate capacity exceeds available area")
        need((forms==20 and block is None) or
             (forms<20 and isinstance(block,dict) and block.get("area") in set(quotas)|{"historial"}
              and isinstance(block.get("reason"),str) and bool(block["reason"].strip())),
             "Sim capacity stop reason missing")
        safe.append({"level":level,"forms":forms,"distinctQuestions":n,
                     "block":None if block is None else {"area":block["area"],"reason":block["reason"]}})
    # The legacy baseline above has its own checked identity and strata.
    # A failure confined to a native admission receipt cannot erase it.
    # Strict callers still reject invalid native evidence outright.
    try:
        need(native_source_error is None,"native source receipt unavailable")
        published=native_sim_publication(queue,all_rows,projection,proportions_projection,proportions_receipt)
        if published is not None:
            base.update(inventory_observed=published["active_inventory"],certified_in_observed_inventory=published["semantic_pass"],review_in_observed_inventory=published["review"],native_published=published)
        base["native_publication_status"]={"status":"RECONCILED" if published is not None else "NOT_DECLARED",
                                          "certification_transfer":False}
    except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        if not isolate_native:raise
        # No native totals, accepted IDs, or current-bank zero are inferred.
        base.update(inventory_observed=None,certified_in_observed_inventory=None,
                    review_in_observed_inventory=None,
                    native_publication_status={"status":"UNKNOWN","reason":native_source_error or provider_error_reason(exc),
                                               "certification_transfer":False})
    base["legacy_inventory_observed"]=len(all_rows)
    base["legacy_semantic_pass_observed"]=0
    return base | {"native_macro_status":"PRODUCER_STRATA_RECONCILED",
            "strata_count":len(strata),"unmapped_ids":unmapped,
            "distinct_stimuli":distinct,"stimulus_collision_groups":collisions,
            "collision_ids":collision_ids,"structural_review_groups":structural,"structural_ids":structural_ids,
            "numeric_reuse":sum(r["numeric_reuse"] for r in strata.values()),
            "candidate_capacity":safe,"official_form":{"questions":120,"minutes":170},
            "capacity_authority":"SEEDED_NATIVE_CANDIDATE_NOT_CERTIFIED_NOT_MAXIMUM",
            "independent_exam_replay_verified":False,"cross_level_originality_verified":False}


def project(repo,sha,files,provenance,*,isolate_native=False,native_source_error=None):
    identity=identity_index(files["phuma-pair-operations-index.json"],repo,sha)
    if repo==PLAY:
        queue=files["qa-rdg-work-queue.json"]
        fronts=[f for f in queue["fronts"] if f["block_id"]==SCOPE]
        need(len(fronts)==1,"missing or duplicate P2 front")
        front=fronts[0]; rows=unique(front["entries"]); c=front["counts"]
        need(set(rows)==set(identity) and len(rows)==450,"Play identity/queue cohort mismatch")
        need(c["selected"]==len(rows) and c["new_pass"]==0,"unexpected Play counts")
        accepted=[]
        for i,r in rows.items():
            need(r["queue"] in ("EVIDENCIA_VIGENTE","REVALIDACION","REVISION_SEMANTICA"),"unknown Play queue state")
            need(isinstance(r.get("content_sha256"),str) and HEX.fullmatch(r["content_sha256"]),"invalid content digest")
            if r["queue"]=="EVIDENCIA_VIGENTE":
                need(r["content_sha256"]==r["live_content_sha256"] and not r["reasons"] and r["ledger"],"inconsistent current evidence")
                accepted.append(i)
        need(c["reusable"]==len(accepted) and c["registered_pass"]>=len(accepted) and c["review"]+c["revalidation"]+c["reusable"]==len(rows),"Play count mismatch")
        extra={"registered_pass":c["registered_pass"],"revalidation":c["revalidation"],"review":c["review"]}
        macro=play_macro(queue,accepted,sha)
    else:
        queue=files["phuma-certification-continuity.json"]
        need(queue.get("checkout")==sha and queue.get("schema")==1 and queue.get("semanticPromotionAuthorized") is False,"Sim queue checkout/schema mismatch")
        all_rows=unique(queue["entries"]); c=queue["counts"]
        need(c["selected"]==len(all_rows) and c["semantic_pass"]==0 and all(r["semantic_status"]=="REVIEW" for r in all_rows.values()),"unsupported Sim semantic ledger; review new schema")
        rows={i:r for i,r in all_rows.items() if (r.get("area"),r.get("topic"),r.get("subtopic"))==("matematicas","Aritmética","Operaciones")}
        need(set(rows)==set(identity),"Sim identity/queue cohort mismatch")
        accepted=[]
        extra={"registered_pass":0,"review":len(rows),"numeric_checks_reusable":sum(r["technical_check"]=="REUSE_VERIFIED_CHECK" for r in rows.values()),"numeric_checks_not_semantic":True}
        macro=sim_macro(queue,all_rows,files["phuma-pair-baseline.json"],sha,files.get("adm-r146-live-projection.json"),files.get("adm-r184-live-projection.json"),files.get("proportions_individual_receipt"),isolate_native=isolate_native,native_source_error=native_source_error)
    return {"repository":repo,"scope":SCOPE,"criterion":"PASS_SEMANTIC","checkout":sha,
            "cohort_sha256":hash_json({"scope":SCOPE,"criterion":"PASS_SEMANTIC","repository":repo,"ids":sorted(rows)}),
            "denominator":len(rows),"accepted_ids":sorted(accepted),"counts":extra,
            "identity_revision":IDENTITY,"identity":list(identity.values()),"provenance":provenance,"macro":macro}


# STEM-05: consume already executed native criterion receipts in the existing
# observation. Scope is a technical subcheck, never the semantic B decision.
# The historical source is exact and explicitly reviewed; a different source
# needs its own provenance review rather than a general PR/checkout exception.
NUMERIC_CHECK="B.numeric_unique_key.v1"
NUMERIC_SOURCE={"run_id":46118505409,"job_id":140897572511,
                "head":"a63c9f303124b82747b46857851e996dd5d5acc0",
                "checkout":"c50575b87af40857f6d9d5fef60174ed76273b2f",
                "tree":"5b5e77f0fbfca03459d073638c58ff97268e1de2",
                "parents":["d95736013af539bf392aa927354213f7f0476b89",
                           "a63c9f303124b82747b46857851e996dd5d5acc0"]}
CRITERION_BATCH_AUTHORITY="NATIVE_CRITERION_RECEIPT_PLANNING_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
NUMERIC_FIELDS=("id","check","content_hash","check_hash","dependencies")

def numeric_log_records(raw,checkout):
    need(isinstance(raw,bytes) and SHA.fullmatch(checkout),"invalid numeric log identity")
    lines=[re.sub(r"\x1b\[[0-9;]*m","",re.sub(r"^\ufeff?\d{4}-\d{2}-\d{2}T\S+Z ","",x)).strip()
           for x in raw.decode("utf-8").splitlines()]
    checkouts=[lines[i+1] for i,x in enumerate(lines[:-1]) if x=="[command]/usr/bin/git log -1 --format=%H"]
    need(checkouts==[checkout],"numeric execution checkout not witnessed")
    observations=[]
    for i,line in enumerate(lines):
        if not line.startswith("# PHUMA_EXECUTED_CHECKS "):continue
        data=decode_adm_receipt(line[len("# PHUMA_EXECUTED_CHECKS "):])
        need(data["checkout"]==checkout and isinstance(data["records"],list)
             and bool(data["records"]),"numeric log receipt checkout/cohort mismatch")
        # The actual TAP test must succeed; an emitted JSON record alone is
        # not an execution receipt.
        need(i+2<len(lines) and lines[i+1]=="# Subtest: Motor matemático v2: 270 reactivos con resultado comprobado de manera independiente"
             and re.fullmatch(r"ok \d+ - Motor matemático v2: 270 reactivos con resultado comprobado de manera independiente",lines[i+2]),
             "numeric native test not observed successful")
        rows=unique(data["records"])
        for row in rows.values():
            need(set(row)==set(NUMERIC_FIELDS) and row["check"]==NUMERIC_CHECK
                 and all(isinstance(row[k],str) and HEX.fullmatch(row[k]) for k in NUMERIC_FIELDS[2:]),
                 "invalid numeric log row")
        observations.append(rows)
    need(bool(observations) and all(rows==observations[0] for rows in observations),
         "missing or contradictory numeric executions")
    return observations[0]

def numeric_receipt_batch(ledger,previous,current,queue,checkout):
    """Use exact old and new execution records and the live native index.
    Changes to content outside the numeric fingerprint do not create semantic
    approval. Missing or incompatible receipts are isolated by ID.
    """
    need(ledger.get("schema")==1 and queue.get("checkout")==checkout
         and queue.get("semanticPromotionAuthorized") is False,"numeric batch authority mismatch")
    stored=unique(ledger["receipts"]);live=unique(queue["entries"])
    need(set(stored)==set(previous),"historical numeric cohort mismatch")
    rows=[]
    for i,receipt in stored.items():
        need(receipt.get("repository")==SIM and receipt.get("checkout")==NUMERIC_SOURCE["checkout"]
             and receipt.get("run_id")==NUMERIC_SOURCE["run_id"] and receipt.get("job_id")==NUMERIC_SOURCE["job_id"]
             and receipt.get("status")=="VERIFIED_CHECK" and receipt.get("result")=="success"
             and receipt.get("evidence_kind")=="E1_CI_EXECUTED_NUMERIC_CHECK"
             and {k:receipt.get(k) for k in NUMERIC_FIELDS}==previous[i],"historical numeric receipt not authenticated")
        entry=live.get(i);observed=current.get(i)
        bound=bool(entry and observed and entry.get("content_hash")==observed["content_hash"]
                   and entry.get("check_hash")==observed["check_hash"]
                   and entry.get("semantic_status")=="REVIEW")
        same=bound and all(receipt[k]==observed[k] for k in ("check","check_hash","dependencies"))
        if same and entry.get("technical_check")=="REUSE_VERIFIED_CHECK":
            action="PRESERVE_MATCHED_NUMERIC_SUBCHECK"
        elif bound and not same:
            action="REVIEW_CHANGED_NUMERIC_INPUT"
        else:
            action="REVIEW_UNBOUND_NUMERIC_RECEIPT"
        rows.append({"id":i,"action":action,"historical_content_hash":receipt["content_hash"],
                     "current_content_hash":observed["content_hash"] if bound else None,
                     "historical_check_hash":receipt["check_hash"],
                     "current_check_hash":observed["check_hash"] if bound else None,
                     "historical_dependencies":receipt["dependencies"],
                     "current_dependencies":observed["dependencies"] if bound else None,
                     "content_changed":receipt["content_hash"]!=observed["content_hash"] if bound else None})
    return {"status":"NATIVE_NUMERIC_RECEIPTS_RECONCILED","authority":CRITERION_BATCH_AUTHORITY,
            "repository":SIM,"checkout":checkout,"criterion":NUMERIC_CHECK,
            "counts":dict(Counter(x["action"] for x in rows)),"records":rows,
            "unreviewed_current_ids":sorted(set(current)-set(stored)),
            "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False,
            "residual":["complete_effective_dependency_graph","local_criterion_adjudication",
                        "other_semantic_criteria_and_cohorts"]}


# Native consumer introduced by PAA #276. Review current execution and its
# actual downstream routing, not a new semantic ledger or a synthetic B.
NUMERIC_NATIVE_AUTHORITY="HISTORICAL_SOURCE_REVIEW_ONLY_NO_NEW_PASS_NO_NEW_REUSE_NO_DISPATCH"
NUMERIC_CONSUMER_AUTHORITY="NATIVE_NUMERIC_CONSUMER_RECONCILIATION_ONLY"
NUMERIC_B_SOURCES={
    "./operations-adjudication.mjs":"qa/certification/operations-adjudication.mjs",
    "../../tests/operationsR1-oracle.mjs":"tests/operationsR1-oracle.mjs",
    "./MAT-ARIT-01-objective-map.json":"qa/certification/MAT-ARIT-01-objective-map.json",
}

def numeric_consumer_projection(queue,ledger,batch,source_hashes):
    """Reconcile the exact historical subcheck, independently produced B
    evidence, and the current task for each ID. Never grant semantic PASS,
    new REUSE, or equivalence of the entire execution environment.
    """
    checkout=batch["checkout"]
    review=queue.get("native_numeric_source_review")
    base={"authority":NUMERIC_CONSUMER_AUTHORITY,"repository":SIM,"checkout":checkout,
          "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}
    if review is None:
        return base|{"status":"LEGACY_INDEX_NO_NATIVE_SOURCE_REVIEW"}
    need(queue.get("checkout")==checkout and review.get("authority")==NUMERIC_NATIVE_AUTHORITY
         and type(review.get("new_pass")) is int and review["new_pass"]==0
         and review.get("reuse_authorized") is False and review.get("dispatch_authorized") is False,
         "numeric native source-review authority mismatch")
    source=review["reviewed_source"]
    need(source.get("repository")==SIM and all(source.get(k)==NUMERIC_SOURCE[k] for k in ("checkout","run_id","job_id"))
         and source.get("reviewed_ledger_blob")==batch["current_source"]["ledger_blob"]
         and source.get("coordinator_review")=="https://github.com/c2melendez/Academia_Play/actions/runs/49466266364",
         "numeric source-review identity mismatch")
    saved=unique(ledger["receipts"]);observations=unique(review["records"]);reconciled=unique(batch["records"])
    entries=unique(queue["entries"])
    need(set(saved)==set(observations)==set(reconciled) and set(saved)<=set(entries)
         and review["counts"]==dict(Counter(x["action"] for x in observations.values())),
         "numeric source-review cohort/count mismatch")
    dossier=queue["adjudication"];plan=queue["production_batches"]
    need(dossier.get("authority")=="DOSSIER_ASSEMBLY_ONLY_NO_PASS_NO_REUSE"
         and dossier.get("routing_authority")=="CURRENT_NATIVE_ROUTING_ONLY_NO_PASS_NO_REUSE"
         and dossier.get("repository")==SIM and dossier.get("criteria_revision")=="7.11"
         and type(dossier.get("new_pass")) is int and dossier["new_pass"]==0
         and dossier.get("activation_authorized") is False
         and plan.get("authority")=="WORK_BATCHES_ONLY_NO_PASS_NO_REUSE"
         and type(plan.get("new_pass")) is int and plan["new_pass"]==0,
         "numeric native consumer authority mismatch")
    dossiers=unique(dossier["records"])
    tasks={}
    for group in plan["batches"]:
        criteria=group["criteria"]
        need(isinstance(criteria,list) and len(set(criteria))==len(criteria)
             and set(criteria)<=set("ABCDEFGH"),"invalid native batch criteria")
        for item in group["items"]:
            i=item["id"]
            need(i not in tasks,"duplicate native task")
            tasks[i]=(group,item)
    need(set(entries)==set(dossiers)==set(tasks) and plan["unique_ids"]==dossier["inventory"]==len(entries),
         "incomplete numeric native consumer inventory")
    need(isinstance(source_hashes,dict) and set(source_hashes)==set(NUMERIC_B_SOURCES)
         and all(isinstance(x,str) and HEX.fullmatch(x) for x in source_hashes.values()),
         "numeric independent source hashes unavailable")
    rows=[]
    for i,receipt in saved.items():
        observed=observations[i];e=entries[i];old=reconciled[i];d=dossiers[i];g,item=tasks[i]
        need(observed.get("receipt_sha256")==hash_json(receipt)
             and observed.get("content_hash")==e["content_hash"]==d["content_hash"]==item["content_sha256"]
             and observed.get("check_hash")==e["check_hash"]
             and e.get("semantic_status")==d.get("semantic_status")=="REVIEW"
             and d.get("criteria_revision")=="7.11","numeric consumer identity mismatch: "+i)
        need(json.loads(g["scope"])==[e[k] for k in ("area","topic","subtopic","level")],
             "numeric consumer task scope mismatch: "+i)
        stale=d["stale_criteria"];pending=d["pending"];insufficient=d["insufficient"]
        need(all(isinstance(x,list) and len(set(x))==len(x) and set(x)<=set("ABCDEFGH")
                 for x in (stale,pending,insufficient)) and set(d["criteria"])==set("ABCDEFGH"),
             "numeric consumer rubric inventory mismatch: "+i)
        need("B" not in stale or "B" in pending,"stale numeric B omitted from pending work")
        if e["technical_check"]=="REVALIDATE_CHECK":
            need("B" in stale and g["stage"] in ("REVALIDATE","RESOLVE_BLOCKERS","REPAIR"),
                 "stale numeric receipt escaped current native routing")
        preserved=(old["action"]=="PRESERVE_MATCHED_NUMERIC_SUBCHECK" and
                   observed.get("source_review")=="EXACT_REVIEWED_HISTORICAL_RECEIPT" and
                   observed.get("action")=="PRESERVE_LEGACY_PARTIAL_B" and
                   e["technical_check"]=="REUSE_VERIFIED_CHECK")
        # Any other state stays REVIEW; do not fabricate a semantic decision
        # or extrapolate the reviewed B evaluator to new IDs.
        if not preserved:
            rows.append({"id":i,"action":"REVIEW_NATIVE_SOURCE_OR_IMPACT",
                         "content_hash":e["content_hash"],"native_stage":g["stage"],
                         "pending_criteria":pending,"task_criteria":g["criteria"]})
            continue
        b=d["criteria"]["B"]
        witness=b.get("evidence")
        verified=(b.get("status")=="ASSESSED_SUFFICIENT" and b.get("oracle_status")=="VERIFIED"
                  and type(b.get("score")) is int and 3<=b["score"]<=4
                  and isinstance(b.get("reason"),str) and bool(b["reason"].strip())
                  and isinstance(witness,list) and len(witness)==1
                  and witness[0].get("content_hash")==e["content_hash"]
                  and witness[0].get("source")==NUMERIC_B_SOURCES["./operations-adjudication.mjs"]
                  and witness[0].get("provenance")==source_hashes)
        if verified:
            need("B" not in pending and "B" not in insufficient and "B" not in stale,
                 "independent numeric B contradicts native routing")
        if g["stage"]=="COMPLETE_CRITERIA":
            need(d["decision"]=="COMPLETE_CRITERIA" and not stale and not insufficient
                 and g["criteria"]==sorted(pending) and bool(pending),
                 "numeric completion task disagrees with native rubric")
        # Expose no automatic adjudication candidate, even if other criteria
        # eventually become sufficient. The native contract remains in charge.
        action=("PRESERVE_INDEPENDENT_B_COMPLETE_REMAINING"
                if verified and g["stage"]=="COMPLETE_CRITERIA" else "REVIEW_INDEPENDENT_B_OR_ROUTE")
        rows.append({"id":i,"action":action,"content_hash":e["content_hash"],
                     "native_stage":g["stage"],"pending_criteria":pending,"task_criteria":g["criteria"]})
    ready=[r for r in rows if r["action"]=="PRESERVE_INDEPENDENT_B_COMPLETE_REMAINING"]
    return base|{"status":"NATIVE_SOURCE_DOSSIER_TASK_RECONCILED","records":rows,
                 "counts":dict(Counter(r["action"] for r in rows)),
                 "remaining_criterion_counts":dict(Counter(k for r in ready for k in r["pending_criteria"])),
                 "source_hashes":source_hashes,"native_inventory":len(entries),
                 "residual":["complete_transitive_effective_inputs","runtime_equivalence","semantic_admission_and_exclusivity"]}

def observe_numeric_consumer(queue,ledger,batch,get):
    # Retrieve three unique exact source blobs once per observation, not
    # once per ID. The native source records use digest(base64(bytes)).
    if queue.get("native_numeric_source_review") is None:
        return numeric_consumer_projection(queue,ledger,batch,{})
    hashes={};blobs={}
    for key,path in NUMERIC_B_SOURCES.items():
        item=get(SIM,"contents/"+path+"?"+urlencode({"ref":batch["checkout"]}))
        need(item.get("encoding")=="base64" and item.get("path")==path,"numeric B source path mismatch")
        raw=base64.b64decode("".join(item["content"].split()),validate=True)
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        need(blob==item.get("sha"),"numeric B source Git blob mismatch")
        hashes[key]=hash_json(base64.b64encode(raw).decode("ascii"));blobs[path]=blob
    result=numeric_consumer_projection(queue,ledger,batch,hashes)
    return result|{"source_blobs":blobs}


def observe_numeric_receipt_batch(queue,checkout,provenance,get,fetch):
    # Current producer and artifacts have already been authenticated by
    # observe_member. Recover the exact historical log, not a replacement run.
    src=NUMERIC_SOURCE
    run=get(SIM,f"actions/runs/{src['run_id']}")
    need(run.get("id")==src["run_id"] and run.get("head_sha")==src["head"]
         and run.get("workflow_id")==WORKFLOWS[SIM] and run.get("event")=="pull_request"
         and run.get("status")=="completed" and run.get("conclusion")=="success"
         and run.get("run_attempt")==1 and (run.get("repository") or {}).get("full_name")==SIM,
         "numeric historical run mismatch")
    page=get(SIM,f"actions/runs/{src['run_id']}/attempts/1/jobs?per_page=100")
    need(page["total_count"]==len(page["jobs"]),"incomplete numeric historical jobs")
    jobs=[j for j in page["jobs"] if j.get("name")==JOBS[SIM][0]]
    need(len(jobs)==1 and jobs[0].get("id")==src["job_id"] and jobs[0].get("run_id")==src["run_id"]
         and jobs[0].get("run_attempt")==1 and jobs[0].get("conclusion")=="success"
         and jobs[0].get("status")=="completed","numeric historical job mismatch")
    need(any(s.get("name")=="Validate question bank and exam generator" and s.get("conclusion")=="success"
             for s in jobs[0]["steps"]),"historical numeric test step missing")
    commit=get(SIM,"git/commits/"+src["checkout"])
    need(commit.get("sha")==src["checkout"] and commit["tree"]["sha"]==src["tree"]
         and [x["sha"] for x in commit["parents"]]==src["parents"],"historical numeric checkout tree mismatch")
    old_raw=fetch(SIM,f"actions/jobs/{src['job_id']}/logs")
    current_raw=fetch(SIM,f"actions/jobs/{provenance['job_id']}/logs")
    # Read the native receipt ledger at the exact current checkout. Check
    # the Git blob identity before comparing its records to the real log.
    item=get(SIM,"contents/qa/certification/verified-checks.json?"+urlencode({"ref":checkout}))
    need(item.get("encoding")=="base64" and item.get("path")=="qa/certification/verified-checks.json",
         "native numeric ledger unavailable")
    raw=base64.b64decode(item["content"])
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item.get("sha"),
         "native numeric ledger blob mismatch")
    ledger=decode_adm_receipt(raw)
    result=numeric_receipt_batch(ledger,numeric_log_records(old_raw,src["checkout"]),
                                 numeric_log_records(current_raw,checkout),queue,checkout)
    result["historical_source"]={**src,"log_sha256":hashlib.sha256(old_raw).hexdigest()}
    result["current_source"]={**provenance,"log_sha256":hashlib.sha256(current_raw).hexdigest(),
                              "ledger_blob":item["sha"]}
    # Localize consumer failure; historical authenticated evidence survives.
    try:
        result["native_consumer_review"]=observe_numeric_consumer(queue,ledger,result,get)
    except Exception as exc:
        result["native_consumer_review"]={"authority":NUMERIC_CONSUMER_AUTHORITY,"repository":SIM,
            "checkout":checkout,"status":"REVIEW_REQUIRED","reason":provider_error_reason(exc),
            "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}
    return result

def play_criterion_batch(queue,checkout,provenance):
    """Consume the existing queue and criterion evidence after its producer
    and macro are verified; preserve historical native decisions separately.
    """
    need(queue.get("macro",{}).get("checkout")==checkout,"Play criterion batch checkout mismatch")
    scopes=[]
    for front in queue["fronts"]:
        rows=unique(front["entries"])
        counts=Counter(r["queue"] for r in rows.values())
        need(set(counts)<={"EVIDENCIA_VIGENTE","REVALIDACION","REVISION_SEMANTICA"}
             and front["counts"]["selected"]==len(rows)
             and front["counts"]["reusable"]==counts["EVIDENCIA_VIGENTE"]
             and front["counts"]["revalidation"]==counts["REVALIDACION"]
             and front["counts"]["review"]==counts["REVISION_SEMANTICA"]
             and front["counts"]["new_pass"]==0,"Play native partition mismatch")
        for row in rows.values():
            if row["queue"]=="EVIDENCIA_VIGENTE":
                need(row.get("ledger") and row.get("reasons")==[]
                     and isinstance(row.get("content_sha256"),str) and HEX.fullmatch(row["content_sha256"])
                     and row["content_sha256"]==row.get("live_content_sha256"),"Play preserved identity mismatch")
        # Use the native partition directly; only pending identities need
        # new decisions. Persist a digest of the exact preserved partition
        # and expose the unresolved IDs, not a second semantic ledger.
        retained=sorted((r["id"],r["content_sha256"]) for r in rows.values() if r["queue"]=="EVIDENCIA_VIGENTE")
        pending=[{"id":r["id"],"content_sha256":r["content_sha256"],"native_queue":r["queue"],
                  "changed_dependencies":r.get("changed_dependencies",[])}
                 for r in rows.values() if r["queue"]!="EVIDENCIA_VIGENTE"]
        scopes.append({"scope":front["scope"],"block_id":front["block_id"],"counts":dict(counts),
                       "preserved_sha256":hash_json(retained),"pending":pending})
    criterion=[]
    for name,block in (("criterion_dependency_evidence",SCOPE),("cell_ce01_dependency_evidence","NATURALES-01")):
        evidence=queue.get(name)
        if not evidence:continue
        need(evidence.get("checkout")==checkout and evidence.get("scope",block)==block
             and evidence.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE","Play criterion evidence identity mismatch")
        # Keep the native diagnosis and its unresolved boundary. Do not
        # infer whole-criterion REUSE from either partial graph or a receipt.
        current=evidence.get("current_revalidation") or {}
        criterion.append({"scope":block,"criterion":"B","checkout_status":evidence.get("checkout_status"),
                          "graph_status":evidence.get("graph_status"),
                          "native_current_revalidation_checkout":current.get("checkout"),
                          "native_current_revalidation_records":len(current.get("records",[])),
                          "revalidation":evidence.get("revalidation"),
                          "missing_historical_bindings":evidence.get("missing_historical_bindings",[])})
    return {"status":"NATIVE_PLAY_PARTITION_RECONCILED","authority":CRITERION_BATCH_AUTHORITY,
            "repository":PLAY,"checkout":checkout,"current_source":provenance,
            "scopes":scopes,"criterion_observations":criterion,
            "counts":{"preserved":sum(s["counts"].get("EVIDENCIA_VIGENTE",0) for s in scopes),
                      "revalidation":sum(s["counts"].get("REVALIDACION",0) for s in scopes),
                      "review":sum(s["counts"].get("REVISION_SEMANTICA",0) for s in scopes)},
            "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False,
            "residual":["complete_criterion_dependency_graph","authenticated_individual_criterion_receipts",
                        "local_authority_for_new_reuse"]}


# Consume the independent visible-B observations of the already authenticated
# native Play queue, without promoting the partial witness to criterion reuse.
OPERATIONS_B_AUTHORITY="OPERATIONS_B_OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
OPERATIONS_B_ROOT="qa/certification/rdg/operations-b-executor.mjs"
OPERATIONS_B_GRAPH={
    OPERATIONS_B_ROOT:["qa/certification/rdg/visible-operation-oracle.mjs",
                       "src/lib/math-operations-r41-visible-oracle.ts"],
    "qa/certification/rdg/visible-operation-oracle.mjs":[],
    "src/lib/math-operations-r41-visible-oracle.ts":[],
}
OPERATIONS_B_EXECUTION_INPUTS={"scripts/ts-resolve.mjs",".github/workflows/ci.yml","package.json"}
OPERATIONS_B_STATUSES={"VERIFIED","PARTIAL","REVIEW","CONTENT_UNVERIFIED"}

def observe_operations_b_source(queue,checkout,provenance,get):
    need(queue.get("macro",{}).get("checkout")==checkout,"Operations B queue checkout mismatch")
    e=queue["criterion_dependency_evidence"]
    need(e.get("scope")==SCOPE and e.get("criterion")=="B" and e.get("checkout")==checkout
         and e.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE"
         and e.get("checkout_status")=="CI_CHECKOUT_MATCH" and e.get("graph_status")=="REVIEWED"
         and e.get("missing_index_bindings")==[] and e.get("root")==OPERATIONS_B_ROOT
         and e.get("imports")==OPERATIONS_B_GRAPH
         and isinstance(e.get("execution_inputs"),list)
         and len(e["execution_inputs"])==len(OPERATIONS_B_EXECUTION_INPUTS)
         and set(e["execution_inputs"])==OPERATIONS_B_EXECUTION_INPUTS,
         "Operations B scope or reviewed graph mismatch")
    need(provenance.get("event")=="push" and type(provenance.get("attempt")) is int
         and provenance["attempt"]>0
         and all(type(provenance.get(k)) is int and provenance[k]>0 for k in ("run_id","job_id"))
         and e.get("producer")=={"repository":PLAY,"run_id":str(provenance["run_id"]),
                                  "attempt":str(provenance["attempt"]),"job":"verificar"},
         "Operations B producer mismatch")
    sources=[a for a in provenance["artifacts"] if a.get("name")=="phuma-rdg-incremental-work-queue"]
    need(len(sources)==1 and type(sources[0].get("id")) is int and sources[0]["id"]>0
         and re.fullmatch(r"sha256:[0-9a-f]{64}",sources[0].get("digest","")),
         "Operations B source artifact mismatch")
    fronts=[f for f in queue["fronts"] if f.get("block_id")==SCOPE]
    need(len(fronts)==1,"Operations B front mismatch")
    front=fronts[0];rows=unique(front["entries"]);files=e["files"]
    expected=set(OPERATIONS_B_GRAPH)|OPERATIONS_B_EXECUTION_INPUTS
    need(len(rows)==front["counts"]["selected"]==450 and set(files)==expected
         and isinstance(e.get("runtime_sha256"),str) and HEX.fullmatch(e["runtime_sha256"]),
         "Operations B dependency inventory mismatch")
    for path,f in files.items():
        digest=f.get("sha256")
        need(isinstance(digest,str) and HEX.fullmatch(digest)
             and f.get("checkout_sha256")==digest and f.get("matches_review") is True
             and front["current_dependency_hashes"].get(path)==digest,
             "Operations B native dependency mismatch: "+path)
        content,_=read_play_blob(get,path,checkout)
        need(hashlib.sha256(content).hexdigest()==digest,"Operations B provider bytes mismatch: "+path)
    recheck=e["individual_b_recheck"]
    need(recheck.get("authority")=="B_RECHECK_ONLY_NO_PASS_NO_REUSE" and recheck.get("status")=="OBSERVED",
         "Operations B individual observation unavailable")
    records=unique(recheck["records"])
    need(set(records)==set(rows),"Operations B cohort mismatch")
    held=[]
    for i,r in records.items():
        native=rows[i];status=r.get("status");digest=r.get("content_sha256")
        need(isinstance(digest,str) and HEX.fullmatch(digest)
             and digest==native.get("content_sha256") and status in OPERATIONS_B_STATUSES,
             "Operations B individual identity mismatch")
        if status!="CONTENT_UNVERIFIED":
            need(digest==native.get("live_content_sha256"),"Operations B live identity mismatch")
        if status=="VERIFIED":
            need(isinstance(r.get("observation_sha256"),str) and HEX.fullmatch(r["observation_sha256"]),
                 "Operations B individual digest missing")
        else:
            need("observation_sha256" not in r,"Operations B nonverified result carries a verified digest")
            held.append({"id":i,"content_sha256":digest,"status":status})
    counts=dict(Counter(r["status"] for r in records.values()))
    need(recheck.get("counts")==counts and all(type(v) is int for v in recheck["counts"].values()),
         "Operations B observation counts mismatch")
    # No duplicate per-ID ledger. The authenticated native archive retains
    # the rows; this digest identifies their exact partition and residuals.
    return {"authority":OPERATIONS_B_AUTHORITY,"repository":PLAY,"scope":SCOPE,"criterion":"B",
            "checkout":checkout,"status":"NATIVE_B_OBSERVATIONS_BOUND",
            "current_source":provenance,"source_artifact":sources[0],
            "observed":len(records),"counts":counts,
            "cohort_sha256":hash_json(sorted(records)),
            "records_sha256":hash_json([records[i] for i in sorted(records)]),
            "tracked_dependency_count":len(expected),"dependency_sha256":hash_json(files),
            "runtime_sha256":e["runtime_sha256"],"held":sorted(held,key=lambda r:r["id"]),
            "complete_acceptance_boundary":False,
            "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False,
            "residual":["effective_external_inputs_and_environment","local_criterion_reuse_authority"]}


# CE01: consume the already executed independent current revalidation. This is
# not a repair of the historical receipt's missing bindings. Review the newer
# exact source, native queue, runtime graph and M0/Pages separately.
CE01_PROOF_PATH="qa/certification/rdg/evidence/NATURALES-01-CE01-current-revalidation.json"
CE01_PROOF_BLOB="36f0230a15929da1dd7e7e3219ed303edf43a1bf"
CE01_HISTORY={"checkout":"34677c6488a68c91d8f517c0c19498c92f06c1ad",
              "run":49207263122,"job":151378557415,"pages":49208000275,
              "queue_artifact":16714204883,"queue_sha256":"25275a279b112cd1f929554aa81d4cb43ca9f2ad217c96c37c01159ffb20d2b0",
              "m0_artifact":16715387966,"m0_sha256":"511bed107fd73b86542c29f69b5e3f49be47b8e1170a829f92af90b7cb50e33d"}
CE01_HISTORICAL_LEDGER="qa/certification/rdg/evidence/NATURALES-01-CE01-pass.json"
CE01_AUTHORITY="CE01_REVIEWED_SOURCE_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"

def ce01_checked_rows(queue,checkout,proof):
    need(queue.get("macro",{}).get("checkout")==checkout,"CE01 queue checkout mismatch")
    fronts=[f for f in queue["fronts"] if f.get("block_id")=="NATURALES-01"]
    need(len(fronts)==1,"CE01 native scope not unique")
    rows=unique(fronts[0]["entries"]);records=unique(proof["records"])
    need(len(rows)==fronts[0]["counts"]["selected"]==450 and len(records)==9,
         "CE01 source cohort mismatch")
    for i,r in records.items():
        n=rows.get(i,{})
        need(isinstance(r["content_sha256"],str) and HEX.fullmatch(r["content_sha256"])
             and n.get("content_sha256")==n.get("live_content_sha256")==r["content_sha256"]
             and n.get("queue")=="EVIDENCIA_VIGENTE" and n.get("reasons")==[]
             and n.get("ledger")==CE01_HISTORICAL_LEDGER
             and r.get("oracle_status")=="VERIFIED" and len(r.get("scores",[]))==8
             and all(type(x) is int and 3<=x<=4 for x in r["scores"])
             and r.get("teacher_status")=="PENDING" and r.get("empirical_status")=="NOT_RUN"
             and r.get("ui_paths")==8,"CE01 individual source identity mismatch")
    return [{"id":i,"content_sha256":r["content_sha256"]} for i,r in sorted(records.items())]

def ce01_dependency_projection(queue,checkout,proof,tree):
    e=queue.get("cell_ce01_dependency_evidence") or {}
    need(e.get("checkout")==checkout and e.get("scope")=="NATURALES-01" and e.get("criterion")=="B"
         and e.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE"
         and e.get("historical_receipt_blob")==proof["historical_receipt_blob"],
         "CE01 dependency observation identity mismatch")
    graph=e["imports"];roots=e["roots"];files=e["files"]
    need(isinstance(graph,dict) and isinstance(roots,list) and len(roots)==2
         and len(set(roots))==2 and all(p in graph for p in roots)
         and isinstance(files,dict) and set(graph)<=set(files)<=set(proof["dependencies"]),
         "CE01 resolved graph inventory mismatch")
    reached=set()
    def visit(p):
        if p in reached:return
        need(p in graph and isinstance(graph[p],list) and len(set(graph[p]))==len(graph[p]),
             "unresolved CE01 import edge")
        reached.add(p)
        for child in graph[p]:visit(child)
    for root in roots:visit(root)
    need(reached==set(graph),"unreachable CE01 graph member")
    for p,f in files.items():
        need(f.get("sha256")==f.get("checkout_sha256")==proof["dependencies"][p]
             and f.get("blob")==tree.get(p) and isinstance(f.get("blob"),str)
             and SHA.fullmatch(f["blob"]),"CE01 tracked dependency mismatch: "+p)
    need(isinstance(e.get("runtime_sha256"),str) and HEX.fullmatch(e["runtime_sha256"]),
         "missing CE01 observed runtime")
    return {"roots":roots,"imports":graph,"files":files,"runtime_sha256":e["runtime_sha256"]}

def ce01_source_log(raw,checkout,proof):
    lines=[re.sub(r"\x1b\[[0-9;]*m","",re.sub(r"^\ufeff?\d{4}-\d{2}-\d{2}T\S+Z ","",x)).strip()
           for x in raw.decode("utf-8").splitlines()]
    need([lines[i+1] for i,x in enumerate(lines[:-1]) if x=="[command]/usr/bin/git log -1 --format=%H"]==[checkout],
         "CE01 historical execution checkout mismatch")
    tests={"src/test/rdg-cell-ce01-classification.test.ts":12,
           "src/test/rdg-cell-r2-c09-bidirectional.test.ts":2,
           "src/test/rdg-uni-bridge-successors.test.tsx":24}
    for path,n in tests.items():
        hits=[x for x in lines if re.fullmatch(r"✓\s+"+re.escape(path)+r"\s+\("+str(n)+r" tests\)\s+\d+(?:\.\d+)?\s*ms",x)]
        need(len(hits)==1,"missing or ambiguous CE01 native test result")
    need(sum(tests.values())==proof["suite"]["focused_tests"],"CE01 focused control count mismatch")
    act=[decode_adm_receipt(x[len("ADM_CE01_ACTIVATION "):]) for x in lines if x.startswith("ADM_CE01_ACTIVATION ")]
    need(act==[{"changed":9,"retained":441,"positions":450,"authority":"PRODUCTION_BINDING_CANDIDATE_NO_PASS"}],
         "CE01 native activation partition mismatch")
    g=[decode_adm_receipt(x[len("ADM_CE01_CURRENT_G "):]) for x in lines if x.startswith("ADM_CE01_CURRENT_G ")]
    by_id=unique(g)
    need(set(by_id)=={r["id"] for r in proof["records"]} and sum(r["controlled"] for r in g)==26
         and all(by_id[r["id"]]["hash"]==r["content_sha256"] and by_id[r["id"]]["reserved"]==0
                 and by_id[r["id"]]["bilateral"]==0 and by_id[r["id"]]["new_pass"]==0 for r in proof["records"]),
         "CE01 individual control witness mismatch")
    return {"focused_tests":tests,"positions":450,"unchanged":441,"revalidated":9,"local_pairs":26,
            "log_sha256":hashlib.sha256(raw).hexdigest()}


def ce01_setup_delta(old_raw,new_raw,old_checkout,new_checkout,before,after):
    """Setup/lockfile diagnostic on authenticated CE01 producer logs only.

    It does not establish effective dependency bytes, complete fixture scope,
    criterion reuse authority or product PASS. A missing witness is local review.
    """
    from runner_evidence import inspect_runtime_context
    def checked(raw,checkout):
        log=raw.decode("utf-8")
        lines=[re.sub(r"\x1b\[[0-9;]*m","",re.sub(r"^\ufeff?\d{4}-\d{2}-\d{2}T\S+Z ","",x)).strip()
               for x in log.splitlines()]
        need([lines[i+1] for i,x in enumerate(lines[:-1])
              if x=="[command]/usr/bin/git log -1 --format=%H"]==[checkout],
             "CE01 setup log checkout mismatch")
        context=inspect_runtime_context(log,("node","npm","bun"))
        need(context["status"]=="SETUP_CONTEXT_OBSERVED" and not context["missing"],
             "CE01 setup context incomplete")
        need(any(x=="##[group]Run bun install --frozen-lockfile" for x in lines),
             "CE01 frozen install not observed")
        return context
    old,new=checked(old_raw,old_checkout),checked(new_raw,new_checkout)
    lock="bun.lock"
    need(all(isinstance(t.get(lock),str) and SHA.fullmatch(t[lock]) for t in (before,after)),
         "CE01 lockfile identity unavailable")
    a,b=old["observed"],new["observed"]
    changed=[k for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
    if before[lock]!=after[lock]:changed.append(lock)
    return {"authority":"CE01_SETUP_DIAGNOSTIC_ONLY",
            "status":"OBSERVED_SETUP_CHANGED" if changed else "OBSERVED_SETUP_AND_LOCK_MATCH",
            "historical":old,"current":new,
            "lockfile":{"path":lock,"historical_blob":before[lock],"current_blob":after[lock]},
            "changed_fields":changed,"complete_acceptance_boundary":False,
            "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}

def read_play_blob(get,path,checkout):
    item=get(PLAY,"contents/"+path+"?"+urlencode({"ref":checkout}))
    need(item.get("encoding")=="base64" and item.get("path")==path,"CE01 source file identity mismatch")
    raw=base64.b64decode("".join(item["content"].split()),validate=True)
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item.get("sha"),
         "CE01 source file blob mismatch")
    return raw,item["sha"]

# Play #459, post-integration queue 17072736803. This pin covers only
# the Node graph and runtime. Browser, publication and PASS stay separate.
CE01_NODE_BASE="c52e7291b86a27052b9b528e752e95aabccf46d2"
CE01_NODE_GRAPH="02ffe67295cf4d06c180cf5edeb225747101d6adff1582d423c10af618345ea2"
CE01_NODE_PAIR={"authority":"NODE_IDENTITY_OBSERVATION_ONLY",
                "baseline_manifest":"a11661e22db276887cf52bb45365a0aaec62af016c79534b6425f7e6b4c058bf",
                "current_manifest":"5dc473bbad11b9bcef94c6f2f1e9bba8820ce77154f023bc59b100d273f5f27c",
                "matching_models":9,"new_pass":0,"reuse_authorized":False,"publication_authorized":False}

def ce01_node_digest(graph):
    return hashlib.sha256(json.dumps(graph,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def ce01_node_projection(queue,checkout,provenance,proof,before,after):
    e=queue["cell_ce01_dependency_evidence"]
    need(ce01_node_digest(e["node_identity"])==ce01_node_digest(CE01_NODE_PAIR)
         and e.get("current_revalidation") is None and e.get("checkout_status")=="UNBOUND"
         and e.get("producer")=={"repository":PLAY,"run_id":str(provenance["run_id"]),
                                "attempt":"1","job":"verificar"}
         and provenance["event"]=="push" and type(provenance["attempt"]) is int and provenance["attempt"]==1
         and all(type(provenance[k]) is int and provenance[k]>0 for k in ("run_id","job_id")),
         "CE01 Node producer or scope mismatch")
    deps=dict(proof["dependencies"])
    need(len(deps)==25 and deps["package.json"]==CE01_NODE_PAIR["baseline_manifest"],
         "CE01 Node baseline mismatch")
    paths=set(deps)|{CE01_PROOF_PATH,CE01_HISTORICAL_LEDGER,
                     "qa/certification/rdg/criterion-impact.mjs",
                     "qa/certification/rdg/cell-ce01-dependency-evidence.mjs",
                     "qa/certification/rdg/incremental-index.mjs"}
    need(all(before.get(p) and before[p]==after.get(p) for p in paths),
         "CE01 Node reviewed input changed")
    deps["package.json"]=CE01_NODE_PAIR["current_manifest"]
    graph=ce01_dependency_projection(queue,checkout,dict(proof,dependencies=deps),after)
    need(ce01_node_digest(graph)==CE01_NODE_GRAPH,"CE01 Node runtime or graph mismatch")
    return ce01_checked_rows(queue,checkout,proof)

# Play #463. These pins cover the reviewed M4 component harness and its
# declared inputs. The Node graph remains mandatory and no route is certified.
M4_INPUTS="2f0ae3d6418ffce1e6d5e0b7bfc0e9864e3f17391c9411e5c0f26a9b05191eae"
M4_BLOBS="cb8e390718de111b446fc28dc9a73ba93564cfe09b5f64757067a02e48da97a8"
M4_NAME="m4-real-browser-privacy-accessibility"

def ce01_paths(rows,models):
    expected={}
    need(len(unique(models))==9,"CE01 model cohort mismatch")
    for model in models:
        answers=model["visible_decisions"]
        need(len(answers)==3 and all(type(b) is bool for b in answers),"invalid CE01 reference")
        target=sum(1<<i for i,b in enumerate(answers) if b)
        for engine in ("chromium","firefox"):
            for mask in range(8):
                expected[model["id"],engine,mask]=(model["content_sha256"],mask==target,
                                                  ("desktop","mobile")[mask%2])
    versions={}
    for r in rows:
        key=(r["id"],r["engine"],r["mask"])
        need(type(r["mask"]) is int and type(r["ok"]) is bool and key in expected
             and expected.pop(key)==(r["content_sha256"],r["ok"],r["profile"])
             and HEX.fullmatch(r["feedback_sha256"]),"CE01 browser path mismatch")
        v=r["version"]
        need(isinstance(v,str) and v.strip() and versions.setdefault(r["engine"],v)==v,
             "CE01 browser version mismatch")
    need(not expected,"incomplete CE01 browser coverage")
    return versions

def ce01_m4(get,fetch,checkout,run,jobs,repo_id,tree,models):
    job,=[j for j in jobs if j["name"]=="M4 - navegadores reales y privacidad de solicitudes"]
    need(job["run_id"]==run and job["run_attempt"]==1 and job["head_sha"]==checkout
         and job["status"]=="completed" and job["conclusion"]=="success","CE01 M4 job mismatch")
    for step in ("Servir compilación local y verificar navegadores","Conservar capturas y solicitudes de red"):
        need([s["conclusion"] for s in job["steps"] if s["name"]==step]==["success"],"CE01 M4 step mismatch")
    page=get(PLAY,f"actions/runs/{run}/artifacts?name={M4_NAME}&per_page=100")
    a,=page["artifacts"]
    w=a["workflow_run"]
    need(page["total_count"]==1 and a["name"]==M4_NAME and a["expired"] is False
         and w["id"]==run and w["head_sha"]==checkout and w["repository_id"]==repo_id
         and when(job["started_at"])<=when(a["created_at"])<=when(job["completed_at"]),
         "CE01 M4 artifact mismatch")
    raw=fetch(PLAY,f"actions/artifacts/{a['id']}/zip")
    name="ce01-browser.json"
    data=read_archive(raw,a["digest"],[name],strict_adm_json=True)[name]
    deps=data["dependencies"]
    need(data["checkout"]==checkout and data["run"]==str(run) and data["attempt"]=="1"
         and data["authority"]=="CE01_COMPONENT_BROWSER_ONLY" and type(data["new_pass"]) is int
         and data["new_pass"]==0 and data["reuse_authorized"] is False and data["publication_authorized"] is False
         and ce01_node_digest(deps)==M4_INPUTS and ce01_node_digest({p:tree[p] for p in deps})==M4_BLOBS
         and HEX.fullmatch(data["bundle_sha256"]) and HEX.fullmatch(data["css_sha256"]),
         "CE01 M4 scope or inputs changed")
    return {"checkout":checkout,"run":run,"attempt":1,"job":job["id"],"artifact":a["id"],
            "digest":a["digest"],"authority":data["authority"],"inputs":M4_INPUTS,"paths":144,
            "versions":ce01_paths(data["records"],models),"bundle":data["bundle_sha256"],"css":data["css_sha256"]}

def checked_ce01_m4(ui,checkout,run):
    need(set(ui)=={"checkout","run","attempt","job","artifact","digest","authority","inputs","paths",
                   "versions","bundle","css"} and ui["checkout"]==checkout and ui["run"]==run
         and ui["attempt"]==1 and ui["paths"]==144 and ui["inputs"]==M4_INPUTS
         and ui["authority"]=="CE01_COMPONENT_BROWSER_ONLY"
         and all(type(ui[k]) is int and ui[k]>0 for k in ("job","artifact","run","attempt","paths"))
         and set(ui["versions"])=={"chromium","firefox"}
         and all(isinstance(v,str) and v.strip() for v in ui["versions"].values())
         and re.fullmatch("sha256:[0-9a-f]{64}",ui["digest"]) and HEX.fullmatch(ui["bundle"])
         and HEX.fullmatch(ui["css"]),"CE01 component observation mismatch")

def observe_ce01_source(queue,checkout,provenance,get,fetch,*,jobs=None,repo_id=None):
    result={"authority":CE01_AUTHORITY,"repository":PLAY,"checkout":checkout,
            "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}
    current=queue.get("cell_ce01_dependency_evidence") or {}
    witness=current.get("current_revalidation")
    if not witness and current.get("node_identity") is not None:
        from closure_vigence import read_graph_tree
        raw,blob=read_play_blob(get,CE01_PROOF_PATH,checkout)
        need(blob==CE01_PROOF_BLOB,"CE01 Node proof changed")
        proof=decode_adm_receipt(raw)
        tree=read_graph_tree(get,PLAY,checkout)
        rows=ce01_node_projection(queue,checkout,provenance,proof,read_graph_tree(get,PLAY,CE01_NODE_BASE),tree)
        if jobs is not None:
            try:
                ui=ce01_m4(get,fetch,checkout,provenance["run_id"],jobs,repo_id,tree,proof["records"])
                checked_ce01_m4(ui,checkout,provenance["run_id"])
                result["component_m4"]=ui
            except Exception as exc:
                # M4 is optional. Never discard the authenticated Node cohort.
                result["component_review"]=provider_error_reason(exc)
        return result|{"status":"NODE_IDENTITY_ONLY_REVIEW_UI","proof_blob":blob,
                       "node_identity":dict(CE01_NODE_PAIR),"graph_sha256":CE01_NODE_GRAPH,
                       "baseline":CE01_NODE_BASE,"current_source":provenance,"records":rows,
                       "current_publication_claimed":False}
    if not witness:
        return result|{"status":"REVIEW_CURRENT_PROOF_UNAVAILABLE",
                       "reason":"Native current proof is absent or incompatible; preserve history, review only this scope."}
    s=CE01_HISTORY;raw,blob=read_play_blob(get,CE01_PROOF_PATH,checkout)
    need(blob==CE01_PROOF_BLOB,"CE01 current proof revision not reviewed")
    proof=decode_adm_receipt(raw)
    need(proof.get("schema")==1 and proof.get("scope")=="NATURALES-01"
         and proof.get("authority")=="NATIVE_CE01_CURRENT_REVALIDATION_NO_NEW_PASS"
         and proof.get("checkout")==s["checkout"] and proof.get("new_pass")==0
         and proof.get("historical_receipt_blob")=="47c29de2361dfd30a6a6de295fdfe2b5e17dae18"
         and proof.get("ci")=={"run":s["run"],"job":s["job"],"event":"push","conclusion":"success",
                              "queue_artifact":s["queue_artifact"],"queue_sha256":s["queue_sha256"],
                              "m0_artifact":s["m0_artifact"],"m0_sha256":s["m0_sha256"]}
         and proof.get("pages")=={"run":s["pages"],"checkout":s["checkout"]}
         and proof["suite"]=={"focused_tests":38,"positions":450,"unchanged":441,"revalidated":9,
                             "local_pairs":26,"external_signals":0,"reserved_signals":0},
         "CE01 reviewed proof identity mismatch")
    need(witness=={"authority":proof["authority"],"checkout":s["checkout"],"ci_run":s["run"],
                   "pages_run":s["pages"],"records":proof["records"],"positions":450,"new_pass":0},
         "CE01 current native projection differs from reviewed proof")
    current_records=ce01_checked_rows(queue,checkout,proof)
    run=get(PLAY,f"actions/runs/{s['run']}")
    need(run.get("id")==s["run"] and run.get("head_sha")==s["checkout"] and run.get("head_branch")=="main"
         and run.get("workflow_id")==WORKFLOWS[PLAY] and run.get("event")=="push" and run.get("run_attempt")==1
         and (run.get("repository") or {}).get("full_name")==PLAY
         and run.get("status")=="completed" and run.get("conclusion")=="success","CE01 source run mismatch")
    from runner_evidence import checked_m0_job,check_m0_steps,inspect_primary
    jobs=get(PLAY,f"actions/runs/{s['run']}/attempts/1/jobs?per_page=100")
    job=checked_m0_job(jobs,s["run"],1,s["checkout"],"success")
    need(job["id"]==s["job"],"CE01 source job mismatch")
    check_m0_steps(job,("Obtener código","Ejecutar pruebas y evidencia M0 (una ejecución nativa)",
                        "STEM-05 - conservar cola incremental por ID y hash","Guardar evidencia M0"))
    def archive(name,artifact_id,digest,members):
        page=get(PLAY,f"actions/runs/{s['run']}/artifacts?"+urlencode({"name":name,"per_page":100}))
        need(page["total_count"]==len(page["artifacts"])==1,"CE01 source artifact ambiguous")
        a=page["artifacts"][0];w=a["workflow_run"]
        need(a.get("id")==artifact_id and a.get("name")==name and a.get("expired") is False
             and a.get("digest")=="sha256:"+digest and w.get("id")==s["run"]
             and w.get("head_sha")==s["checkout"] and w.get("repository_id")==1459105402,
             "CE01 source artifact provenance mismatch")
        return read_archive(fetch(PLAY,f"actions/artifacts/{artifact_id}/zip"),a["digest"],members,strict_adm_json=True)
    historical=archive("phuma-rdg-incremental-work-queue",s["queue_artifact"],s["queue_sha256"],
                       ["qa-rdg-work-queue.json"])["qa-rdg-work-queue.json"]
    m0=archive("m0-auditoria",s["m0_artifact"],s["m0_sha256"],["m0-evidence.json","m0-verification.json"])
    verified=inspect_primary(m0["m0-evidence.json"],m0["m0-verification.json"],s["checkout"],True)
    need(ce01_checked_rows(historical,s["checkout"],proof)==current_records,"CE01 source/current cohort mismatch")
    historical_log=fetch(PLAY,f"actions/jobs/{s['job']}/logs")
    controls=ce01_source_log(historical_log,s["checkout"],proof)
    pages=get(PLAY,f"actions/runs/{s['pages']}")
    need(pages.get("id")==s["pages"] and pages.get("head_sha")==s["checkout"] and pages.get("head_branch")=="main"
         and pages.get("workflow_id")==445614231 and pages.get("event")=="workflow_run" and pages.get("run_attempt")==1
         and (pages.get("repository") or {}).get("full_name")==PLAY
         and pages.get("status")=="completed" and pages.get("conclusion")=="success","CE01 historical Pages mismatch")
    page_jobs=get(PLAY,f"actions/runs/{s['pages']}/attempts/1/jobs?per_page=100")
    need(page_jobs["total_count"]==len(page_jobs["jobs"]) and all(j["conclusion"]=="success" for j in page_jobs["jobs"]),
         "CE01 historical publication jobs incomplete")
    deploy=[j for j in page_jobs["jobs"] if j["name"]=="deploy"]
    need(len(deploy)==1 and any(x["name"]=="Run actions/deploy-pages@v4" and x["conclusion"]=="success"
                               for x in deploy[0]["steps"]),"CE01 historical Pages deployment not witnessed")
    # Compare exactly the reviewed Git dependency slice, rather than the
    # entire changing bank. Authenticate every proof SHA256, including the
    # review inputs that were not runtime-import graph leaves.
    from closure_vigence import read_graph_tree
    before=read_graph_tree(get,PLAY,s["checkout"]);after=read_graph_tree(get,PLAY,checkout)
    deps=proof["dependencies"]
    need(isinstance(deps,dict) and len(deps)==25 and all(HEX.fullmatch(v) for v in deps.values()),
         "CE01 reviewed dependency boundary mismatch")
    old=ce01_dependency_projection(historical,s["checkout"],proof,before)
    new=ce01_dependency_projection(queue,checkout,proof,after)
    need(old["roots"]==new["roots"] and old["imports"]==new["imports"] and old["files"]==new["files"],
         "CE01 resolved runtime graph changed")
    need(all(p in before and before[p]==after.get(p) for p in deps),"CE01 tracked review input changed")
    for p in sorted(set(deps)-set(old["files"])):
        content,old_blob=read_play_blob(get,p,s["checkout"])
        need(old_blob==before[p] and hashlib.sha256(content).hexdigest()==deps[p],"CE01 historical review input hash mismatch")
    # The current queue and provider provenance were already authenticated by
    # observe_member. Reuse the historical log and bind the current setup
    # observation to that same native producer rather than dispatching a run.
    try:
        need(current.get("producer")=={"repository":PLAY,"run_id":str(provenance["run_id"]),
             "attempt":str(provenance["attempt"]),"job":"verificar"}
             and provenance["event"]=="push" and provenance["attempt"]==1
             and type(provenance["job_id"]) is int and provenance["job_id"]>0,
             "CE01 current setup producer mismatch")
        current_log=(historical_log if provenance["job_id"]==s["job"] else
                     fetch(PLAY,f"actions/jobs/{provenance['job_id']}/logs"))
        setup=ce01_setup_delta(historical_log,current_log,s["checkout"],checkout,before,after)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        setup={"authority":"CE01_SETUP_DIAGNOSTIC_ONLY","status":"REVIEW_REQUIRED",
               "reason":provider_error_reason(exc),"complete_acceptance_boundary":False,
               "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}
    return result|{"status":"HISTORICAL_SOURCE_AUTHENTICATED_TRACKED_INPUTS_MATCH",
                   "setup_comparison":setup,
                   "source":dict(s),"proof_blob":blob,"current_source":provenance,
                   "records":current_records,"dependency_count":len(deps),"controls":controls,
                   "historical_m0_obligations":verified["obligations"],
                   "runtime_match":old["runtime_sha256"]==new["runtime_sha256"],
                   "historical_runtime_sha256":old["runtime_sha256"],"current_runtime_sha256":new["runtime_sha256"],
                   "historical_pages_verified":True,"current_publication_claimed":False,
                   "residual":["effective_external_inputs_and_environment","local_criterion_reuse_authority"]}


def checked_criterion_batch(repo,observation):
    batch=observation.get("criterion_batch")
    if not isinstance(batch,dict):return None
    need(batch.get("authority")==CRITERION_BATCH_AUTHORITY and batch.get("repository")==repo
         and batch.get("checkout")==observation["checkout"]
         and batch.get("product_pass") is False and batch.get("reuse_authorized") is False
         and batch.get("dispatch_authorized") is False,"criterion batch authority mismatch")
    if batch.get("status")=="REVIEW_REQUIRED":return batch
    need(batch.get("status")==("NATIVE_PLAY_PARTITION_RECONCILED" if repo==PLAY else "NATIVE_NUMERIC_RECEIPTS_RECONCILED"),
         "criterion batch status mismatch")
    p=observation["provenance"];source=batch["current_source"]
    need(all(source.get(k)==v for k,v in p.items()),"criterion batch producer mismatch")
    counts=batch["counts"]
    need(isinstance(counts,dict) and all(type(v) is int and v>=0 for v in counts.values()),"invalid criterion batch counts")
    if repo==SIM:
        need(counts==dict(Counter(x["action"] for x in unique(batch["records"]).values())),
             "numeric criterion batch count mismatch")
        nc=batch.get("native_consumer_review")
        if nc is not None:
            need(nc.get("authority")==NUMERIC_CONSUMER_AUTHORITY and nc.get("repository")==SIM
                 and nc.get("checkout")==observation["checkout"] and nc.get("product_pass") is False
                 and nc.get("reuse_authorized") is False and nc.get("dispatch_authorized") is False,
                 "numeric consumer review authority mismatch")
            if nc.get("status")=="NATIVE_SOURCE_DOSSIER_TASK_RECONCILED":
                cr=unique(nc["records"])
                need(set(cr)==set(unique(batch["records"])) and
                     nc["counts"]==dict(Counter(r["action"] for r in cr.values())) and
                     nc["remaining_criterion_counts"]==dict(Counter(k for r in cr.values()
                         if r["action"]=="PRESERVE_INDEPENDENT_B_COMPLETE_REMAINING" for k in r["pending_criteria"])),
                     "numeric consumer review count mismatch")
    else:
        need(counts["preserved"]==observation["macro"]["confirmed_minimum"],"Play criterion batch preservation mismatch")
        ob=batch.get("operations_b_source_review")
        if ob is not None:
            need(ob.get("authority")==OPERATIONS_B_AUTHORITY and ob.get("repository")==PLAY
                 and ob.get("scope")==SCOPE and ob.get("criterion")=="B"
                 and ob.get("checkout")==observation["checkout"] and ob.get("product_pass") is False
                 and ob.get("reuse_authorized") is False and ob.get("dispatch_authorized") is False,
                 "Operations B observation authority mismatch")
            if ob.get("status")=="NATIVE_B_OBSERVATIONS_BOUND":
                bc=ob["counts"];identity=unique(observation["identity"])
                need(ob.get("current_source")==p and ob.get("source_artifact") in p["artifacts"]
                     and ob["source_artifact"].get("name")=="phuma-rdg-incremental-work-queue"
                     and ob.get("observed")==450 and set(bc)<=OPERATIONS_B_STATUSES
                     and all(type(v) is int and v>0 for v in bc.values()) and sum(bc.values())==450
                     and ob.get("cohort_sha256")==hash_json(sorted(identity))
                     and ob.get("tracked_dependency_count")==6
                     and all(isinstance(ob.get(k),str) and HEX.fullmatch(ob[k])
                             for k in ("records_sha256","dependency_sha256","runtime_sha256"))
                     and ob.get("complete_acceptance_boundary") is False
                     and Counter(r["status"] for r in ob["held"])==Counter({k:v for k,v in bc.items() if k!="VERIFIED"})
                     and len({r["id"] for r in ob["held"]})==len(ob["held"])
                     and all(r["id"] in identity and r["status"]!="VERIFIED"
                             and HEX.fullmatch(r["content_sha256"]) for r in ob["held"]),
                     "Operations B reviewed observation partition mismatch")
            else:
                need(ob.get("status")=="REVIEW_REQUIRED","Operations B observation status mismatch")
        ce=batch.get("ce01_source_review")
        if ce is not None:
            need(ce.get("authority")==CE01_AUTHORITY and ce.get("repository")==PLAY
                 and ce.get("checkout")==observation["checkout"] and ce.get("product_pass") is False
                 and ce.get("reuse_authorized") is False and ce.get("dispatch_authorized") is False,
                 "CE01 source review authority mismatch")
            if ce.get("status")=="NODE_IDENTITY_ONLY_REVIEW_UI":
                need(ce.get("baseline")==CE01_NODE_BASE and ce.get("graph_sha256")==CE01_NODE_GRAPH
                     and ce01_node_digest(ce.get("node_identity"))==ce01_node_digest(CE01_NODE_PAIR)
                     and ce.get("proof_blob")==CE01_PROOF_BLOB and ce.get("current_source")==p
                     and ce01_node_digest(ce["records"])=="67b5657a5cfcecd1d0b39ec3569836481c6ed004d496f1fad2865e5a9d8344aa"
                     and ce.get("current_publication_claimed") is False,
                     "CE01 Node observation drift")
                if "component_m4" in ce:
                    checked_ce01_m4(ce["component_m4"],observation["checkout"],p["run_id"])
            if ce.get("status")=="HISTORICAL_SOURCE_AUTHENTICATED_TRACKED_INPUTS_MATCH":
                need(ce.get("source")==CE01_HISTORY and ce.get("proof_blob")==CE01_PROOF_BLOB
                     and ce.get("current_source")==p and ce.get("dependency_count")==25
                     and len(unique(ce["records"]))==9 and ce.get("current_publication_claimed") is False,
                     "CE01 reviewed source identity mismatch")
    return batch


def ci_step_profile(job, checkout, run_id):
    """Advisory timing of the authenticated producer job, never agent active time."""
    base={"authority":"CI_TIME_OBSERVATION_ONLY","checkout":checkout,"run_id":run_id,
          "job_id":job["id"],"job_name":job["name"],"active_hours":None,
          "status":"UNKNOWN","job_seconds":None,"measured_step_seconds":None,
          "unattributed_seconds":None,"steps":[]}
    try:
        start,end=when(job["started_at"]),when(job["completed_at"])
        need(start<=end,"invalid job time")
        intervals=[];numbers=set()
        for step in job["steps"]:
            if step.get("conclusion")=="skipped" and not step.get("started_at") and not step.get("completed_at"):
                continue
            n=step["number"]
            need(type(n) is int and n>0 and n not in numbers,"invalid step number")
            numbers.add(n)
            a,b=when(step["started_at"]),when(step["completed_at"])
            need(start<=a<=b<=end,"invalid step time")
            need(isinstance(step["name"],str) and bool(step["name"].strip()),"invalid step name")
            intervals.append((a,b,n,step["name"],step.get("conclusion")))
        intervals.sort()
        need(bool(intervals) and all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:])),"missing/overlapping step times")
        seconds=(end-start).total_seconds()
        steps=[{"number":n,"name":name,"seconds":(b-a).total_seconds(),"conclusion":conclusion}
               for a,b,n,name,conclusion in intervals]
        measured=sum(s["seconds"] for s in steps)
        return base | {"status":"OBSERVED_PRODUCER_JOB","job_seconds":seconds,
                       "measured_step_seconds":measured,"unattributed_seconds":seconds-measured,
                       "steps":steps,"longest_steps":sorted(steps,key=lambda s:(-s["seconds"],s["number"]))[:10]}
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return base | {"reason":"Missing or inconsistent provider timestamps; not zero duration."}

def observe_member(repo,get=get_json,fetch=get_bytes):
    # Resolve current main through provider, not a cached event SHA.
    meta=get(repo,"")
    need(meta.get("full_name")==repo and meta.get("default_branch")=="main","repository/default branch mismatch")
    sha=get(repo,"git/ref/heads/main")["object"]["sha"]
    need(isinstance(sha,str) and SHA.fullmatch(sha),"invalid head")
    p=get(repo,"actions/workflows/"+str(WORKFLOWS[repo])+"/runs?"+urlencode({"head_sha":sha,"event":"push","branch":"main","per_page":100}))
    runs=p["workflow_runs"]
    need(p["total_count"]<=len(runs),"incomplete run page")
    rows=[r for r in runs if r.get("head_sha")==sha and r.get("head_branch")=="main" and r.get("event")=="push" and r.get("workflow_id")==WORKFLOWS[repo] and (r.get("repository") or {}).get("full_name")==repo]
    need(bool(rows),"no current push run")
    run=max(rows,key=lambda r:(r["created_at"],r["id"]))
    if run.get("status") in ACTIVE_PRODUCER_STATES:
        need(type(run.get("id")) is int and run["id"]>0 and type(run.get("run_attempt")) is int and run["run_attempt"]>0
             and run.get("conclusion") is None,"invalid active producer identity")
        need(get(repo,"git/ref/heads/main")["object"]["sha"]==sha,"head moved during active run observation")
        raise ActiveProducerRun(repo,sha,run)
    if run.get("status")=="completed" and run.get("conclusion") in UNSUCCESSFUL_PRODUCER_CONCLUSIONS:
        need(type(run.get("id")) is int and run["id"]>0 and type(run.get("run_attempt")) is int
             and run["run_attempt"]>0,"invalid unsuccessful producer identity")
        need(get(repo,"git/ref/heads/main")["object"]["sha"]==sha,"head moved during unsuccessful run observation")
        raise UnsuccessfulProducerRun(repo,sha,run)
    need(run.get("status")=="completed" and run.get("conclusion")=="success","current run not successful")
    run_id,attempt=run["id"],run["run_attempt"]
    need(type(run_id) is int and run_id>0 and type(attempt) is int and attempt>0,"invalid producer attempt")
    p=get(repo,f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    need(p["total_count"]<=len(p["jobs"]),"incomplete job page")
    p_jobs=p["jobs"]
    name,required=JOBS[repo]
    jobs=[j for j in p["jobs"] if j["name"]==name]
    need(len(jobs)==1 and jobs[0]["conclusion"]=="success","missing successful producer")
    job=jobs[0]
    need(type(job.get("id")) is int and job["id"]>0
         and type(job.get("run_id")) is int and job["run_id"]==run_id
         and type(job.get("run_attempt")) is int and job["run_attempt"]==attempt
         and job.get("head_sha")==sha and job.get("status")=="completed",
         "producer job provenance mismatch")
    for step in required:
        hits=[s for s in job["steps"] if s["name"]==step]
        need(len(hits)==1 and hits[0]["conclusion"]=="success","missing successful producer step")
    artifacts=[]; merged={}; optional_errors={}
    def created_during_exact_job(a):
        try:
            created=datetime.fromisoformat(a["created_at"].replace("Z","+00:00"))
            started=datetime.fromisoformat(job["started_at"].replace("Z","+00:00"))
            completed=datetime.fromisoformat(job["completed_at"].replace("Z","+00:00"))
        except (KeyError,TypeError,ValueError,AttributeError):
            raise ValueError("artifact/job attempt timestamps unavailable")
        need(created.tzinfo is not None and started.tzinfo is not None and completed.tzinfo is not None
             and started<=completed,"invalid artifact/job attempt timestamps")
        return started<=created<=completed

    for artifact_name,wanted in FILES[repo].items():
        p=get(repo,f"actions/runs/{run_id}/artifacts?"+urlencode({"name":artifact_name,"per_page":100}))
        rows=p["artifacts"]; need(p["total_count"]==len(rows),"incomplete artifact page")
        for candidate in rows:
            w=candidate["workflow_run"]
            need(candidate["name"]==artifact_name and w["id"]==run_id and w["head_sha"]==sha
                 and w.get("repository_id")==meta["id"],"artifact provenance mismatch")
        eligible=[a for a in rows if not a["expired"] and created_during_exact_job(a)]
        need(len(eligible)==1,"missing/ambiguous artifact for exact producer attempt")
        a=eligible[0]
        artifact_id=a["id"]; need(type(artifact_id) is int and artifact_id>0,"invalid artifact ID")
        max_uncompressed=artifact_uncompressed_limit(repo,artifact_name)
        merged.update(read_archive(fetch(repo,f"actions/artifacts/{artifact_id}/zip"),a["digest"],wanted,
                                   optional_errors=optional_errors if repo==SIM else None,
                                   strict_adm_json=True,max_uncompressed=max_uncompressed))
        artifacts.append({"id":artifact_id,"name":artifact_name,"digest":a["digest"]})
    native_source_error="; ".join(optional_errors.values()) or None
    if repo==SIM and native_source_error is None and "adm-r184-live-projection.json" in merged:
        try:
            merged["proportions_individual_receipt"]=proportions_source(repo,sha,get)
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
            native_source_error=provider_error_reason(exc)
    need(get(repo,"git/ref/heads/main")["object"]["sha"]==sha,"head moved during observation")
    row=project(repo,sha,merged,{"run_id":run_id,"attempt":attempt,"job_id":job["id"],"artifacts":artifacts,"event":"push"},
                isolate_native=True,native_source_error=native_source_error)
    row["ci_profile"]=ci_step_profile(job,sha,run_id)
    # One batch, same authenticated artifacts, no native CI dispatch. A
    # missing criterion receipt must not erase an independent native admission.
    try:
        if repo==PLAY and "criterion_dependency_evidence" in merged["qa-rdg-work-queue.json"]:
            queue=merged["qa-rdg-work-queue.json"]
            row["criterion_batch"]=play_criterion_batch(queue,sha,row["provenance"])
            # An unavailable Operations B recheck does not invalidate the
            # separately authenticated native partition or the CE01 receipt.
            if "individual_b_recheck" in queue["criterion_dependency_evidence"]:
                try:
                    row["criterion_batch"]["operations_b_source_review"]=observe_operations_b_source(queue,sha,row["provenance"],get)
                except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
                    row["criterion_batch"]["operations_b_source_review"]={"authority":OPERATIONS_B_AUTHORITY,
                        "repository":PLAY,"scope":SCOPE,"criterion":"B","checkout":sha,"status":"REVIEW_REQUIRED",
                        "reason":provider_error_reason(exc),"product_pass":False,
                        "reuse_authorized":False,"dispatch_authorized":False}
            # A CE01 receipt failure is localized and must not erase a
            # separately authenticated native partition.
            if queue.get("cell_ce01_dependency_evidence"):
                try:
                    row["criterion_batch"]["ce01_source_review"]=observe_ce01_source(queue,sha,row["provenance"],get,fetch,jobs=p_jobs,repo_id=meta["id"])
                except Exception as exc:
                    row["criterion_batch"]["ce01_source_review"]={"authority":CE01_AUTHORITY,"repository":PLAY,
                        "checkout":sha,"status":"REVIEW_REQUIRED","reason":provider_error_reason(exc),
                        "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}
        elif repo==SIM and "reuse_checks" in merged["phuma-certification-continuity.json"]["counts"]:
            queue=merged["phuma-certification-continuity.json"]
            # Legacy projections may contain only counts and labels. They
            # cannot bind a receipt to its current content or criterion.
            # Hold locally before any historical provider reads.
            need(all(isinstance(e.get(k),str) and HEX.fullmatch(e[k])
                     for e in queue["entries"] for k in ("content_hash","check_hash")),
                 "native index lacks individual numeric fingerprints")
            row["criterion_batch"]=observe_numeric_receipt_batch(queue,sha,row["provenance"],get,fetch)
        if "criterion_batch" in row:
            checked_criterion_batch(repo,row)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        row["criterion_batch"]={"status":"REVIEW_REQUIRED","authority":CRITERION_BATCH_AUTHORITY,
                                "repository":repo,"checkout":sha,"reason":provider_error_reason(exc),
                                "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}

    if repo==SIM and ("macro" in merged["phuma-certification-continuity.json"] or
                      "exclusive_exam" in merged["phuma-certification-continuity.json"]):
        try:
            queue=merged["phuma-certification-continuity.json"]
            source=exclusive_receipt_source(sha,get) if "exclusive_publication" in queue else None
            cell_sources=None
            cell_sources_error=None
            if queue.get("exclusive_publication",{}).get("scope")=="MULTI_SCOPE":
                try:
                    cell_sources=cell_receipt_sources(sha,get)
                except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
                    cell_sources_error=provider_error_reason(exc)
            row["contractual_adm"]=adm_contract_observation(
                adm_contract_source(sha,get),queue,sha,source,cell_sources,cell_sources_error
            )
        except Exception as exc:
            row["contractual_adm"]={"status":"UNKNOWN","reason":str(exc) if isinstance(exc,ValueError) else "Contract evidence unavailable or unsupported: "+type(exc).__name__,
                "targets":dict(ADM_TARGETS),"combined_target":55800}
        # The final Pages C09 projection is independent of historical M0.
        # Do not repeat a producer campaign just to reconcile this publication.
        if "exclusive_cell_publication" in queue:
            try:
                row["contractual_adm"].update(observe_final_pages_scopes(sha,run_id,meta["id"],get,fetch,
                    row["macro"].get("native_published",{}),e1=queue.get("proportions_study_publication")))
            except Exception as exc:
                for key,authority,scope in (("cell_final_pages",CELL_PAGES_AUTHORITY,"NATURALES-01"),
                    ("proportions_study_pages",PROPORTIONS_STUDY_AUTHORITY,PROPORTIONS_SCOPE)):
                    row["contractual_adm"][key]={"authority":authority,"scope":scope,
                        "checkout":sha,"status":"REVIEW_REQUIRED","reason":provider_error_reason(exc),"new_pass":0}
        # Study receipt failure must not erase the independently verified Simulacro.
        if "study_publication" in queue:
            contract=row["contractual_adm"]
            try:
                study=study_publication_observation(queue,sha,study_receipt_source(sha,get),
                    merged["adm-r146-live-projection.json"],row["macro"]["native_published"],
                    contract["simulacro"]["native_publication"])
                contract["estudio"]["native_publication"]=study
            except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
                contract["study_observation_status"]={"status":"UNKNOWN","reason":provider_error_reason(exc)}
        # Persist only checked IDs/hashes in the existing observation artifact.
        # A malformed role does not erase a valid sibling or historical projection.
        contract=row["contractual_adm"]
        for role,key in (("estudio","study_publication"),("simulacro","exclusive_publication")):
            if "native_publication" in contract.get(role,{}):
                try:
                    publication=contract[role]["native_publication"];rows=queue[key]["records"]
                    if role=="simulacro" and "by_scope" in publication:
                        publication=publication["by_scope"][SCOPE]
                        rows=[v for v in rows if v["scope"]["area"]=="matematicas" and v["scope"]["topic"]=="Aritmética" and v["scope"]["subtopic"]=="Operaciones"]
                    cohort=native_role_cohort(role,sha,rows,publication)
                    row.setdefault("native_role_cohorts",{})[role]=cohort
                except (ValueError,KeyError,TypeError,AttributeError) as exc:
                    contract.setdefault("native_role_cohort_errors",{})[role]=provider_error_reason(exc)
        need(get(repo,"git/ref/heads/main")["object"]["sha"]==sha,"head moved during contract observation")
    return row

NATIVE_ROLE_AUTHORITY={
    "estudio":"NATIVE_STUDY_SELECTOR_OBSERVED_NOT_UNION_CERTIFIED",
    "simulacro":"NATIVE_EXCLUSIVE_ADMISSIONS_OBSERVED_NOT_UNION_CERTIFIED",
}
NATIVE_ROLE_COHORT_SIZE={"estudio":150,"simulacro":24}


def native_role_cohort(role,checkout,rows,publication):
    """Projection from an already reconciled native producer receipt, never an admission."""
    need(role in NATIVE_ROLE_AUTHORITY and publication.get("authority")==NATIVE_ROLE_AUTHORITY[role]
         and publication.get("checkout")==checkout and SHA.fullmatch(checkout)
         and type(publication.get("new_pass")) is int and publication["new_pass"]==0,
         "native role publication mismatch")
    index=unique(rows)
    need(len(index)==NATIVE_ROLE_COHORT_SIZE[role],"unexpected native cohort size")
    records=[];accepted=[]
    for i,v in sorted(index.items()):
        need(v.get("bank_role")==role and HEX.fullmatch(v.get("content_hash",""))
             and v.get("semantic_status") in ("PASS_SEMANTIC","REVIEW"),"invalid native role record")
        if v["semantic_status"]=="PASS_SEMANTIC":
            need(v.get("oracle_status")=="VERIFIED","native role oracle missing")
            accepted.append(i)
        records.append({"id":i,"content_hash":v["content_hash"]})
    need(len({v["content_hash"] for v in records})==len(records)
         and type(publication.get("observed_native_admissions")) is int
         and publication["observed_native_admissions"]==len(accepted),"native role acceptance mismatch")
    scope=SCOPE+"/"+role
    return {"authority":"OBSERVED_NATIVE_ROLE_COHORT_NO_NEW_PASS","repository":SIM,"checkout":checkout,
            "scope":scope,"role":role,"criterion":"PASS_SEMANTIC","denominator":len(records),
            "cohort_sha256":hash_json({"repository":SIM,"scope":scope,"criterion":"PASS_SEMANTIC","records":records}),
            "records":records,"accepted_ids":accepted,"new_pass":0}


def checked_native_role(snapshot,role):
    member=snapshot["members"].get(SIM)
    if member is None:return None
    projection=member.get("native_role_cohorts",{}).get(role)
    if projection is None:return None
    checked_projection(SIM,member)
    scope=SCOPE+"/"+role
    need(projection.get("authority")=="OBSERVED_NATIVE_ROLE_COHORT_NO_NEW_PASS"
         and projection.get("repository")==SIM and projection.get("checkout")==member["checkout"]
         and projection.get("scope")==scope and projection.get("role")==role
         and projection.get("criterion")=="PASS_SEMANTIC"
         and type(projection.get("new_pass")) is int and projection["new_pass"]==0,
         "native role identity mismatch")
    records=projection["records"];index=unique(records)
    need(records==[{"id":i,"content_hash":v["content_hash"]} for i,v in sorted(index.items())]
         and all(HEX.fullmatch(v["content_hash"]) for v in records)
         and len({v["content_hash"] for v in records})==len(records)
         and type(projection.get("denominator")) is int
         and projection["denominator"]==len(records)==NATIVE_ROLE_COHORT_SIZE[role]
         and projection["cohort_sha256"]==hash_json({"repository":SIM,"scope":scope,
             "criterion":"PASS_SEMANTIC","records":records}),"native role cohort mismatch")
    accepted=projection["accepted_ids"]
    need(isinstance(accepted,list) and all(isinstance(i,str) for i in accepted)
         and accepted==sorted(set(accepted)) and set(accepted)<=set(index),"native role accepted IDs mismatch")
    role_row=snapshot["contractual_adm"]["roles"][role];pub=role_row["native_publication"]
    minimum=role_row.get("confirmed_minimum")
    # Final Pages expands the macro floor, never the fixed Operations cohort.
    # Replay the existing producer rules before reading the pre-Pages subtotal.
    if "cell_final_pages" in role_row or "proportions_study_pages" in role_row:
        observations=snapshot["contractual_adm"].get("member_observations",{})
        need(isinstance(observations,dict) and SIM in observations,"missing Pages role observations")
        expected=contractual_macro({SIM:member},{},observations,snapshot["observed_at"])["roles"][role]
        need(expected==role_row and type(minimum) is int
             and role_row.get("minimum_authority")=="NATIVE_SCOPE_PUBLICATION_NOT_BILATERAL_EXCLUSIVITY"
             and pub.get("authority")==NATIVE_ROLE_AUTHORITY[role]
             and pub.get("checkout")==member["checkout"]
             and type(pub.get("new_pass")) is int and pub["new_pass"]==0
             and type(pub.get("observed_native_admissions")) is int
             and 0<pub["observed_native_admissions"]<minimum,"inconsistent Pages role summary")
        minimum=pub["observed_native_admissions"]
    if role=="simulacro" and "by_scope" in pub:
        need(pub.get("observed_native_admissions")==minimum and pub.get("checkout")==member["checkout"],
             "multi-scope summary mismatch")
        if minimum==33:
            need(set(pub["by_scope"])=={SCOPE,"NATURALES-01"}
                 and pub["by_scope"]["NATURALES-01"]["observed_native_admissions"]==9
                 and (pub.get("scope_complete",True) is True or
                      (pub.get("scope_complete") is False
                       and pub.get("additional_observation_status",{}).get("status")=="UNKNOWN"
                       and type(pub["additional_observation_status"].get("unverified_records")) is int
                       and pub["additional_observation_status"]["unverified_records"]>0)),"multi-scope summary mismatch")
        else:
            need(minimum==24 and set(pub["by_scope"])=={SCOPE}
                 and pub.get("scope_complete") is False
                 and pub.get("cell_observation_status",{}).get("status")=="UNKNOWN","partial scope summary mismatch")
        pub=pub["by_scope"][SCOPE];minimum=24
    need(pub.get("authority")==NATIVE_ROLE_AUTHORITY[role]
         and pub.get("checkout")==role_row.get("checkout")==member["checkout"]
         and type(pub.get("observed_native_admissions")) is int
         and pub["observed_native_admissions"]==minimum==len(accepted)
         and type(pub.get("new_pass")) is int and pub["new_pass"]==0
         and snapshot["contractual_adm"].get("exclusive_identity_verified") is False,
         "native role summary mismatch")
    return projection,member["provenance"]


def check_history_job(checkout,provenance,seen):
    # A producer job remains bound to one run, attempt and checkout across gaps.
    # A repeated observation of the same identity is not a new execution.
    job=provenance["job_id"]
    fingerprint=(provenance["run_id"],provenance["attempt"],checkout)
    need(job not in seen or seen[job]==fingerprint,"contradictory history producer job identity")
    seen[job]=fingerprint


def check_history_artifacts(provenance,seen):
    for artifact in provenance["artifacts"]:
        ident=artifact["id"]
        fingerprint=(artifact["name"],artifact["digest"])
        need(ident not in seen or seen[ident]==fingerprint,"contradictory history artifact identity")
        seen[ident]=fingerprint


def native_role_pace(captures,causal_projections=None):
    """Independent fixed-cohort publication histories, not global productivity.
    Legacy artifacts without role IDs start a new baseline, never a zero.
    """
    reports={}
    for role in NATIVE_ROLE_AUTHORITY:
        status={"scope":SCOPE+"/"+role,"target_global":ADM_TARGETS[role],"status":"UNKNOWN",
                "distinct_windows":0,"accepted_count":None,"net":None,"revoked":None,
                "action":"MEASURE_AND_CONTINUE","global_certified":None,"global_percentage":None}
        try:
            chain=[];boundary="START_OF_HISTORY";previous_time=None
            seen_checkouts={};seen_runs={};seen_jobs={};seen_artifacts={}
            for snapshot in captures:
                now=capture_envelope(snapshot)
                need(previous_time is None or now>previous_time,"nonchronological role captures")
                previous_time=now
                current=checked_native_role(snapshot,role)
                if current is None:
                    chain=[];boundary="MISSING_ROLE_PROJECTION"
                    continue
                p,provenance=current
                check_history_artifacts(provenance,seen_artifacts)
                checkout=p["checkout"];run=provenance["run_id"]
                revisited=checkout in seen_checkouts
                if revisited:
                    need(seen_checkouts[checkout]==(p,provenance),"contradictory immutable native role")
                need(run not in seen_runs or seen_runs[run]==checkout,"reused native role run")
                check_history_job(checkout,provenance,seen_jobs)
                seen_checkouts[checkout]=(p,provenance);seen_runs[run]=checkout
                if chain:
                    old,oldprov,_=chain[-1]
                    if old["checkout"]==p["checkout"]:
                        need(old==p and oldprov==provenance,"contradictory immutable native role")
                        continue
                    if revisited:
                        chain=[];boundary="REVISITED_CHECKOUT"
                    elif old["cohort_sha256"]!=p["cohort_sha256"] or old["denominator"]!=p["denominator"]:
                        chain=[];boundary="COHORT_CHANGED"
                chain.append((p,provenance,snapshot["observed_at"]))
            status["history_boundary"]=boundary
            if chain:
                latest,prov,end=chain[-1]
                status.update(status="MEASURE",checkout=latest["checkout"],cohort_sha256=latest["cohort_sha256"],
                              denominator=latest["denominator"],accepted_count=len(latest["accepted_ids"]),
                              producer_run=prov["run_id"],observed_at=end)
                windows=[]
                for (a,ap,start),(b,bp,finish) in zip(chain,chain[1:]):
                    windows.append({"line":"ADM","scope":latest["scope"],"repository":SIM,
                        "criterion":"PASS_SEMANTIC","cohort_sha256":b["cohort_sha256"],"denominator":b["denominator"],
                        "before_sha":a["checkout"],"after_sha":b["checkout"],"start":start,"end":finish,
                        "source_kind":"REVIEWED_LOCAL_LEDGER",
                        "evidence_ref":f"Native {role} GitHub run {ap['run_id']} at {start} -> {bp['run_id']} at {finish}",
                        "accepted_before":a["accepted_ids"],"accepted_after":b["accepted_ids"]})
                if windows:
                    result=summarize({"windows":windows})
                    measured=result["members"][0];sac=result["sac"][0]
                    status.update(status="COMPARABLE_WINDOWS",distinct_windows=len(windows),
                                  net=measured["net"],revoked=measured["revoked"],action=sac["action"],
                                  diagnostic=measured,sac=sac)
        except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
            status.update(status="UNKNOWN",distinct_windows=0,accepted_count=None,net=None,revoked=None,
                          action="MEASURE_AND_CONTINUE",reason=provider_error_reason(exc))
            status.pop("diagnostic",None);status.pop("sac",None)
        reports[role]=status
    # Reviewed causal cases apply only to exact native role windows; orphaned
    # or duplicate identities are rejected rather than silently discarded.
    reviewed=[] if causal_projections is None else causal_projections
    need(isinstance(reviewed,list),"invalid native causal projections")
    measured=[row["diagnostic"] for row in reports.values() if row["status"]=="COMPARABLE_WINDOWS"]
    selected=sac_from_pace(measured,[],reviewed)
    by_scope={row["scope"]:row for row in selected}
    for row in reports.values():
        if row["status"]=="COMPARABLE_WINDOWS":
            row["sac"]=by_scope[row["scope"]]
            row["action"]=row["sac"]["action"]
    return {"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH","roles":reports,
            **({"causal_projections":reviewed} if reviewed else {}),
            "limitations":"Native role cohorts only; no bilateral mapping, global union, active time or implied zero for missing evidence."}


def screen(a,b):
    need(a["identity_revision"]==b["identity_revision"],"identity revisions differ")
    result={}
    for k in ("prompt_sha256","stimulus_sha256"):
        left={};right={}
        for row in a["identity"]:left.setdefault(row[k],[]).append(row["id"])
        for row in b["identity"]:right.setdefault(row[k],[]).append(row["id"])
        result[k]=[{"hash":h,"play_ids":sorted(left[h]),"sim_ids":sorted(right[h])} for h in sorted(left.keys()&right.keys())]
    return {"status":"EXACT_SCREEN_ONLY","matches":result,"semantic_originality_verified":False,"limitations":"Play game models only, not RDG or exam; Sim legacy bank; no structural or semantic clearance"}

def capture(observe=observe_member):
    # Independent read-only member observations; no shared ledger writers.
    from concurrent.futures import ThreadPoolExecutor
    from time import monotonic
    def observe_timed(repo):
        start=monotonic()
        return dict(observe(repo)), round(monotonic()-start, 6)
    members={};errors={};ci_profiles={};observation_seconds={};contractual={}
    
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures={repo:executor.submit(observe_timed,repo) for repo in (PLAY,SIM)}
        for repo in (PLAY,SIM):
            try:
                row,seconds=futures[repo].result()
                # Validate identity before accepting any member or its side receipts.
                need(row.get("repository")==repo,"member identity mismatch")
                observation_seconds[repo]=seconds
                # Timing remains outside immutable ledger projections and cannot change pace history.
                if "ci_profile" in row: ci_profiles[repo]=row.pop("ci_profile")
                if "contractual_adm" in row:contractual[repo]=row.pop("contractual_adm")
                members[repo]=row
            except Exception as exc:
                errors[repo]={"type":type(exc).__name__,"status":"UNKNOWN","reason":provider_error_reason(exc)}
                if isinstance(exc,ActiveProducerRun) and checked_active_producer(repo,exc.campaign.get("checkout"),exc.campaign):
                    errors[repo]["active_producer"]=exc.campaign
                elif isinstance(exc,UnsuccessfulProducerRun) and exc.observation["repository"]==repo:
                    errors[repo]["unsuccessful_producer"]=exc.observation
    pair_screen=None;pair_screen_error=None
    if len(members)==2:
        try:
            pair_screen=screen(members[PLAY],members[SIM])
        except (ValueError,KeyError,TypeError) as exc:
            # A failed bilateral comparison cannot erase independently observed members.
            # No originality result is published in this case.
            pair_screen_error={"status":"UNKNOWN","reason":provider_error_reason(exc)}
    observed_at=datetime.now(timezone.utc).isoformat()
    return {"schema":1,"observed_at":observed_at,"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","members":members,"errors":errors,"ci_profiles":ci_profiles,"observation_seconds":observation_seconds,
            "contractual_adm":contractual_macro(members,errors,contractual,observed_at),
            "pair_screen":pair_screen,"pair_screen_error":pair_screen_error}

def contractual_macro(members,errors,contractual,observed_at):
    """Approved targets survive producer failure; no cross-role PASS inference."""
    def unknown(role,repo):
        member=members.get(repo)
        return {"target":ADM_TARGETS[role],"certified":None,"confirmed_minimum":None,
                "percentage":None,"remaining":None,"status":"UNKNOWN",
                "checkout":member["checkout"] if member else None,
                "reason":errors.get(repo,{}).get("reason") or "Exclusive current acceptance not reconciled."}
    roles={role:unknown(role,repo) for role,repo in
           (("play",PLAY),("estudio",SIM),("simulacro",SIM),("repaso",PLAY))}
    # Native Play per-ID observations are not an exclusive union certificate.
    if PLAY in members:
        m=members[PLAY]["macro"]
        minimum=m.get("confirmed_minimum")
        if type(minimum) is int and 0<=minimum<=ADM_TARGETS["play"]:
            roles["play"]["confirmed_minimum"]=minimum
            roles["play"]["minimum_authority"]="NATIVE_PLAY_OBSERVED_NOT_BILATERAL_EXCLUSIVITY"
    if SIM in members:
        native=members[SIM]["macro"]
        roles["estudio"]["historical_native_admissions_unallocated"]=native.get("certified_in_observed_inventory")
        if "native_publication_status" in native:
            roles["estudio"]["native_publication_status"]=native["native_publication_status"]
        receipt=contractual.get(SIM,{})
        if receipt.get("authority")=="CONTRACTUAL_TARGETS_OBSERVATION_ONLY":
            study=receipt.get("estudio",{}).get("native_publication")
            if isinstance(study,dict):
                roles["estudio"]["native_publication"]=study
                minimum=study.get("observed_native_admissions")
                if (study.get("authority")=="NATIVE_STUDY_SELECTOR_OBSERVED_NOT_UNION_CERTIFIED"
                    and study.get("checkout")==members[SIM]["checkout"]
                    and type(minimum) is int and 0<minimum<=ADM_TARGETS["estudio"]
                    and type(study.get("new_pass")) is int and study["new_pass"]==0
                    and study.get("exclusive_union_verified") is False):
                    roles["estudio"]["confirmed_minimum"]=minimum
                    roles["estudio"]["minimum_authority"]="NATIVE_STUDY_SELECTOR_NOT_BILATERAL_EXCLUSIVITY"
            if "study_observation_status" in receipt:
                roles["estudio"]["study_observation_status"]=receipt["study_observation_status"]
            roles["simulacro"]["candidate_review"]=receipt["simulacro"].get("candidate_review")
            roles["simulacro"]["contract_verified"]=True
            if "native_publication" in receipt["simulacro"]:
                publication=receipt["simulacro"]["native_publication"]
                roles["simulacro"]["native_publication"]=publication
                # Like Play, report a native lower bound, not a certified
                # bilateral union. The historical candidate review is not
                # another cohort and must never be added to this count.
                minimum=publication.get("observed_native_admissions")
                if (publication.get("authority")=="NATIVE_EXCLUSIVE_ADMISSIONS_OBSERVED_NOT_UNION_CERTIFIED"
                    and publication.get("checkout")==members[SIM]["checkout"]
                    and type(minimum) is int and 0<minimum<=ADM_TARGETS["simulacro"]
                    and type(publication.get("new_pass")) is int and publication["new_pass"]==0
                    and publication.get("full_exam_enabled") is False):
                    roles["simulacro"]["confirmed_minimum"]=minimum
                    roles["simulacro"]["minimum_authority"]="NATIVE_SIM_OBSERVED_NOT_BILATERAL_EXCLUSIVITY"
        else:
            roles["simulacro"]["contract_verified"]=False
            roles["simulacro"]["contract_observation_reason"]=receipt.get("reason","No current contractual receipt")
        # Current final Pages proves the Cell scope independently, including
        # the six omitted by the pre-Pages M0 projection. Never add a prior
        # Cell subset to its successor or transfer this evidence to another scope.
        cell=receipt.get("cell_final_pages") or {}
        if (cell.get("authority")==CELL_PAGES_AUTHORITY and cell.get("status")=="OBSERVED"
            and cell.get("checkout")==members[SIM]["checkout"] and cell.get("scope")=="NATURALES-01"
            and cell.get("new_pass")==0 and cell.get("exclusive_union_verified") is False
            and cell.get("full_exam_enabled") is False and cell.get("estudio")==150 and cell.get("simulacro")==18):
            for role in ("estudio","simulacro"):
                roles[role]["cell_final_pages"]={k:v for k,v in cell.items() if k!="records"}
            study=receipt.get("estudio",{}).get("native_publication") or {}
            sim=receipt.get("simulacro",{}).get("native_publication") or {}
            ops_study=150 if (study.get("scope")==SCOPE and roles["estudio"].get("confirmed_minimum")==150) else 0
            ops_sim=sim.get("by_scope",{}).get(SCOPE,sim)
            ops_exam=24 if (ops_sim.get("observed_native_admissions")==24
                and type(roles["simulacro"].get("confirmed_minimum")) is int
                and roles["simulacro"]["confirmed_minimum"]>=24) else 0
            for role,minimum in (("estudio",ops_study+150),("simulacro",ops_exam+18)):
                roles[role]["confirmed_minimum"]=max(roles[role].get("confirmed_minimum") or 0,minimum)
                roles[role]["minimum_authority"]="NATIVE_SCOPE_PUBLICATION_NOT_BILATERAL_EXCLUSIVITY"
        proportions=receipt.get("proportions_study_pages") or {}
        confirmed_e1=(proportions.get("successors_review")==0 and proportions.get("native_successors_observed")==3
                      and hash_json(proportions.get("reported_e1"))==PROPORTIONS_E1_DIGEST)
        if (proportions.get("authority")==PROPORTIONS_STUDY_AUTHORITY and proportions.get("status")=="OBSERVED"
            and proportions.get("checkout")==members[SIM]["checkout"] and proportions.get("scope")==PROPORTIONS_SCOPE
            and proportions.get("active")==150 and proportions.get("historical_admissions_retained")==147
            and (proportions.get("successors_review")==3 or confirmed_e1) and proportions.get("new_pass")==0
            and proportions.get("retirement_authorized") is False and proportions.get("reuse_authorized") is False
            and proportions.get("exclusive_union_verified") is False):
            study=receipt.get("estudio",{}).get("native_publication") or {}
            ops=150 if (study.get("scope")==SCOPE and study.get("authority")=="NATIVE_STUDY_SELECTOR_OBSERVED_NOT_UNION_CERTIFIED"
                and study.get("checkout")==members[SIM]["checkout"] and study.get("observed_native_admissions")==150
                and study.get("new_pass")==0 and study.get("exclusive_union_verified") is False) else 0
            cell_min=150 if roles["estudio"].get("cell_final_pages") else 0
            roles["estudio"]["confirmed_minimum"]=max(roles["estudio"].get("confirmed_minimum") or 0,ops+cell_min+(150 if confirmed_e1 else 147))
            roles["estudio"]["minimum_authority"]="NATIVE_SCOPE_PUBLICATION_NOT_BILATERAL_EXCLUSIVITY"
            roles["estudio"]["proportions_study_pages"]={k:v for k,v in proportions.items() if k not in ("records","reported_e1")}
    return {"authority":"CONTRACTUAL_TARGETS_OBSERVATION_ONLY","observed_at":observed_at,
            "targets":dict(ADM_TARGETS),"combined_target":55800,"combined_certified":None,
            "combined_percentage":None,"combined_remaining":None,"exclusive_identity_verified":False,
            "roles":roles,"member_observations":contractual,
            "limitations":"Targets are owner-approved; current numerator and exclusive union require independent evidence. Repaso is not a reactivo."}


def observation_summary(result):
    """Single tested log projection; keep full evidence in existing artifact."""
    members={}
    for repo,row in result["members"].items():
        macro={k:v for k,v in row["macro"].items() if k!="subtopics"}
        if "native_published" in macro:
            macro["native_published"]={k:v for k,v in macro["native_published"].items() if k!="records"}
        members[repo]={"checkout":row["checkout"],"denominator":row["denominator"],
                       "accepted":len(row["accepted_ids"]),"counts":row["counts"],
                       "macro":macro,"provenance":row["provenance"]}
        if "criterion_batch" in row:
            b=row["criterion_batch"]
            members[repo]["criterion_batch"]={k:b.get(k) for k in ("status","counts","criterion","reason") if k in b}
            if "native_consumer_review" in b:
                nc=b["native_consumer_review"]
                members[repo]["criterion_batch"]["native_consumer_review"]={k:nc[k] for k in
                    ("status","counts","remaining_criterion_counts","native_inventory","reason") if k in nc}
            if "ce01_source_review" in b:
                ce=b["ce01_source_review"]
                members[repo]["criterion_batch"]["ce01_source_review"]={k:ce[k] for k in
                    ("status","reason","dependency_count","runtime_match","historical_pages_verified","component_m4","component_review") if k in ce}
                members[repo]["criterion_batch"]["ce01_source_review"]["records"]=len(ce.get("records",[]))
    screen=result["pair_screen"]
    return {"observed_at":result["observed_at"],"members":members,"errors":result["errors"],
            "contractual_adm":result["contractual_adm"],"pace":result.get("pace"),
            "pair_screen_error":result.get("pair_screen_error"),
            "exact_matches":None if screen is None else {k:len(v) for k,v in screen["matches"].items()}}


def checked_projection(repo,row):
    # Historical captures must be authenticated by the caller. These checks
    # enforce internal scope/cohort/provenance, not an independent signature.
    need(repo in WORKFLOWS and row["repository"]==repo and row["scope"]==SCOPE
         and row["criterion"]=="PASS_SEMANTIC" and row["identity_revision"]==IDENTITY,
         "capture member/scope/revision mismatch")
    need(isinstance(row["checkout"],str) and SHA.fullmatch(row["checkout"]),"invalid capture checkout")
    members=unique(row["identity"])
    for item in members.values():
        need(all(isinstance(item.get(k),str) and HEX.fullmatch(item[k]) for k in ("prompt_sha256","stimulus_sha256")),"invalid capture identity")
    need(type(row["denominator"]) is int and row["denominator"]==len(members),"invalid capture denominator")
    expected=hash_json({"scope":SCOPE,"criterion":"PASS_SEMANTIC","repository":repo,"ids":sorted(members)})
    need(row["cohort_sha256"]==expected,"capture cohort mismatch")
    accepted=row["accepted_ids"]
    need(isinstance(accepted,list) and all(isinstance(i,str) for i in accepted)
         and len(set(accepted))==len(accepted) and set(accepted)<=set(members),"invalid capture accepted IDs")
    p=row["provenance"]
    need(p["event"]=="push" and type(p["attempt"]) is int and p["attempt"]==1
         and all(type(p[k]) is int and p[k]>0 for k in ("run_id","job_id")),"invalid capture producer")
    artifacts=p["artifacts"]
    need(isinstance(artifacts,list) and len(artifacts)==len(FILES[repo])
         and {a["name"] for a in artifacts}==set(FILES[repo])
         and len({a["id"] for a in artifacts})==len(artifacts)
         and all(type(a["id"]) is int and a["id"]>0 and isinstance(a["digest"],str)
                 and re.fullmatch(r"sha256:[0-9a-f]{64}",a["digest"]) for a in artifacts),
         "invalid capture artifacts")
    return row

def capture_envelope(capture):
    """Validate shared capture identity; each consumer validates its own member."""
    need(capture.get("schema")==1 and capture.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE","unsupported capture")
    need(isinstance(capture.get("members"),dict) and isinstance(capture.get("errors"),dict),"invalid capture shape")
    need(set(capture["members"]) | set(capture["errors"]) == set(WORKFLOWS)
         and not set(capture["members"]) & set(capture["errors"]),"invalid capture membership")
    return when(capture["observed_at"])

def checked_capture(capture):
    observed=capture_envelope(capture)
    for repo,row in capture["members"].items(): checked_projection(repo,row)
    return observed

def windows(before,after):
    start,end=checked_capture(before),checked_capture(after)
    need(start<end,"capture times must strictly increase")
    result=[]
    for repo,current in after["members"].items():
        old=before["members"].get(repo)
        if not old:continue
        if old["checkout"]==current["checkout"]:
            for key in ("accepted_ids","identity","cohort_sha256","denominator","provenance"):
                need(old[key]==current[key],"contradictory immutable checkout projection")
        else:
            need(old["provenance"]["run_id"]!=current["provenance"]["run_id"],"run reused across different checkouts")
        if old["cohort_sha256"]!=current["cohort_sha256"] or old["denominator"]!=current["denominator"]:continue
        result.append({"line":"ADM","repository":repo,"scope":SCOPE,"criterion":"PASS_SEMANTIC","cohort_sha256":current["cohort_sha256"],"denominator":current["denominator"],
                       "before_sha":old["checkout"],"after_sha":current["checkout"],"source_kind":"REVIEWED_LOCAL_LEDGER",
                       "evidence_ref":f"GitHub run {old['provenance']['run_id']} at {before['observed_at']} -> {current['provenance']['run_id']} at {after['observed_at']}",
                       "start":before["observed_at"],"end":after["observed_at"],"accepted_before":old["accepted_ids"],"accepted_after":current["accepted_ids"]})
    # No mapping hash: objective equivalence still needs independent review.
    return result

def history_windows(captures):
    """Calendar-only diagnostic (not publication productivity or SAC input).

    Latest consecutive comparable calendar windows per member.

    Do not bridge missing evidence or a changed cohort; do not interpret
    calendar intervals as active work. Caller selects real execution windows.
    """
    need(len(captures)>=2,"need at least two captures")
    chains={}
    for before,after in zip(captures,captures[1:]):
        rows={w["repository"]:w for w in windows(before,after)}
        chains={repo:chains.get(repo,[])+[row] for repo,row in rows.items()}
    return [w for repo in WORKFLOWS for w in chains.get(repo,[])]

COORDINATOR="c2melendez/Academia_Play"
COORDINATOR_WORKFLOW=425123083

def prior_captures(get=get_json,fetch=get_bytes,limit=7,*,before_observed=None):
    """Read only bounded, authenticated prior coordinator push artifacts.
    A missing/expired artifact breaks history rather than inventing a window.
    """
    need(type(limit) is int and 1<=limit<=7,"invalid history limit")
    data=get(COORDINATOR,"actions/runs?"+urlencode({"branch":"main","event":"push","per_page":30}))
    runs=[r for r in data["workflow_runs"] if r.get("workflow_id")==COORDINATOR_WORKFLOW and r.get("head_branch")=="main" and r.get("event")=="push" and (r.get("repository") or {}).get("full_name")==COORDINATOR and r.get("status")=="completed"]
    runs=sorted(runs,key=lambda r:(r["created_at"],r["id"]),reverse=True)[:limit]
    repo_id=get(COORDINATOR,"")["id"]
    captures=[]; errors=[]
    # Runs are enumerated newest first by creation, but concurrent jobs may
    # finish and capture out of order. Never sort their observations to invent
    # a contiguous chain, nor discard an already authenticated newer suffix.
    upper=when(before_observed) if before_observed is not None else None
    seen_runs=set();seen_artifacts=set()
    for run in runs:
        try:
            need(run.get("conclusion")=="success" and type(run.get("run_attempt")) is int
                 and run["run_attempt"]==1,"coordinator run not eligible")
            run_id=run["id"]; sha=run["head_sha"]
            need(type(run_id) is int and run_id>0 and isinstance(sha,str) and SHA.fullmatch(sha),"invalid history checkout")
            need(run_id not in seen_runs,"duplicate coordinator history run")
            seen_runs.add(run_id)
            data=get(COORDINATOR,f"actions/runs/{run_id}/artifacts?"+urlencode({"name":"stem-adm-observation","per_page":100}))
            need(data["total_count"]==len(data["artifacts"])==1,"missing history artifact")
            a=data["artifacts"][0]; w=a["workflow_run"]
            need(a["name"]=="stem-adm-observation" and not a["expired"] and w["id"]==run_id and w["head_sha"]==sha and w.get("repository_id")==repo_id,"history provenance mismatch")
            aid=a["id"]; need(type(aid) is int and aid>0,"invalid history artifact ID")
            need(aid not in seen_artifacts,"duplicate coordinator history artifact")
            seen_artifacts.add(aid)
            capture=read_archive(fetch(COORDINATOR,f"actions/artifacts/{aid}/zip"),a["digest"],["stem-adm-observation.json"],strict_adm_json=True)["stem-adm-observation.json"]
            # Archive digest and producer identity are still checked above.
            # A malformed member must not discard a valid independent producer.
            observed=capture_envelope(capture)
            need(when(run["created_at"])<=observed<=when(run["updated_at"]),"capture outside producer run")
            need(upper is None or observed<upper,"nonchronological coordinator history boundary")
            captures.append(capture)
            upper=observed
        except Exception as exc:
            errors.append({"run_id":run.get("id"),"status":"UNKNOWN","reason":str(exc) if isinstance(exc,ValueError) else "provider or artifact unavailable"})
            break
    return list(reversed(captures)),errors

def publication_history(captures):
    """Independent producer windows, never bridge a gap or count a repeated SHA."""
    previous_time=None
    for snapshot in captures:
        now=capture_envelope(snapshot)
        need(previous_time is None or previous_time<now,"capture times must strictly increase")
        previous_time=now
    result=[];states={}
    for repo in WORKFLOWS:
        chain=[];boundary="START_OF_HISTORY";last_observed=None
        seen_checkouts={};seen_runs={};seen_jobs={};seen_artifacts={}
        try:
            for snapshot in captures:
                current=snapshot["members"].get(repo)
                if current is None:
                    chain=[];boundary="MISSING_MEMBER"
                    continue
                checked_projection(repo,current)
                check_history_artifacts(current["provenance"],seen_artifacts)
                last_observed=snapshot
                checkout=current["checkout"];run=current["provenance"]["run_id"]
                identity={k:current[k] for k in ("accepted_ids","identity","cohort_sha256","denominator","provenance")}
                revisited=checkout in seen_checkouts
                if revisited:
                    need(seen_checkouts[checkout]==identity,"contradictory immutable producer")
                need(run not in seen_runs or seen_runs[run]==checkout,"run reused across different checkouts")
                check_history_job(checkout,current["provenance"],seen_jobs)
                seen_checkouts[checkout]=identity;seen_runs[run]=checkout
                if chain:
                    prior=chain[-1]["members"][repo]
                    if prior["cohort_sha256"]!=current["cohort_sha256"] or prior["denominator"]!=current["denominator"]:
                        chain=[];boundary="COHORT_CHANGED"
                    elif prior["checkout"]==current["checkout"]:
                        for key in ("accepted_ids","identity","cohort_sha256","denominator","provenance"):
                            need(prior[key]==current[key],"contradictory unchanged producer")
                        continue
                    elif revisited:
                        # Returning to a previously measured immutable revision is
                        # not another production execution. Break the rate chain.
                        chain=[];boundary="REVISITED_CHECKOUT"
                chain.append(snapshot)
            rows=[]
            for before,after in zip(chain,chain[1:]):
                old=before["members"][repo];current=after["members"][repo]
                need(old["checkout"]!=current["checkout"] and
                     old["provenance"]["run_id"]!=current["provenance"]["run_id"],
                     "run reused across different checkouts")
                # Only inspect the selected member. Another producer's repeated
                # projection or diagnostic additions cannot reject this window.
                rows.append({"line":"ADM","repository":repo,"scope":SCOPE,"criterion":"PASS_SEMANTIC",
                    "cohort_sha256":current["cohort_sha256"],"denominator":current["denominator"],
                    "before_sha":old["checkout"],"after_sha":current["checkout"],"source_kind":"REVIEWED_LOCAL_LEDGER",
                    "evidence_ref":f"GitHub run {old['provenance']['run_id']} at {before['observed_at']} -> {current['provenance']['run_id']} at {after['observed_at']}",
                    "start":before["observed_at"],"end":after["observed_at"],"accepted_before":old["accepted_ids"],"accepted_after":current["accepted_ids"]})
            result.extend(rows)
            current=captures[-1]["members"].get(repo) if captures else None
            states[repo]={"status":"COMPARABLE_WINDOWS" if rows else "MEASURE" if current else "UNKNOWN",
                "history_boundary":boundary,"distinct_windows":len(rows),
                "current_checkout":current["checkout"] if current else None,
                "last_observed_checkout":last_observed["members"][repo]["checkout"] if last_observed else None,
                "last_observed_at":last_observed["observed_at"] if last_observed else None,
                "criterion":"PASS_SEMANTIC","scope":SCOPE,
                "cohort_kind":"LEGACY_BILATERAL_OPERACIONES" if repo==SIM else "PLAY_NATIVE_OPERACIONES",
                "current_net":None,"native_admissions_included":False}
        except (ValueError,KeyError,TypeError,AttributeError) as exc:
            states[repo]={"status":"UNKNOWN","history_boundary":"CONTRADICTORY_MEMBER_HISTORY",
                "distinct_windows":0,"current_checkout":None,"current_net":None,
                "reason":provider_error_reason(exc),"native_admissions_included":False}
    return result,states


def distinct_publication_windows(captures):
    """Distinct observed producer checkouts, not agent execution time."""
    return publication_history(captures)[0]


def ci_timing_history(captures):
    """DEP-10: descriptive timings of distinct authenticated producer jobs.
    No inference of queue time, active academic time, or causal speedup.
    """
    from math import ceil, isfinite
    from statistics import median
    def duration(x):
        return type(x) in (int,float) and isfinite(x) and x>=0
    def profile(snapshot,repo):
        member=snapshot["members"].get(repo)
        p=snapshot.get("ci_profiles",{}).get(repo)
        if not member or not isinstance(p,dict) or p.get("status")!="OBSERVED_PRODUCER_JOB":
            return None
        checked_projection(repo,member)
        provenance=member["provenance"]
        need(p.get("authority")=="CI_TIME_OBSERVATION_ONLY" and p.get("checkout")==member["checkout"]
             and type(p.get("run_id")) is int and type(p.get("job_id")) is int
             and p.get("run_id")==provenance["run_id"] and p.get("job_id")==provenance["job_id"]
             and p.get("job_name")==JOBS[repo][0] and p.get("active_hours") is None,
             "CI timing provenance mismatch")
        total=p["job_seconds"];measured=p["measured_step_seconds"];other=p["unattributed_seconds"]
        need(all(duration(x) for x in (total,measured,other)) and abs(total-measured-other)<1e-6,
             "CI timing totals mismatch")
        steps=p["steps"]
        need(isinstance(steps,list) and bool(steps),"missing timing steps")
        need(all(type(x["number"]) is int and x["number"]>0 and isinstance(x["name"],str)
                 and x["name"].strip() and duration(x["seconds"]) for x in steps),"invalid timing step")
        need(len({x["number"] for x in steps})==len(steps)
             and abs(sum(x["seconds"] for x in steps)-measured)<1e-6,"CI timing step mismatch")
        ordered=sorted(steps,key=lambda x:x["number"])
        signature=hash_json([p["job_name"],[[x["number"],x["name"],x.get("conclusion")] for x in ordered]])
        return {"checkout":p["checkout"],"run_id":p["run_id"],"job_id":p["job_id"],
                "job_seconds":total,"measured_step_seconds":measured,"unattributed_seconds":other,
                "signature":signature,"steps":ordered}
    def stats(values):
        return {"p50_seconds":median(values),"p95_seconds":sorted(values)[ceil(.95*len(values))-1]} if len(values)>=3 else {"p50_seconds":None,"p95_seconds":None}
    reports={}
    for repo in WORKFLOWS:
        chain=[];boundary="START_OF_HISTORY";seen={};previous=None
        # Identity is immutable across missing observations and signature changes.
        # A gap resets statistics, never the provenance already witnessed.
        by_checkout={};by_run={};by_job={}
        try:
            for snapshot in captures:
                now=capture_envelope(snapshot)
                need(previous is None or previous<now,"capture times must strictly increase")
                previous=now
                # Ledger producer identity survives even when timing is absent.
                # A later timing receipt must not repurpose an already observed job.
                member=snapshot["members"].get(repo)
                if member is not None:
                    checked_projection(repo,member)
                    provenance=member["provenance"]
                    ledger_key=(member["checkout"],provenance["run_id"],provenance["job_id"])
                    for index,identity in ((by_checkout,ledger_key[0]),(by_run,ledger_key[1]),(by_job,ledger_key[2])):
                        need(identity not in index or index[identity]==ledger_key,
                             "contradictory CI timing producer identity")
                        index[identity]=ledger_key
                p=profile(snapshot,repo)
                if p is None:
                    chain=[];boundary="MISSING_TIMING";continue
                key=(p["checkout"],p["run_id"],p["job_id"])
                for index,identity in ((by_checkout,key[0]),(by_run,key[1]),(by_job,key[2])):
                    need(identity not in index or index[identity]==key,
                         "contradictory CI timing producer identity")
                    index[identity]=key
                if key in seen:
                    need(seen[key]==p,"contradictory repeated producer timing")
                    if chain and chain[-1]==p:continue
                    chain=[];boundary="REPEATED_JOB_AFTER_GAP"
                seen[key]=p
                if chain and chain[-1]["signature"]!=p["signature"]:
                    chain=[];boundary="STEP_SIGNATURE_CHANGED"
                if chain and any(x["checkout"]==p["checkout"] or x["run_id"]==p["run_id"] for x in chain):
                    chain=[];boundary="NON_DISTINCT_CHECKOUT_OR_RUN"
                chain.append(p)
            if not chain:
                reports[repo]={"status":"UNKNOWN","samples":0,"history_boundary":boundary}
                continue
            latest=chain[-1];values=[x["job_seconds"] for x in chain]
            stages=[]
            for i,x in enumerate(latest["steps"]):
                stages.append({"number":x["number"],"name":x["name"],"latest_seconds":x["seconds"],
                               **stats([p["steps"][i]["seconds"] for p in chain])})
            reports[repo]={"status":"DESCRIPTIVE_BASELINE" if len(chain)>=3 else "MEASURE",
                           "samples":len(chain),"history_boundary":boundary,"step_signature":latest["signature"],
                           "latest_checkout":latest["checkout"],"latest_run_id":latest["run_id"],
                           "latest_job_id":latest["job_id"],"latest_job_seconds":latest["job_seconds"],
                           "latest_unattributed_seconds":latest["unattributed_seconds"],
                           **stats(values),"longest_steps":sorted(stages,key=lambda x:(-x["latest_seconds"],x["number"]))[:5],
                           "queue_seconds":None,"active_hours":None}
        except (ValueError,KeyError,TypeError,AttributeError,OverflowError) as exc:
            reports[repo]={"status":"UNKNOWN","samples":0,"reason":str(exc) if isinstance(exc,ValueError) else "invalid timing receipt"}
    return {"authority":"CI_TIMING_HISTORY_ONLY","members":reports,
            "minimum_samples":3,"p95_method":"nearest_rank","limitations":"Bounded successful producer jobs with matching ordered step names/conclusions; workload and runner equivalence are not established. No queue, failure-rate, active-time or causal savings inference."}


def publication_pace(captures,errors,history_source,causal_projections=None,native_causal_projections=None):
    """One publication-rate path for both CLI modes; no repeated SHA windows."""
    need(history_source in ("AUTHENTICATED_COORDINATOR","CALLER_REVIEWED"),"invalid history source")
    data,member_history=publication_history(captures)
    # Summarize each producer independently before bilateral comparison.
    # Invalid windows for one producer do not suppress a valid sibling.
    valid=[]
    for repo in WORKFLOWS:
        member_rows=[w for w in data if w["repository"]==repo]
        try:
            summarize({"windows":member_rows})
            valid.extend(member_rows)
        except (ValueError,KeyError,TypeError,AttributeError) as exc:
            member_history[repo].update(status="UNKNOWN",history_boundary="INVALID_MEMBER_WINDOWS",
                distinct_windows=0,current_net=None,reason=provider_error_reason(exc))
    data=valid
    # Causal inputs must be reviewed by the caller; this instrument validates
    # their linkage, not their source authenticity or authority to dispatch.
    reviewed=[] if causal_projections is None else causal_projections
    need(isinstance(reviewed,list),"invalid reviewed causal projection list")
    report=summarize({"windows":data,"causal_projections":reviewed})
    if reviewed:
        report["causal_projections"]=reviewed
    for row in report["members"]:
        member_history[row["repository"]]["current_net"]=row["net"]
    report["member_history"]=member_history
    report["native_role_pace"]=native_role_pace(captures,native_causal_projections)
    report["ci_timing_history"]=ci_timing_history(captures)
    report["history_errors"]=errors
    report["history_source"]=history_source
    if history_source=="AUTHENTICATED_COORDINATOR":
        report["authenticated_prior_captures"]=len(captures)-1
    report["prior_capture_count"]=len(captures)-1
    report["distinct_publication_windows"]={repo:sum(w["repository"]==repo for w in data) for repo in WORKFLOWS}
    report["measurement_limit"]="Observed publication windows only; not active academic time or causal proof. Same checkout never counts as a new window."
    return report


def automatic_pace(result,get=get_json,fetch=get_bytes,causal_projections=None,native_causal_projections=None):
    try:
        earlier,errors=prior_captures(get,fetch,before_observed=result["observed_at"])
        return publication_pace(earlier+[result],errors,"AUTHENTICATED_COORDINATOR",causal_projections,native_causal_projections)
    except Exception as exc:
        if causal_projections or native_causal_projections:
            # A rejected reviewed input must never be disguised as missing history.
            raise
        return {"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE","decision":"MEASURE","members":[],"pairs":[],"reason":str(exc) if isinstance(exc,ValueError) else "history unavailable","native_role_pace":native_role_pace([result]),"measurement_limit":"No authenticated comparable history; active time UNKNOWN."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous",type=Path,action="append",help="Independently verified capture; repeat in chronological order for comparable execution windows")
    parser.add_argument("--history",action="store_true",help="Authenticate bounded prior coordinator observations and compare distinct producer checkouts")
    parser.add_argument("--causal-projections",type=Path,help="Caller-reviewed causal projection list (not self-authenticating); requires --history or --previous")
    parser.add_argument("--native-causal-projections",type=Path,help="Caller-reviewed Estudio/Simulacro causal cases (exact native scope); requires --history or --previous")
    args=parser.parse_args()
    need(not (args.history and args.previous),"select one history source")
    need((args.causal_projections is None and args.native_causal_projections is None) or args.history or args.previous,
         "causal projections require historical observations")
    reviewed=None if args.causal_projections is None else json.loads(args.causal_projections.read_text(encoding="utf-8"))
    native_reviewed=None if args.native_causal_projections is None else json.loads(args.native_causal_projections.read_text(encoding="utf-8"))
    result=capture()
    if args.history:
        result["pace"]=automatic_pace(result,causal_projections=reviewed,native_causal_projections=native_reviewed)
    if args.previous:
        captures=[json.loads(path.read_text(encoding="utf-8")) for path in args.previous]+[result]
        result["pace"]=publication_pace(captures,[],"CALLER_REVIEWED",reviewed,native_reviewed)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    # Advisory only. Unknown evidence cannot become a certification or block unrelated work.
    return 0

if __name__=="__main__":
    raise SystemExit(main())
