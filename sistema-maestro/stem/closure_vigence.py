"""VIGENCIA-STEM-001, first executable migration of the existing STEM audit.

Read-only projection of implementation history and present evidence, not a new
ledger, product PASS, REUSE decision, dispatch permission or legacy state change.
The same transition function is used for every cell. Scope-specific native
verifiers remain the source of accepted evidence. Incomplete graphs fail closed.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from dataclasses import dataclass

SCHEMA = "STEM_VIGENCIA_1"
AUTHORITY = "TRANSVERSAL_VIGENCE_OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
IMPLEMENTED = "IMPLEMENTADO"
CURRENT = "IMPLEMENTADO — VIGENTE"
PENDING = "REVALIDACIÓN PENDIENTE"
REGRESSION = "REABIERTO POR REGRESIÓN"
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
AP = "c2melendez/Academia_Play"
PLAY = "c2melendez/desafio-gramatical"
SIM = "c2melendez/academia-paa-phuma"
WORKFLOW = 425123083
# Exact reviewed historical native audit, recovered and checked on 2026-12-14:
# ZIP digest, CRC and full per-cell canonical digests. The pin preserves the
# historical decision even after retention expiry; it cannot prove live validity.
SEED_SOURCE = {
    "run_id": 49342449249, "job_id": 151841171626,
    "checkout": "e109d1a7860e970cfe31c84a963c9c989af2b935",
    "artifact_id": 16784303847,
    "digest": "sha256:5f3509344b73dea4249c06fce36637aac6bc12e85737141f1405668d207ed737",
}
SEEDS = {
    (PLAY, "STEM-01"): ("Directiva y PHUMA Pair",
        "3ab4429edb24d2245ec53becc9eea8e3fefb8498",
        "972bc84315f3b5d6b1555df9e214b83fe6ce894a17471a7171e465b64467d2cc"),
    (PLAY, "STEM-04"): ("Consolidación Vitest M0",
        "3ab4429edb24d2245ec53becc9eea8e3fefb8498",
        "eb368e06c1300be5fed60614ba77f0173d0fbf525dd4ff7be54456e773c59f5e"),
    (SIM, "STEM-01"): ("Contrato PHUMA Pair",
        "8f5661576f08f8ff12d0080d1c503d4e1fa7be5d",
        "0f67942c3c22c5c3218c7ce400389aebef6a77b15ae25a70a8fe292bdd9021fa"),
}
AUDIT_STEPS = ("Run positive and negative contract tests",
               "Reconcile transversal STEM implementation without granting PASS",
               "Preserve transversal audit")
# No cross-version inheritance of an unreviewed audit implementation.
PRODUCER_FILES = (
    "sistema-maestro/stem/closure_vigence.py",
    "sistema-maestro/stem/implementation_audit.py",
    "sistema-maestro/stem/runner_evidence.py",
    "sistema-maestro/stem/adm_evidence.py",
    "sistema-maestro/stem/pilot.py",
    "sistema-maestro/stem/policy_sentinel.py",
    ".github/workflows/academia-play-contracts.yml",
)
REQUIREMENTS = ("authority", "integration", "native_execution", "positive_negative",
                "coverage_equivalence", "authentic_receipt", "publication",
                "transitive_impact", "review", "continuity")
OPTIONAL = frozenset(("coverage_equivalence", "publication"))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def valid_sha(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def key(cell):
    return cell["repository"], cell["stem"]


def exact_native_receipt(receipt, checkout):
    return (isinstance(receipt, dict) and receipt.get("checkout") == checkout
            and valid_sha(checkout)
            and all(type(receipt.get(k)) is int and receipt[k] > 0
                    for k in ("run_id", "job_id", "artifact_id"))
            and isinstance(receipt.get("digest"), str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", receipt["digest"]) is not None)


def complete_contract(checks):
    """Uniform machine gate for new scope adjudicators, independent of prose.
    A verified check has a reviewed evidence identity; N/A requires a reason and
    is limited to genuinely conditional obligations. Call only on verifier output.
    A self-declared checklist is never a native proof.
    """
    if not isinstance(checks, dict) or set(checks) != set(REQUIREMENTS):
        return False
    for name, item in checks.items():
        if not isinstance(item, dict):
            return False
        if item.get("status") == "VERIFIED":
            if not isinstance(item.get("evidence_sha256"), str) or not DIGEST.fullmatch(item["evidence_sha256"]):
                return False
        elif not (name in OPTIONAL and item.get("status") == "NOT_APPLICABLE"
                  and isinstance(item.get("reason"), str) and item["reason"].strip()
                  and isinstance(item.get("evidence_sha256"), str)
                  and DIGEST.fullmatch(item["evidence_sha256"])):
            return False
    return True


@dataclass(frozen=True)
class VerifiedGraph:
    """Constructed by a reviewed verifier, never by reading an LLM's checklist.

    Nodes include producer, consumer, contract, tools/environment and oracles as
    applicable. Each maps to (content digest, dependency node names). Complete
    means the adapter has established the full input boundary, not just files
    that happened to be listed by SCOPE. Unknown boundaries are incomplete.
    """
    roots: tuple
    nodes: dict
    complete: bool


def graph_inputs(graph):
    require(isinstance(graph, VerifiedGraph) and graph.complete is True, "incomplete dependency boundary")
    require(isinstance(graph.roots, tuple) and graph.roots and len(set(graph.roots)) == len(graph.roots), "invalid graph roots")
    require(isinstance(graph.nodes, dict), "invalid dependency nodes")
    reached = {}
    visiting = set()

    def visit(name):
        require(isinstance(name, str) and name, "invalid node name")
        require(name not in visiting, "cyclic dependency graph")
        if name in reached:
            return
        require(name in graph.nodes, "missing transitive dependency: " + name)
        node = graph.nodes[name]
        require(isinstance(node, tuple) and len(node) == 2, "invalid dependency record")
        fingerprint, children = node
        require(isinstance(fingerprint, str) and (SHA.fullmatch(fingerprint) or DIGEST.fullmatch(fingerprint)),
                "invalid dependency fingerprint")
        require(isinstance(children, tuple) and len(children) == len(set(children)), "invalid dependency edges")
        visiting.add(name)
        for child in children:
            visit(child)
        visiting.remove(name)
        reached[name] = (fingerprint, tuple(sorted(children)))

    for root in graph.roots:
        visit(root)
    return reached


def impact(before, after):
    """Compare the complete reachable input boundary, not the checkout SHA."""
    try:
        old, new = graph_inputs(before), graph_inputs(after)
        require(set(before.roots) == set(after.roots), "obligation roots changed")
        changed = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
        return {"status": "CHANGED" if changed else "EQUIVALENT", "changed": changed}
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
        return {"status": "UNKNOWN", "changed": [], "reason": str(exc)}


@dataclass(frozen=True)
class VerifiedRegression:
    """Only a native verifier may construct this after authenticating a negative
    witness of the same accepted obligation. A red CI, missing file, stale pin,
    unavailable provider or UNKNOWN is NOT this object.
    """
    repository: str
    stem: str
    scope: str
    head: str
    previous_evidence_sha256: str
    obligation: str
    receipt_sha256: str


def regression_matches(regression, cell, accepted):
    return (isinstance(regression, VerifiedRegression) and accepted is not None
            and (regression.repository, regression.stem) == key(cell)
            and regression.scope == cell["scope"] == accepted["scope"]
            and regression.head == cell["head"] and valid_sha(regression.head)
            and regression.previous_evidence_sha256 == accepted["evidence_sha256"]
            and isinstance(regression.obligation, str) and bool(regression.obligation.strip())
            and isinstance(regression.receipt_sha256, str) and DIGEST.fullmatch(regression.receipt_sha256) is not None)


def seed_records():
    return {k: {"repository": k[0], "stem": k[1], "scope": scope, "head": head,
                "evidence_sha256": fingerprint, "coordinator_head": SEED_SOURCE["checkout"],
                "origin": "REVIEWED_HISTORICAL_AUDIT", "source": deepcopy(SEED_SOURCE)}
            for k, (scope, head, fingerprint) in SEEDS.items()}


def valid_record(record, cell):
    return (isinstance(record, dict) and (record.get("repository"), record.get("stem")) == key(cell)
            and record.get("scope") == cell.get("scope") and valid_sha(record.get("head"))
            and valid_sha(record.get("coordinator_head"))
            and isinstance(record.get("evidence_sha256"), str)
            and DIGEST.fullmatch(record["evidence_sha256"]) is not None
            and record.get("origin") in ("REVIEWED_HISTORICAL_AUDIT", "NATIVE_SCOPE_REVIEW"))


def native_record(cell, coordinator_head, heads):
    """Adapter for the existing, already-reviewed STEM-01/02/04 adjudicators.
    No new legacy closure is granted here. Validate exact scope and receipt
    identity again; other axes wait for a reviewed native adapter.
    """
    if (cell.get("state") != IMPLEMENTED or cell.get("closure_authorized") is not True
            or cell.get("missing_paths") != [] or not valid_sha(cell.get("head"))
            or not valid_sha(coordinator_head)):
        return None
    evidence = cell.get("evidence") or {}
    stem = cell["stem"]
    accepted = False
    if stem == "STEM-01":
        accepted = (evidence.get("status") == "INTEROPERABILITY_VERIFIED"
                    and evidence.get("authority") == "STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS"
                    and evidence.get("canonical_revision") == coordinator_head
                    and evidence.get("license", {}).get("redistribution_authorized") is False
                    and not evidence.get("changed_dependencies")
                    and not evidence.get("unverified_dependencies"))
        if cell["repository"] == AP:
            accepted = accepted and valid_sha(heads.get("UNI"))
    elif stem == "STEM-02":
        review = evidence.get("implementation_review", {})
        accepted = (review.get("status") == "IMPLEMENTATION_SCOPE_VERIFIED"
                    and review.get("authority") == "REVIEWED_STEM_02_IMPLEMENTATION_ONLY"
                    and review.get("closure_authorized") is True
                    and review.get("certification_transfer") is False
                    and review.get("reuse_authorized") is False
                    and evidence.get("native_execution", {}).get("checkout",
                        evidence.get("native_execution", {}).get("head")) == cell["head"])
    elif stem == "STEM-04" and cell["repository"] in (PLAY, SIM):
        expected = 31 if cell["repository"] == PLAY else 7
        accepted = (evidence.get("status") == "PRIMARY_EXECUTION_VERIFIED"
                    and evidence.get("authority") == "STEM_04_SCOPE_ONLY_NO_PRODUCT_PASS"
                    and evidence.get("head") == cell["head"]
                    and evidence.get("obligations") == expected
                    and evidence.get("reuse_authorized") is False
                    and exact_native_receipt(evidence.get("after"), cell["head"]))
    if not accepted:
        return None
    # Digest the actual observed cell, without a recursive lifecycle field.
    return {"repository": cell["repository"], "stem": stem, "scope": cell["scope"],
            "head": cell["head"], "coordinator_head": coordinator_head,
            "evidence_sha256": digest({k: v for k, v in cell.items() if k != "vigence"}),
            "origin": "NATIVE_SCOPE_REVIEW"}


def common_scope_review(cell, native, heads, trees, member, lifecycle):
    """Evaluate the same mandatory contract for every actual audit cell.

    Native adapters above establish narrowly reviewed legacy proof; they do
    not yet certify the complete v2.2 contract. Only credit checks that their
    verified results establish. The common gate is fail-closed and cannot
    authorize the legacy state, product PASS, REUSE, or dispatch.
    """
    checks = {name: {"status": "REVIEW_REQUIRED"} for name in REQUIREMENTS}

    def verified(name, proof):
        checks[name] = {"status": "VERIFIED", "evidence_sha256": digest(proof)}

    def not_applicable(name, reason, proof):
        checks[name] = {"status": "NOT_APPLICABLE", "reason": reason,
                        "evidence_sha256": digest(proof)}

    if native is not None and valid_record(native, cell) and native["head"] == cell["head"]:
        evidence = cell["evidence"]
        verified("authority", {"scope": cell["scope"], "authority": evidence["authority"]
                              if "authority" in evidence else evidence.get("implementation_review", {}).get("authority"),
                              "record": native})
        verified("review", native)
        observed = cell.get("observed_blobs") or {}
        if (observed and heads.get(member) == cell["head"] and isinstance(trees.get(member), dict)
                and all((trees.get("UNI", {}).get(path[4:]) if path.startswith("UNI:")
                         else trees[member].get(path)) == blob
                        for path, blob in observed.items())
                and not cell.get("missing_paths")):
            verified("integration", {"repository": cell["repository"], "head": cell["head"],
                                     "blobs": observed})
        if cell["stem"] == "STEM-04":
            # Existing runner verifiers already authenticate the exact native
            # checkout/run/job/archive, stage outcomes and fail-closed witnesses.
            verified("native_execution", evidence)
            verified("authentic_receipt", evidence["after"])
            if cell["repository"] == SIM:
                # Explicit current native TAP proof from the runner adapter;
                # generic CI success does not prove required negatives ran.
                controls = evidence.get("after_primary", {}).get("native_controls")
                if isinstance(controls, dict) and controls.get("status") == "NATIVE_CONTROLS_VERIFIED":
                    verified("positive_negative", {"scope": evidence["scope"], "receipt": evidence["after"],
                                                    "controls": controls})
            else:
                verified("positive_negative", {"scope": evidence["scope"], "receipt": evidence["after"],
                                                "verifier": evidence["authority"]})
            verified("coverage_equivalence", {"before": evidence.get("before"),
                                               "after": evidence["after"],
                                               "obligations": evidence["obligations"],
                                               "scope": evidence["scope"]})
            not_applicable("publication", "This reviewed M0 internal runner optimization is not product publication.",
                           {"scope": evidence["scope"], "authority": evidence["authority"]})
        elif cell["stem"] == "STEM-02":
            review = evidence["implementation_review"]
            native_execution = evidence["native_execution"]
            verified("native_execution", native_execution)
            verified("authentic_receipt", review["reviewed_provenance"])
            # Preserve the native review, not an extrapolation to all domains.
            verified("positive_negative", {"review": review, "native": native_execution})
            # Publication and coverage are not inferred from a historical
            # captured deployment or a fixed pilot; they remain REVIEW.
    # No complete dependency or durable continuity adapter is connected yet.
    # In particular, do not credit a partial hash comparison or the presence
    # of an artifact as proof of these obligations.
    missing = [name for name in REQUIREMENTS if checks[name]["status"] == "REVIEW_REQUIRED"]
    satisfied = complete_contract(checks)
    return {"status": "VERIFIED" if satisfied else "REVIEW_REQUIRED",
            "checks": checks, "missing_requirements": missing,
            "uniform_contract_verified": satisfied,
            "legacy_state_changed": False, "product_pass": False,
            "reuse_authorized": False, "dispatch_authorized": False,
            "limits": "Reviewed native scope only; complete transitive impact and durable continuity require verified adapters."}


def classify(cell, initial=None, accepted=None, native=None, *, before_graph=None,
             after_graph=None, historical_evidence_live=False, regression=None,
             previous_regression=None, last_regression=None):
    """One transition for all five repositories. No mutation of legacy fields."""
    initial = initial if valid_record(initial, cell) else None
    accepted = accepted if initial and valid_record(accepted, cell) else initial
    native = native if valid_record(native, cell) and native["head"] == cell.get("head") else None
    delta = impact(before_graph, after_graph)
    observed = cell.get("head")
    previous_failure = previous_regression if isinstance(previous_regression, dict) else None
    historical_failure = last_regression if isinstance(last_regression, dict) else previous_failure
    failure = None
    if regression_matches(regression, cell, accepted):
        failure = {"head": regression.head, "obligation": regression.obligation,
                   "receipt_sha256": regression.receipt_sha256,
                   "previous_evidence_sha256": regression.previous_evidence_sha256}
    elif previous_failure and not native:
        failure = previous_failure
    if failure:
        status, reason = REGRESSION, "MATERIAL_NATIVE_REGRESSION_REVIEWED"
    elif native:
        successor = initial is not None and (native["head"] != initial["head"]
                    or native["coordinator_head"] != initial["coordinator_head"]
                    or previous_failure is not None)
        status, reason = (CURRENT if successor else IMPLEMENTED), "EXACT_NATIVE_SCOPE_REVALIDATED"
        initial = initial or native
        accepted = native
    elif initial and historical_evidence_live is True and delta["status"] == "EQUIVALENT" and valid_sha(observed):
        status, reason = CURRENT, "COMPLETE_TRANSITIVE_BOUNDARY_EQUIVALENT"
    elif initial:
        status, reason = PENDING, "CURRENT_SCOPE_EVIDENCE_OR_COMPLETE_IMPACT_REQUIRED"
    else:
        status, reason = cell["state"], "NO_VERIFIED_HISTORICAL_CLOSURE"
        # A legacy implementation without a supported native proof is not a
        # new lifecycle adjudication and must not be counted as current here.
        if status == IMPLEMENTED:
            status, reason = PENDING, "LEGACY_CLOSURE_REQUIRES_NATIVE_ADAPTER"
    active = status in (IMPLEMENTED, CURRENT) and (native is not None or
              (historical_evidence_live is True and delta["status"] == "EQUIVALENT"))
    return {"schema": SCHEMA, "status": status, "reason": reason, "legacy_state": cell["state"],
            "historical_implementation": initial is not None, "observed_head": observed,
            "initial": deepcopy(initial), "last_accepted": deepcopy(accepted),
            "native_current": deepcopy(native), "regression": deepcopy(failure),
            "last_regression": deepcopy(failure or historical_failure),
            "impact": delta, "current_scope_verified": bool(active),
            "legacy_closure_authorized": cell.get("closure_authorized") is True,
            "reuse_authorized": False, "product_pass": False, "dispatch_authorized": False,
            "action": ("REPAIR_AND_REVALIDATE_SCOPE" if status == REGRESSION else
                       "RECOVER_OR_REVIEW_AFFECTED_SCOPE" if status == PENDING else
                       "PRESERVE_SCOPE_NO_DUPLICATE" if active else "CONTINUE_LEGACY_SELECTION")}


def recover_seed(get, fetch):
    from runner_evidence import checked_archive
    payload, _, provenance = checked_archive(get, fetch, AP, SEED_SOURCE["run_id"],
        SEED_SOURCE["checkout"], WORKFLOW, "contracts", AUDIT_STEPS,
        "stem-implementation-audit", ["stem-implementation-audit.json"])
    require(provenance == SEED_SOURCE, "historical seed provenance mismatch")
    report = payload["stem-implementation-audit.json"]
    require(report.get("heads", {}).get("AP") == SEED_SOURCE["checkout"], "wrong seed coordinator")
    require(len(report["cells"]) == len({key(c) for c in report["cells"]}) == 40, "wrong seed matrix")
    records = seed_records()
    for cell in report["cells"]:
        if key(cell) in records:
            record = records[key(cell)]
            require(cell["state"] == IMPLEMENTED and cell["closure_authorized"] is True
                    and cell["head"] == record["head"] and cell["scope"] == record["scope"]
                    and digest(cell) == record["evidence_sha256"], "historical seed cell mismatch")
    require({key(c) for c in report["cells"] if c["closure_authorized"] is True} == set(records),
            "historical seed closures mismatch")
    return report


def current_producer_files():
    root = Path(__file__).resolve().parents[2]
    result = {}
    for name in PRODUCER_FILES:
        raw = (root / name).read_bytes()
        result[name] = hashlib.sha1(("blob %d" % len(raw)).encode() + bytes(1) + raw).hexdigest()
    return result


def recover_previous(get, fetch, coordinator_head):
    """Read at most the newest two successful main observations; no workflow
    dispatch. Authenticate artifact and exact producer profile; never trust a PR,
    a changed producer or a non-ancestor. Seeds in Git are the retention fallback.
    """
    from runner_evidence import checked_archive, verify_producer_tree
    page = get(AP, f"actions/workflows/{WORKFLOW}/runs?branch=main&event=push&status=success&per_page=10")
    rows = page["workflow_runs"]
    profile = current_producer_files()
    for run in sorted(rows, key=lambda r: (r["created_at"], r["id"]), reverse=True)[:2]:
        try:
            checkout = run["head_sha"]
            require(valid_sha(checkout), "bad prior checkout")
            if checkout != coordinator_head:
                comparison = get(AP, f"compare/{checkout}...{coordinator_head}")
                require(comparison["merge_base_commit"]["sha"] == checkout, "prior audit not ancestor")
            verify_producer_tree(get, AP, checkout, profile)
            payload, _, source = checked_archive(get, fetch, AP, run["id"], checkout, WORKFLOW,
                "contracts", AUDIT_STEPS, "stem-implementation-audit", ["stem-implementation-audit.json"])
            report = payload["stem-implementation-audit.json"]
            require(report.get("heads", {}).get("AP") == checkout, "wrong previous coordinator")
            require(report.get("vigence", {}).get("schema") == SCHEMA
                    and report["vigence"]["authority"] == AUTHORITY, "unknown previous lifecycle")
            require(len(report["cells"]) == len({key(c) for c in report["cells"]}) == 40,
                    "wrong previous matrix")
            return report, source
        except Exception:
            continue
    return None, None


def diagnostic_dependencies(cell, history_cell, trees, member):
    """Partial fingerprint diagnostics from actual reviewed records. Never
    converts absence of a changed known file into complete graph equivalence."""
    if not history_cell:
        return {"status": "UNKNOWN", "changed": [], "unknown": []}
    evidence = history_cell.get("evidence") or {}
    local = dict(history_cell.get("observed_blobs") or {})
    for name in ("reviewed_authority_blobs", "local_authority_blobs"):
        local.update(evidence.get(name) or {})
    canonical = evidence.get("reviewed_dependency_blobs") or {}
    changed, unknown = [], []
    for label, expected, tree in ((member, local, trees.get(member)),
                                  ("AP", canonical, trees.get("AP"))):
        for path, blob in expected.items():
            name = label + ":" + path
            if not isinstance(tree, dict) or path not in tree:
                unknown.append(name)
            elif tree[path] != blob:
                changed.append(name)
    return {"status": "PARTIAL_DEPENDENCY_OBSERVATION", "changed": sorted(set(changed)),
            "unknown": sorted(set(unknown)), "complete": False}


def annotate(report, trees, repos, get=None, fetch=None):
    """Extend the existing 40-cell artifact. No new authoritative ledger."""
    expected = {(repo, f"STEM-{i:02d}") for repo in repos.values() for i in range(1, 9)}
    require(len(report["cells"]) == len(expected) == 40
            and {key(c) for c in report["cells"]} == expected, "incomplete vigence matrix")
    seeds = seed_records()
    historical, previous, previous_source = None, None, None
    seed_status = "PINNED_REVIEWED_HISTORY_ONLY"
    previous_status = "NO_COMPATIBLE_PREVIOUS_ARTIFACT"
    if get is not None and fetch is not None and valid_sha(report["heads"].get("AP")):
        try:
            historical = recover_seed(get, fetch)
            seed_status = "AUTHENTICATED_HISTORICAL_ARCHIVE"
        except Exception:
            seed_status = "PINNED_HISTORY_ARCHIVE_UNAVAILABLE_OR_UNVERIFIED"
        try:
            previous, previous_source = recover_previous(get, fetch, report["heads"]["AP"])
            if previous is not None:
                previous_status = "AUTHENTICATED_PREVIOUS_MAIN_ARTIFACT"
        except Exception:
            previous_status = "PREVIOUS_ARTIFACT_UNAVAILABLE_OR_UNVERIFIED"
    prior_rows = {key(c): c for c in (previous or {}).get("cells", [])}
    historical_rows = {key(c): c for c in (historical or {}).get("cells", [])}
    members = {repo: member for member, repo in repos.items()}
    for cell in report["cells"]:
        k = key(cell)
        initial = seeds.get(k)
        accepted = initial
        prior = prior_rows.get(k, {}).get("vigence", {})
        if prior.get("schema") == SCHEMA:
            p_initial, p_accepted = prior.get("initial"), prior.get("last_accepted")
            if valid_record(p_initial, cell) and (initial is None or p_initial == initial):
                initial = p_initial
                if valid_record(p_accepted, cell):
                    accepted = p_accepted
                else:
                    accepted = initial
        native = native_record(cell, report["heads"].get("AP"), report["heads"])
        result = classify(cell, initial, accepted, native,
                          previous_regression=prior.get("regression"),
                          last_regression=prior.get("last_regression"))
        result["known_dependency_diagnostic"] = diagnostic_dependencies(
            cell, historical_rows.get(k), trees, members[cell["repository"]])
        # No native adapter has certified a complete dependency graph or a
        # material regression receipt yet. Do not promote through either route.
        result["complete_graph_adapter"] = False
        result["regression_adapter"] = False
        result["common_contract"] = common_scope_review(
            cell, native, report["heads"], trees, members[cell["repository"]], result)
        cell["vigence"] = result
    counts = Counter(c["vigence"]["status"] for c in report["cells"])
    report["vigence"] = {"schema": SCHEMA, "authority": AUTHORITY, "counts": dict(sorted(counts.items())),
        "historical_implementations": sum(c["vigence"]["historical_implementation"] for c in report["cells"]),
        "current_scope_verified": sum(c["vigence"]["current_scope_verified"] for c in report["cells"]),
        "uniform_contract_verified": sum(c["vigence"]["common_contract"]["uniform_contract_verified"]
                                         for c in report["cells"]),
        "seed_status": seed_status, "seed_source": deepcopy(SEED_SOURCE),
        "previous_status": previous_status, "previous_source": previous_source,
        "legacy_counts_unchanged": True, "product_pass": False, "reuse_authorized": False,
        "dispatch_authorized": False,
        "limits": "First migration: native legacy closure adapters STEM-01/02/04; complete graph and native material regression adapters pending. History from reviewed seed and same-producer main artifacts; retention/version changes require reviewed archival migration."}
    report["priority_selection"]["vigence_review"] = [
        {"repository": c["repository"], "stem": c["stem"], "scope": c["scope"],
         "status": c["vigence"]["status"], "action": c["vigence"]["action"],
         "dispatch_authorized": False}
        for c in report["cells"] if c["vigence"]["status"] in (PENDING, REGRESSION)]
    return report
