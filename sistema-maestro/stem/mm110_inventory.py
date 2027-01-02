"""Validate the scoped MM110 reuse/capability inventory, never a product certification."""
import hashlib
import json
import re
from pathlib import Path

INVENTORY = Path(__file__).with_name("mm110-reuse-inventory.json")
FAMILIES = {f"F{i:02d}" for i in range(1, 8)}
REPOS = {
    "c2melendez/Academia_Play",
    "c2melendez/desafio-gramatical",
    "c2melendez/precision-lab-lite",
    "c2melendez/precision-lab-plus",
}
PRECISION_LAB = {"c2melendez/precision-lab-lite", "c2melendez/precision-lab-plus"}
LICENSE_STATUSES = {"UNDECLARED_RESTRICTED", "LICENSED_REVIEWED"}
SEMVER = re.compile(r"^(0|[1-9]\\d*)\\.(0|[1-9]\\d*)\\.(0|[1-9]\\d*)$")
SHA40 = re.compile(r"^[0-9a-f]{40}$")
FORBIDDEN_STATES = {"PASS", "APROBAR_DISEÑO", "APPROVED", "ACCEPTED", "REUSE"}


def _license_review(data):
    review = data.get("license_review")
    if not isinstance(review, dict) or review.get("scope") != "NO_NEW_REDISTRIBUTION_WITHOUT_ASSET_RIGHTS_REVIEW":
        raise ValueError("missing license review scope")
    rows = review.get("repositories")
    if not isinstance(rows, dict) or not rows:
        raise ValueError("missing license review repositories")
    for repo, row in rows.items():
        if repo not in REPOS or not isinstance(row, dict):
            raise ValueError("invalid license review repository")
        if row.get("status") not in LICENSE_STATUSES:
            raise ValueError("invalid license status")
        if type(row.get("redistribution_authorized")) is not bool:
            raise ValueError("invalid redistribution authorization")
        if row["status"] == "UNDECLARED_RESTRICTED" and row["redistribution_authorized"] is not False:
            raise ValueError("redistribution unauthorized without license")
        if row["redistribution_authorized"] and not row.get("provider_spdx"):
            raise ValueError("redistribution unauthorized without declared license")
    if not rows.keys() >= REPOS:
        raise ValueError("incomplete license review coverage")
    return rows


def _precision_provenance(data, sources):
    block = data.get("precision_lab_provenance")
    if (not isinstance(block, dict)
            or block.get("authority") != "PROVENANCE_ONLY_NO_PASS_NO_REDISTRIBUTION"
            or block.get("certification_transfer") is not False):
        raise ValueError("invalid Precision Lab provenance authority")
    rows = block.get("repositories")
    if not isinstance(rows, dict):
        raise ValueError("missing Precision Lab provenance")
    used = {s["repository"] for s in sources if s["repository"] in PRECISION_LAB}
    if set(rows) != used:
        raise ValueError("Precision Lab provenance coverage mismatch")
    licenses = _license_review(data)
    for repo in used:
        row = rows[repo]
        if not isinstance(row, dict):
            raise ValueError("invalid Precision Lab provenance row")
        allowed = row.get("allowed_commits", [row.get("commit")])
        if row.get("commit") not in allowed:
            raise ValueError("Precision Lab provenance commit mismatch")
        if (not isinstance(row, dict) or row.get("status") != "PINNED_PUBLIC_SOURCE_REVIEWED"
                or row.get("license_status") != licenses[repo]["status"]
                or row.get("usage") != "ADAPT_REFERENCE_ONLY"
                or not isinstance(allowed, list) or not allowed
                or any(not isinstance(x, str) or not SHA40.fullmatch(x) for x in allowed)):
            raise ValueError("incomplete Precision Lab provenance")
        if licenses[repo]["status"] != "UNDECLARED_RESTRICTED" or licenses[repo]["redistribution_authorized"] is not False:
            raise ValueError("Precision Lab license does not permit redistribution")
        evidence = licenses[repo].get("license_evidence", row.get("license_evidence", {}))
        if evidence and (evidence.get("root_license_found") is not False
                         or evidence.get("package_private") is not True
                         or evidence.get("package_license") is not None):
            raise ValueError("Precision Lab license evidence mismatch")
    for source in sources:
        if source["repository"] in PRECISION_LAB:
            row = rows[source["repository"]]
            allowed = row.get("allowed_commits", [row.get("commit")])
            if source["commit"] not in allowed or source.get("usage") != "ADAPT_REFERENCE_ONLY":
                raise ValueError("Precision Lab source is not pinned as reference-only")
    return rows


def _interfaces(data):
    seen = {}
    for entry in data["entries"]:
        interface = entry.get("interface")
        if not isinstance(interface, dict):
            raise ValueError("missing interface version")
        expected_id = f"mm110-{entry['family'].lower()}-reuse"
        if interface.get("id") != expected_id or interface.get("id") in seen:
            raise ValueError("invalid or duplicate interface id")
        version = interface.get("version")
        if not isinstance(version, str) or not SEMVER.fullmatch(version):
            raise ValueError("invalid interface version")
        if interface.get("consumer") != f"{entry['module']}/{entry['family']}":
            raise ValueError("interface consumer mismatch")
        seen[interface["id"]] = version
    return seen


def _capabilities(data, refs):
    capabilities = data.get("capabilities")
    if not isinstance(capabilities, list) or not capabilities:
        raise ValueError("missing shared capability registry")
    if not isinstance(data.get("consumer_head_sha"), str) or not SHA40.fullmatch(data["consumer_head_sha"]):
        raise ValueError("missing consumer head pin")
    ids = {}
    interfaces = set()
    required_kinds = {"renderer", "editor", "contextual_keyboard", "lab", "feedback", "runtime", "engine"}
    for cap in capabilities:
        if not isinstance(cap, dict) or not isinstance(cap.get("id"), str) or not cap["id"]:
            raise ValueError("invalid capability")
        if cap["id"] in ids:
            raise ValueError("duplicate capability id")
        ids[cap["id"]] = cap
        if not isinstance(cap.get("kind"), str) or not cap["kind"]:
            raise ValueError("missing capability kind")
        if cap.get("status") in FORBIDDEN_STATES:
            raise ValueError("capability status cannot grant acceptance")
        if not isinstance(cap.get("status"), str) or not cap["status"]:
            raise ValueError("missing capability observation status")
        interface = cap.get("interface")
        if interface is None:
            if not (cap["kind"] == "engine" and not cap.get("source_ids")):
                raise ValueError("unversioned capability interface")
        else:
            if (not isinstance(interface, dict) or not isinstance(interface.get("id"), str)
                    or interface["id"] in interfaces
                    or not isinstance(interface.get("version"), str)
                    or not SEMVER.fullmatch(interface["version"])
                    or interface.get("versioning_basis") != "STEM07_INVENTORY_CONTRACT"):
                raise ValueError("invalid or duplicate capability interface")
            interfaces.add(interface["id"])
        source_ids = cap.get("source_ids")
        consumer_ids = cap.get("consumer_ids")
        test_ids = cap.get("test_ids")
        external_ids = cap.get("external_reference_ids")
        if any(not isinstance(x, list) or len(x) != len(set(x)) for x in (source_ids, consumer_ids, test_ids, external_ids)):
            raise ValueError("invalid capability source lists")
        if not set(source_ids) <= refs.keys() or not set(consumer_ids) <= set(source_ids) or not set(test_ids) <= set(source_ids) or not set(external_ids) <= set(source_ids):
            raise ValueError("capability references unknown or unlinked source")
        if not set(consumer_ids) or not set(test_ids):
            if cap["kind"] != "engine":
                raise ValueError("capability lacks consumer or test evidence")
        for source_id in source_ids:
            source = refs[source_id]
            if source["repository"] == "c2melendez/Academia_Play":
                if source["commit"] != data["consumer_head_sha"]:
                    raise ValueError("capability source is not pinned to consumer head")
            elif source["repository"] in PRECISION_LAB:
                if source_id not in external_ids or source.get("usage") != "ADAPT_REFERENCE_ONLY":
                    raise ValueError("external source must be explicitly reference-only")
            else:
                raise ValueError("capability source outside permitted local/external repositories")
        for source_id in external_ids:
            if refs[source_id]["repository"] not in PRECISION_LAB:
                raise ValueError("external reference id does not point to Precision Lab")
        if not isinstance(cap.get("depends_on"), list) or not isinstance(cap.get("consumer_modules"), list):
            raise ValueError("missing capability dependency or consumer modules")
        if not isinstance(cap.get("contract"), dict) or not isinstance(cap.get("limitations"), list) or not cap["limitations"]:
            raise ValueError("missing capability contract or limitations")
    if not required_kinds <= {cap["kind"] for cap in capabilities}:
        raise ValueError("capability registry omits a required library category")
    for cap in capabilities:
        if not set(cap["depends_on"]) <= ids.keys():
            raise ValueError("capability dependency is unresolved")
    # Reject dependency cycles; source/consumer/test edges are terminal evidence nodes.
    visiting, visited = set(), set()
    def visit(cap_id):
        if cap_id in visiting:
            raise ValueError("capability dependency cycle")
        if cap_id in visited:
            return
        visiting.add(cap_id)
        for dependency in ids[cap_id]["depends_on"]:
            visit(dependency)
        visiting.remove(cap_id)
        visited.add(cap_id)
    for cap_id in ids:
        visit(cap_id)
    engine = next(cap for cap in capabilities if cap["kind"] == "engine")
    if engine.get("status") != "NOT_REGISTERED" or engine.get("contract", {}).get("manifest_engine_count") != 0:
        raise ValueError("unregistered engine must remain explicitly unregistered")
    labs = [cap for cap in capabilities if cap["kind"] == "lab"]
    if not any(cap.get("status") == "PILOT_ONLY_UNREGISTERED"
               and cap.get("contract", {}).get("training_only") is True
               and cap.get("contract", {}).get("manifest_labs_registered") is False
               and cap.get("contract", {}).get("academic_acceptance") is False for cap in labs):
        raise ValueError("pilot labs cannot be promoted to product acceptance")
    feedback = [cap for cap in capabilities if cap["kind"] == "feedback"]
    if not any(cap.get("contract", {}).get("training_only") is True
               and cap.get("contract", {}).get("exam_help") is False for cap in feedback):
        raise ValueError("feedback must remain unavailable as exam help")
    runtime = [cap for cap in capabilities if cap["kind"] == "runtime"]
    if not any(cap.get("contract", {}).get("loopback_only") is True
               and cap.get("contract", {}).get("sqlite_disposable") is True
               and cap.get("contract", {}).get("supabase_paused") is True for cap in runtime):
        raise ValueError("runtime boundary changed")
    if data.get("constraints", {}).get("pass") is not False or data.get("constraints", {}).get("product_acceptance") is not False:
        raise ValueError("inventory cannot grant PASS or product acceptance")
    if data.get("constraints", {}).get("redistribution_authorized") is not False or data.get("constraints", {}).get("certification_transfer") is not False:
        raise ValueError("inventory cannot transfer rights or certification")
    return ids


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("invalid inventory object")
    schema_version = data.get("schema_version")
    if data.get("course") != "unah-mm110":
        raise ValueError("unsupported course")
    if schema_version == 1:
        if data.get("status") != "STATIC_INVENTORY_REVIEW":
            raise ValueError("unsupported legacy inventory status")
    elif schema_version == 2:
        if data.get("status") != "STATIC_SHARED_CAPABILITY_INVENTORY_REVIEW":
            raise ValueError("unsupported capability inventory status")
    else:
        raise ValueError("unsupported inventory schema")
    sources = data.get("sources")
    entries = data.get("entries")
    if not isinstance(sources, list) or not isinstance(entries, list):
        raise ValueError("invalid sources or entries collection")
    refs = {}
    pinned_locations = set()
    for source in sources:
        if not isinstance(source, dict):
            raise ValueError("invalid pinned source")
        source_id=source.get("id")
        repository=source.get("repository")
        path=source.get("path")
        if (not isinstance(source_id,str) or not source_id or source_id in refs
                or repository not in REPOS
                or not isinstance(path,str) or not path
                or any(not isinstance(source.get(k), str) or not SHA40.fullmatch(source[k]) for k in ("commit", "blob"))):
            raise ValueError("invalid or duplicate pinned source")
        if any(part in ("", ".", "..") for part in path.split("/")):
            raise ValueError("invalid source path")
        location = (repository, source["commit"], path)
        if location in pinned_locations:
            raise ValueError("duplicate pinned source location")
        pinned_locations.add(location)
        refs[source_id] = source
    _license_review(data)
    _precision_provenance(data, data["sources"])
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("invalid inventory entry")
        family = entry.get("family")
        module = entry.get("module")
        if family not in FAMILIES or family in seen or module != ("M0" if family == "F01" else "M1"):
            raise ValueError("invalid family/module coverage")
        seen.add(family)
        ids = entry.get("source_ids")
        if not isinstance(ids,list) or not ids or len(set(ids)) != len(ids) or not set(ids) <= refs.keys():
            raise ValueError("missing or invalid source reference")
        if not any(refs[source_id]["repository"] == "c2melendez/Academia_Play" for source_id in ids):
            raise ValueError("missing local contract")
        limits=entry.get("limits")
        if entry.get("decision") not in ("ADAPT", "REUSE_LOCAL") or entry.get("certification_transfer") is not False or not isinstance(limits,str) or not limits.strip():
            raise ValueError("unapproved transfer or missing limits")
        if entry["decision"] == "REUSE_LOCAL" and any(refs[source_id]["repository"] != "c2melendez/Academia_Play" for source_id in ids):
            raise ValueError("external reuse requires adaptation review")
    if seen != FAMILIES:
        raise ValueError("incomplete family coverage")
    _interfaces(data)
    if schema_version == 2:
        _capabilities(data, refs)
        registry_tests = data.get("registry_test_ids")
        if (not isinstance(registry_tests, list) or not registry_tests
                or len(registry_tests) != len(set(registry_tests))
                or not set(registry_tests) <= refs.keys()
                or any(refs[x]["repository"] != "c2melendez/Academia_Play" or "test_" not in refs[x]["path"] for x in registry_tests)):
            raise ValueError("invalid registry test references")
    return sorted(seen)


def capability_graph(data):
    if data.get("schema_version") != 2:
        return {"complete": False, "status": "LEGACY_SCHEMA_V1", "nodes": [], "edges": [], "node_count": 0, "edge_count": 0, "sha256": None}
    caps = data["capabilities"]
    nodes, edges = [], []
    for cap in caps:
        cap_node = "capability:" + cap["id"]
        nodes.append({"id": cap_node, "kind": "capability"})
        for source_id in cap["source_ids"]:
            source = next(s for s in data["sources"] if s["id"] == source_id)
            source_node = "source:" + source_id
            if not any(n["id"] == source_node for n in nodes):
                nodes.append({"id": source_node, "kind": "source", "repository": source["repository"], "path": source["path"], "commit": source["commit"], "blob": source["blob"], "usage": source.get("usage")})
            edges.append({"from": cap_node, "to": source_node, "relation": "uses"})
        for dependency in cap["depends_on"]:
            edges.append({"from": cap_node, "to": "capability:" + dependency, "relation": "depends_on"})
        for consumer_id in cap["consumer_ids"]:
            edges.append({"from": cap_node, "to": "source:" + consumer_id, "relation": "consumed_by"})
        for test_id in cap["test_ids"]:
            edges.append({"from": cap_node, "to": "source:" + test_id, "relation": "verified_by"})
    graph = {"complete": True, "status": "CANDIDATE_GRAPH_COMPLETE", "nodes": sorted(nodes, key=lambda x: x["id"]), "edges": sorted(edges, key=lambda x: (x["from"], x["relation"], x["to"]))}
    graph["node_count"] = len(graph["nodes"])
    graph["edge_count"] = len(graph["edges"])
    canonical = json.dumps({"nodes": graph["nodes"], "edges": graph["edges"]}, sort_keys=True, separators=(",", ":")).encode("utf-8")
    graph["sha256"] = hashlib.sha256(canonical).hexdigest()
    return graph


def summarize(data, inventory_blob=None, validator_blob=None):
    families = validate(data)
    graph = capability_graph(data)
    capabilities = data.get("capabilities", [])
    return {
        "schema_version": data["schema_version"],
        "inventory_status": data["status"],
        "scope": data.get("scope"),
        "consumer_head_sha": data.get("consumer_head_sha"),
        "families": families,
        "interface_versions": _interfaces(data),
        "entry_count": len(data["entries"]),
        "source_count": len(data["sources"]),
        "capability_count": len(capabilities),
        "capability_kinds": sorted({cap["kind"] for cap in capabilities}),
        "capability_interfaces": {cap["id"]: cap["interface"] for cap in capabilities},
        "capability_graph": graph,
        "capability_graph_sha256": graph["sha256"],
        "capability_evidence_status": data.get("capability_evidence_status", "LEGACY_SCHEMA_V1"),
        "registry_test_ids": data.get("registry_test_ids", []),
        "constraints": data.get("constraints", {}),
        "inventory_blob": inventory_blob,
        "validator_blob": validator_blob,
        "precision_lab_provenance": data.get("precision_lab_provenance"),
        "license_statuses": {repo: row["status"] for repo, row in _license_review(data).items()},
        "certification_transfer": False,
        "redistribution_authorized": False,
        "reuse_authorized": False,
        "product_acceptance": False,
        "pass": False,
    }


def load_inventory():
    data = json.loads(INVENTORY.read_text(encoding="utf-8"))
    validate(data)
    return data


if __name__ == "__main__":
    print(json.dumps(summarize(load_inventory()), sort_keys=True))
