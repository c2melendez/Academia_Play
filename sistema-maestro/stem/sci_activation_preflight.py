"""Read-only STEM §10 compatibility evidence for the two SCI consumers."""
import argparse
from hashlib import sha256
import json
import os
import re
from runpy import run_path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

import pace
from pathlib import Path

from implementation_audit import (
    AuditReads, MASTER, PACE, REPOS, SCI_MANDATE_BLOB, SCI_MANDATE_PATH,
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



def reconcile_readers(get, member, repo, base, candidate, main_sha, coordinator_tree, pace_revision):
    active_identity = sci_mandate_identity(get, member, base, main_sha, tree_at(get, repo, base))
    candidate_identity = sci_mandate_identity(get, member, candidate, main_sha, tree_at(get, repo, candidate))
    require(active_identity["status"] == "EXACT_REVIEWED_MANDATE_CONTENT",
            f"{member}: integrated v1.3 no longer passes the live mandate-identity reader")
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
            "mandate_identity": active_identity["status"],
            "entry_disposition": reviewed_entry(member, active_entry, active_entry_blob, active_policy, coordinator_tree) or "REVIEW_REQUIRED",
            "links": active_policy["links"],
        },
        "candidate": {
            "mandate_identity": candidate_identity["status"],
            "entry_disposition": "REVIEW_REQUIRED",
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



def classify_candidate_checks(envelope, repo, number, branch, candidate, canonical):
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
                and len(links) == 1 and (links[0].get("head") or {}).get("sha") == candidate
                and type(run.get("run_attempt")) is int and run["run_attempt"] == 1):
            return result | {"status": "REVIEW_UNVERIFIED_RUN_IDENTITY"}
        run_ids.add(run_id)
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
            "content_head": head_sha, "merge": None,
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

    for path in (SCI_MANDATE_PATH, SCI_PROMPT):
        _, expected = read_text(get, repo, head_sha, path)
        _, at_merge = read_text(get, repo, merged, path)
        _, live = read_text(get, repo, canonical, path)
        require(expected == at_merge == live, f"Migration bytes differ from the canonical candidate: {path}")
    return {
        "phase": "INTEGRATED_CANDIDATE", "before": prior, "evidence_head": head_sha,
        "content_head": canonical, "merge": merged,
        "comparison": get(repo, f"compare/{prior}...{merged}"),
    }


def preflight(get):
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
    canonical_mandate, canonical_blob = read_text(get, coordinator, main_sha, "sistema-maestro/stem/PROMPT_SCI.md")
    require(canonical_blob == SCI_MANDATE_BLOB and "ejecución y certificación v1.3" in canonical_mandate, "Coordinator still requires an authority review")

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
            "repo": repo, "branch": branch, "canonical_sha": base,
            "candidate_sha": candidate, "pr": number, "active_authority_blob": active_blob,
            "migration_phase": snapshot["phase"],
            "migration_merge_sha": snapshot["merge"],
            "legacy_authority_sha": legacy_base,
            "candidate_mandate_blob": local_blob, "candidate_entry_blob": entry_blob,
            "candidate_changed_paths": sorted(changes),
            "negative_controls": negative_controls(active_blob, frozen, local, entry, changes),
            "pace_revision_observed": pace_revision,
            "declared_pr_checks": classify_candidate_checks(checks, repo, number, branch, candidate, legacy_base),
            "pace_revision_tested_for_migration": PACE_REMEDIATION_REF,
            "pace_remediation_negative_controls": negative_controls(
                active_blob, frozen, local, remedied_entry, changes
            ),
            "live_readers": reconcile_readers(get, member, repo, legacy_base, current, main_sha,
                                               coordinator_tree, pace_revision),
        }

    return {
        "status": "CANDIDATE_POLICY_COMPATIBILITY_REVIEW_REQUIRED",
        "candidate_normative_content": "VERIFIED",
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
        "active_authority": "SCI v1.3",
        "activation": "PENDING_FORMAL_DECISION_AND_POST_INTEGRATION_EVIDENCE",
        "authority": "STEM_DIAGNOSTIC_ONLY",
        "candidate_check_controls": candidate_check_controls(),
        "workflow_checkout": os.environ.get("GITHUB_SHA"),
        "run": os.environ.get("GITHUB_RUN_ID"),
        "attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "coordinator_main_sha": main_sha, "pinned_revision": PIN,
        "pins": {path: {key: value for key, value in evidence.items() if key != "content"} for path, evidence in pins.items()},
        "consumers": consumers,
        "reader_scope": {
            "existing_implementation_audit": "Executed against each verified v1.3 reference and the live candidate snapshots",
            "remaining": ["reconcile the evidenced reader gaps", "demonstrate SAC in actual selection and continuity", "obtain formal SCI authority", "verify each canonical consumer after integration"],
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
