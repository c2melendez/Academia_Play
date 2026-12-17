"""Read-only STEM §10 compatibility evidence for the two SCI consumers."""
import argparse
from hashlib import sha1, sha256
import json
import os
import re
from runpy import run_path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

import pace
from adm_evidence import get_bytes
from pathlib import Path

from implementation_audit import (
    sci22_identity, SCI22_ENTRIES, AuditReads, MASTER, PACE, REPOS, SCI_MANDATE_BLOB, SCI_MANDATE_PATH,
    SCI_PROMPT, get_json, head, policy_check, read_text, resolve_science,
    reviewed_entry, sci_mandate_identity, tree_at,
)

PIN = "372cce2ff1d16cc8c06756ad954c654c74bf1dcf"
V2_MASTER = "sistema-maestro/stem/v2/PROMPT_MAESTRO.md"
V2_SCI = "sistema-maestro/stem/v2/PROMPT_SCI.md"
V2_HASHES = {
    V2_MASTER: "9cbac8f2fe3aeb3eb480944bdc114b25ba06759e3b6ba7869f163a86a35a44a8",
    V2_SCI: "c03cace8212dcc4aff16b69976946ec255a7113cec1ae5732ad43ecd08044088",
}
PINNED_PACE_SHA256 = "4fc782427fe1163c58ccbea1b9f5ac7cfe2a845afdf99127b498ca98855daf01"
PACE_REMEDIATION_REF = "d25f3aeff480bdd9ba7a04f3f39a27c964cfaf62"
PACE_REMEDIATION_BLOB = "b1f1ab0c195d565b355eccb407c5b22665915333"
PACE_REMEDIATION_SHA256 = "649421aba27386d9c670ac14a6bb653fa5979aa47ef7034562224194c53bdc36"
PULLS = {"LITE": 146, "PLUS": 85}
# Explicit owner cut 2026-12-14. These are exact reviewed append-only successors,
# not replacement acceptance criteria and not authorization to activate v2.2.
LEGACY_COORDINATOR_REF = "4b81f5c9c0b20b1fa1f68a5def30b14c11750cfe"
COORDINATOR_CUT_BLOB = "0d2241bf28c6777d0a04b425b68bc45a1d1fe9d9"
REVIEWED_CUT_ENTRIES = dict(SCI22_ENTRIES)
# Complete continuation entries from the reviewed migration PRs. These pins
# classify candidate evidence only. The predecessor remains a historical witness.
REVIEWED_CANDIDATE_ENTRIES = {
    "LITE": "586d2a80ac408a37087f7378808545acb851d47d",
    "PLUS": "5dffbc272c7d35cd4ef53b2a2a7a71f230681988",
}
PRECEDENCE_PULLS = {"LITE": 163, "PLUS": 94}
# These controls can supersede evidence only after their native integration.
# They do not replace the mandates selected by the live SCI readers.
PRECEDENCE_PENDING_SUCCESSORS = {"LITE": (170, 181), "PLUS": (96, 102)}
PRECEDENCE_SUCCESSORS = {
    ("c2melendez/precision-lab-lite", 181): "db979d9a9ac60e31ed95d6d6af63d4745f1cbbb1",
    ("c2melendez/precision-lab-plus", 102): "cbeaaa149a95f490bae9895c3fd847929f8ec4b5",
    ("c2melendez/precision-lab-lite", 170): "6603a197d3b57294ba6637045f6ea844786d05a0",
    ("c2melendez/precision-lab-plus", 96): "870e8429c9d230fca9a7a33f7c80c57c78fc3510",
    ("c2melendez/precision-lab-plus", 94): "f7403062aed523ba4d0c79066e420cb755d88c0b",
}
POLARITY_CONTROL_BLOB = "71dab58d3d5493e2c9be058f0b1787166d34de73"
POLARITY_CONTROL_PULLS = {("c2melendez/precision-lab-lite", 181), ("c2melendez/precision-lab-plus", 102)}
PRECEDENCE_WORKFLOW = ".github/workflows/sci-v21-authority-precedence.yml"
PRECEDENCE_STEP = "Verify base red, candidate green and fail-closed negatives"
S19_SCOPE_CASE = {
    "pr": 91,
    "candidate": "ee7336769da9e07b25f78c265e7d05b42e34a719",
    "run": 48961636364,
    "attempt": 1,
    "classifier": 150591990885,
    "backend": 150592020653,
}
S19_WORKFLOW = ".github/workflows/s19-mutation.yml"
LITE_EV_D_BRANCH = "sci/tr324-evd-family-browser-20261212"
ALLOWED_CHANGES = {SCI_PROMPT, SCI_MANDATE_PATH}
COORDINATOR = f"https://github.com/{REPOS['AP']}/blob/"
URL = COORDINATOR + PIN + "/"
POLICY_PATHS = (MASTER, PACE, V2_MASTER, V2_SCI, "sistema-maestro/stem/PROMPT_SCI.md")
POLICY_LINK = re.compile(
    re.escape(COORDINATOR) + r"([^/\s)]+)/(?:"
    + "|".join(re.escape(path) for path in POLICY_PATHS) + r")(?:[?#][^\s)>]+)?(?=$|[\s)>\]])"
)
CANDIDATE_NOTE = (
    f"\nReferencia coordinada exacta: {URL}{V2_SCI}. "
    "Copia de consumo candidata; autoridad central única, comprobar igualdad de contenido normativo y activación.\n"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git_blob(text):
    raw = text.encode("utf-8")
    return sha1(f"blob {len(raw)}".encode("ascii") + bytes(1) + raw).hexdigest()


def review_exact_append(before, before_blob, current, current_blob, expected_before, expected_cut):
    """Validate bytes as well as provider identity; an unknown suffix stays rejected."""
    require(git_blob(before) == before_blob == expected_before, "Unverified predecessor")
    require(git_blob(current) == current_blob, "Unverified successor bytes")
    if current_blob == before_blob:
        require(current == before, "Predecessor bytes differ")
        return "EXACT_PREDECESSOR"
    require(current_blob == expected_cut and current.startswith(before)
            and len(current) > len(before), "Unreviewed successor authority")
    return "EXACT_OWNER_CUT_APPEND"


def coordinator_authority_review(get, coordinator, main_sha):
    path = "sistema-maestro/stem/PROMPT_SCI.md"
    before, before_blob = read_text(get, coordinator, LEGACY_COORDINATOR_REF, path)
    current, current_blob = read_text(get, coordinator, main_sha, path)
    require(get(coordinator, f"compare/{LEGACY_COORDINATOR_REF}...{main_sha}")
            ["merge_base_commit"]["sha"] == LEGACY_COORDINATOR_REF,
            "Legacy coordinator authority outside main ancestry")
    status = review_exact_append(before, before_blob, current, current_blob,
                                 SCI_MANDATE_BLOB, COORDINATOR_CUT_BLOB)
    require("ejecución y certificación v1.3" in before, "Unverified v1.3 core")
    return {"status": status, "historical_revision": LEGACY_COORDINATOR_REF,
            "historical_blob": before_blob, "observed_revision": main_sha,
            "observed_blob": current_blob, "scope": "HISTORICAL_V21_COMPATIBILITY_AND_OWNER_CUT_ONLY",
            "migration_activated": False}


def validate_candidate(active_blob, frozen_mandate, local_mandate, entry, changes):
    require(active_blob == SCI_MANDATE_BLOB, "Canonical SCI v1.3 must be revalidated")
    require(
        local_mandate == frozen_mandate + CANDIDATE_NOTE,
        "Local candidate differs from pinned normative content",
    )
    require(entry.startswith("**CANDIDATO DE MIGRACIÓN"), "Missing candidate-only guard")
    normative = [URL + path for path in (V2_MASTER, V2_SCI)]
    links = sorted(match.group(0) for match in POLICY_LINK.finditer(entry))
    require(set(changes) == ALLOWED_CHANGES, "Candidate changes scientific controls or is incomplete")
    for revision in (PIN, PACE_REMEDIATION_REF):
        if links == sorted([*normative, COORDINATOR + revision + "/" + PACE]):
            return revision
    raise ValueError("Missing, ambiguous, or competing coordinate policy reference")


def negative_controls(active_blob, frozen, local, entry, changes):
    samples = (
        ("authority_changed", ("0" * 40, frozen, local, entry, changes)),
        ("normative_content_changed", (active_blob, frozen, local.replace("M1–M6", "M1–M5"), entry, changes)),
        ("candidate_guard_removed", (active_blob, frozen, local, entry.removeprefix("**"), changes)),
        ("foreign_pin", (active_blob, frozen, local, entry.replace(PIN, "0" * 40), changes)),
        ("competing_legacy_master", (active_blob, frozen, local, entry + "\n" + URL + MASTER, changes)),
        ("competing_frozen_pace", (active_blob, frozen, local, entry + "\n" + COORDINATOR + "1" * 40 + "/" + PACE, changes)),
        ("unpinned_pace", (active_blob, frozen, local, entry.replace("/" + PACE, "/" + PACE + "?raw=1"), changes)),
        ("duplicated_url_suffix", (active_blob, frozen, local, entry + "\n" + URL + PACE + "#L1", changes)),
        ("gate_changed", (active_blob, frozen, local, entry, {*changes, ".github/workflows/certification-runner.yml"})),
    )
    verified = []
    for name, args in samples:
        require(args != (active_blob, frozen, local, entry, changes), f"{name}: unchanged control")
        try:
            validate_candidate(*args)
        except ValueError as exc:
            verified.append({"case": name, "result": "rejected", "reason": str(exc)})
        else:
            raise ValueError(f"{name}: invalid activation input was accepted")
    return verified


def candidate_entry_lineage(member, entry, observed_blob):
    raw = entry.encode("utf-8")
    content_blob = sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    reviewed_blob = REVIEWED_CANDIDATE_ENTRIES[member]
    verified = observed_blob == content_blob == reviewed_blob
    return {
        "status": "VERIFIED_CANDIDATE_ENTRY" if verified else "REVIEW_UNVERIFIED_CANDIDATE_ENTRY",
        "observed_blob": observed_blob,
        "reviewed_blob": reviewed_blob,
        "reviewed_migration_pr": PULLS[member],
    }


def candidate_lineage_controls(member, entry, entry_blob, active_blob, frozen, local, changes):
    exact = candidate_entry_lineage(member, entry, entry_blob)
    edited = entry + "\nTexto de continuidad sin revisión de autoridad.\n"
    require(validate_candidate(active_blob, frozen, local, edited, changes)
            == validate_candidate(active_blob, frozen, local, entry, changes),
            "Lineage control must isolate local prose from existing pin checks")
    replacements = (
        ("changed_entry", member, edited, entry_blob),
        ("forged_blob", member, entry, "0" * 40),
        ("other_product", "PLUS" if member == "LITE" else "LITE", entry, entry_blob),
    )
    for name, consumer, text, blob in replacements:
        require(candidate_entry_lineage(consumer, text, blob)["status"] == "REVIEW_UNVERIFIED_CANDIDATE_ENTRY",
                f"{member}: unexpected candidate entry lineage for {name}")
    return {"exact_entry": exact["status"], "rejected": [sample[0] for sample in replacements]}



def reconcile_readers(get, member, repo, base, candidate, main_sha, coordinator_tree, pace_revision,
                      authority_review):
    base_tree = tree_at(get, repo, base)
    active_identity = sci_mandate_identity(get, member, base, authority_review["historical_revision"], base_tree)
    active_live_identity = sci_mandate_identity(get, member, base, main_sha, base_tree)
    candidate_identity = sci_mandate_identity(get, member, candidate, main_sha, tree_at(get, repo, candidate))
    require(active_identity["status"] == "EXACT_REVIEWED_MANDATE_CONTENT",
            f"{member}: historical v1.3 no longer passes the mandate-identity reader")
    if authority_review["status"] == "EXACT_PREDECESSOR":
        require(active_live_identity["status"] == "EXACT_REVIEWED_MANDATE_CONTENT",
                f"{member}: unchanged authority is not verified live")
    else:
        require(active_live_identity["status"] == "REVIEW_REQUIRED"
                and "SCI mandate differs or not reviewed" in active_live_identity.get("reason", ""),
                f"{member}: owner cut unexpectedly promoted the legacy mandate")
    require(candidate_identity["status"] == "REVIEW_REQUIRED" and
            "SCI mandate differs or not reviewed" in candidate_identity.get("reason", ""),
            f"{member}: candidate did not produce the expected identity mismatch")

    active_entry, active_entry_blob = read_text(get, repo, base, SCI_PROMPT)
    candidate_entry, candidate_entry_blob = read_text(get, repo, candidate, SCI_PROMPT)
    active_policy = policy_check(get, member, repo, base, main_sha, coordinator_tree)
    candidate_policy = policy_check(get, member, repo, candidate, main_sha, coordinator_tree)
    require(candidate_policy["links"][MASTER]["status"] == "MISSING_OR_AMBIGUOUS_PIN",
            f"{member}: the candidate unexpectedly satisfied the v1.3 master reader")
    candidate_pace = candidate_policy["links"][PACE]
    require(candidate_pace["revision"] == pace_revision,
            f"{member}: the live PACE reader did not resolve the candidate pin")
    if pace_revision == PACE_REMEDIATION_REF:
        require(candidate_pace["status"] == "COMPATIBLE_CONTENT" and
                candidate_pace["revision_ancestor_of_main"] is True,
                f"{member}: remediated PACE differs from integrated coordination")
    require(reviewed_entry(member, candidate_entry, candidate_entry_blob, candidate_policy, coordinator_tree) is None,
            f"{member}: the candidate was silently classified as the reviewed entry")

    return {
        "active": {
            "mandate_identity": active_live_identity["status"],
            "historical_mandate_identity": active_identity["status"],
            "entry_disposition": reviewed_entry(member, active_entry, active_entry_blob, active_policy, coordinator_tree) or "REVIEW_REQUIRED",
            "links": active_policy["links"],
        },
        "candidate": {
            "mandate_identity": candidate_identity["status"],
            "entry_disposition": "REVIEW_REQUIRED",
            "reviewed_entry_lineage": candidate_entry_lineage(member, candidate_entry, candidate_entry_blob),
            "links": candidate_policy["links"],
        },
        "required_migration": ["SCI_MANDATE_IDENTITY", "MASTER_PATH", "REVIEWED_ENTRY_LINEAGE"],
    }



def read_pace_baseline(source, current):
    """Execute only the frozen coordinator source and verify the working copy."""
    raw = source.encode("utf-8")
    require(sha256(raw).hexdigest() == PINNED_PACE_SHA256, "Unreviewed candidate PACE bytes")
    require(Path(pace.__file__).read_bytes() == current.encode("utf-8"),
            "The tested PACE file differs from the integrated coordinator")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "frozen_pace.py"
        path.write_bytes(raw)
        return run_path(str(path))


def verify_pace_compatibility(frozen):
    # These local case shapes exercise routing only. They cannot dispatch jobs
    # or prove acceptance, authority or an observed regression in either product.
    control = {
        "source_kind": "REVIEWED_CAUSAL_PROJECTION",
        "scope": "SCI / receipt safety",
        "material_insufficiency": False,
        "authorized": True,
        "independent_work": True,
        "cause_state": "INTEGRADA",
        "reviewed_cause_evidence": True,
        "cause_evidence_ref": "fixture-reviewed-witness",
        "active_equivalent_intervention": False,
        "outcome": "PENDING",
    }
    controls = (
        ("ordinary", {}, "CONTINUE", "CONTINUE"),
        ("reviewed_regression", {"outcome": "REGRESSION", "material_insufficiency": True},
         "REVERT_AND_DIAGNOSE", "REVERT_AND_DIAGNOSE"),
        ("retains_regression_without_shortfall_flag", {"outcome": "REGRESSION"},
         "CONTINUE", "REVERT_AND_DIAGNOSE"),
        ("preserves_active_writer", {"outcome": "REGRESSION", "active_equivalent_intervention": True},
         "CONTINUE", "RECOVER_EXISTING"),
    )
    results = []
    for name, patch, old_expected, current_expected in controls:
        projection = control | patch
        old = frozen["sac_action"](projection)["action"]
        current = pace.sac_action(projection)["action"]
        require((old, current) == (old_expected, current_expected), f"PACE changed: {name}")
        results.append({"case": name, "candidate_pin": old, "integrated": current})

    invalid = control | {"outcome": "UNREVIEWED_TOKEN"}
    require(frozen["sac_action"](invalid)["action"] == "CONTINUE", "Frozen PACE behavior changed")
    try:
        pace.sac_action(invalid)
    except ValueError as exc:
        require(str(exc) == "invalid outcome", "Unrelated PACE failure")
    else:
        raise ValueError("Unknown outcome passed the integrated PACE reader")
    results.append({"case": "unknown_outcome", "candidate_pin": "CONTINUE", "integrated": "REJECTED"})
    return results



def diagnostic_merge_checkout(log, number):
    expected_ref = f"refs/remotes/pull/{number}/merge"
    lines = [line.partition(" ")[2] for line in log.splitlines()]
    refs = [line.rsplit(" ", 1)[-1] for line in lines
            if re.fullmatch(r"\[command\].*/git checkout --progress --force refs/remotes/pull/\d+/merge", line)]
    require(refs == [expected_ref], "Wrong or ambiguous diagnostic PR merge ref")
    checkouts = [lines[index + 1] for index, line in enumerate(lines[:-1])
                 if re.fullmatch(r"\[command\].*/git log -1 --format=%H", line)]
    require(len(checkouts) == 1 and re.fullmatch(r"[0-9a-f]{40}", checkouts[0]),
            "Missing or ambiguous diagnostic checkout")
    return checkouts[0]


def recover_candidate_checkout(get, fetch, repo, number, head_ref, candidate, base, run):
    require(run["head_branch"] == head_ref, "Diagnostic run candidate branch differs")
    require(run["status"] == "completed" and run["conclusion"] == "success",
            "Diagnostic run has no successful execution to recover")
    workflow = run["path"]
    require(re.fullmatch(r"\.github/workflows/[A-Za-z0-9_-]+\.ya?ml", workflow),
            "Unexpected diagnostic workflow path")
    run_id, attempt = run["id"], run["run_attempt"]
    listing = get(repo, f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    jobs = listing["jobs"]
    require(jobs and listing["total_count"] == len(jobs), "Incomplete attempt-specific job list")
    job_ids = set()
    checkouts = set()
    for job in jobs:
        job_id = job["id"]
        require(type(job_id) is int and job_id > 0 and job_id not in job_ids
                and job["run_id"] == run_id and job["run_attempt"] == attempt
                and job["head_sha"] == candidate and job["status"] == "completed"
                and job["conclusion"] == "success", "Unverified diagnostic job")
        checkout_steps = [step for step in job["steps"]
                          if step["name"].startswith("Run actions/checkout@")]
        require(len(checkout_steps) == 1 and checkout_steps[0]["conclusion"] == "success",
                "Diagnostic checkout step did not succeed")
        data = fetch(repo, f"actions/jobs/{job_id}/logs")
        checkouts.add(diagnostic_merge_checkout(data.decode("utf-8"), number))
        job_ids.add(job_id)
    require(len(checkouts) == 1, "Diagnostic jobs used different checkouts")
    tested = checkouts.pop()
    require(tested not in {base, candidate}, "Diagnostic checkout is not a merge")
    commit = get(repo, f"git/commits/{tested}")
    require(commit["sha"] == tested and [parent["sha"] for parent in commit["parents"]] == [base, candidate],
            "Diagnostic merge parents differ from the reviewed base and candidate")
    _, workflow_blob = read_text(get, repo, tested, workflow)
    return {"evidence": "DIAGNOSTIC_JOB_CHECKOUT_AND_PARENTS", "tested_sha": tested,
            "workflow_blob": workflow_blob, "jobs": sorted(job_ids),
            "base_sha": base, "head_sha": candidate}


def recovered_checkout_controls():
    number, candidate, base, tested = 146, "a" * 40, "b" * 40, "c" * 40
    repo, head_ref = REPOS["LITE"], "governance/stem-2-1-multilateral"
    workflow = ".github/workflows/diagnostic.yml"
    run = {"id": 100, "run_attempt": 1, "status": "completed", "conclusion": "success",
           "head_branch": head_ref, "path": workflow}
    job = {"id": 9, "run_id": 100, "run_attempt": 1, "head_sha": candidate,
           "status": "completed", "conclusion": "success",
           "steps": [{"name": "Run actions/checkout@v7", "conclusion": "success"}]}
    log = (f"t [command]/usr/bin/git checkout --progress --force refs/remotes/pull/{number}/merge\n"
           f"t [command]/usr/bin/git log -1 --format=%H\nt {tested}\n")

    def verified(checkout_log, parents, observed_job):
        def get(repository, path):
            require(repository == repo, "Wrong control repository")
            if path == "actions/runs/100/attempts/1/jobs?per_page=100":
                return {"jobs": [observed_job], "total_count": 1}
            if path == f"git/commits/{tested}":
                return {"sha": tested, "parents": [{"sha": value} for value in parents]}
            if path.startswith(f"contents/{workflow}?ref="):
                return {"sha": sha1(b"blob 1\0x").hexdigest(), "encoding": "base64", "content": "eA=="}
            raise ValueError("Unexpected diagnostic evidence path")
        return recover_candidate_checkout(get, lambda _repo, _path: checkout_log.encode(),
                                           repo, number, head_ref, candidate, base, run)

    require(verified(log, [base, candidate], job)["tested_sha"] == tested,
            "Exact diagnostic checkout was not recovered")
    cases = (
        ("wrong_pr_ref", log.replace(f"/{number}/", "/999/"), [base, candidate], job, "Wrong or ambiguous diagnostic PR merge ref"),
        ("duplicate_checkout", log + log, [base, candidate], job, "Wrong or ambiguous diagnostic PR merge ref"),
        ("wrong_base_parent", log, [tested, candidate], job, "Diagnostic merge parents differ"),
        ("direct_head_checkout", log.replace(tested, candidate), [base, candidate], job, "Diagnostic checkout is not a merge"),
        ("skipped_checkout", log, [base, candidate], job | {"steps": []}, "Diagnostic checkout step did not succeed"),
        ("wrong_attempt", log, [base, candidate], job | {"run_attempt": 2}, "Unverified diagnostic job"),
    )
    for name, checkout_log, parents, observed_job, reason in cases:
        try:
            verified(checkout_log, parents, observed_job)
        except ValueError as exc:
            require(str(exc).startswith(reason), f"Unexpected diagnostic control result: {name}")
        else:
            raise ValueError(f"Invalid diagnostic evidence accepted: {name}")
    return {"verified": "exact_job_checkout_and_parents", "rejected": [case[0] for case in cases]}


def classify_candidate_checks(envelope, repo, number, branch, candidate, canonical, recover=None):
    """Summarize provider declarations without claiming the job checkout or acceptance."""
    result = {"expected_canonical_base": canonical, "runs": [], "scope": "DECLARED_PR_METADATA_ONLY"}
    if not isinstance(envelope, dict):
        return result | {"status": "REVIEW_INCOMPLETE_RUN_LIST"}
    runs = envelope.get("workflow_runs")
    if not isinstance(runs, list) or envelope.get("total_count") != len(runs):
        return result | {"status": "REVIEW_INCOMPLETE_RUN_LIST"}
    if not runs:
        return result | {"status": "REVIEW_NO_PR_CHECKS"}

    run_ids = set()
    for run in runs:
        if not isinstance(run, dict) or not isinstance(run.get("pull_requests"), list):
            return result | {"status": "REVIEW_UNVERIFIED_RUN_IDENTITY"}
        links = [pr for pr in run["pull_requests"] if isinstance(pr, dict)
                 and pr.get("number") == number and (pr.get("base") or {}).get("ref") == branch]
        run_id = run.get("id")
        if not (type(run_id) is int and run_id > 0 and run_id not in run_ids
                and run.get("event") == "pull_request" and run.get("head_sha") == candidate
                and (run.get("head_repository") or {}).get("full_name") == repo
                and type(run.get("run_attempt")) is int and run["run_attempt"] == 1):
            return result | {"status": "REVIEW_UNVERIFIED_RUN_IDENTITY"}
        run_ids.add(run_id)
        if not run["pull_requests"] and recover is not None:
            try:
                verified = recover(run)
            except (KeyError, TypeError, ValueError, OSError) as error:
                return result | {"status": "REVIEW_UNVERIFIED_RUN_IDENTITY", "failed_run": run_id,
                                 "reason": str(error)}
            result["scope"] = "PR_METADATA_AND_DIAGNOSTIC_CHECKOUTS_ONLY"
            result["runs"].append(verified | {
                "run": run_id, "attempt": 1, "workflow": run.get("path"),
                "status": run.get("status"), "conclusion": run.get("conclusion"),
            })
            continue
        if len(links) != 1 or (links[0].get("head") or {}).get("sha") != candidate:
            return result | {"status": "REVIEW_UNVERIFIED_RUN_IDENTITY"}
        declared_base = (links[0].get("base") or {}).get("sha")
        if not isinstance(declared_base, str) or not re.fullmatch(r"[0-9a-f]{40}", declared_base):
            return result | {"status": "REVIEW_UNVERIFIED_RUN_IDENTITY"}
        result["runs"].append({
            "run": run_id, "attempt": 1, "base_sha": declared_base, "head_sha": candidate,
            "workflow": run.get("path"), "status": run.get("status"),
            "conclusion": run.get("conclusion"),
        })
    if any(run["base_sha"] != canonical for run in result["runs"]):
        return result | {"status": "REVIEW_STALE_CANONICAL_BASE"}
    if any(run["status"] == "completed" and run["conclusion"] != "success" for run in result["runs"]):
        return result | {"status": "REVIEW_UNSUCCESSFUL_CHECK"}
    if any(run["status"] != "completed" for run in result["runs"]):
        return result | {"status": "CHECKS_PENDING"}
    if any("tested_sha" in run for run in result["runs"]):
        return result | {"status": "DIAGNOSTIC_CHECKOUTS_VERIFIED"}
    return result | {"status": "DECLARED_CHECKS_GREEN"}


def candidate_check_controls():
    repo = REPOS["LITE"]
    candidate, base, stale = ("a" * 40, "b" * 40, "c" * 40)
    branch, number = ("qa/science", 1)
    run = {
        "id": 100, "event": "pull_request", "run_attempt": 1, "status": "completed",
        "conclusion": "success", "head_sha": candidate, "head_repository": {"full_name": repo},
        "pull_requests": [{"number": number, "head": {"sha": candidate},
                           "base": {"ref": branch, "sha": base}}],
    }
    foreign_base = run | {"pull_requests": [
        {"number": number, "head": {"sha": candidate}, "base": {"ref": branch, "sha": stale}}]}
    cases = (
        ("exact_declarations", [run], 1, "DECLARED_CHECKS_GREEN"),
        ("current_run_pending", [run | {"status": "in_progress", "conclusion": None}], 1, "CHECKS_PENDING"),
        ("green_against_old_base", [foreign_base], 1, "REVIEW_STALE_CANONICAL_BASE"),
        ("duplicate_identity", [run, run], 2, "REVIEW_UNVERIFIED_RUN_IDENTITY"),
        ("retry", [run | {"run_attempt": 2}], 1, "REVIEW_UNVERIFIED_RUN_IDENTITY"),
        ("skipped_run", [run | {"conclusion": "skipped"}], 1, "REVIEW_UNSUCCESSFUL_CHECK"),
        ("missing_page", [run], 2, "REVIEW_INCOMPLETE_RUN_LIST"),
    )
    controls = []
    for name, rows, total, expected in cases:
        report = classify_candidate_checks({"workflow_runs": rows, "total_count": total},
                                           repo, number, branch, candidate, base)
        require(report["status"] == expected, f"Unexpected candidate check classification: {name}")
        controls.append({"case": name, "status": expected})
    return controls



def migration_snapshot(get, repo, branch, canonical, pr):
    """Identify the historical comparison and keep the live candidate separate."""
    require(pr["base"]["ref"] == branch and pr["head"]["repo"]["full_name"] == repo,
            "Unexpected migration PR identity")
    head_sha = pr["head"]["sha"]
    require(re.fullmatch(r"[0-9a-f]{40}", head_sha), "Invalid migration candidate")
    if pr["state"] == "open":
        return {
            "phase": "OPEN_CANDIDATE", "before": canonical, "evidence_head": head_sha,
            "content_head": head_sha, "live_head": head_sha, "merge": None,
            "live_entry_review": "OPEN_CANDIDATE_ONLY",
            "comparison": get(repo, f"compare/{canonical}...{head_sha}"),
        }

    require(pr["state"] == "closed" and pr.get("merged") is True and pr.get("merged_at"),
            "Closed migration PR has no verified integration")
    merged = pr["merge_commit_sha"]
    require(re.fullmatch(r"[0-9a-f]{40}", merged), "Invalid migration merge")
    commit = get(repo, f"git/commits/{merged}")
    require(commit.get("sha") == merged and commit["parents"],
            "Migration merge has no verified parent")
    prior = commit["parents"][0]["sha"]
    require(re.fullmatch(r"[0-9a-f]{40}", prior), "Invalid pre-migration parent")
    if canonical != merged:
        history = get(repo, f"compare/{merged}...{canonical}")
        require(history["merge_base_commit"]["sha"] == merged,
                "Migration merge is outside the canonical branch")

    member = next((m for m in PULLS if REPOS[m] == repo), None)
    require(member is not None, "Unexpected migration consumer")
    live_entry_review = None
    for path in (SCI_MANDATE_PATH, SCI_PROMPT):
        expected_text, expected = read_text(get, repo, head_sha, path)
        merged_text, at_merge = read_text(get, repo, merged, path)
        live_text, live = read_text(get, repo, canonical, path)
        require(expected == at_merge and expected_text == merged_text,
                f"Migration bytes differ at integration: {path}")
        if path == SCI_MANDATE_PATH:
            require(expected == live and expected_text == live_text,
                    f"Migration mandate bytes changed: {path}")
        else:
            live_entry_review = review_exact_append(
                expected_text, expected, live_text, live,
                REVIEWED_CANDIDATE_ENTRIES[member], REVIEWED_CUT_ENTRIES[member])
    return {
        "phase": "INTEGRATED_CANDIDATE", "before": prior, "evidence_head": head_sha,
        "content_head": merged, "live_head": canonical, "merge": merged,
        "live_entry_review": live_entry_review,
        "comparison": get(repo, f"compare/{prior}...{merged}"),
    }


def verify_precedence_checks(runs, repo, branch, merged, read_jobs):
    rows = runs["workflow_runs"]
    require(runs["total_count"] == len(rows), "Incomplete precedence run list")
    matching = [row for row in rows if row["path"] == PRECEDENCE_WORKFLOW]
    require(len(matching) == 1, "Expected exactly one canonical precedence run")
    run = matching[0]
    require(run["event"] == "push" and run["head_branch"] == branch
            and run["head_sha"] == merged and run["head_repository"]["full_name"] == repo
            and run["status"] == "completed" and run["conclusion"] == "success",
            "Precedence run is unverified or unsuccessful")
    attempt = run["run_attempt"]
    require(type(attempt) is int and attempt > 0, "Invalid precedence attempt")
    result = read_jobs(run["id"], attempt)
    jobs = result["jobs"]
    require(result["total_count"] == len(jobs), "Incomplete precedence job list")
    matches = [job for job in jobs if job["name"] == "authority-precedence"]
    require(len(matches) == 1, "Expected exactly one precedence job")
    job = matches[0]
    require(job["run_id"] == run["id"] and job["run_attempt"] == attempt
            and job["head_sha"] == merged and job["status"] == "completed"
            and job["conclusion"] == "success", "Precedence job identity or result differs")
    passed_steps = {step["name"] for step in job["steps"]
                    if step["status"] == "completed" and step["conclusion"] == "success"}
    require({"Run actions/checkout@v4", PRECEDENCE_STEP} <= passed_steps,
            "Checkout or precedence controls did not execute successfully")
    return {"run": run["id"], "attempt": attempt, "job": job["id"], "step": PRECEDENCE_STEP}


def verify_precedence_successor(get, repo, number, merged):
    predecessor = PRECEDENCE_SUCCESSORS.get((repo, number))
    if predecessor is None:
        return {}
    history = get(repo, f"compare/{predecessor}...{merged}")
    require(history["merge_base_commit"]["sha"] == predecessor,
            "Reviewed precedence predecessor is outside successor ancestry")
    files = get(repo, f"pulls/{number}/files?per_page=100")
    require(len(files) == 1 and files[0]["filename"] == PRECEDENCE_WORKFLOW,
            "Successor changes a path outside the reviewed precedence control")
    for path in (SCI_PROMPT, SCI_MANDATE_PATH):
        _, reviewed = read_text(get, repo, predecessor, path)
        _, current = read_text(get, repo, merged, path)
        require(reviewed == current, f"Successor changes SCI authority input: {path}")
    _, workflow = read_text(get, repo, merged, PRECEDENCE_WORKFLOW)
    require(workflow == files[0]["sha"], "Integrated successor workflow differs from reviewed PR")
    if (repo, number) in POLARITY_CONTROL_PULLS:
        require(workflow == POLARITY_CONTROL_BLOB, "Unreviewed receipt polarity control")
    return {"reviewed_predecessor_sha": predecessor, "successor_workflow_blob": workflow}


def integrated_precedence(get, repo, branch, canonical, number):
    """Corroborate the scoped consumer controls without changing authority."""
    evidence = {"pr": number, "status": "REVIEW"}
    try:
        pr = get(repo, f"pulls/{number}")
        require(pr["number"] == number and pr["base"]["ref"] == branch
                and pr["head"]["repo"]["full_name"] == repo and pr["state"] == "closed"
                and pr["merged"] is True and pr["merged_at"], "Precedence PR not integrated")
        merged = pr["merge_commit_sha"]
        require(re.fullmatch(r"[0-9a-f]{40}", merged), "Invalid precedence merge SHA")
        evidence["merge_sha"] = merged
        evidence.update(verify_precedence_successor(get, repo, number, merged))
        if canonical != merged:
            history = get(repo, f"compare/{merged}...{canonical}")
            require(history["merge_base_commit"]["sha"] == merged,
                    "Precedence merge not in canonical ancestry")
        for path in (PRECEDENCE_WORKFLOW, SCI_PROMPT, SCI_MANDATE_PATH):
            _, before = read_text(get, repo, merged, path)
            _, current = read_text(get, repo, canonical, path)
            require(before == current, f"Canonical control inputs changed: {path}")
            if path == PRECEDENCE_WORKFLOW:
                evidence["workflow_blob"] = current
        query = urlencode({"head_sha": merged, "branch": branch, "event": "push", "per_page": 100})
        check = verify_precedence_checks(
            get(repo, f"actions/runs?{query}"), repo, branch, merged,
            lambda run, attempt: get(repo, f"actions/runs/{run}/attempts/{attempt}/jobs?per_page=100"),
        )
    except (KeyError, TypeError, ValueError, OSError) as error:
        return evidence | {"reason": str(error)}
    return evidence | check | {"status": "INTEGRATED_PRECEDENCE_VERIFIED"}


def select_precedence_pull(get, member, repo, branch):
    pending = []
    for number in reversed(PRECEDENCE_PENDING_SUCCESSORS.get(member, ())):
        pr = get(repo, f"pulls/{number}")
        require(pr["number"] == number and pr["base"]["ref"] == branch
                and pr["head"]["repo"]["full_name"] == repo,
                "Precedence candidate repository or base differs")
        if pr.get("merged") is True:
            require(pr["state"] == "closed" and pr.get("merged_at"),
                    "Precedence candidate has inconsistent merge state")
            return number, pending
        require(pr["state"] in {"open", "closed"} and not pr.get("merged_at"),
                "Precedence candidate state is unverified")
        if pr["state"] == "open":
            pending.append(number)
    return PRECEDENCE_PULLS[member], pending


def consumer_precedence(get, member, repo, branch, canonical):
    try:
        number, pending = select_precedence_pull(get, member, repo, branch)
    except (KeyError, TypeError, ValueError, OSError) as error:
        return {"status": "REVIEW", "reason": str(error)}
    return integrated_precedence(get, repo, branch, canonical, number) | {"pending_successor_prs": pending}


def precedence_selection_controls():
    branch = "qa/syntax-audit-in625-a1"
    merged = {"state": "closed", "merged": True, "merged_at": "2026-12-15T21:24:22Z"}
    opened = {"state": "open", "merged": False}
    closed_without_merge = {"state": "closed", "merged": False}
    for member, predecessor, successor, historical in (
        ("LITE", 170, 181, 163), ("PLUS", 96, 102, 94)
    ):
        repo = REPOS[member]

        def read(first, latest):
            def get(requested_repo, path):
                assert requested_repo == repo
                number = int(path.split("/")[-1])
                state = {predecessor: first, successor: latest}[number]
                return {"number": number, "base": {"ref": branch},
                        "head": {"repo": {"full_name": repo}}} | state
            return get

        assert select_precedence_pull(read(merged, opened), member, repo, branch) == (predecessor, [successor])
        assert select_precedence_pull(read(merged, closed_without_merge), member, repo, branch) == (predecessor, [])
        assert select_precedence_pull(read(opened, opened), member, repo, branch) == (historical, [successor, predecessor])
        assert select_precedence_pull(read(merged, merged), member, repo, branch) == (successor, [])
        for invalid in (opened | {"merged": True}, opened | {"base": {"ref": "main"}}):
            result = consumer_precedence(read(merged, invalid), member, repo, branch, "0" * 40)
            require(result["status"] == "REVIEW" and "pr" not in result,
                    "Mismatched candidate cannot inherit predecessor evidence")
    return ["open_retains_integrated", "closed_without_merge_retains_integrated",
            "two_open_retain_historical", "merged_selects_new_evidence",
            "inconsistent_state_review", "wrong_branch_review", "independent_lite_and_plus_lineage"]

def precedence_check_controls():
    repo, branch, sha = "owner/product", "qa/canonical", "a" * 40
    run = {
        "id": 100, "path": PRECEDENCE_WORKFLOW, "event": "push", "head_branch": branch,
        "head_sha": sha, "head_repository": {"full_name": repo}, "run_attempt": 1,
        "status": "completed", "conclusion": "success",
    }
    steps = [{"name": name, "status": "completed", "conclusion": "success"}
             for name in ("Run actions/checkout@v4", PRECEDENCE_STEP)]
    job = {
        "id": 200, "name": "authority-precedence", "run_id": 100, "run_attempt": 1,
        "head_sha": sha, "status": "completed", "conclusion": "success", "steps": steps,
    }
    cases = [
        ("exact_push", [run], 1, [job], 1, None),
        ("incomplete_runs", [run], 2, [job], 1, "Incomplete precedence run list"),
        ("foreign_workflow", [run | {"path": ".github/workflows/ci.yml"}], 1, [job], 1,
         "Expected exactly one canonical precedence run"),
        ("wrong_checkout", [run | {"head_sha": "b" * 40}], 1, [job], 1,
         "Precedence run is unverified or unsuccessful"),
        ("skipped_step", [run], 1, [job | {"steps": steps[:1]}], 1,
         "Checkout or precedence controls did not execute successfully"),
        ("wrong_attempt", [run], 1, [job | {"run_attempt": 2}], 1,
         "Precedence job identity or result differs"),
    ]
    evidence = []
    for case, rows, count, jobs, job_count, failure in cases:
        try:
            verify_precedence_checks(
                {"workflow_runs": rows, "total_count": count}, repo, branch, sha,
                lambda _, __: {"jobs": jobs, "total_count": job_count},
            )
        except ValueError as error:
            require(str(error) == failure, f"Unexpected precedence result: {case}")
        else:
            require(failure is None, f"Invalid precedence receipt accepted: {case}")
        evidence.append({"case": case, "result": "REVIEW" if failure else "VERIFIED"})
    return evidence


def precedence_successor_controls():
    repo, number, merged = "c2melendez/precision-lab-plus", 94, "a" * 40
    predecessor = PRECEDENCE_SUCCESSORS[repo, number]

    # Use the real private read helper with correctly encoded Git blobs.
    from base64 import b64encode

    def item(value):
        raw = value.encode("utf-8")
        return {"encoding": "base64", "content": b64encode(raw).decode("ascii"),
                "sha": sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()}

    workflow = item("successor workflow")
    paths = [{"filename": PRECEDENCE_WORKFLOW, "sha": workflow["sha"]}]

    def check(ancestor, scope, mandate):
        def read(provider_repo, path):
            require(provider_repo == repo, "Unexpected successor provider")
            if path == f"compare/{predecessor}...{merged}":
                return {"merge_base_commit": {"sha": ancestor}}
            if path == f"pulls/{number}/files?per_page=100":
                return scope
            if path.startswith(f"contents/{PRECEDENCE_WORKFLOW}?"):
                return workflow
            if path == f"contents/{SCI_MANDATE_PATH}?ref={merged}":
                return item(mandate)
            return item("same reviewed authority")
        return verify_precedence_successor(read, repo, number, merged)

    require(check(predecessor, paths, "same reviewed authority")["successor_workflow_blob"] == workflow["sha"],
            "Exact reviewed precedence successor rejected")
    controls = [
        ("wrong_ancestry", "b" * 40, paths, "same reviewed authority"),
        ("extra_authority_path", predecessor, paths + [{"filename": SCI_PROMPT}], "same reviewed authority"),
        ("changed_authority_bytes", predecessor, paths, "changed authority"),
        ("wrong_workflow_blob", predecessor, [paths[0] | {"sha": "b" * 40}], "same reviewed authority"),
    ]
    for name, base, scope, mandate in controls:
        try:
            check(base, scope, mandate)
        except ValueError:
            continue
        raise ValueError(f"Invalid precedence successor accepted: {name}")
    return ["exact_successor", *[c[0] for c in controls]]


def classify_s19_scope(pr, run, jobs, independent, historical_lineage=False):
    """Apply SAC to the reviewed incident only, with no dispatch authority."""
    case = S19_SCOPE_CASE
    repo = REPOS["PLUS"]
    identity = {"case": case, "authority": "DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"}
    valid_pr = pr.get("number") == case["pr"] and pr["head"]["repo"]["full_name"] == repo
    current_scope = pr.get("state") == "open" and pr["head"]["sha"] == case["candidate"]
    links = run.get("pull_requests") or []
    linked = (len(links) == 1 and links[0]["number"] == case["pr"]
              and links[0]["head"]["sha"] == case["candidate"])
    historical = not links and historical_lineage and not current_scope and run["status"] == "completed"
    valid_run = (run["id"] == case["run"] and run["run_attempt"] == case["attempt"]
                 and run["repository"]["full_name"] == repo and run["head_sha"] == case["candidate"]
                 and run["event"] == "pull_request" and run["path"] == S19_WORKFLOW
                 and (linked or historical))
    require(valid_pr and valid_run, "Reviewed S19 case no longer matches the PR or run")
    require(jobs["total_count"] == len(jobs["jobs"]), "Incomplete S19 jobs")
    relevant = {case["classifier"]: "change-scope", case["backend"]: "plus-backend-mutmut"}
    verified = {}
    for job in jobs["jobs"]:
        if job["id"] not in relevant:
            continue
        require(job["id"] not in verified and job["name"] == relevant[job["id"]]
                and job["run_id"] == case["run"] and job["run_attempt"] == case["attempt"]
                and job["head_sha"] == case["candidate"], "S19 job identity differs")
        verified[job["id"]] = job
    require(verified.keys() == relevant.keys(), "Missing S19 classifier or backend job")
    classifier = verified[case["classifier"]]
    require(classifier["status"] == "completed" and classifier["conclusion"] == "success",
            "S19 scope classifier evidence is incomplete")
    backend = verified[case["backend"]]
    if backend["status"] == "completed":
        require(backend["conclusion"] in {"success", "failure", "cancelled", "timed_out"},
                "Expected a terminal outcome from the reviewed backend job")
        require(current_scope or run["status"] == "completed",
                "Run is still active on an earlier pull request revision")
        return identity | {"status": "REVIEW_TERMINAL_OUTCOME", "backend_conclusion": backend["conclusion"],
                           "current_scope": current_scope}
    require(current_scope, "Reviewed run is outside the current pull request scope")
    require(run["status"] != "completed" and backend["status"] in {"in_progress", "queued", "waiting", "pending"},
            "S19 backend state is unverified")

    projection = {
        "source_kind": "REVIEWED_CAUSAL_PROJECTION",
        "scope": "Plus/S19/PR91/mutation-scope",
        "material_insufficiency": True,
        "independent_work": independent,
        "authorized": True,
        "cause_state": "DETECTADA",
        "outcome": "PENDING",
        "reviewed_cause_evidence": True,
        "cause_evidence_ref": classifier["html_url"],
        "active_equivalent_intervention": True,
    }
    return identity | {"status": "NATIVE_CASE_OBSERVED", "projection": projection,
                       "sac": pace.sac_action(projection)}


def s19_historical_lineage(get, pr, run):
    """Verify the native PR lineage if GitHub omits a completed run's PR link."""
    case = S19_SCOPE_CASE
    repo = REPOS["PLUS"]
    if (run.get("pull_requests") or run.get("status") != "completed"
            or pr.get("state") != "closed" or not pr.get("merged_at")
            or pr.get("number") != case["pr"]):
        return False
    head = pr["head"]
    if (run.get("head_branch") != head["ref"] or head["repo"]["full_name"] != repo
            or run["head_repository"]["full_name"] != repo
            or not re.fullmatch(r"[0-9a-f]{40}", head["sha"])):
        return False
    comparison = get(repo, f"compare/{case['candidate']}...{head['sha']}")
    return comparison["merge_base_commit"]["sha"] == case["candidate"]


def observe_s19_scope(get):
    case = S19_SCOPE_CASE
    plus = REPOS["PLUS"]
    independent_status = "UNKNOWN"
    try:
        query = urlencode({"branch": LITE_EV_D_BRANCH, "status": "in_progress", "per_page": 100})
        lite_runs = get(REPOS["LITE"], f"actions/runs?{query}")
        require(lite_runs["total_count"] == len(lite_runs["workflow_runs"]), "Incomplete Lite run list")
        if any(row["head_branch"] == LITE_EV_D_BRANCH and row["status"] == "in_progress"
               and row["head_repository"]["full_name"] == REPOS["LITE"]
               and row["path"] in {".github/workflows/sci-tr324-evd-literal-ui.yml",
                                   ".github/workflows/playwright.yml"}
               for row in lite_runs["workflow_runs"]):
            independent_status = "LITE_WORK_OBSERVED"
        else:
            independent_status = "LITE_WORK_NOT_OBSERVED"
    except (KeyError, TypeError, ValueError, OSError):
        pass
    try:
        pr = get(plus, f"pulls/{case['pr']}")
        run = get(plus, f"actions/runs/{case['run']}")
        jobs = get(plus, f"actions/runs/{case['run']}/attempts/{case['attempt']}/jobs?per_page=100")
        lineage = s19_historical_lineage(get, pr, run)
        result = classify_s19_scope(pr, run, jobs, independent_status == "LITE_WORK_OBSERVED", lineage)
        return result | {"independent_status": independent_status}
    except (KeyError, TypeError, ValueError, OSError) as error:
        return {"status": "REVIEW", "reason": str(error), "case": case,
                "authority": "DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"}


def s19_scope_controls():
    case = S19_SCOPE_CASE
    repo = REPOS["PLUS"]
    branch = "sci/reviewed-native-run"
    head = {"sha": case["candidate"], "repo": {"full_name": repo}, "ref": branch}
    pr = {"number": case["pr"], "state": "open", "head": head}
    run = {"id": case["run"], "run_attempt": case["attempt"], "repository": {"full_name": repo},
           "head_sha": case["candidate"], "event": "pull_request", "path": S19_WORKFLOW,
           "status": "in_progress", "pull_requests": [pr], "head_branch": branch,
           "head_repository": {"full_name": repo}}
    shared = {"run_id": case["run"], "run_attempt": case["attempt"], "head_sha": case["candidate"]}
    classifier = shared | {"id": case["classifier"], "name": "change-scope",
                           "status": "completed", "conclusion": "success",
                           "html_url": f"https://github.com/{repo}/actions/runs/{case['run']}/job/{case['classifier']}"}
    backend = shared | {"id": case["backend"], "name": "plus-backend-mutmut", "status": "in_progress"}
    evidence = {"total_count": 2, "jobs": [classifier, backend]}
    active = classify_s19_scope(pr, run, evidence, True)
    require(active["sac"]["action"] == "RECOVER_EXISTING" and active["sac"]["continue_independent"],
            "Active case must wait and preserve independent work")
    terminal = evidence | {"jobs": [classifier, backend | {"status": "completed", "conclusion": "success"}]}
    require(classify_s19_scope(pr, run, terminal, True)["status"] == "REVIEW_TERMINAL_OUTCOME",
            "A terminal result must be reviewed")
    moved = pr | {"state": "closed", "merged_at": "2026-12-12T21:03:27Z", "head": head | {"sha": "a" * 40}}
    ended = terminal | {"jobs": [classifier, backend | {"status": "completed", "conclusion": "cancelled"}]}
    history = classify_s19_scope(moved, run | {"status": "completed"}, ended, True)
    require(history["status"] == "REVIEW_TERMINAL_OUTCOME" and history["current_scope"] is False
            and history["backend_conclusion"] == "cancelled" and "sac" not in history,
            "Historical outcome must not restart the reviewed scope")
    detached = run | {"status": "completed", "pull_requests": []}

    def compare(repository, endpoint):
        require(repository == repo and endpoint == f"compare/{case['candidate']}...{moved['head']['sha']}",
                "Comparison must use the exact reviewed and merged PR revisions")
        return {"merge_base_commit": {"sha": case["candidate"]}}

    lineage = s19_historical_lineage(compare, moved, detached)
    require(lineage and classify_s19_scope(moved, detached, ended, True, lineage) == history,
            "A verified detached run must retain the same diagnostic outcome")
    require(not s19_historical_lineage(compare, moved, detached | {"head_branch": "sci/foreign"})
            and not s19_historical_lineage(lambda *_: {"merge_base_commit": {"sha": "b" * 40}}, moved, detached),
            "An unrelated branch or divergent ancestor cannot replace the native PR link")
    for name, p, r, j, confirmed in (
        ("moved_head", moved, run, evidence, False),
        ("moved_active_run", moved, run, ended, False),
        ("detached_unverified", moved, detached, ended, False),
        ("detached_active", moved, detached | {"status": "in_progress"}, ended, True),
        ("explicit_wrong_pr", moved, detached | {"pull_requests": [pr | {"number": 99}]}, ended, True),
        ("skipped_backend", pr, run, terminal | {"jobs": [classifier, backend | {
            "status": "completed", "conclusion": "skipped",
        }]}, False),
        ("wrong_attempt", pr, run | {"run_attempt": 2}, evidence, False),
        ("missing_backend", pr, run, {"total_count": 1, "jobs": [classifier]}, False),
    ):
        try:
            classify_s19_scope(p, r, j, True, confirmed)
        except ValueError:
            continue
        raise ValueError(f"Invalid S19 scope accepted: {name}")
    return ["recover_active", "review_terminal", "review_historical_terminal", "review_detached_terminal",
            "reject_foreign_branch", "reject_divergent_ancestor", "reject_moved_head", "reject_moved_active_run",
            "reject_detached_unverified", "reject_detached_active", "reject_explicit_wrong_pr",
            "reject_skipped_backend", "reject_wrong_attempt", "reject_missing_backend"]


def preflight(get, fetch=get_bytes):
    get = AuditReads(get)
    coordinator = REPOS["AP"]
    main_sha = head(get, coordinator, "main")
    pins = {}
    for path, expected in V2_HASHES.items():
        text, blob = read_text(get, coordinator, PIN, path)
        digest = sha256(text.encode("utf-8")).hexdigest()
        require(digest == expected, f"Pin hash mismatch: {path}")
        _, integrated_blob = read_text(get, coordinator, main_sha, path)
        require(integrated_blob == blob, f"Integrated candidate differs: {path}")
        pins[path] = {"content": text, "sha256": digest, "blob": blob}
    require("## 10. Transición y activación" in pins[V2_MASTER]["content"], "Missing §10")
    authority_review = coordinator_authority_review(get, coordinator, main_sha)

    coordinator_tree = tree_at(get, coordinator, main_sha)
    frozen_pace, frozen_pace_blob = read_text(get, coordinator, PIN, PACE)
    current_pace, current_pace_blob = read_text(get, coordinator, main_sha, PACE)
    require(current_pace_blob == coordinator_tree.get(PACE), "Integrated PACE tree mismatch")
    repaired_pace, repaired_blob = read_text(get, coordinator, PACE_REMEDIATION_REF, PACE)
    comparison = get(coordinator, f"compare/{PACE_REMEDIATION_REF}...{main_sha}")
    require(comparison["merge_base_commit"]["sha"] == PACE_REMEDIATION_REF,
            "Remediated PACE reference is outside coordinator main")
    require(repaired_blob == PACE_REMEDIATION_BLOB == current_pace_blob and
            sha256(repaired_pace.encode("utf-8")).hexdigest() == PACE_REMEDIATION_SHA256,
            "Remediated PACE bytes are unverified or differ from integrated coordination")
    pace_controls = verify_pace_compatibility(read_pace_baseline(frozen_pace, current_pace))
    consumers = {}
    for member, number in PULLS.items():
        repo = REPOS[member]
        branch = resolve_science(get, repo, "main")
        base = head(get, repo, branch)
        pr = get(repo, f"pulls/{number}")
        snapshot = migration_snapshot(get, repo, branch, base, pr)
        legacy_base = snapshot["before"]
        candidate = snapshot["evidence_head"]
        current = snapshot["content_head"]
        live_head = snapshot["live_head"]
        _, active_blob = read_text(get, repo, legacy_base, SCI_MANDATE_PATH)
        local, local_blob = read_text(get, repo, current, SCI_MANDATE_PATH)
        entry, entry_blob = read_text(get, repo, current, SCI_PROMPT)
        comparison = snapshot["comparison"]
        require(comparison["base_commit"]["sha"] == legacy_base, "Wrong comparison base")
        files = comparison["files"]
        require(len(files) == len({f["filename"] for f in files}), "Ambiguous changed paths")
        changes = {f["filename"] for f in files}
        frozen = pins[V2_SCI]["content"]
        pace_revision = validate_candidate(active_blob, frozen, local, entry, changes)
        current_link = COORDINATOR + pace_revision + "/" + PACE
        verified_link = COORDINATOR + PACE_REMEDIATION_REF + "/" + PACE
        remedied_entry = entry.replace(current_link, verified_link)
        require(validate_candidate(active_blob, frozen, local, remedied_entry, changes) == PACE_REMEDIATION_REF,
                f"{member}: replacing only PACE did not preserve approved normative identity")
        query = urlencode({"head_sha": candidate, "event": "pull_request", "per_page": 100})
        checks = get(repo, f"actions/runs?{query}")
        consumers[member] = {
            "effective_profile": sci22_identity(get, member, base, main_sha,
                                                 tree_at(get, repo, base), coordinator_tree),
            "repo": repo, "branch": branch, "canonical_sha": base,
            "candidate_sha": candidate, "pr": number, "active_authority_blob": active_blob, "active_authority_blob_scope": "HISTORICAL_READER_ONLY",
            "migration_phase": snapshot["phase"],
            "migration_merge_sha": snapshot["merge"],
            "historical_candidate_content_sha": current,
            "live_entry_review": snapshot["live_entry_review"],
            "live_entry_blob": read_text(get, repo, live_head, SCI_PROMPT)[1],
            "legacy_authority_sha": legacy_base,
            "candidate_mandate_blob": local_blob, "candidate_entry_blob": entry_blob,
            "candidate_changed_paths": sorted(changes),
            "negative_controls": negative_controls(active_blob, frozen, local, entry, changes),
            "candidate_entry_lineage_controls": candidate_lineage_controls(
                member, entry, entry_blob, active_blob, frozen, local, changes
            ),
            "pace_revision_observed": pace_revision,
            "declared_pr_checks": classify_candidate_checks(
                checks, repo, number, branch, candidate, legacy_base,
                lambda run: recover_candidate_checkout(
                    get, fetch, repo, number, pr["head"]["ref"], candidate, legacy_base, run
                ),
            ),
            "integrated_precedence": consumer_precedence(get, member, repo, branch, base),
            "pace_revision_tested_for_migration": PACE_REMEDIATION_REF,
            "pace_remediation_negative_controls": negative_controls(
                active_blob, frozen, local, remedied_entry, changes
            ),
            "historical_entry_lineage": candidate_entry_lineage(member, entry, entry_blob),
            "live_readers": reconcile_readers(get, member, repo, legacy_base, live_head, main_sha,
                                               coordinator_tree, pace_revision, authority_review),
        }

    return {
        "status": "CANDIDATE_POLICY_COMPATIBILITY_REVIEW_REQUIRED",
        "candidate_normative_content": "VERIFIED",
        "candidate_entry_lineage_state": "VERIFIED" if all(
            c["historical_entry_lineage"]["status"] == "VERIFIED_CANDIDATE_ENTRY"
            and c["live_entry_review"] in ("EXACT_PREDECESSOR", "OPEN_CANDIDATE_ONLY")
            for c in consumers.values()
        ) else "REVIEW",
        "pace_compatibility": {
            "disposition": "REVIEW_DIVERGENT_SAC_BEHAVIOR",
            "candidate_pin_blob": frozen_pace_blob,
            "integrated_blob": current_pace_blob,
            "verified_remediation": {
                "revision": PACE_REMEDIATION_REF,
                "sha256": PACE_REMEDIATION_SHA256,
                "state": "LIVE_CANDIDATES_ALIGNED" if all(
                    c["pace_revision_observed"] == PACE_REMEDIATION_REF for c in consumers.values()
                ) else "CANDIDATE_CONSUMERS_REQUIRE_REPIN",
            },
            "controls": pace_controls,
        },
        "active_authority": "SCI v2.2",
        "historical_authority": "SCI v1.3",
        "owner_decision": "2026-12-16",
        "profile_pair_verified": all(consumers[m]["effective_profile"]["status"] ==
                                     "EXACT_REVIEWED_MANDATE_CONTENT" for m in ("LITE", "PLUS")),
        "coordinator_authority_review": authority_review,
        "activation": "OWNER_DECISION_2026_12_16",
        "authority": "STEM_DIAGNOSTIC_ONLY",
        "candidate_check_controls": candidate_check_controls(),
        "recovered_checkout_controls": recovered_checkout_controls(),
        "precedence_check_controls": precedence_check_controls(),
        "precedence_successor_controls": precedence_successor_controls(),
        "precedence_selection_controls": precedence_selection_controls(),
        "s19_scope_routing": observe_s19_scope(get),
        "s19_scope_controls": s19_scope_controls(),
        "workflow_checkout": os.environ.get("GITHUB_SHA"),
        "run": os.environ.get("GITHUB_RUN_ID"),
        "attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "coordinator_main_sha": main_sha, "pinned_revision": PIN,
        "pins": {path: {key: value for key, value in evidence.items() if key != "content"} for path, evidence in pins.items()},
        "consumers": consumers,
        "reader_scope": {
            "existing_implementation_audit": "SCI v2.2 governs. Profile identity does not establish interoperability or product acceptance.",
            "remaining": ["reconcile the evidenced reader gaps", "demonstrate SAC in actual selection and continuity", "verify each canonical consumer after integration"],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    record = preflight(get_json)
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: record[key] for key in ("status", "active_authority", "activation", "pace_compatibility", "consumers")}))


if __name__ == "__main__":
    main()
