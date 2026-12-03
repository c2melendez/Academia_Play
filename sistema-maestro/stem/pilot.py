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


# Successor emitters reviewed independently. Their presence is not an
# integration receipt: exact current native CI remains mandatory.
ADM_ID_TEST_BLOBS={"PLAY":"52ec94133d3eb0b6955a6548199a3d35d8c4b679",
                   "SIM":"5d90a57c498b085e696dc4fe7bd7785ba4dd6f37"}
ADM_ID_CHECKS={
    "PLAY":("bank_identity","exact_oracle","wrong_operator_rejected"),
    "SIM":("exact_oracle","wrong_operator_rejected","wrong_answer_rejected","excluded_from_bank"),
}

def inspect_adm_id_receipts(log,member):
    """Return only validated IDs/hashes, never keys or stimulus text."""
    from adm_evidence import need
    need(member in ADM_ID_CHECKS,"unsupported pilot consumer")
    raw=PILOT.read_bytes()
    need(hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()==PILOT_BLOB,
         "local frozen fixture identity mismatch")
    fixture=json.loads(raw)
    validate(fixture)
    expected={c["id"]:c for c in fixture["cases"]}
    def unique_pairs(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,"duplicate receipt field")
            d[k]=v
        return d
    seen={}
    for line in log.splitlines():
        line=re.sub(r"\x1b\[[0-9;]*m","",re.sub(r"^\d{4}-\d{2}-\d{2}T\S+Z ","",line)).strip()
        if member=="SIM" and line.startswith("# "):line=line[2:]
        if not line.startswith("STEM_PILOT_ID "):continue
        try:
            row=json.loads(line[len("STEM_PILOT_ID "):],object_pairs_hook=unique_pairs)
        except (ValueError,TypeError):
            raise ValueError("invalid pilot receipt JSON") from None
        need(isinstance(row,dict) and set(row)=={"schema","id","content_hash","stimulus_sha256","oracle","checks","certification_transfer"} and
             type(row["schema"]) is int and row["schema"]==1 and row["certification_transfer"] is False,"invalid pilot receipt shape or authority")
        i=row["id"]
        need(isinstance(i,str) and i in expected and i not in seen,"missing, foreign or duplicate pilot ID")
        c=expected[i]
        need(row["content_hash"]==c["content_hash"] and row["stimulus_sha256"]==hashlib.sha256(c["stimulus"].encode()).hexdigest(),
             "pilot receipt identity mismatch")
        need(row["oracle"]==member+"_BIGINT_RATIONAL_V1" and row["checks"]==list(ADM_ID_CHECKS[member]),"pilot receipt checks or oracle mismatch")
        seen[i]=row
    need(set(seen)==FROZEN_IDS,"incomplete individual pilot evidence")
    return {"status":"INDIVIDUAL_RECEIPTS_VERIFIED","records":[seen[i] for i in sorted(seen)],
            "content_hash_semantics":"NATIVE_BANK_IDENTITY" if member=="PLAY" else "HISTORICAL_FIXTURE_IDENTITY_NOT_NATIVE_BANK",
            "scope":"FROZEN_QA_PILOT_ONLY","certification_transfer":False,"reuse_authorized":False}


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


# Scoring is a separate didactic QA obligation, not an item-oracle result.
SIM_SCORING_FILES={
    "package.json":"63f5bb3d8791a3095baea212f66e2f25afb67018",
    "scripts/qa-module.mjs":"76daeef5f831e0277ab8da598374db9a1655a458",
    SIM_PILOT_WORKFLOW:SIM_PILOT_WORKFLOW_BLOB,
    "src/scoring.js":"f516b8b3f40a05dc5881eb5f4291c2ee908bf0f1",
    "src/scoring/models.js":"e0fa131638fbdd388944a93faf4d55d943e1c249",
    "tests/scoring-models.test.js":"762eab0274ef43a51cf927e58d392debef8a50b7",
    "tests/stem-scoring-oracle.test.js":"05da7df8706216f6aa591f706dc8e75b2bffda8b",
}
SCORING_TAP_NAMES=(
    "STEM-02 scoring: independent eight-model oracle, threshold and remediation boundaries",
    "STEM-02 scoring: invalid input and soft skill separation",
)
SCORING_PAIR_BLOB="cbff28b4d9f61a68e6383ae7f8ebc490ea72ee4c"

def inspect_scoring_receipt(log,checkout,tree):
    from adm_evidence import need
    base={"authority":"DIDACTIC_QA_ONLY_NOT_OFFICIAL_CALIBRATION",
          "certification_transfer":False,"reuse_authorized":False,"closure_authorized":False}
    if "tests/stem-scoring-oracle.test.js" not in tree:
        return base|{"status":"NOT_PRESENT"}
    changed=sorted(k for k,v in SIM_SCORING_FILES.items() if tree.get(k)!=v)
    if changed:return base|{"status":"REVIEW_REQUIRED","changed_paths":changed}
    try:
        # The same successful native TAP invocation already used for pilot QA.
        # Reparse locally, never re-download or dispatch a test.
        detail=inspect_sim_pilot_log(log,checkout)
        lines=[re.sub(r"^\d{4}-\d{2}-\d{2}T\S+Z ","",l).strip() for l in log.splitlines()]
        start=lines.index("> node --test tests/*.test.js")
        end=next(i for i in range(start+1,len(lines)) if re.fullmatch(r"# tests \d+",lines[i]))
        tail=lines[start+1:end]
        markers=[l[len("# STEM_SCORING_ORACLE "):] for l in tail if l.startswith("# STEM_SCORING_ORACLE ")]
        need(len(markers)==1,"missing or duplicate scoring summary")
        def unique_pairs(pairs):
            result={}
            for k,v in pairs:
                need(k not in result,"duplicate scoring field")
                result[k]=v
            return result
        row=json.loads(markers[0],object_pairs_hook=unique_pairs)
        expected={"schema":1,"scope":"QA_ONLY_DIDACTIC_EAP","scenarios":14,"model_checks":112,
                  "threshold_only_counterexamples":5,"certification_transfer":False}
        need(isinstance(row,dict) and set(row)==set(expected) and
             all(type(row[k]) is type(v) and row[k]==v for k,v in expected.items()),"scoring receipt differs from reviewed scenario contract")
        ordinals=[]
        for name in SCORING_TAP_NAMES:
            need(tail.count("# Subtest: "+name)==1,"missing or duplicate scoring subtest")
            results=[l for l in tail if re.match(r"^(?:not )?ok \d+ - "+re.escape(name)+r"(?:$| )",l)]
            need(len(results)==1,"missing or duplicate scoring result")
            hit=re.fullmatch(r"ok (\d+) - "+re.escape(name),results[0])
            need(hit is not None,"scoring subtest failed or skipped")
            ordinals.append(int(hit[1]))
        need(len(set(ordinals))==2 and not set(ordinals)&set(detail["tap_ordinals"]) and
             all(0<n<=detail["suite_totals"]["tests"] for n in ordinals),"invalid scoring TAP ordinals")
        return base|{"status":"NATIVE_SCORING_ORACLE_VERIFIED","checkout":checkout,
                     "pair_contract_blob":SCORING_PAIR_BLOB,"reviewed_blobs":dict(SIM_SCORING_FILES),
                     "tap_ordinals":ordinals,"scenario_summary":row,
                     "execution_granularity":"REVIEWED_FILE_TAP_AND_AGGREGATE_SCENARIO_RECEIPT"}
    except (ValueError,KeyError,TypeError,IndexError,StopIteration) as exc:
        return base|{"status":"UNKNOWN","reason":str(exc) or type(exc).__name__}


def observe_sim_pilot(checkout,branch,tree,run_rows,lineage,copy_status,get,fetch):
    from adm_evidence import SIM,WORKFLOWS,need,provider_error_reason
    from urllib.parse import urlencode
    base={"head":checkout,"authority":"STEM_02_OBSERVATION_ONLY_NO_PRODUCT_PASS_NO_REUSE",
          "certification_transfer":False,"closure_authorized":False}
    try:
        if lineage.get("status")!="HISTORICAL_LINEAGE_VERIFIED" or copy_status.get("status")!="IDENTICAL_BYTES":
            return base|{"status":"SOURCE_UNVERIFIED"}
        need(branch=="main","unsupported SIM branch")
        test_blob=tree.get(SIM_PILOT_TEST)
        need(tree.get("qa/stem/arithmetic-pilot.json")==PILOT_BLOB and
             test_blob in (SIM_PILOT_TEST_BLOB,ADM_ID_TEST_BLOBS["SIM"]) and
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
        if test_blob==ADM_ID_TEST_BLOBS["SIM"]:
            # Do not promote an individual receipt if its enclosing TAP run failed.
            detail["individual_evidence"]=inspect_adm_id_receipts(log,"SIM")
            detail["execution_granularity"]="REVIEWED_FILE_TAP_BLOCKS_AND_INDIVIDUAL_RECEIPTS"
        else:detail["individual_evidence"]={"status":"NOT_EMITTED_BY_REVIEWED_REVISION"}
        detail["scoring_evidence"]=inspect_scoring_receipt(log,checkout,tree)
        need(get(SIM,"git/ref/heads/"+branch)["object"]["sha"]==checkout,"SIM HEAD moved during pilot observation")
        return base|{"status":"NATIVE_PILOT_EXECUTION_VERIFIED","run_id":r["id"],"job_id":job["id"],
                     "run_attempt":1,"fixture_blob":PILOT_BLOB,"test_blob":test_blob,
                     "workflow_blob":SIM_PILOT_WORKFLOW_BLOB,
                     "job_log_sha256":hashlib.sha256(log.encode("utf-8")).hexdigest(),**detail}
    except Exception as exc:
        return base|{"status":"UNKNOWN","reason":provider_error_reason(exc)}



# Reviewed historical execution, distinct from the current scientific HEAD.
LITE_HISTORY={"run_id":47056828035,"job_id":144082183038,
              "pr_head":"4eb1e1c0a15e7db5ae821f4c913e0d952103557f",
              "checkout":"626c5767dee58fb7f343a99503f07703e0814642"}
LITE_REVIEWED_FILES={
    ".github/workflows/ci.yml":"827631d4a911e0ea6563193895290161924bfbc3",
    "scripts/certification/frontend-runner.sh":"ca10eaa4de9b7e252103acc423f0b89f6dc36b7f",
    "tests/stemRationalPilot.test.ts":"f11159332e0c415adc529e902b74dc30aa5c11e8",
    "qa/stem/arithmetic-pilot.json":PILOT_BLOB,
    "package-lock.json":"c8b39432ad57054851a8720023e95b8483bdada2",
}

def pilot_blob_comparison(executed,current,reviewed):
    """Compare all observed blob paths, not just PR merge-base diffs.
    Does not inspect file modes, submodules, environment or prove a dependency closure.
    """
    from adm_evidence import need,SHA
    for tree in (executed,current):
        need(isinstance(tree,dict) and bool(tree) and
             all(isinstance(k,str) and k and isinstance(v,str) and SHA.fullmatch(v)
                 for k,v in tree.items()),"invalid blob inventory")
    need(all(executed.get(k)==v for k,v in reviewed.items()),"historical reviewed source drift")
    changed=sorted(k for k in set(executed)|set(current) if executed.get(k)!=current.get(k))
    reviewed_changed=sorted(k for k in reviewed if k in changed)
    return {"status":"DIFFERENT_OBSERVED_BLOBS" if changed else "MATCHING_OBSERVED_BLOBS",
            "changed_paths":changed,"reviewed_changed_paths":reviewed_changed,
            "reviewed_unchanged_paths":sorted(set(reviewed)-set(reviewed_changed)),
            "executed_blob_count":len(executed),"current_blob_count":len(current),
            "scope":"OBSERVED_BLOB_IDENTITY_ONLY_NOT_TRANSITIVE_DEPENDENCY_EQUIVALENCE",
            "decision":"REVIEW","reuse_authorized":False,"certification_transfer":False}

def inspect_lite_pilot_log(log,checkout):
    from adm_evidence import need
    lines=[re.sub(r"\x1b\[[0-9;]*m","",re.sub(r"^\d{4}-\d{2}-\d{2}T\S+Z ","",l)).strip() for l in log.splitlines()]
    hits=[lines[i+1] for i,l in enumerate(lines[:-1]) if "git log -1 --format=%H" in l]
    need(hits==[checkout],"Lite actual checkout mismatch")
    phase=[i for i,l in enumerate(lines) if l.startswith("STEM frontend phase=test ")]
    need(len(phase)==1,"Lite test phase missing or ambiguous")
    i=phase[0]
    match=re.fullmatch(r"STEM frontend phase=test checkout="+re.escape(checkout)+r" node=(\S+) npm=(\S+)",lines[i])
    need(match is not None,"Lite test phase identity mismatch")
    lock=re.fullmatch(r"Lockfile SHA256: ([0-9a-f]{64})\s+package-lock.json",lines[i+1])
    need(lock is not None,"Lite test lockfile identity missing")
    tail=lines[i+2:]
    rows=[l for l in tail if "tests/stemRationalPilot.test.ts" in l and not l.startswith("stdout |")]
    need(len(rows)==1 and re.fullmatch(r"✓\s+tests/stemRationalPilot\.test\.ts\s+\(6 tests\)\s+\d+(?:\.\d+)?\s*ms",rows[0]) is not None,
         "Lite pilot file result missing or incomplete")
    totals=[l for l in tail if re.match(r"^Tests\s+\d+ passed",l)]
    need(len(totals)==1,"Lite suite summary missing or ambiguous")
    return {"file_tests":6,"reviewed_frozen_ids":sorted(FROZEN_IDS),
            "test_summary":totals[0],"node":match[1],"npm":match[2],"lockfile_sha256":lock[1],
            "job_log_sha256":hashlib.sha256(log.encode()).hexdigest(),
            "execution_granularity":"REVIEWED_FILE_AND_VITEST_FILE_RESULT_NOT_PER_ID_LOG"}

def observe_lite_history(checkout,branch,current,run_rows,lineage,copy_status,get,fetch,read_tree):
    from adm_evidence import need,provider_error_reason
    repo="c2melendez/precision-lab-lite"
    base={"head":checkout,"authority":"STEM_02_OBSERVATION_ONLY_NO_PRODUCT_PASS_NO_REUSE",
          "certification_transfer":False,"reuse_authorized":False,"closure_authorized":False}
    try:
        if lineage.get("status")!="HISTORICAL_LINEAGE_VERIFIED" or copy_status.get("status")!="IDENTICAL_BYTES":
            return base|{"status":"SOURCE_UNVERIFIED"}
        h=LITE_HISTORY
        r=get(repo,f"actions/runs/{h['run_id']}")
        need(r["id"]==h["run_id"] and r["workflow_id"]==363082362 and r["path"]==".github/workflows/ci.yml"
             and r["repository"]["full_name"]==repo and r["head_sha"]==h["pr_head"] and r["event"]=="pull_request"
             and r["run_attempt"]==1 and r["status"]=="completed" and r["conclusion"]=="success","historical Lite run identity mismatch")
        page=get(repo,f"actions/runs/{h['run_id']}/attempts/1/jobs?per_page=100")
        need(page["total_count"]==len(page["jobs"]),"incomplete Lite job inventory")
        jobs=[j for j in page["jobs"] if j["name"]=="frontend"]
        need(len(jobs)==1 and jobs[0]["id"]==h["job_id"] and jobs[0]["status"]=="completed" and jobs[0]["conclusion"]=="success","historical Lite job mismatch")
        for name in ("Run actions/checkout@v7","Unit and parity tests"):
            need(len([s for s in jobs[0]["steps"] if s["name"]==name and s["conclusion"]=="success"])==1,"Lite required step unavailable")
        log=fetch(repo,f"actions/jobs/{h['job_id']}/logs").decode("utf-8")
        detail=inspect_lite_pilot_log(log,h["checkout"])
        executed=read_tree(get,repo,h["checkout"])
        comparison=pilot_blob_comparison(executed,current,LITE_REVIEWED_FILES)
        need(get(repo,"git/ref/heads/"+branch)["object"]["sha"]==checkout,"Lite HEAD moved during pilot observation")
        rows=None if run_rows is None else [x for x in run_rows if x.get("path")==".github/workflows/ci.yml"]
        return base|{"status":"HISTORICAL_PILOT_EXECUTION_VERIFIED",
                     "historical_execution":h|detail,"blob_comparison":comparison,
                     "current_execution_status":"UNKNOWN" if rows is None else "EXACT_HEAD_RUN_REPORTED_NOT_VERIFIED" if rows else "NO_EXACT_HEAD_CI_RUN"}
    except Exception as exc:
        return base|{"status":"UNKNOWN","reason":provider_error_reason(exc)}



LITE_INDIVIDUAL_CHECKOUT="b9aaab6429b7d9e93d4ffaeb3fd42202e333a529"
LITE_INDIVIDUAL_FILES=LITE_REVIEWED_FILES|{
    "tests/stemRationalPilot.test.ts":"1d50247ab12026163cbcdb92a8ba8f391d8b4055",
    "package.json":"bb0580de91af6b04d68ec982d9ffbe74d8bbc79e",
    "scripts/certification/core_receipt.py":"f8af9bb44c85004183999c477c3c10906ec359e4",
    "src/engine/algebriteClient.ts":"a77b5de6004b655f5fceaacc7731235fbb10f474",
    "src/engine/parsing/index.ts":"d96a56320e1ac9ee25221d90a51116bfed30eb8e",
}
LITE_PHASE_CHECKS={
    "positive":["stimulus_expression_identity","independent_reference","native_evaluator"],
    "negative":["independent_wrong_root","independent_wrong_operator","native_mutants_rejected"],
}
LITE_LOCK_SHA256="33f6c5c05948c4ab8aeecc05facb21790514f55cccc2cd7e6688b08f1f999cea"

def inspect_lite_individual(log,checkout):
    from adm_evidence import need
    detail=inspect_lite_pilot_log(log,checkout)
    need(detail["lockfile_sha256"]==LITE_LOCK_SHA256,"Lite reviewed lockfile mismatch")
    raw=PILOT.read_bytes()
    need(hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()==PILOT_BLOB,"local fixture drift")
    fixture=json.loads(raw);validate(fixture)
    expected={c["id"]:c for c in fixture["cases"]}
    def pairs(items):
        row={}
        for k,v in items:
            need(k not in row,"duplicate Lite receipt field")
            row[k]=v
        return row
    lines=[re.sub(r"\x1b\[[0-9;]*m","",re.sub(r"^\d{4}-\d{2}-\d{2}T\S+Z ","",l)).strip() for l in log.splitlines()]
    start=next(i for i,l in enumerate(lines) if l.startswith("STEM frontend phase=test "))
    end=next(i for i,l in enumerate(lines[start+1:],start+1) if re.match(r"^Tests\s+\d+ passed",l))
    seen={}
    for i,line in enumerate(lines):
        if not line.startswith("STEM_SCI_PILOT_ID "):continue
        need(start<i<end,"Lite receipt outside test phase")
        row=json.loads(line[len("STEM_SCI_PILOT_ID "):],object_pairs_hook=pairs)
        need(isinstance(row,dict) and set(row)=={"schema","id","phase","content_hash","stimulus_sha256","expression_sha256","oracle","checks","certification_transfer"}
             and type(row["schema"]) is int and row["schema"]==1 and row["certification_transfer"] is False,"Lite receipt shape or authority mismatch")
        ident,phase=row["id"],row["phase"]
        need(isinstance(ident,str) and ident in expected and isinstance(phase,str) and phase in LITE_PHASE_CHECKS
             and (ident,phase) not in seen,"unexpected or duplicate Lite receipt")
        c=expected[ident]
        need(row["content_hash"]==c["content_hash"] and
             all(row[k+"_sha256"]==hashlib.sha256(c[k].encode()).hexdigest() for k in ("stimulus","expression")),
             "Lite receipt identity mismatch")
        need(row["oracle"]=="LITE_INDEPENDENT_RATIONAL_V1" and row["checks"]==LITE_PHASE_CHECKS[phase],"Lite controls mismatch")
        seen[ident,phase]=row
    need(set(seen)=={(i,p) for i in FROZEN_IDS for p in LITE_PHASE_CHECKS},"incomplete Lite per-ID receipts")
    return detail|{"execution_granularity":"REVIEWED_FILE_VITEST_AND_INDIVIDUAL_POSITIVE_NEGATIVE_RECEIPTS",
                   "individual_evidence":{"status":"INDIVIDUAL_RECEIPTS_VERIFIED","records":[seen[k] for k in sorted(seen)],
                    "scope":"FROZEN_QA_PILOT_ONLY","certification_transfer":False,"reuse_authorized":False}}

def observe_lite_current(checkout,branch,tree,run_rows,lineage,copy_status,get,fetch):
    from adm_evidence import need,provider_error_reason
    repo="c2melendez/precision-lab-lite"
    base={"head":checkout,"authority":"STEM_02_OBSERVATION_ONLY_NO_PRODUCT_PASS_NO_REUSE",
          "certification_transfer":False,"reuse_authorized":False,"closure_authorized":False}
    try:
        if lineage.get("status")!="HISTORICAL_LINEAGE_VERIFIED" or copy_status.get("status")!="IDENTICAL_BYTES":
            return base|{"status":"SOURCE_UNVERIFIED"}
        # Exact reviewed integrated checkout; a successor needs review, not a
        # presumption of transitive equivalence from the listed blobs.
        if checkout!=LITE_INDIVIDUAL_CHECKOUT:return base|{"status":"REVIEW_REQUIRED","reason":"unreviewed exact checkout"}
        need(all(tree.get(k)==v for k,v in LITE_INDIVIDUAL_FILES.items()),"reviewed Lite source mismatch")
        if run_rows is None:return base|{"status":"UNKNOWN","reason":"run inventory unavailable"}
        rows=[r for r in run_rows if r.get("path")==".github/workflows/ci.yml" and r.get("event")=="push"]
        if not rows:return base|{"status":"NO_EXACT_HEAD_RUN"}
        need(len(rows)==1,"ambiguous Lite native CI")
        row=rows[0]
        if row["status"]!="completed":return base|{"status":"CURRENT_RUN_PENDING","run_id":row["id"]}
        r=get(repo,f"actions/runs/{row['id']}")
        need(r["id"]==row["id"] and r["workflow_id"]==363082362 and r["repository"]["full_name"]==repo
             and r["path"]==".github/workflows/ci.yml" and r["head_sha"]==checkout and r["head_branch"]==branch
             and r["event"]=="push" and r["status"]=="completed" and r["conclusion"]=="success"
             and r["run_attempt"]==row["run_attempt"]==1,"Lite current run provenance mismatch")
        page=get(repo,f"actions/runs/{r['id']}/attempts/1/jobs?per_page=100")
        need(page["total_count"]==len(page["jobs"]),"incomplete Lite jobs")
        jobs=[j for j in page["jobs"] if j["name"]=="frontend"]
        need(len(jobs)==1 and jobs[0]["status"]=="completed" and jobs[0]["conclusion"]=="success","Lite frontend job unavailable")
        job=jobs[0]
        for name in ("Run actions/checkout@v7","Unit and parity tests","Production build","Publish exact frontend core receipt"):
            need(len([s for s in job["steps"] if s["name"]==name and s["conclusion"]=="success"])==1,"Lite required step failed or missing")
        log=fetch(repo,f"actions/jobs/{job['id']}/logs").decode("utf-8")
        detail=inspect_lite_individual(log,checkout)
        need(get(repo,"git/ref/heads/"+branch)["object"]["sha"]==checkout,"Lite HEAD moved")
        return base|{"status":"NATIVE_PILOT_EXECUTION_VERIFIED","checkout":checkout,"run_id":r["id"],"job_id":job["id"],
                     "run_attempt":1,"reviewed_blobs":dict(LITE_INDIVIDUAL_FILES),**detail}
    except Exception as exc:
        return base|{"status":"UNKNOWN","reason":provider_error_reason(exc)}


if __name__ == "__main__":
    print(json.dumps({"scope":"reference-only","verified_ids":validate(json.loads(PILOT.read_text(encoding="utf-8"))),"fixture_sha256":hashlib.sha256(PILOT.read_bytes()).hexdigest()},ensure_ascii=False))
