"""Reference oracle for a deliberately narrow, frozen cross-project pilot."""
import hashlib
import json
import math
import re
from fractions import Fraction
from pathlib import Path

PILOT = Path(__file__).with_name("arithmetic-pilot.json")
FROZEN_SOURCE = {
    "repository":"c2melendez/desafio-gramatical",
    "commit":"a9e042cfa4857ba475a81cba05b6dd26ee8fc131",
    "path":"qa/certification/rdg/evidence/MAT-ARIT-01-v79-OP04-pass.json",
}
FROZEN_SOURCE_BLOB = "d810d1f2f1151aa25f4f2a3b22a253b2a57c5873"
FROZEN_SCOPE = "principal-real-root-rational-sum"
FROZEN_IDS = frozenset("math-m3-aritmetica-operaciones-clasificar-intermedio-"+n for n in ("12","13","14"))
PATTERN = re.compile(r"Calcula √\((\d{1,6})/(\d{1,6})\) \+ (\d{1,6})/(\d{1,6}) − (\d{1,6})/(\d{1,6})\.", re.ASCII)
def reference(stimulus):
    match = PATTERN.fullmatch(stimulus)
    if not match:
        raise ValueError("outside pilot scope")
    a,b,c,d,e,f = map(int, match.groups())
    if not b or not d or not f:
        raise ValueError("zero denominator")
    radicand = Fraction(a,b)
    n,q = math.isqrt(radicand.numerator),math.isqrt(radicand.denominator)
    if n*n != radicand.numerator or q*q != radicand.denominator:
        raise ValueError("nonrational root")
    return Fraction(n,q)+Fraction(c,d)-Fraction(e,f)

def canonical_fingerprint(inputs):
    """Identity only; never grants PASS or proves execution."""
    required = {"repository","scope","criterion_revision","oracle_revision","source_hash","dependency_hash","environment"}
    if set(inputs) != required or any(not isinstance(v,str) or not v.strip() for v in inputs.values()):
        raise ValueError("complete explicit scope required")
    for field in ("source_hash","dependency_hash"):
        if not re.fullmatch(r"[0-9a-f]{64}", inputs[field]):
            raise ValueError("invalid hash")
    return hashlib.sha256(json.dumps(inputs,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")).hexdigest()

def validate(data):
    if type(data["schema_version"]) is not int or data["schema_version"] != 1 or not data["cases"]:
        raise ValueError("unsupported or empty pilot")
    if data.get("scope") != FROZEN_SCOPE:
        raise ValueError("unexpected frozen pilot scope")
    seen=set()
    for case in data["cases"]:
        if case["id"] in seen or not re.fullmatch(r"[0-9a-f]{64}",case["content_hash"]):
            raise ValueError("duplicate or invalid identity")
        seen.add(case["id"])
        match=PATTERN.fullmatch(case["stimulus"])
        if not match:
            raise ValueError("outside pilot scope")
        a,b,c,d,e,f=match.groups()
        if case["expression"] != f"sqrt({a}/{b})+{c}/{d}-{e}/{f}":
            raise ValueError("expression does not preserve stimulus")
        if str(reference(case["stimulus"])) != case["expected"]:
            raise ValueError("incorrect expected result: "+case["id"])
    if seen != FROZEN_IDS:
        raise ValueError("frozen pilot cohort mismatch")
    return sorted(seen)

def verify_source_lineage(data, raw):
    """Check the exact historical source, never current eligibility or transferred PASS."""
    verified=validate(data)
    if data.get("source")!=FROZEN_SOURCE:
        raise ValueError("unexpected frozen source pointer")
    if not isinstance(raw,bytes):
        raise ValueError("source bytes required")
    digest=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
    if digest!=FROZEN_SOURCE_BLOB:
        raise ValueError("source blob mismatch")
    ledger=json.loads(raw.decode("utf-8"))
    if ledger.get("scope")!="MAT-ARIT-01" or ledger.get("criteria_revision")!="7.9":
        raise ValueError("unexpected source ledger scope")
    records=ledger["records"]
    by_id={r["id"]:r for r in records}
    if len(by_id)!=len(records):
        raise ValueError("duplicate source ID")
    for case in data["cases"]:
        source=by_id.get(case["id"])
        if not source or not (
            source.get("content_hash")==case["content_hash"]
            and source.get("stimulus")==case["stimulus"]
            and source.get("respuesta_esperada")==case["expected"]
            and source.get("oracle_status")=="VERIFIED"
            and source.get("semantic_status")=="PASS_SEMANTIC"
            and source.get("oraculo_independiente",{}).get("status")=="VERIFIED"
            and source["oraculo_independiente"].get("result")==case["expected"]
        ):
            raise ValueError("source record mismatch: "+case["id"])
    return {"status":"HISTORICAL_LINEAGE_VERIFIED","source":dict(FROZEN_SOURCE),
            "source_blob":digest,"verified_ids":verified,
            "authority":"IDENTITY_ONLY_NO_PASS_NO_REUSE_NO_REDISTRIBUTION"}


# Reviewed SIM native test and workflow identities. Execution evidence is
# scoped to this QA pilot; no local semantic admission or REUSE is implied.
SIM_PILOT_TEST="tests/stem-rational-pilot.test.js"
SIM_PILOT_TEST_BLOB="d095b0eea6b9f17221c64c8ae437f8515bc2357b"
SIM_PILOT_WORKFLOW=".github/workflows/deploy.yml"
SIM_PILOT_WORKFLOW_BLOB="7d90b60f3e438e51245ef8c9a16ca4dec2cec7b7"
PILOT_BLOB="fcea552a7aee4431261d195bf81a3423fc1bf544"
SIM_TAP_NAMES=(
    "STEM-02: independent exact rational oracle on frozen QA-only interdisciplinary pilot",
    "STEM-02: reduced radicand, canonical integers and exact bounds",
    "STEM-02: reject unsupported syntax, nonrational roots and every zero denominator",
)

def inspect_sim_pilot_log(log,checkout):
    """Require a complete successful TAP run and exact checkout, not a green job alone."""
    from adm_evidence import need
    lines=[re.sub(r"^\d{4}-\d{2}-\d{2}T\S+Z ","",l) for l in log.splitlines()]
    checkouts=[lines[i+1].strip() for i,l in enumerate(lines[:-1]) if "git log -1 --format=%H" in l]
    need(checkouts==[checkout],"pilot checkout mismatch")
    commands=[i for i,l in enumerate(lines) if l.strip()=="> node --test tests/*.test.js"]
    need(len(commands)==1,"missing or ambiguous native test invocation")
    tail=lines[commands[0]+1:]
    ordinals=[]
    for name in SIM_TAP_NAMES:
        declared=[l for l in tail if l.strip()=="# Subtest: "+name]
        results=[l.strip() for l in tail if re.match(r"^(?:not )?ok \d+ - "+re.escape(name)+r"(?:$| )",l.strip())]
        need(len(declared)==len(results)==1,"missing or ambiguous pilot subtest")
        hit=re.fullmatch(r"ok (\d+) - "+re.escape(name),results[0])
        need(hit is not None,"pilot subtest failed or skipped")
        ordinals.append(int(hit.group(1)))
    need(len(set(ordinals))==len(ordinals),"duplicate TAP ordinal")
    counts={}
    for label in ("tests","pass","fail","skipped","todo"):
        values=[int(m.group(1)) for l in tail if (m:=re.fullmatch(r"# "+label+r" (\d+)",l.strip()))]
        need(len(values)==1,"missing or ambiguous TAP total")
        counts[label]=values[0]
    need(counts["tests"]==counts["pass"] and counts["fail"]==counts["skipped"]==counts["todo"]==0
         and counts["tests"]>=max(ordinals),"incomplete native TAP success")
    return {"suite_totals":counts,"tap_ordinals":ordinals,"reviewed_frozen_ids":sorted(FROZEN_IDS),
            "synthetic_positive_witnesses":5,"synthetic_negative_witnesses":8,
            "execution_granularity":"REVIEWED_FILE_AND_PASSED_TAP_BLOCKS_NOT_PER_ID_LOG"}

def observe_sim_pilot(checkout,branch,tree,run_rows,lineage,copy_status,get,fetch):
    from adm_evidence import SIM,WORKFLOWS,need,provider_error_reason
    from urllib.parse import urlencode
    base={"head":checkout,"authority":"STEM_02_OBSERVATION_ONLY_NO_PRODUCT_PASS_NO_REUSE",
          "certification_transfer":False,"closure_authorized":False}
    try:
        if lineage.get("status")!="HISTORICAL_LINEAGE_VERIFIED" or copy_status.get("status")!="IDENTICAL_BYTES":
            return base|{"status":"SOURCE_UNVERIFIED"}
        need(branch=="main","unsupported SIM branch")
        need(tree.get("qa/stem/arithmetic-pilot.json")==PILOT_BLOB and
             tree.get(SIM_PILOT_TEST)==SIM_PILOT_TEST_BLOB and
             tree.get(SIM_PILOT_WORKFLOW)==SIM_PILOT_WORKFLOW_BLOB,"native pilot source changed; review")
        if run_rows is None:return base|{"status":"UNKNOWN","reason":"native run inventory unavailable"}
        rows=[r for r in run_rows if r.get("path")==SIM_PILOT_WORKFLOW and r.get("event")=="push"]
        if not rows:return base|{"status":"NO_EXACT_HEAD_RUN"}
        need(len(rows)==1,"ambiguous exact-head runs")
        run=rows[0]
        if run["status"]!="completed":return base|{"status":"CURRENT_RUN_PENDING","run_id":run["id"]}
        r=get(SIM,"actions/runs/"+str(run["id"]))
        need(r["id"]==run["id"] and r["workflow_id"]==WORKFLOWS[SIM] and r["repository"]["full_name"]==SIM
             and r["head_sha"]==checkout and r["head_branch"]==branch and r["event"]=="push"
             and r["path"]==SIM_PILOT_WORKFLOW and r["status"]=="completed" and r["conclusion"]=="success"
             and r["run_attempt"]==1 and run["run_attempt"]==1,"native pilot run provenance mismatch")
        page=get(SIM,f"actions/runs/{r['id']}/attempts/1/jobs?per_page=100")
        need(page["total_count"]==len(page["jobs"]),"incomplete native job inventory")
        jobs=[j for j in page["jobs"] if j["name"]=="validate"]
        need(len(jobs)==1 and jobs[0]["status"]=="completed" and jobs[0]["conclusion"]=="success","native validate job unavailable")
        job=jobs[0]
        for step in ("Run actions/checkout@v4","Exercise fail-closed M0 QA runner"):
            need(len([s for s in job["steps"] if s["name"]==step and s["conclusion"]=="success"])==1,
                 "native pilot step missing or unsuccessful")
        log=fetch(SIM,f"actions/jobs/{job['id']}/logs").decode("utf-8")
        detail=inspect_sim_pilot_log(log,checkout)
        need(get(SIM,"git/ref/heads/"+branch)["object"]["sha"]==checkout,"SIM HEAD moved during pilot observation")
        return base|{"status":"NATIVE_PILOT_EXECUTION_VERIFIED","run_id":r["id"],"job_id":job["id"],
                     "run_attempt":1,"fixture_blob":PILOT_BLOB,"test_blob":SIM_PILOT_TEST_BLOB,
                     "workflow_blob":SIM_PILOT_WORKFLOW_BLOB,
                     "job_log_sha256":hashlib.sha256(log.encode("utf-8")).hexdigest(),**detail}
    except Exception as exc:
        return base|{"status":"UNKNOWN","reason":provider_error_reason(exc)}


if __name__ == "__main__":
    print(json.dumps({"scope":"reference-only","verified_ids":validate(json.loads(PILOT.read_text(encoding="utf-8"))),"fixture_sha256":hashlib.sha256(PILOT.read_bytes()).hexdigest()},ensure_ascii=False))
