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

if __name__ == "__main__":
    print(json.dumps({"scope":"reference-only","verified_ids":validate(json.loads(PILOT.read_text(encoding="utf-8"))),"fixture_sha256":hashlib.sha256(PILOT.read_bytes()).hexdigest()},ensure_ascii=False))
