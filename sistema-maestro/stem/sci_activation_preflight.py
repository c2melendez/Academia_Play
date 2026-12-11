"""Read-only STEM §10 compatibility evidence for the two SCI consumers."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

from implementation_audit import (
    AuditReads, MASTER, PACE, REPOS, SCI_MANDATE_BLOB, SCI_MANDATE_PATH,
    SCI_PROMPT, get_json, head, read_text, resolve_science,
)

PIN = "372cce2ff1d16cc8c06756ad954c654c74bf1dcf"
V2_MASTER = "sistema-maestro/stem/v2/PROMPT_MAESTRO.md"
V2_SCI = "sistema-maestro/stem/v2/PROMPT_SCI.md"
V2_HASHES = {
    V2_MASTER: "9cbac8f2fe3aeb3eb480944bdc114b25ba06759e3b6ba7869f163a86a35a44a8",
    V2_SCI: "c03cace8212dcc4aff16b69976946ec255a7113cec1ae5732ad43ecd08044088",
}
PULLS = {"LITE": 146, "PLUS": 85}
ALLOWED_CHANGES = {SCI_PROMPT, SCI_MANDATE_PATH}
URL = f"https://github.com/{REPOS['AP']}/blob/{PIN}/"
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
    for path in (V2_MASTER, V2_SCI, PACE):
        require(entry.count(URL + path) == 1, f"Missing or duplicate pinned link: {path}")
    require(set(changes) == ALLOWED_CHANGES, "Candidate changes scientific controls or is incomplete")


def negative_controls(active_blob, frozen, local, entry, changes):
    samples = (
        ("authority_changed", ("0" * 40, frozen, local, entry, changes)),
        ("normative_content_changed", (active_blob, frozen, local.replace("M1–M6", "M1–M5"), entry, changes)),
        ("candidate_guard_removed", (active_blob, frozen, local, entry.removeprefix("**"), changes)),
        ("foreign_pin", (active_blob, frozen, local, entry.replace(PIN, "0" * 40), changes)),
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

    consumers = {}
    for member, number in PULLS.items():
        repo = REPOS[member]
        branch = resolve_science(get, repo, "main")
        base = head(get, repo, branch)
        _, active_blob = read_text(get, repo, base, SCI_MANDATE_PATH)
        pr = get(repo, f"pulls/{number}")
        require(
            pr["state"] == "open" and pr["base"]["ref"] == branch
            and pr["head"]["repo"]["full_name"] == repo,
            f"Unexpected migration PR identity: {repo}",
        )
        candidate = pr["head"]["sha"]
        local, local_blob = read_text(get, repo, candidate, SCI_MANDATE_PATH)
        entry, entry_blob = read_text(get, repo, candidate, SCI_PROMPT)
        comparison = get(repo, f"compare/{base}...{candidate}")
        require(comparison["base_commit"]["sha"] == base, "Wrong comparison base")
        files = comparison["files"]
        require(len(files) == len({f["filename"] for f in files}), "Ambiguous changed paths")
        changes = {f["filename"] for f in files}
        frozen = pins[V2_SCI]["content"]
        validate_candidate(active_blob, frozen, local, entry, changes)
        consumers[member] = {
            "repo": repo, "branch": branch, "canonical_sha": base,
            "candidate_sha": candidate, "pr": number, "active_authority_blob": active_blob,
            "candidate_mandate_blob": local_blob, "candidate_entry_blob": entry_blob,
            "candidate_changed_paths": sorted(changes),
            "negative_controls": negative_controls(active_blob, frozen, local, entry, changes),
        }

    return {
        "status": "CANDIDATE_COMPATIBILITY_VERIFIED",
        "active_authority": "SCI v1.3",
        "activation": "PENDING_FORMAL_DECISION_AND_POST_INTEGRATION_EVIDENCE",
        "authority": "STEM_DIAGNOSTIC_ONLY",
        "workflow_checkout": os.environ.get("GITHUB_SHA"),
        "run": os.environ.get("GITHUB_RUN_ID"),
        "attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "coordinator_main_sha": main_sha, "pinned_revision": PIN,
        "pins": {path: {key: value for key, value in evidence.items() if key != "content"} for path, evidence in pins.items()},
        "consumers": consumers,
        "reader_scope": {
            "existing_implementation_audit": "The live v1.3 identity and existing master/pace reader remain effective",
            "remaining": ["review compatibility of active readers", "demonstrate SAC in actual selection and continuity", "obtain formal SCI authority", "verify each canonical consumer after integration"],
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    record = preflight(get_json)
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: record[key] for key in ("status", "active_authority", "activation", "consumers")}))


if __name__ == "__main__":
    main()
