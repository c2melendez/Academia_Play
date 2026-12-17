"""STEM-08 policy-drift sentinel. Advisory, never grants PASS or deletes gates.

Run on a native checkout: python policy_sentinel.py --root PATH
Optional --apply-known repairs ONLY a recognized stale positive witness, never
the native gate or ledger. Run the repository's existing CI after any repair.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

# Signals are candidates for causal review, NOT adjudicated policy violations.
# Quotas, immutable historical cohorts, security and exact evidence identities
# can legitimately be fixed. Preserve those; examine scope and dependency.
RULES = (
 ("DEP-01", re.compile(r"(?:length|size|count|registered_pass|semantic_pass|remaining|total|len\([^)\n]+\))\s*(?:===|!==|==|!=)\s*(?:439|450|375|150|989|1289|24|75)\b|\b(?:assert\.equal|assertEqual|toBe)\s*\([^\n]{0,180}\b(?:439|450|375|150|989|1289|24|75)\b"),
  "Fixed population equality: distinguish historical witness or contractual quota from growing inventory."),
 ("DEP-04", re.compile(r"(?:dependency_hashes|dependency_hash|staleDeps|DEPENDENCY_CHANGED|source_blob_pins|base_ledger|git_blob_dependencies).{0,130}(?:!==|===|!=|==|throw|revalid|block|need\(|require\()|(?:need|require|assert)\(.{0,130}(?:dependency_hashes|source_blob_pins|base_ledger)"),
  "Dependency pin or invalidation: review criterion/scope impact and preservation of compatible evidence."),
 ("DEP-05", re.compile(r"(?:publication|published|activation|admission|adjudication|RDG_READY).{0,120}(?:required|pending|throw|blocked|!==|===|need\(|require\()|(?:need|require|assert)\(.{0,130}(?:publication|activation|RDG_READY)"),
  "Lifecycle gate: check for a circular prerequisite; preserve admission/publication/activation authority."),
 ("DEP-08", re.compile(r"(?:scope|subtopic|bankVersion|block_id|criteria_revision|denominator|catalog).{0,90}(?:===|!==|==|!=).{0,100}(?:Operaciones|MAT-ARIT-01|NATURALES-01|7\.10|7\.11|[\"']3[\"'])|(?:denominator|target_total)\s*[:=]\s*(?:None|null)\b"),
  "Scope/revision/denominator pin: confirm adapter is historical or has current macro coverage."),
 ("DEP-12", re.compile(r"(?:s\.build|scripts\.build|pkg\.scripts\.build)\s*(?:!==|===|!=|==)\s*[\"']|(?:syntaxFingerprint|fingerprint)\(.{0,50}(?:assert\.match|toMatch)"),
  "Fixed build/fingerprint assumption: changed valid builds must fall back safely, not fail unrelated witnesses."),
)
PREFIXES = ("scripts/", "qa/", "src/", "tests/", ".github/workflows/", "sistema-maestro/")
EXTENSIONS = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".sh", ".yml", ".yaml"}
EXCLUDE = {"fixtures", "evidence", "generated", "node_modules", "dist", "archive", "__pycache__"}
OLD = "  const pkg=JSON.parse(readFileSync(new URL('../package.json',import.meta.url),'utf8'));\n  const write="
NEW = "  // Positive witness is the supported optimization contract, not the evolving app build.\n  const pkg={type:'module',scripts:{'check:syntax':'node scripts/check-syntax.mjs',build:'npm run check:syntax && npm run check:m1 && node scripts/build-current.mjs'}};\n  const write="
OLD_NEG = "  pkg.scripts.prebuild='echo extra';write();assert.equal(syntaxFingerprint(cwd),null);"
NEW_NEG = "  pkg.scripts.build+=' && node scripts/publish-study-c09.mjs';write();assert.equal(syntaxFingerprint(cwd),null);\n  pkg.scripts.build='npm run check:syntax && npm run check:m1 && node scripts/build-current.mjs';write();\n"+OLD_NEG
BASE_BUILD = "npm run check:syntax && npm run check:m1 && node scripts/build-current.mjs"
WITNESS = "tests/qa-module.test.js"

AUTHORITY_ORDER=("CONSTITUCION","RUNBOOK","GATES")
AUTHORITY_PATHS={"CONSTITUCION":"sistema-maestro/CONSTITUCION.md",
                 "RUNBOOK":"sistema-maestro/RUNBOOK.md",
                 "GATES":"sistema-maestro/GATES.md"}

def authority_precedence(tree,profile="UNI",declared_order=None):
    """Check local authority precedence only; never activate ADM/SCI norms."""
    if profile!="UNI":
        raise ValueError("foreign policy profile cannot activate ADM or SCI norms")
    order=list(AUTHORITY_ORDER) if declared_order is None else list(declared_order)
    if order!=list(AUTHORITY_ORDER):
        raise ValueError("incompatible authority precedence")
    if not isinstance(tree,dict):
        raise ValueError("missing local authority tree")
    blobs={}
    for name in AUTHORITY_ORDER:
        path=AUTHORITY_PATHS[name]
        value=tree.get(path)
        if not isinstance(value,str) or not re.fullmatch(r"[0-9a-f]{40}",value):
            raise ValueError("missing or invalid local authority: "+name)
        blobs[path]=value
    return {"authority":"AUTHORITY_PRECEDENCE_OBSERVED_NO_PASS","profile":"UNI",
            "precedence":list(AUTHORITY_ORDER),"local_authority_blobs":blobs,
            "foreign_norms_activated":False,
            "limits":"Local precedence check only. No ADM/SCI norm activation, PASS, approval or publication."}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def tracked(root):
    p = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], check=True, capture_output=True)
    return sorted(set(x.decode("utf-8") for x in p.stdout.split(b"\0") if x))

def source_path(path):
    p = Path(path)
    return (path.startswith(PREFIXES) and p.suffix in EXTENSIONS
            and not EXCLUDE.intersection(p.parts)
            and p.name not in {"policy_sentinel.py", "test_stem_policy_sentinel.py"})

def signals(path, text):
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("//", "#", "*")):
            continue
        for code, pattern, reason in RULES:
            if pattern.search(line):
                found.append({"rule": code, "path": path, "line": n,
                              "reason": reason, "disposition": "REVIEW_NOT_VIOLATION"})
    return found

def repair_known(root, apply=False):
    """Exact preconditions; never patch an unknown version or a production gate."""
    paths = [WITNESS, "scripts/qa-module.mjs", "package.json"]
    try:
        for name in paths:
            p = root / name
            if p.is_symlink() or p.resolve() != p or not p.is_file():
                return {"state": "NOT_APPLICABLE"}
        witness = (root / WITNESS).read_bytes()
        t = witness.decode("utf-8")
        runner = (root / paths[1]).read_text(encoding="utf-8")
        pkg = json.loads((root / paths[2]).read_text(encoding="utf-8"))
        if (t.count(OLD) != 1 or t.count(OLD_NEG) != 1 or
            "const a=syntaxFingerprint(cwd);assert.match(a,/^[a-f0-9]{64}$/);" not in t or
            "s.build!=='"+BASE_BUILD+"'" not in runner or
            pkg["scripts"]["build"] != BASE_BUILD+" && node scripts/publish-study-c09.mjs"):
            return {"state": "NOT_APPLICABLE_OR_ALREADY_REPAIRED"}
        updated = t.replace(OLD, NEW, 1).replace(OLD_NEG, NEW_NEG, 1).encode()
        if apply:
            # Refuse a moving file; preserve unrelated user changes.
            if (root / WITNESS).read_bytes() != witness:
                return {"state": "CONCURRENT_CHANGE_REFUSED"}
            (root / WITNESS).write_bytes(updated)
        return {"state": "REPAIRED_REQUIRES_NATIVE_CI" if apply else "KNOWN_REPAIR_AVAILABLE",
                "path": WITNESS, "before_sha256": sha(witness), "after_sha256": sha(updated),
                "new_pass": 0, "gate_removed": False}
    except (OSError, UnicodeError, KeyError, ValueError, TypeError):
        return {"state": "NOT_APPLICABLE_OR_UNREADABLE"}

def scan(root, apply=False):
    root = Path(root).resolve()
    files = tracked(root)
    repair = repair_known(root, apply)
    findings, errors, hashes = [], [], {}
    for name in files:
        if not source_path(name):
            continue
        try:
            p = root / name
            if p.is_symlink() or p.resolve() != p:
                raise ValueError("noncanonical path")
            data = p.read_bytes()
            text = data.decode("utf-8")
            hashes[name] = sha(data)
            findings.extend(signals(name, text))
        except (OSError, ValueError, UnicodeError):
            errors.append(name)
    head = subprocess.run(["git","-C",str(root),"rev-parse","HEAD"],check=True,capture_output=True,text=True).stdout.strip()
    return {"authority": "ADVISORY_NO_PASS_NO_GATE_REMOVAL", "head": head,
            "tracked": len(files), "scanned": len(hashes), "unreadable": errors,
            "scope_complete": not errors, "source_digest": sha(json.dumps(hashes,sort_keys=True).encode()),
            "findings": findings, "known_repair": repair,
            "limits": "Heuristic line-level signals, not a semantic proof. Review every signal; validate all changes in native CI."}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--apply-known", action="store_true")
    p.add_argument("--github-warnings", action="store_true")
    p.add_argument("--output")
    a = p.parse_args()
    result = scan(a.root, a.apply_known)
    if a.github_warnings:
        # Group by file/rule to avoid flooding CI, retain every match in JSON.
        emitted = set()
        for row in result["findings"]:
            key = (row["path"],row["rule"])
            if key in emitted:
                continue
            emitted.add(key)
            if len(emitted)>40:
                continue
            print("::warning file="+row["path"]+",line="+str(row["line"])+"::"+row["rule"]+" "+row["reason"],file=sys.stderr)
        print('STEM_POLICY_DRIFT scanned=%d findings=%d file_rule_groups=%d unreadable=%d' % (result['scanned'],len(result['findings']),len(emitted),len(result['unreadable'])),file=sys.stderr)
    report = json.dumps(result, ensure_ascii=False, indent=2)+"\n"
    if a.output:
        Path(a.output).write_text(report,encoding="utf-8")
    else:
        print(report,end="")

if __name__ == "__main__":
    main()
