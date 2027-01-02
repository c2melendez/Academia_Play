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
    "sistema-maestro/stem/pace.py",
    "sistema-maestro/stem/s19_recovery.py",
    "sistema-maestro/scripts/stem_continuity.py",
    "sistema-maestro/scripts/branch_continuity.py",
    "sistema-maestro/requirements-dev.txt",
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


# STEM-01/06/07 UNI successor review 2027-01-01 (exact curriculum/mm110 checkout 3cfbe3f).
UNI_SUCCESSOR_BASELINE="3cfbe3ff85795bfda1677f3506905eeaa901b604"


def record_successor(evidence,head,baseline):
    """Exact reviewed checkout, or a verified record-only successor of it."""
    if evidence.get("reviewed_checkout")!=baseline:
        return False
    if head==baseline:
        return evidence.get("record_equivalence") in (None,{})
    eq=evidence.get("record_equivalence")
    return (isinstance(eq,dict) and eq.get("verified") is True and eq.get("baseline")==baseline
            and eq.get("head")==head
            and eq.get("authority")=="STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE")



def valid_stem07_capability_evidence(cell,evidence,coordinator_head,heads):
    try:
        pins=evidence.get("reviewed_blobs") or {}
        reuse=evidence.get("reuse_inventory") or {}
        graph=evidence.get("capability_graph") or {}
        captests=evidence.get("capability_test_provenance") or {}
        coverage=evidence.get("coverage_equivalence") or {}
        continuity=evidence.get("continuity_reconciliation") or {}
        provenance=evidence.get("reviewed_provenance") or {}
        contracts=provenance.get("contracts") or {}
        browser=provenance.get("browser") or {}
        live=provenance.get("receipt_import_verification") or {}
        tests=evidence.get("reviewed_tests") or []
        required={"sistema-maestro/stem/mm110-reuse-inventory.json",
                  "sistema-maestro/stem/mm110_inventory.py","continuity.json"}
        witnesses=("test_schema_v1_remains_readable_as_legacy",
            "test_v2_capability_graph_is_complete_and_pinned",
            "test_capability_dependency_cycle_is_rejected",
            "test_engine_remains_unregistered",
            "test_feedback_is_not_exam_help",
            "test_external_precision_lab_reference_is_not_redistributable",
            "test_capability_status_cannot_grant_pass",
            "test_capability_source_cannot_be_missing",
            "test_capability_source_must_match_consumer_head")
        if not (evidence.get("current_receipt_verified") is True
            and evidence.get("reviewed_checkout")==cell.get("head")
            and evidence.get("checkout")==cell.get("head")
            and live.get("verified") is True and live.get("checkout")==cell.get("head")
            and cell.get("branch")=="curriculum/mm110"
            and heads.get("AP")==coordinator_head and heads.get("UNI")==cell.get("head")
            and cell.get("scope")=="Recursos MM110"
            and evidence.get("status")=="IMPLEMENTATION_SCOPE_VERIFIED"
            and evidence.get("authority")=="REVIEWED_STEM_07_IMPLEMENTATION_ONLY"
            and evidence.get("scope")=="UNI_STATIC_REUSE_INVENTORY_LICENSE_INTERFACES_PRECISION_LAB_PROVENANCE"
            and evidence.get("closure_authorized") is True
            and evidence.get("reuse_authorized") is False
            and evidence.get("certification_transfer") is False
            and evidence.get("redistribution_authorized") is False
            and evidence.get("publication_authorized") is False
            and continuity.get("status") in ("ALIGNED","RECONCILED")
            and continuity.get("head")==cell.get("head")):
            return False
        if not (reuse.get("schema_version")==2 and reuse.get("consumer_head_sha")==cell["head"]
            and reuse.get("inventory_blob")==pins.get("sistema-maestro/stem/mm110-reuse-inventory.json")
            and reuse.get("validator_blob")==pins.get("sistema-maestro/stem/mm110_inventory.py")
            and reuse.get("capability_count")==8 and reuse.get("pass") is False
            and reuse.get("product_acceptance") is False and reuse.get("reuse_authorized") is False
            and reuse.get("redistribution_authorized") is False and reuse.get("certification_transfer") is False):
            return False
        if not (graph.get("complete") is True and graph.get("status")=="CANDIDATE_GRAPH_COMPLETE"
            and type(graph.get("node_count")) is int and graph["node_count"]>=40
            and type(graph.get("edge_count")) is int and graph["edge_count"]>=80
            and len(graph.get("nodes") or [])==graph["node_count"]
            and len(graph.get("edges") or [])==graph["edge_count"]
            and isinstance(graph.get("sha256"),str) and DIGEST.fullmatch(graph["sha256"]) is not None):
            return False
        if not (isinstance(pins,dict) and required<=set(pins) and len(pins)>=30
            and all(valid_sha(v) for v in pins.values())
            and cell.get("observed_blobs")=={"UNI:"+k:v for k,v in pins.items()}):
            return False
        precision=(reuse.get("precision_lab_provenance") or {}).get("repositories") or {}
        license_statuses=reuse.get("license_statuses") or {}
        external_nodes=[n for n in graph.get("nodes",[]) if n.get("kind")=="source"
                        and n.get("repository") in ("c2melendez/precision-lab-lite","c2melendez/precision-lab-plus")]
        if len(external_nodes)<4:
            return False
        for node in graph.get("nodes",[]):
            if node.get("kind")=="source" and node.get("repository")=="c2melendez/Academia_Play":
                if not (node.get("commit")==cell.get("head") and pins.get(node.get("path"))==node.get("blob")):
                    return False
        for node in external_nodes:
            row=precision.get(node.get("repository")) or {}
            if not (node.get("usage")=="ADAPT_REFERENCE_ONLY"
                and node.get("commit") in row.get("allowed_commits",[])
                and row.get("license_status")=="UNDECLARED_RESTRICTED"
                and license_statuses.get(node.get("repository"))=="UNDECLARED_RESTRICTED"):
                return False
        if not (captests.get("status")=="CURRENT_CONSUMER_E1_MATCHED"
            and captests.get("current_consumer_e1_matched") is True
            and captests.get("checkout")==cell.get("head")
            and captests.get("inventory_test_count",0)>=33
            and len(tests)>=33 and len(set(tests))==len(tests)
            and all(isinstance(t,str) and "test_stem_mm110_inventory." in t for t in tests)
            and all(any(w in t for t in tests) for w in witnesses)):
            return False
        for row,minimum in ((contracts,1516),(browser,324)):
            if not all(type(row.get(k)) is int and row[k]>0 for k in ("run_id","attempt","job_id","artifact_id","tests_run")):
                return False
            digest=row.get("digest")
            if row.get("tests_run",0)<minimum or not isinstance(digest,str) or not digest.startswith("sha256:") or DIGEST.fullmatch(digest[7:]) is None:
                return False
        if not (coverage.get("preserved") is True
            and coverage.get("baseline",{}).get("contracts_tests_run")==1516
            and coverage.get("baseline",{}).get("browser_tests_run")==324
            and coverage.get("current",{}).get("contracts_tests_run",0)>=1516
            and coverage.get("current",{}).get("browser_tests_run",0)>=324):
            return False
        return True
    except (ValueError,TypeError,KeyError,AttributeError):
        return False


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
    if stem == "STEM-01" and cell["repository"] == AP and evidence.get("status") == "IMPLEMENTATION_SCOPE_VERIFIED":
        # The UNI adjudicator has a different native receipt from the general
        # interoperability contract. Credit only its reviewed authority scope.
        provenance=evidence.get("reviewed_provenance")
        coordinator=evidence.get("coordinator")
        pins=evidence.get("reviewed_blobs")
        observed=cell.get("observed_blobs")
        provenance=provenance if isinstance(provenance,dict) else {}
        coordinator=coordinator if isinstance(coordinator,dict) else {}
        pins=pins if isinstance(pins,dict) else {}
        proof=evidence.get("record_equivalence")
        reviewed=evidence.get("reviewed_checkout")
        required={"sistema-maestro/CONSTITUCION.md","sistema-maestro/RUNBOOK.md",
                  "sistema-maestro/GATES.md","sistema-maestro/stem/policy_sentinel.py",
                  "sistema-maestro/tests/test_stem_policy_sentinel.py"}
        files=coordinator.get("files") or {}
        expected_files={"sistema-maestro/stem/implementation_audit.py",
                        "sistema-maestro/tests/test_stem_implementation_audit.py"}
        receipt_digest=provenance.get("digest")
        tests=evidence.get("reviewed_tests")
        accepted=(cell.get("branch")=="curriculum/mm110" and heads.get("AP")==coordinator_head
                  and heads.get("UNI")==cell["head"]
                  and evidence.get("authority")=="REVIEWED_STEM_BASE_IMPLEMENTATION_ONLY"
                  and evidence.get("stem")==stem
                  and cell.get("scope")=="Registro maestro"
                  and evidence.get("scope")=="UNI_AUTORIDAD_PRECEDENCIA_LOCAL_SIN_ADM_NI_SCI"
                  and evidence.get("closure_authorized") is True
                  and evidence.get("reuse_authorized") is False
                  and evidence.get("certification_transfer") is False
                  and evidence.get("publication_authorized") is False
                  and evidence.get("checkout")==cell["head"] and valid_sha(reviewed)
                  and isinstance(pins,dict) and required<=set(pins)
                  and all(valid_sha(v) for v in pins.values())
                  and observed=={"UNI:"+k:v for k,v in pins.items()}
                  and coordinator.get("integrated") is True and coordinator.get("head")==coordinator_head
                  and isinstance(files,dict) and set(files)==expected_files
                  and all(isinstance(v,dict) and valid_sha(v.get("checkout_blob"))
                          and v.get("checkout_blob")==v.get("coordinator_blob") for v in files.values())
                  and isinstance(provenance,dict)
                  and all(type(provenance.get(k)) is int and provenance[k]>0
                          for k in ("run_id","attempt","job_id","artifact_id","tests_run"))
                  and isinstance(receipt_digest,str) and receipt_digest.startswith("sha256:")
                  and DIGEST.fullmatch(receipt_digest[7:]) is not None
                  and isinstance(tests,list) and len(tests)==5
                  and all(isinstance(t,str) and t.startswith("test_stem_policy_sentinel.") for t in tests)
                  and len(set(tests))==5
                  and (reviewed==cell["head"] or
                       isinstance(proof,dict) and proof.get("verified") is True
                       and proof.get("baseline")==reviewed and proof.get("head")==cell["head"]
                       and proof.get("authority")=="STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"))
    elif stem == "STEM-07" and cell["repository"] == AP:
        if evidence.get("current_receipt_verified") is True:
            accepted=valid_stem07_capability_evidence(cell,evidence,coordinator_head,heads)
        else:
            pins=evidence.get("reviewed_blobs") or {}
            tests=evidence.get("reviewed_tests") or []
            receipt=evidence.get("reviewed_provenance") or {}
            required={"sistema-maestro/stem/mm110-reuse-inventory.json",
                      "sistema-maestro/stem/mm110_inventory.py",
                      "sistema-maestro/tests/test_stem_mm110_inventory.py",
                      "sistema-maestro/pilot/stem_area_grid.js",
                      "sistema-maestro/pilot/mm110_m1.html"}
            accepted=(cell.get("branch")=="curriculum/mm110"
                      and heads.get("AP")==coordinator_head and heads.get("UNI")==cell["head"]
                      and cell.get("scope")=="Recursos MM110"
                      and evidence.get("status")=="IMPLEMENTATION_SCOPE_VERIFIED"
                      and evidence.get("authority")=="REVIEWED_STEM_07_IMPLEMENTATION_ONLY"
                      and evidence.get("scope")=="UNI_STATIC_REUSE_INVENTORY_LICENSE_INTERFACES_PRECISION_LAB_PROVENANCE"
                      and evidence.get("checkout")==cell["head"]
                      and record_successor(evidence,cell["head"],UNI_SUCCESSOR_BASELINE)
                      and evidence.get("closure_authorized") is True
                      and evidence.get("reuse_authorized") is False
                      and evidence.get("certification_transfer") is False
                      and evidence.get("redistribution_authorized") is False
                      and isinstance(pins,dict) and set(pins)==required
                      and all(valid_sha(v) for v in pins.values())
                      and hashlib.sha256(json.dumps(pins,sort_keys=True,separators=(",",":")).encode()).hexdigest()=="b26ddeea2497542eb4979ba51fe1de5e645c04ef5af9ac70f64603a1526cfd52"
                      and cell.get("observed_blobs")=={"UNI:"+k:v for k,v in pins.items()}
                      and isinstance(tests,list) and len(tests)==19 and len(set(tests))==19
                      and all(isinstance(t,str) and t.startswith("test_stem_mm110_inventory.") for t in tests)
                      and hashlib.sha256(json.dumps({t:"OK" for t in tests},sort_keys=True,separators=(",",":")).encode()).hexdigest()=="921474e5613840664ccbf4282467d10609af1bfe3800532cd410f1110c9683e6"
                      and receipt=={"run_id":53077001035,"attempt":1,"job_id":164357614201,
                          "artifact_id":18376618450,
                          "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                          "tests_run":1516,"module_tests":19})
    elif stem == "STEM-06" and cell["repository"] == AP:
        pins=evidence.get("reviewed_blobs") or {}
        tests=evidence.get("reviewed_tests") or []
        receipt=evidence.get("reviewed_provenance") or {}
        required={"sistema-maestro/scripts/branch_continuity.py",
                  "sistema-maestro/scripts/provider_evidence.py",
                  "sistema-maestro/tests/test_stem_branch_continuity.py",
                  "sistema-maestro/tests/test_continuity.py"}
        accepted=(cell.get("branch")=="curriculum/mm110"
                  and heads.get("AP")==coordinator_head and heads.get("UNI")==cell["head"]
                  and cell.get("scope")=="Reconciliación de ramas"
                  and evidence.get("status")=="IMPLEMENTATION_SCOPE_VERIFIED"
                  and evidence.get("authority")=="REVIEWED_STEM_BASE_IMPLEMENTATION_ONLY"
                  and evidence.get("stem")==stem
                  and evidence.get("scope")=="UNI_CONTINUIDAD_RAMA_CHECKPOINT_SIN_PROMOCION"
                  and evidence.get("checkout")==cell["head"]
                  and record_successor(evidence,cell["head"],UNI_SUCCESSOR_BASELINE)
                  and evidence.get("closure_authorized") is True
                  and evidence.get("reuse_authorized") is False
                  and evidence.get("certification_transfer") is False
                  and evidence.get("publication_authorized") is False
                  and isinstance(pins,dict) and set(pins)==required
                  and all(valid_sha(v) for v in pins.values())
                  and hashlib.sha256(json.dumps(pins,sort_keys=True,separators=(",",":")).encode()).hexdigest()=="4ff89adb7699cd399d217d50aa2d650d9c46485785d276a3013ff002f7cc031f"
                  and cell.get("observed_blobs")=={"UNI:"+k:v for k,v in pins.items()}
                  and isinstance(tests,list) and len(tests)==26 and len(set(tests))==26
                  and all(isinstance(t,str) and t.startswith(("test_stem_branch_continuity.","test_continuity.")) for t in tests)
                  and hashlib.sha256(json.dumps({t:"OK" for t in tests},sort_keys=True,
                      separators=(",",":")).encode()).hexdigest()=="00b5ca769851b48bdd41830a45e1a0928df2ce421734658768643f2f80b01e25"
                  and receipt=={"run_id":53077001035,"attempt":1,"job_id":164357614201,
                      "artifact_id":18376618450,
                      "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                      "tests_run":1516,"module_tests":26})
    elif stem == "STEM-01":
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
        evidence = cell["evidence"] or {}
        verified("authority", {"scope": cell["scope"], "authority": evidence["authority"]
                              if "authority" in evidence else evidence.get("implementation_review", {}).get("authority"),
                              "record": native})
        verified("review", native)
        observed = cell.get("observed_blobs") or {}
        # Academia_Play has two roles. The UNI matrix cell is carried by the
        # curriculum branch, while AP identifies the coordinator on main.
        consumer = ("UNI" if cell["repository"] == AP
                    and cell.get("branch") == "curriculum/mm110" else member)
        if (observed and heads.get(consumer) == cell["head"] and isinstance(trees.get(consumer), dict)
                and all((trees.get("UNI", {}).get(path[4:]) if path.startswith("UNI:")
                         else trees[consumer].get(path)) == blob
                        for path, blob in observed.items())
                and not cell.get("missing_paths")):
            verified("integration", {"repository": cell["repository"], "head": cell["head"],
                                     "blobs": observed})
        if "adm_review" in cell and cell["repository"] in (PLAY,SIM):
            proof=cell["adm_review"]
            verified("authority", {"local_review":proof["decision_sha256"],"matrix":proof["matrix_blob"]})
            verified("native_execution",proof["result"])
            verified("authentic_receipt",proof["receipt"])
            verified("positive_negative",proof["controls"])
            verified("continuity",[proof["residual"],proof["next_action"]])
            # Full native execution on the reviewed commit, never equivalence across revisions.
            verified("transitive_impact",{"checkout":cell["head"],"producer":proof["receipt"],
                                          "peer":proof.get("peer_receipt"),"review":proof["decision_sha256"]})
            not_applicable("coverage_equivalence","No native test or obligation was removed.",proof["controls"])
            not_applicable("publication","Evidence reconciliation only. Historical releases remain separate.",proof["receipt"])
        elif cell["stem"] == "STEM-01" and cell["repository"] == AP:
            # Narrow authority witnesses only. The full causal graph and
            # durable continuity remain independently unverified.
            verified("native_execution", {"checkout": evidence["reviewed_checkout"],
                                          "scope": evidence["scope"]})
            verified("authentic_receipt", evidence["reviewed_provenance"])
            verified("positive_negative", {"tests": evidence["reviewed_tests"],
                                           "receipt": evidence["reviewed_provenance"]})
            not_applicable("publication", "Authority precedence does not publish product.",
                           {"scope": evidence["scope"], "authority": evidence["authority"]})
        elif cell["stem"] == "STEM-07" and cell["repository"] == AP:
            verified("native_execution", {"checkout": evidence["checkout"], "scope": evidence["scope"]})
            verified("authentic_receipt", evidence["reviewed_provenance"])
            verified("positive_negative", {"tests": evidence["reviewed_tests"],
                                           "receipt": evidence["reviewed_provenance"],
                                           "test_provenance": evidence.get("capability_test_provenance")})
            if evidence.get("current_receipt_verified") is True:
                verified("coverage_equivalence", evidence["coverage_equivalence"])
                verified("continuity", evidence["continuity_reconciliation"])
                verified("transitive_impact", {"graph": evidence["capability_graph"],
                                               "reviewed_blobs": evidence["reviewed_blobs"],
                                               "external_references": evidence["external_reference_review"]})
            not_applicable("publication", "Static capability inventory review does not publish or redistribute assets.",
                           {"scope": evidence["scope"], "authority": evidence["authority"]})
        elif cell["stem"] == "STEM-06" and cell["repository"] == AP:
            verified("native_execution", {"checkout": evidence["checkout"], "scope": evidence["scope"]})
            verified("authentic_receipt", evidence["reviewed_provenance"])
            verified("positive_negative", {"tests": evidence["reviewed_tests"],
                                           "receipt": evidence["reviewed_provenance"]})
            not_applicable("publication", "Branch and checkpoint continuity review does not publish product.",
                           {"scope": evidence["scope"], "authority": evidence["authority"]})
        elif cell["stem"] == "STEM-04":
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



# Native ADM tracked-input adapter. A complete Git-tree observation of a
# bounded group is not a complete execution/acceptance boundary. The groups
# below route review; the lifecycle classifier must not consume them as a
# full equivalent graph until runtime, external inputs and receipts are bound.
GRAPH_SCHEMA = "ADM_STEM_TRACKED_GRAPH_1"
ROOT = "sistema-maestro/stem/"
COMMON_AUTHORITY = (
    ROOT+"PROMPT_MAESTRO_STEM.md", ROOT+"PHUMA_PAIR_MASTER.md", ROOT+"pace.py",
    ROOT+"DIRECTIVA.md", ROOT+"phuma-pair-sources.json",
)
CUT_AUTHORITY = (
    ROOT+"v2.2/PROMPT_MAESTRO.md", ROOT+"v2.2/PROMPT_ADM.md",
    ROOT+"CORTE_2026-12-14.md",
)
AUTHORITY_LOCAL = {
    "PLAY": (
        "PROMPT_EJECUTOR_REPOSITORIO.md", "docs/Sistema_modulos_Academia_PHUMA_Play_v7_6.md",
        "qa/certification/rdg/README.md", "docs/CORTE_STEM_2026-12-14.md",
    ),
    "SIM": (
        "PROMPT_EJECUTOR_REPOSITORIO.md", "docs/CORTE_STEM_2026-12-14.md",
        "qa/certification/contracts/ADM-SIM-EXAM-001_v1.0.json",
        "tests/stem-v21-authority-precedence.test.js", "scripts/qa-module.mjs",
    ),
}
CONTINUITY_LOCAL = {
    "PLAY": ("qa/certification/rdg/continuity-v80.json",),
    "SIM": ("qa/certification/verified-checks.json",),
}
# Readers that interpret the native receipt also affect its review. A change
# routes review of evidence; it does not automatically invalidate execution.
M0_EVIDENCE_READERS = (
    ROOT+"runner_evidence.py", ROOT+"adm_evidence.py", ROOT+"implementation_audit.py",
    ROOT+"pilot.py", ROOT+"closure_vigence.py", ROOT+"policy_sentinel.py",
    "sistema-maestro/scripts/stem_continuity.py",
    "sistema-maestro/scripts/branch_continuity.py",
    "sistema-maestro/requirements-dev.txt", ".github/workflows/academia-play-contracts.yml",
)
# Explicit, bounded import/read edges from native consumers reviewed at Play
# 5e1e539c41531b62c1aeb8af228962cc17371ea6 and PAA f914010272954755e327a6ee2b86eb7e88b679c3.
# This is a conservative tracked projection, not a general JS/TS import resolver.
# It includes direct imports of the bank consumed by the pilot. Changed parent
# bytes are themselves inputs; new/unreviewed dependencies remain in the
# residual inventory. Dynamic external selection checkouts are NOT covered.
M0_NATIVE_EDGES = {
    "PLAY": {
        "native_arithmetic_pilot": {
            "src/test/stem-rational-pilot.test.ts": (
                "qa/stem/arithmetic-pilot.json",
                "src/lib/math-m3.ts",
            ),
            "src/lib/math-m3.ts": (
                "src/lib/math-operations-r119-candidate.ts",
                "src/lib/math-operations-r114-activation.ts",
                "src/lib/math-operations-r99-activation.ts",
                "src/lib/math-operations-r61-candidate.ts",
                "src/lib/math-operations-r41-candidate.ts",
                "src/lib/math-operations-r36-candidate.ts",
                "src/lib/math-operations-r37-candidate.ts",
                "src/lib/math-operations-r22-candidate.ts",
                "src/lib/math-operations-r23-candidate.ts",
                "src/lib/math-operations-root-r28-candidate.ts",
                "src/lib/math-operations-zero-r28-candidate.ts",
                "src/lib/grammar.ts",
                "src/lib/math-m1.ts",
                "src/lib/math-m2.ts",
                "src/lib/math-operations-rational.ts",
                "src/lib/math-operations-diversity-r10.ts",
                "src/lib/math-operations-diversity.ts",
                "src/lib/math-operations-advanced-r14.ts",
                "src/lib/math-operations-decision-r15.ts",
                "src/lib/math-operations-classification-r16.ts",
                "src/lib/math-operations-rational-r17.ts",
                "src/lib/math-operations-classification-r18.ts",
                "src/lib/math-operations-classification-r19.ts",
                "src/lib/math-operations-classification-r20.ts",
                "src/lib/math-operations-classification-r21-candidate.ts",
                "src/lib/math-operations-contrast-r13.ts",
                "src/lib/math-operations-transfer-r12.ts",
                "src/lib/math-operations-mixed-r11.ts",
                "src/lib/math-operations-distractors.ts",
                "src/lib/math-operations-classification.ts",
                "src/lib/math-operations-r123-candidate.ts",
                "src/lib/math-operations-r173-candidate.ts",
            ),
        },
        "native_selection_oracles": {
            "scripts/check-selection-oracles.mjs": (
                "scripts/content-contracts.mjs",
                "docs/evidencia/oraculos-seleccion-72-20261117.json",
                "docs/evidencia/seleccion-distinta-20261117.json",
            ),
        },
        "native_test_setup": {
            "vitest.config.ts": (
                "src/test/setup.ts",
            ),
        },
    },
    "SIM": {
        "native_arithmetic_pilot": {
            "tests/stem-rational-pilot.test.js": (
                "qa/stem/arithmetic-pilot.json",
                "data/questionBank.js",
                "src/certification/identity.js",
            ),
            "data/questionBank.js": (
                "data/mathEngine.js",
                "data/operationsR1.js",
                "data/spanishR1.js",
                "data/spanishEditorialBank.js",
                "data/disciplinaryBank.js",
                "data/spanishExplanations.js",
                "data/visualBank.js",
                "data/readingBank.js",
                "data/precisionBank.js",
                "data/advancedVisualBank.js",
                "data/enrichmentBank.js",
                "data/foundationBank.js",
                "data/gapClosureBank.js",
                "data/curated.js",
                "data/operationsR3Candidates.js",
                "data/capacityR55Candidates.js",
                "data/capacityR56Candidates.js",
                "data/capacityR57Candidates.js",
                "data/geneticsIndependentCandidates.js",
                "src/catalog.js",
                "src/certification/candidateIsolation.js",
            ),
        },
        "native_scoring_oracle": {
            "tests/stem-scoring-oracle.test.js": (
                "src/scoring/models.js",
            ),
        },
    },
}
RUNNER_GROUPS = {
    "PLAY": {
        "runner": ("scripts/qa_m0.py","scripts/verify_m0_report.py","scripts/audit_stem_m0_overlap.py"),
        "native_controls": ("scripts/test_qa_m0.py","scripts/test_verify_m0_report.py"),
        "workflow": (".github/workflows/ci.yml",),
        "toolchain": ("package.json","bun.lock","tsconfig.json","vite.config.ts","vitest.config.ts"),
    },
    "SIM": {
        "runner": ("scripts/qa-module.mjs","scripts/check-syntax.mjs"),
        "native_controls": ("tests/qa-module.test.js","tests/check-syntax.test.js"),
        "workflow": (".github/workflows/deploy.yml",),
        "toolchain": ("package.json","package-lock.json"),
        "build_consumers": ("scripts/build-current.mjs","scripts/publish-study-c09.mjs","scripts/m0-reconcile.mjs"),
    },
}


def read_graph_tree(get, repo, checkout):
    """Immutable Git tree identity; no cache of branch heads or provider state."""
    require(valid_sha(checkout), "invalid dependency checkout")
    commit = get(repo, "git/commits/"+checkout)
    require(commit.get("sha")==checkout and valid_sha(commit.get("tree",{}).get("sha")),
            "dependency commit identity mismatch")
    tree_sha = commit["tree"]["sha"]
    result = get(repo, "git/trees/"+tree_sha+"?recursive=1")
    require(result.get("sha")==tree_sha and result.get("truncated") is False,
            "incomplete dependency tree")
    rows = result["tree"]
    require(isinstance(rows,list) and all(isinstance(r,dict) and isinstance(r.get("path"),str)
            and r.get("type") in ("blob","tree","commit") and valid_sha(r.get("sha")) for r in rows),
            "invalid dependency tree rows")
    require(len({r["path"] for r in rows})==len(rows),"ambiguous dependency tree")
    # Current audit tree_at observes blobs. A gitlink is not a blob and its
    # contents are not silently treated as verified. Record it as unresolved.
    require(not any(r["type"]=="commit" for r in rows),"unresolved gitlink dependency")
    return {r["path"]:r["sha"] for r in rows if r["type"]=="blob"}


def tracked_graph(cell, member, trees):
    """Graph of actual reviewed ADM tracked paths, not a reuse authorization.

    root -> obligation group -> repository path. For M0 any other tracked
    blob is a conservative residual input; no claim that a test cannot read it.
    Provider/runtime evidence and external immutable references are separate
    residuals. Absent paths in a verified complete tree are distinguishable
    from an unavailable tree. No synthetic blob is described as a Git hash.
    """
    stem = cell.get("stem")
    require(member in AUTHORITY_LOCAL and stem in ("STEM-01","STEM-04")
            and cell.get("repository")=={"PLAY":PLAY,"SIM":SIM}[member],
            "unsupported tracked graph adapter")
    for name in (member,"AP"):
        t = trees.get(name)
        require(isinstance(t,dict) and bool(t) and all(isinstance(p,str) and valid_sha(b) for p,b in t.items()),
                "unavailable or invalid tracked tree: "+name)
    groups = {}
    nodes = {}
    absent = []
    def leaf(repo,path):
        name = repo+":"+path
        value = trees[repo].get(path)
        if value is None:
            absent.append(name)
            # This is a namespaced absence marker, not an invented Git blob.
            value = digest({"kind":"ABSENT_IN_VERIFIED_BLOB_TREE","path":name})
        nodes[name] = (value,())
        return name
    def group(name,repo,paths):
        name = "group:"+name
        children = tuple(sorted({leaf(repo,p) for p in paths}))
        nodes[name] = (digest({"schema":GRAPH_SCHEMA,"group":name}),children)
        groups[name] = children

    def linked_group(name, repo, edges):
        # Separate logical consumer nodes from Git blob leaves. Multiple groups
        # may use the same leaf without losing any of their dependency edges.
        paths = set(edges) | {p for children in edges.values() for p in children}
        dependencies = {p for children in edges.values() for p in children}
        def node(path):
            return "consumer:"+repo+":"+name+":"+path
        for path in sorted(paths):
            children = (leaf(repo,path),) + tuple(sorted(node(p) for p in edges.get(path,())))
            n = node(path)
            nodes[n] = (digest({"schema":GRAPH_SCHEMA,"reviewed_consumer":n}),children)
        roots = sorted(set(edges)-dependencies)
        require(bool(roots),"reviewed native dependency group has no root")
        label = "group:"+name
        children = tuple(node(p) for p in roots)
        nodes[label] = (digest({"schema":GRAPH_SCHEMA,"group":label}),children)
        groups[label] = children
        reached = graph_inputs(VerifiedGraph((label,),nodes,True))
        require(all(node(p) in reached for p in paths),"unreachable reviewed native dependency")
        return paths

    if stem=="STEM-01":
        group("local_authority",member,AUTHORITY_LOCAL[member])
        group("continuity",member,CONTINUITY_LOCAL[member])
        paths = COMMON_AUTHORITY+CUT_AUTHORITY
        if member=="SIM":paths += (ROOT+"v2.2/PROMPT_UNI.md",ROOT+"adm_evidence.py")
        group("coordinate_authority","AP",paths)
        license_paths = [p for p in trees[member] if re.search(r"(^|/)(licen[cs]e|copying|notice|copyright)([._-]|$)",p,re.I)]
        group("license_inventory",member,license_paths)
        residual = ("provider_license_and_authority_metadata","frozen_reference_liveness_and_ancestry",
                    "native_acceptance_receipt_and_producer_identity")
    else:
        known=set()
        for name,paths in RUNNER_GROUPS[member].items():
            group(name,member,paths)
            known.update(paths)
        for name,edges in M0_NATIVE_EDGES[member].items():
            known.update(linked_group(name,member,edges))
        group("adjudication_criterion","AP",(ROOT+"STEM-04.md",ROOT+"STEM-05.md",ROOT+"v2.2/PROMPT_MAESTRO.md"))
        group("evidence_readers","AP",M0_EVIDENCE_READERS)
        # A test or build script may consume any other tracked input. Store
        # their inventory hash rather than a huge per-file graph. A change
        # here is unresolved relevance, not a material defect or equivalence.
        others={p:b for p,b in trees[member].items() if p not in known}
        residual_node=member+":<remaining-tracked-inventory>"
        nodes[residual_node]=(digest(others),())
        name="group:unclassified_tracked_inputs"
        nodes[name]=(digest({"schema":GRAPH_SCHEMA,"group":name}),(residual_node,))
        groups[name]=(residual_node,)
        residual=("runtime_and_tool_image_identity","external_actions_dependencies_and_generated_inputs",
                  "unreviewed_transitive_oracle_fixture_and_dynamic_inputs",
                  "unclassified_tracked_input_relevance","authentic_receipt_liveness_and_adjudicator_identity")
    root = "obligation:"+member+":"+stem
    nodes[root]=(digest({"schema":GRAPH_SCHEMA,"repository":cell["repository"],"stem":stem,"scope":cell["scope"]}),
                 tuple(sorted(groups)))
    # VerifiedGraph is complete ONLY for this explicit tracked projection.
    # It must never be passed to classify as the complete acceptance graph.
    g=VerifiedGraph((root,),nodes,True)
    graph_inputs(g)
    return g, {"schema":GRAPH_SCHEMA,"roots":list(g.roots),
               "nodes":{k:{"fingerprint":v[0],"dependencies":list(v[1])} for k,v in sorted(nodes.items())},
               "absent_in_blob_tree":sorted(set(absent)),
               "unresolved_boundary":list(residual),"complete_acceptance_boundary":False}


def tracked_delta(cell,member,before,after,baseline_record,baseline_source):
    """Compare only bounded tracked projections, route affected groups, no promotion."""
    old, old_view=tracked_graph(cell,member,before)
    new, new_view=tracked_graph(cell,member,after)
    delta=impact(old,new)
    require(delta["status"] in ("EQUIVALENT","CHANGED"),"invalid tracked comparison")
    changed=set(delta["changed"])
    affected=[]
    for name in sorted(set(old.nodes)|set(new.nodes)):
        if not name.startswith("group:"):continue
        inputs=set()
        for graph in (old,new):
            if name in graph.nodes:
                inputs.update(graph_inputs(VerifiedGraph((name,),graph.nodes,True)))
        if changed & inputs:affected.append(name.removeprefix("group:"))
    status="TRACKED_CHANGE" if changed else "NO_TRACKED_CHANGE_OBSERVED"
    if changed and affected==["unclassified_tracked_inputs"]:
        status="UNCLASSIFIED_TRACKED_CHANGE_REVIEW"
    return {"schema":GRAPH_SCHEMA,"status":status,"authority":"TRACKED_IMPACT_DIAGNOSTIC_ONLY",
            "baseline_record":deepcopy(baseline_record),"baseline_source":baseline_source,
            "baseline":old_view,"observed":new_view,"changed_nodes":sorted(changed),
            "affected_groups":affected,"unresolved_boundary":new_view["unresolved_boundary"],
            "complete_acceptance_boundary":False,"reuse_authorized":False,
            "dispatch_authorized":False,"regression_proven":False}


def observed_tracked_delta(cell,member,trees,heads,accepted,native,get,cache):
    """Observe against last accepted baseline; never replace it with HEAD.

    The historical record is distinct from current observation. A first
    native scope can establish its tracked baseline without granting REUSE.
    If a tree or historical revision cannot be verified, fail closed.
    """
    if member not in AUTHORITY_LOCAL or cell["stem"] not in ("STEM-01","STEM-04"):
        return {"schema":GRAPH_SCHEMA,"status":"NOT_ADAPTED","complete_acceptance_boundary":False,
                "affected_groups":[],"reuse_authorized":False,"dispatch_authorized":False}
    baseline=accepted or native
    try:
        require(valid_record(baseline,cell),"missing accepted baseline")
        require(valid_sha(cell.get("head")) and heads.get(member)==cell["head"]
                and valid_sha(heads.get("AP")),"missing exact observed HEAD")
        past={}
        for label,repo,h in ((member,cell["repository"],baseline["head"]),
                             ("AP",AP,baseline["coordinator_head"])):
            if heads.get(label)==h:
                past[label]=trees.get(label)
            else:
                require(get is not None,"historical dependency tree unavailable")
                k=(repo,h)
                if k not in cache:cache[k]=read_graph_tree(get,repo,h)
                past[label]=cache[k]
        r=tracked_delta(cell,member,past,trees,baseline,
                        "LAST_ACCEPTED_RECORD" if accepted else "FIRST_NATIVE_SCOPE_BASELINE")
        r["observed_heads"]={member:cell["head"],"AP":heads["AP"]}
        if not accepted:r["status"]="FIRST_NATIVE_TRACKED_BASELINE"
        return r
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError) as exc:
        return {"schema":GRAPH_SCHEMA,"status":"UNKNOWN","reason":str(exc),
                "affected_groups":[],"complete_acceptance_boundary":False,
                "reuse_authorized":False,"dispatch_authorized":False}
    except Exception as exc:
        # Provider failure is not an empty tree, unchanged evidence, or regression.
        return {"schema":GRAPH_SCHEMA,"status":"UNKNOWN","reason":type(exc).__name__,
                "affected_groups":[],"complete_acceptance_boundary":False,
                "reuse_authorized":False,"dispatch_authorized":False}



# This first durable event is an explicitly reviewed historical PR capture.
# Its immutable source checkout, whole Git tree and report bytes were checked.
# It may authenticate a historical observation, never previous main acceptance.
REVIEWED_CANDIDATE_SOURCE = {
    "repository":AP,"run_id":49373798756,"job_id":151953476019,"attempt":1,
    "event":"pull_request","pr":297,"head_sha":"84cde43249e24cfde513431a66843d9416ed45df",
    "checkout":"06723de39485c5d1d8e5b0e8d78724fe8a14d3ce",
    "base_sha":"3c02bc3fcff83de420e654c46953ea7105d82a6c",
    "artifact_id":16802010094,
    "digest":"sha256:d1afd46773e55c93da15c868404872daddf61c5d66f1a1779daddc43ef146eb3",
    "report_sha256":"2f95f9b2f4c0a25981de67b92699fcbdd41bfe2b869e47bbb438f3a5733151bb",
}
REVIEWED_CANDIDATE_TREE = "d435a01cf7199f3c6fa6d5b36c484e537dfad21a"
# Reviewed first main observation: immutable receipt, not blanket producer compatibility.
REVIEWED_MAIN_SOURCE = {
    "repository":AP,"run_id":49400291859,"job_id":152047950928,"attempt":1,
    "event":"push","pr":None,"head_sha":"1417fb761b35feedee43dd9397d7b39f8216f19f",
    "checkout":"1417fb761b35feedee43dd9397d7b39f8216f19f","base_sha":"1417fb761b35feedee43dd9397d7b39f8216f19f",
    "artifact_id":16811818382,"digest":"sha256:fb933b58cf99751cd30b818d7c0244757a74396f1f423e69fa4ee52a7d8e71b7",
    "report_sha256":"b07a9ff34f2084b075eb55213db7251eb15d4d74a0aa645c3ca0283a026e67eb",
}
REVIEWED_MAIN_TREE = "5092afc75ffa87043154d5823b777a4b90e44d08"
# #300 persisted this exact authenticated main observation of all four scopes.
# Preserve the immutable reviewed historical source across the bounded reader
# extension; do not infer general producer compatibility.
REVIEWED_RUNTIME_MAIN_SOURCE = {
    "repository":AP,"run_id":49446413297,"job_id":152208618519,"attempt":1,
    "event":"push","pr":None,"head_sha":"0228d9193b0e8f4ba0b5bcb00908e041d16c0000",
    "checkout":"0228d9193b0e8f4ba0b5bcb00908e041d16c0000","base_sha":"0228d9193b0e8f4ba0b5bcb00908e041d16c0000",
    "artifact_id":16835712463,
    "digest":"sha256:b22a1f03faa4c5e6a864614deb8edca7d9d070d16f94a92c2092c9aa95129ade",
    "report_sha256":"9e0e4ab28d7010978928de10b5df380b3870f1ebaabd80fca8c356fcb932e9a0",
}
REVIEWED_RUNTIME_MAIN_TREE = "7cb14b51a09db9d4197e516d7627e4f4a75225dd"
AUDIT_REPOS = {AP,PLAY,SIM,"c2melendez/precision-lab-lite","c2melendez/precision-lab-plus"}
AUDIT_MEMBER = "stem-implementation-audit.json"


def verify_checkpoint_projection(event, report):
    """Compare every persisted scope to the authenticated source, not its prose."""
    require(report.get("vigence",{}).get("schema")==SCHEMA and
            report["vigence"].get("authority")==AUTHORITY,"unknown checkpoint source lifecycle")
    require(report.get("observed_at")==event["observed_at"] and
            {k:report["heads"].get(k) for k in ("AP","PLAY","SIM")}==event["heads"],
            "checkpoint source observation mismatch")
    cells=report["cells"]
    expected={(r,f"STEM-{i:02d}") for r in AUDIT_REPOS for i in range(1,9)}
    require(len(cells)==len(expected) and {key(c) for c in cells}==expected,"incomplete checkpoint source matrix")
    by={key(c):c for c in cells}
    scopes={key(r) for r in event["cells"]}
    legacy={(r,s) for r in (PLAY,SIM) for s in ("STEM-01","STEM-04")}
    expanded={k for k in expected if k[0] in (PLAY,SIM)}
    require(len(scopes)==len(event["cells"]) and scopes in (legacy,expanded),"invalid ADM projection")
    for row in event["cells"]:
        c=by[key(row)]
        v=c["vigence"]
        require(digest(c)==row["cell_sha256"] and c["scope"]==row["scope"] and
                all(row[k]==v[k] for k in ("observed_head","status","initial","last_accepted","native_current")) and
                row["next_action"]==c["next_action"],"checkpoint cell projection mismatch: "+str(key(row)))
        g=v["tracked_dependency_graph"]
        projected={"status":g["status"],
                   "baseline_sha256":digest(g["baseline"]) if "baseline" in g else None,
                   "observed_sha256":digest(g["observed"]) if "observed" in g else None,
                   "affected_groups":g.get("affected_groups",[]),"unresolved_boundary":g.get("unresolved_boundary",[]),
                   "complete_acceptance_boundary":g.get("complete_acceptance_boundary")}
        require(projected==row["graph"],"checkpoint graph projection mismatch: "+str(key(row)))
        native_receipt=(c.get("evidence") or {}).get("after") if c["stem"]=="STEM-04" and v["native_current"] else None
        if key(c) not in legacy and v["native_current"]:
            native_receipt=c["adm_review"]["receipt"]
            require(exact_native_receipt(native_receipt,c["head"]) and
                    v["common_contract"]["uniform_contract_verified"] is True,"unverified native ADM receipt")
        require(native_receipt==row["native_receipt"],"checkpoint native receipt projection mismatch")
    return report


def checkpoint_main_producer(source,get):
    """Allow only exact reviewed historical main receipts across reader repairs."""
    from runner_evidence import verify_producer_tree
    reviewed_tree = next((tree for approved,tree in (
        (REVIEWED_MAIN_SOURCE,REVIEWED_MAIN_TREE),
        (REVIEWED_RUNTIME_MAIN_SOURCE,REVIEWED_RUNTIME_MAIN_TREE)) if source==approved),None)
    if reviewed_tree is not None:
        checkout=source["checkout"]
        commit=get(AP,"git/commits/"+checkout)
        require(commit.get("sha")==checkout and commit["tree"]["sha"]==reviewed_tree,
                "reviewed main history tree mismatch")
        return "REVIEWED_MAIN_HISTORY_TREE"
    profile=current_producer_files()
    if source=={'repository': 'c2melendez/Academia_Play', 'run_id': 50040817317, 'job_id': 154262206052, 'attempt': 1, 'event': 'push', 'pr': None, 'head_sha': '75e2f342671dabe5335d55d3b73be364283e7651', 'checkout': '75e2f342671dabe5335d55d3b73be364283e7651', 'base_sha': '75e2f342671dabe5335d55d3b73be364283e7651', 'artifact_id': 17108887038, 'digest': 'sha256:e0cb84f6d146fb721869a0343fbe1b81ad89d8714eadd0e7138c6534107aa72a', 'report_sha256': 'ab3b90c469c5f48e33b97304f7e92d7bdc190727043caea676b8751717d81348'}:
        profile.update({'sistema-maestro/stem/implementation_audit.py': '236d39f304beaf1205ba7160d124f1957e555df5', 'sistema-maestro/stem/closure_vigence.py': '30c2f27630a728140810b3e21093e94078ad7519', 'sistema-maestro/scripts/stem_continuity.py': '9b1d09898816bb829ad1b80c1373a932f9bf33ff'})
    verify_producer_tree(get,AP,source["checkout"],profile)
    return "CURRENT_PRODUCER"


def candidate_pr_binding(source,run,get,lines,coordinator_head):
    """GitHub may remove a PR association after squash. Never infer identity
    from a branch name alone; recover the reviewed closed PR and logged ref."""
    listed=run.get("pull_requests")
    require(isinstance(listed,list),"invalid run PR association")
    repo_id=run["repository"]["id"]
    if listed:
        prs=[p for p in listed if p.get("number")==source["pr"]]
        require(len(prs)==1 and prs[0]["base"]["ref"]=="main" and
                prs[0]["base"]["repo"]["id"]==prs[0]["head"]["repo"]["id"]==repo_id,
                "checkpoint candidate PR identity mismatch")
        return "RUN_PR_ASSOCIATION"
    pr=get(AP,f"pulls/{source['pr']}")
    require(pr["number"]==source["pr"] and pr["state"]=="closed" and pr["merged"] is True and
            pr["base"]["ref"]=="main" and pr["base"]["sha"]==source["base_sha"] and
            pr["base"]["repo"]["id"]==pr["head"]["repo"]["id"]==repo_id and
            pr["head"]["ref"]==run["head_branch"],
            "detached checkpoint PR identity mismatch")
    head,merged=pr["head"]["sha"],pr["merge_commit_sha"]
    require(valid_sha(head) and valid_sha(merged) and valid_sha(coordinator_head),
            "detached checkpoint PR revisions unavailable")
    require(get(AP,f"compare/{source['head_sha']}...{head}")["merge_base_commit"]["sha"]==source["head_sha"],
            "detached checkpoint head not in reviewed PR lineage")
    require(get(AP,f"compare/{merged}...{coordinator_head}")["merge_base_commit"]["sha"]==merged,
            "detached checkpoint merge not in main lineage")
    refs=[line for line in lines if re.fullmatch(r"\[command\].*/git checkout --progress --force refs/remotes/pull/\d+/merge",line)]
    require(len(refs)==1 and refs[0].endswith(f" refs/remotes/pull/{source['pr']}/merge"),
            "detached checkpoint logged PR ref mismatch")
    return "REVIEWED_CLOSED_PR_AND_LOG"


def authenticate_checkpoint_event(event, get, fetch, coordinator_head):
    """Recover an exact persisted source. Candidate and main have separate authority.

    The historical PR requires the reviewed whole-tree witness. Main recovery
    uses same-producer compatibility or an exact reviewed immutable main
    observation. Expiry and unknown producer changes leave REVIEW.
    """
    import io
    import zipfile
    from adm_evidence import read_archive
    from runner_evidence import check_m0_steps, inspect_runtime_context
    source=event["source"]
    run_id=source["run_id"];attempt=source["attempt"];checkout=source["checkout"];head=source["head_sha"]
    require(source["repository"]==AP and source["base_sha"]==event["heads"]["AP"],"checkpoint source authority mismatch")
    require(type(attempt) is int and attempt==1,"checkpoint source attempt not reviewed")
    candidate=source["event"]=="pull_request"
    producer_status="REVIEWED_CANDIDATE_TREE"
    if candidate:
        require(source==REVIEWED_CANDIDATE_SOURCE and
                event["authority"]=="CANDIDATE_OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
                "unreviewed candidate checkpoint source")
        commit=get(AP,"git/commits/"+checkout)
        require(commit.get("sha")==checkout and commit["tree"]["sha"]==REVIEWED_CANDIDATE_TREE and
                [p["sha"] for p in commit["parents"]]==[source["base_sha"],head],
                "candidate checkout tree or parents mismatch")
    else:
        require(source["event"]=="push" and source["pr"] is None and
                head==checkout==source["base_sha"] and
                event["authority"]=="MAIN_OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
                "not a main checkpoint source")
        require(valid_sha(coordinator_head),"coordinator main unavailable")
        if checkout!=coordinator_head:
            comparison=get(AP,"compare/"+checkout+"..."+coordinator_head)
            require(comparison["merge_base_commit"]["sha"]==checkout,"checkpoint main source not an ancestor")
        producer_status=checkpoint_main_producer(source,get)
    run=get(AP,f"actions/runs/{run_id}")
    require(run["id"]==run_id and run["workflow_id"]==WORKFLOW and
            run["head_sha"]==head and run["event"]==source["event"] and
            run["status"]=="completed" and run["conclusion"]=="success" and
            type(run["run_attempt"]) is int and run["run_attempt"]==attempt and
            run["repository"]["full_name"]==AP and
            run.get("head_repository",{}).get("id")==run["repository"]["id"],
            "checkpoint run provenance mismatch")
    repo_id=run["repository"]["id"]
    if not candidate:
        require(run["head_branch"]=="main","checkpoint source not main branch")
    page=get(AP,f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    require(page["total_count"]==len(page["jobs"]),"checkpoint jobs page incomplete")
    jobs=[j for j in page["jobs"] if j["name"]=="contracts"]
    require(len(jobs)==1,"checkpoint contracts job ambiguous")
    job=jobs[0]
    require(type(job["id"]) is int and job["id"]==source["job_id"] and
            job["run_id"]==run_id and type(job["run_attempt"]) is int and job["run_attempt"]==attempt and
            job["head_sha"]==head and job["status"]=="completed" and job["conclusion"]=="success",
            "checkpoint job provenance mismatch")
    check_m0_steps(job,AUDIT_STEPS)
    log=fetch(AP,f"actions/jobs/{job['id']}/logs").decode("utf-8")
    lines=[re.sub(r"^\ufeff?\d{4}-\d{2}-\d{2}T\S+Z ","",l).strip() for l in log.splitlines()]
    require([lines[i+1] for i,l in enumerate(lines[:-1]) if "git log -1 --format=%H" in l]==[checkout],
            "checkpoint logged checkout mismatch")
    binding=candidate_pr_binding(source,run,get,lines,coordinator_head) if candidate else "MAIN_PUSH"
    page=get(AP,f"actions/runs/{run_id}/artifacts?name=stem-implementation-audit&per_page=100")
    require(page["total_count"]==len(page["artifacts"])==1,"checkpoint archive unavailable or ambiguous")
    a=page["artifacts"][0];origin=a["workflow_run"]
    require(a["name"]=="stem-implementation-audit" and type(a["id"]) is int and a["id"]==source["artifact_id"]
            and a["digest"]==source["digest"] and a["expired"] is False and origin["id"]==run_id
            and origin["head_sha"]==head and origin["repository_id"]==repo_id
            and origin["head_repository_id"]==repo_id,"checkpoint archive identity or retention mismatch")
    finalized=f"Artifact stem-implementation-audit.zip successfully finalized. Artifact ID {a['id']}"
    indices=[i for i,l in enumerate(lines) if l==finalized]
    require(len(indices)==1 and indices[0]>=2 and
            lines[indices[0]-1]=="Finalizing artifact upload" and
            lines[indices[0]-2]=="SHA256 digest of uploaded artifact zip is "+source["digest"].removeprefix("sha256:"),
            "checkpoint upload digest not bound to exact artifact finalization")
    raw=fetch(AP,f"actions/artifacts/{a['id']}/zip")
    payload=read_archive(raw,source["digest"],[AUDIT_MEMBER],strict_adm_json=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.namelist()==[AUDIT_MEMBER],"unexpected checkpoint archive members")
        require(hashlib.sha256(z.read(AUDIT_MEMBER)).hexdigest()==source["report_sha256"],
                "checkpoint raw report digest mismatch")
    report=verify_checkpoint_projection(event,payload[AUDIT_MEMBER])
    proof={"status":"AUTHENTICATED_CANDIDATE_OBSERVATION" if candidate else "AUTHENTICATED_MAIN_OBSERVATION",
           "authority":event["authority"],"source":deepcopy(source),"event_sha256":event["event_sha256"],
           "runtime_context":inspect_runtime_context(log,("python",)),
           "projected_keys":[list(key(row)) for row in event["cells"]],
           "producer_status":producer_status,"source_binding":binding,
           "archive_live_verified":True,"product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}
    return report,proof


def recover_durable_checkpoint(get,fetch,coordinator_head,*,carrier=None):
    """Read immutable coordinator continuity and recover its latest event.

    In candidate CI, observe the actual merge checkout but do not adopt its
    history as main. Only an integrated main carrier and authenticated main
    event may feed the existing historical adjudication path.
    """
    import base64
    import os
    import sys
    from urllib.parse import urlencode
    from adm_evidence import decode_adm_receipt
    scripts=str(Path(__file__).resolve().parents[1]/"scripts")
    if scripts not in sys.path:sys.path.insert(0,scripts)
    from stem_continuity import FIELD, git_blob, validate_checkpoint
    candidate_carrier=False
    if carrier is None:
        if os.environ.get("GITHUB_REPOSITORY")==AP and os.environ.get("GITHUB_EVENT_NAME")=="pull_request":
            carrier=os.environ.get("GITHUB_SHA")
            candidate_carrier=True
        else:carrier=coordinator_head
    else:candidate_carrier=carrier!=coordinator_head
    meta={"carrier":carrier,"carrier_kind":"CANDIDATE" if candidate_carrier else "MAIN",
          "archive_live_verified":False,"historical_main_adopted":False,
          "product_pass":False,"reuse_authorized":False,"dispatch_authorized":False}
    try:
        require(valid_sha(carrier) and valid_sha(coordinator_head),"checkpoint carrier unavailable")
        tree=read_graph_tree(get,AP,carrier)
        item=get(AP,"contents/continuity.json?"+urlencode({"ref":carrier}))
        require(item["encoding"]=="base64","checkpoint carrier encoding mismatch")
        raw=base64.b64decode("".join(item["content"].split()),validate=True)
        require(git_blob(raw)==item.get("sha")==tree.get("continuity.json"),"checkpoint carrier blob mismatch")
        cp=decode_adm_receipt(raw)
        if FIELD not in cp:return None,meta|{"status":"NO_DURABLE_STEM_CHECKPOINT"}
        require(not validate_checkpoint(cp),"invalid durable checkpoint chain")
        event=cp[FIELD]["events"][-1]
        report,proof=authenticate_checkpoint_event(event,get,fetch,coordinator_head)
        require(get(AP,"git/ref/heads/main")["object"]["sha"]==coordinator_head,"coordinator moved during checkpoint recovery")
        adopt=not candidate_carrier and proof["status"]=="AUTHENTICATED_MAIN_OBSERVATION"
        return report if adopt else None,meta|proof|{"carrier_blob":item["sha"],"historical_main_adopted":adopt}
    except Exception as exc:
        return None,meta|{"status":"CHECKPOINT_UNAVAILABLE_OR_UNVERIFIED",
                          "reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}


RUNTIME_REQUIRED = {
    PLAY: ("runner_version","image","image_version","image_provisioner_version","node","npm","bun"),
    SIM: ("runner_version","image","image_version","image_provisioner_version","node","npm"),
}
RUNTIME_FIELDS = {"runner_version","image","image_version","image_provisioner_version",
                  "resolved_actions","node","npm","bun","python"}
RUNTIME_RESIDUAL = ("effective_environment_during_every_command",
                    "resolved_dependency_bytes_and_external_inputs",
                    "complete_oracle_and_fixture_boundary")


def reviewed_runtime(cell, native):
    """Use only setup metadata bound to a native adjudicated cell and receipt.

    Caller supplies a native verifier result or a record from an authenticated
    prior archive. This does not authenticate a caller-supplied standalone log.
    The whole-cell digest prevents a detached or modified runtime projection.
    """
    require(cell.get("stem")=="STEM-04" and cell.get("repository") in RUNTIME_REQUIRED,
            "runtime scope not adapted")
    require(valid_record(native,cell) and native==native_record(cell,native["coordinator_head"],{}),
            "runtime not bound to reviewed native cell")
    evidence=cell["evidence"]
    receipt=evidence["after"]
    require(exact_native_receipt(receipt,cell["head"]),"runtime receipt identity mismatch")
    if cell["repository"]==PLAY:
        primary=evidence.get("current_primary") or {}
        require(primary.get("status")=="VERIFIED_CURRENT_RECEIPT" and
                primary.get("provenance")==receipt and primary.get("authority")==evidence["authority"]
                and primary.get("reuse_authorized") is False,
                "Play runtime not bound to current receipt")
    else:
        primary=evidence.get("after_primary") or {}
    context=primary.get("runtime_context") or {}
    require(context.get("status")=="SETUP_CONTEXT_OBSERVED" and context.get("missing")==[] and
            context.get("complete_acceptance_boundary") is False and context.get("reuse_authorized") is False
            and context.get("unresolved_boundary")==list(RUNTIME_RESIDUAL),
            "runtime setup incomplete or overclaimed")
    observed=context.get("observed")
    require(isinstance(observed,dict) and set(observed)==RUNTIME_FIELDS and
            all(isinstance(observed[k],str) and bool(observed[k].strip()) for k in RUNTIME_REQUIRED[cell["repository"]]),
            "runtime setup inventory incomplete")
    require(all(v is None or isinstance(v,str) and bool(v.strip())
                for k,v in observed.items() if k!="resolved_actions"),
            "invalid runtime setup value")
    actions=observed["resolved_actions"]
    require(isinstance(actions,dict) and bool(actions) and all(
            isinstance(k,str) and re.fullmatch(r"[A-Za-z0-9_.@/-]+",k) and valid_sha(v)
            for k,v in actions.items()),"unverified action resolution")
    require(context.get("observed_sha256")==digest(observed) and
            isinstance(context.get("job_log_sha256"),str) and DIGEST.fullmatch(context["job_log_sha256"]),
            "runtime setup or log digest mismatch")
    return observed, {"record":deepcopy(native),"receipt":deepcopy(receipt),
                      "setup_sha256":context["observed_sha256"],"job_log_sha256":context["job_log_sha256"]}


def observed_runtime_delta(cell, prior_cell, accepted, native, previous_status):
    """Supplement tracked impact with receipt-bound observed setup comparison.

    Matching setup is not full equivalence; changed setup is not a material
    regression. Do not supersede the native scope verdict or dispatch work.
    """
    result={"authority":"NATIVE_SETUP_IMPACT_DIAGNOSTIC_ONLY","status":"NOT_ADAPTED",
            "baseline":None,"observed":None,"changed_setup_fields":[],
            "unresolved_boundary":list(RUNTIME_RESIDUAL),"complete_acceptance_boundary":False,
            "reuse_authorized":False,"dispatch_authorized":False,"regression_proven":False}
    if cell.get("stem")!="STEM-04" or cell.get("repository") not in RUNTIME_REQUIRED:
        return result
    if native is None:
        state=(cell.get("evidence") or {}).get("status")
        result["status"]="CURRENT_NATIVE_PENDING" if state=="CURRENT_RUN_PENDING" else "CURRENT_NATIVE_UNVERIFIED"
        result["action"]="RECOVER_EXISTING_NATIVE_RECEIPT_OR_REVIEW"
        return result
    try:
        new,result["observed"]=reviewed_runtime(cell,native)
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        result.update(status="CURRENT_RUNTIME_UNVERIFIED",reason=str(exc),
                      action="REVIEW_RUNTIME_EVIDENCE")
        return result
    result["action"]="PRESERVE_EXACT_NATIVE_REVALIDATION_NO_DUPLICATE"
    if previous_status not in ("AUTHENTICATED_PREVIOUS_MAIN_ARTIFACT","AUTHENTICATED_DURABLE_MAIN_ARTIFACT"):
        result["status"]="BASELINE_NOT_AUTHENTICATED"
        return result
    try:
        require(isinstance(prior_cell,dict) and key(prior_cell)==key(cell) and
                prior_cell.get("scope")==cell.get("scope") and
                (prior_cell.get("vigence") or {}).get("native_current")==accepted and
                (prior_cell.get("vigence") or {}).get("last_accepted")==accepted,
                "accepted baseline has no matching authenticated native observation")
        old,result["baseline"]=reviewed_runtime(prior_cell,accepted)
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        result.update(status="BASELINE_RUNTIME_UNAVAILABLE",reason=str(exc))
        return result
    changed=[k for k in sorted(RUNTIME_FIELDS-{"resolved_actions"}) if old[k]!=new[k]]
    changed.extend("action:"+k for k in sorted(old["resolved_actions"].keys()|new["resolved_actions"].keys())
                   if old["resolved_actions"].get(k)!=new["resolved_actions"].get(k))
    result["changed_setup_fields"]=changed
    result["status"]="OBSERVED_SETUP_CHANGED" if changed else "OBSERVED_SETUP_MATCH"
    return result


def annotate(report, trees, repos, get=None, fetch=None, *, reviewed_adm=False):
    """Extend the existing 40-cell artifact. No new authoritative ledger."""
    expected = {(repo, f"STEM-{i:02d}") for repo in repos.values() for i in range(1, 9)}
    require(len(report["cells"]) == len(expected) == 40
            and {key(c) for c in report["cells"]} == expected, "incomplete vigence matrix")
    extended = report.get("extended_cells") or []
    expected_extended = {(repo, f"STEM-{i:02d}") for repo in repos.values() for i in range(9, 16)}
    if extended:
        require(len(extended) == len(expected_extended) == 35
                and {key(c) for c in extended} == expected_extended
                and not ({key(c) for c in extended} & expected), "incomplete extended vigence matrix")
    seeds = seed_records()
    historical, previous, previous_source = None, None, None
    seed_status = "PINNED_REVIEWED_HISTORY_ONLY"
    previous_status = "NO_COMPATIBLE_PREVIOUS_ARTIFACT"
    durable = {"status":"NOT_QUERIED","historical_main_adopted":False,"reuse_authorized":False,"dispatch_authorized":False}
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
        recovered,durable = recover_durable_checkpoint(get,fetch,report["heads"]["AP"])
        if previous is None and recovered is not None:
            previous,previous_source = recovered,durable["source"]
            previous_status = "AUTHENTICATED_DURABLE_MAIN_ARTIFACT"
    prior_rows = {key(c): c for c in (previous or {}).get("cells", [])}
    if previous_status=="AUTHENTICATED_DURABLE_MAIN_ARTIFACT":
        projected={tuple(k) for k in durable.get("projected_keys",[])}
        prior_rows={k:c for k,c in prior_rows.items() if k in projected}
    historical_rows = {key(c): c for c in (historical or {}).get("cells", [])}
    members = {repo: member for member, repo in repos.items()}
    graph_tree_cache = {}
    for cell in report["cells"] + extended:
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
        # Only the live producer passes reviewed_adm. Archived fields alone have no authority.
        review=cell.get("adm_review") if reviewed_adm else None
        if review and k[0] in (PLAY,SIM):
            candidate={"repository":k[0],"stem":k[1],"scope":cell["scope"],"head":cell["head"],
                       "coordinator_head":report["heads"].get("AP"),"origin":"NATIVE_SCOPE_REVIEW",
                       "evidence_sha256":digest(review)}
            if (valid_record(candidate,cell) and exact_native_receipt(review["receipt"],cell["head"])
                    and common_scope_review(cell,candidate,report["heads"],trees,members[k[0]],{})["uniform_contract_verified"]):
                native=candidate
        result = classify(cell, initial, accepted, native,
                          previous_regression=prior.get("regression"),
                          last_regression=prior.get("last_regression"))
        result["known_dependency_diagnostic"] = diagnostic_dependencies(
            cell, historical_rows.get(k), trees, members[cell["repository"]])
        # No native adapter has certified a complete dependency graph or a
        # material regression receipt yet. Do not promote through either route.
        result["tracked_dependency_graph"] = observed_tracked_delta(
            cell, members[cell["repository"]], trees, report["heads"], accepted, native, get, graph_tree_cache)
        result["runtime_impact"] = observed_runtime_delta(
            cell, prior_rows.get(k), accepted, native, previous_status)
        result["complete_graph_adapter"] = False
        result["regression_adapter"] = False
        result["common_contract"] = common_scope_review(
            cell, native, report["heads"], trees, members[cell["repository"]], result)
        if (cell["stem"] == "STEM-07" and cell["repository"] == AP
                and result["common_contract"]["uniform_contract_verified"]
                and (cell.get("evidence") or {}).get("current_receipt_verified") is True):
            result["complete_graph_adapter"] = True
        cell["vigence"] = result
    counts = Counter(c["vigence"]["status"] for c in report["cells"])
    report["vigence"] = {"schema": SCHEMA, "authority": AUTHORITY, "counts": dict(sorted(counts.items())),
        "historical_implementations": sum(c["vigence"]["historical_implementation"] for c in report["cells"]),
        "current_scope_verified": sum(c["vigence"]["current_scope_verified"] for c in report["cells"]),
        "uniform_contract_verified": sum(c["vigence"]["common_contract"]["uniform_contract_verified"]
                                         for c in report["cells"]),
        "seed_status": seed_status, "seed_source": deepcopy(SEED_SOURCE),
        "previous_status": previous_status, "previous_source": previous_source,
        "durable_checkpoint": durable,
        "tracked_graph_counts": dict(sorted(Counter(c["vigence"]["tracked_dependency_graph"]["status"] for c in report["cells"]).items())),
        "runtime_impact_counts": dict(sorted(Counter(c["vigence"]["runtime_impact"]["status"] for c in report["cells"]).items())),
        "legacy_counts_unchanged": True, "product_pass": False, "reuse_authorized": False,
        "dispatch_authorized": False,
        "limits": "Native legacy closure adapters STEM-01/02/04 plus exact-head STEM-07 capability graph; tracked reader and receipt-bound setup impact remain diagnostic; native material regression adapters pending. History from reviewed seed and same-producer main artifacts, including authenticated durable main checkpoints; candidate receipts remain observation only. Expiry or unreviewed producer changes require REVIEW."}
    adm=[c for c in report["cells"] if c["repository"] in (PLAY,SIM)]
    report["vigence"]["adm"]={"total":len(adm),"verified":sum(c["vigence"]["current_scope_verified"] for c in adm),
        "by_status":dict(Counter(c["vigence"]["status"] for c in adm)),
        "scope":"Review native scopes only. Preserve legacy SAC, product and release decisions."}
    report["priority_selection"]["vigence_review"] = [
        {"repository": c["repository"], "stem": c["stem"], "scope": c["scope"],
         "status": c["vigence"]["status"], "action": c["vigence"]["action"],
         "tracked_graph_status": c["vigence"]["tracked_dependency_graph"]["status"],
         "affected_groups": c["vigence"]["tracked_dependency_graph"]["affected_groups"],
         "runtime_impact_status": c["vigence"]["runtime_impact"]["status"],
         "dispatch_authorized": False}
        for c in report["cells"] if c["vigence"]["status"] in (PENDING, REGRESSION)]
    if extended:
        ext_adm = [c for c in extended if c["repository"] in (PLAY, SIM)]
        report["vigence"]["extended"] = {
            "total": len(extended), "separate_series": True,
            "counts": dict(sorted(Counter(c["vigence"]["status"] for c in extended).items())),
            "current_scope_verified": sum(c["vigence"]["current_scope_verified"] for c in extended),
            "uniform_contract_verified": sum(c["vigence"]["common_contract"]["uniform_contract_verified"]
                                             for c in extended),
            "adm": {"total": len(ext_adm),
                    "verified": sum(c["vigence"]["current_scope_verified"] for c in ext_adm)},
            "product_pass": False, "reuse_authorized": False, "dispatch_authorized": False,
        }
    return report
