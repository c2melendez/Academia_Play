"""Validate the scoped reuse inventory, not a certification decision."""
import json
import re
from pathlib import Path
INVENTORY=Path(__file__).with_name("mm110-reuse-inventory.json")
FAMILIES={f"F{i:02d}" for i in range(1,8)}
REPOS={"c2melendez/Academia_Play","c2melendez/desafio-gramatical","c2melendez/precision-lab-lite","c2melendez/precision-lab-plus"}
PRECISION_LAB={"c2melendez/precision-lab-lite","c2melendez/precision-lab-plus"}
LICENSE_STATUSES={"UNDECLARED_RESTRICTED","LICENSED_REVIEWED"}
SEMVER=re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")

def _license_review(data):
    review=data.get("license_review")
    if not isinstance(review,dict) or review.get("scope")!="NO_NEW_REDISTRIBUTION_WITHOUT_ASSET_RIGHTS_REVIEW":
        raise ValueError("missing license review scope")
    rows=review.get("repositories")
    if not isinstance(rows,dict) or not rows:
        raise ValueError("missing license review repositories")
    for repo,row in rows.items():
        if repo not in REPOS or not isinstance(row,dict):
            raise ValueError("invalid license review repository")
        if row.get("status") not in LICENSE_STATUSES:
            raise ValueError("invalid license status")
        if type(row.get("redistribution_authorized")) is not bool:
            raise ValueError("invalid redistribution authorization")
        if row["status"]=="UNDECLARED_RESTRICTED" and row["redistribution_authorized"] is not False:
            raise ValueError("redistribution unauthorized without license")
        if row["redistribution_authorized"] and not row.get("provider_spdx"):
            raise ValueError("redistribution unauthorized without declared license")
    if not rows.keys() >= REPOS:
        raise ValueError("incomplete license review coverage")
    return rows

def _precision_provenance(data,sources):
    block=data.get("precision_lab_provenance")
    if (not isinstance(block,dict) or block.get("authority")!="PROVENANCE_ONLY_NO_PASS_NO_REDISTRIBUTION"
            or block.get("certification_transfer") is not False):
        raise ValueError("invalid Precision Lab provenance authority")
    rows=block.get("repositories")
    if not isinstance(rows,dict):
        raise ValueError("missing Precision Lab provenance")
    used={s["repository"] for s in sources if s["repository"] in PRECISION_LAB}
    if set(rows)!=used:
        raise ValueError("Precision Lab provenance coverage mismatch")
    licenses=_license_review(data)
    for repo in used:
        row=rows[repo]
        if (not isinstance(row,dict) or row.get("status")!="PINNED_PUBLIC_SOURCE_REVIEWED"
                or row.get("license_status")!=licenses[repo]["status"]
                or not isinstance(row.get("usage"),str) or not row["usage"].strip()):
            raise ValueError("incomplete Precision Lab provenance")
    for s in sources:
        if s["repository"] in PRECISION_LAB and rows[s["repository"]].get("commit")!=s["commit"]:
            raise ValueError("Precision Lab provenance commit mismatch")
    return rows

def _interfaces(data):
    seen={}
    for e in data["entries"]:
        interface=e.get("interface")
        if not isinstance(interface,dict):
            raise ValueError("missing interface version")
        expected_id=f"mm110-{e['family'].lower()}-reuse"
        if interface.get("id")!=expected_id or interface.get("id") in seen:
            raise ValueError("invalid or duplicate interface id")
        version=interface.get("version")
        if not isinstance(version,str) or not SEMVER.fullmatch(version):
            raise ValueError("invalid interface version")
        if interface.get("consumer")!=f"{e['module']}/{e['family']}":
            raise ValueError("interface consumer mismatch")
        seen[interface["id"]]=version
    return seen

def validate(data):
    if data["schema_version"]!=1 or data["course"]!="unah-mm110" or data["status"]!="STATIC_INVENTORY_REVIEW":
        raise ValueError("unsupported inventory or claimed approval")
    refs={}
    pinned_locations=set()
    for s in data["sources"]:
        if s["id"] in refs or s["repository"] not in REPOS or any(not re.fullmatch(r"[0-9a-f]{40}",s[k]) for k in ("commit","blob")):
            raise ValueError("invalid or duplicate pinned source")
        if any(part in ("", ".", "..") for part in s["path"].split("/")):
            raise ValueError("invalid source path")
        # A different label for the same immutable object would make a reuse
        # inventory look broader without adding an independent input.
        location=(s["repository"],s["commit"],s["path"])
        if location in pinned_locations:
            raise ValueError("duplicate pinned source location")
        pinned_locations.add(location)
        refs[s["id"]]=s
    _license_review(data)
    _precision_provenance(data,data["sources"])
    seen=set()
    for e in data["entries"]:
        family=e["family"]
        if family not in FAMILIES or family in seen or e["module"]!=("M0" if family=="F01" else "M1"):
            raise ValueError("invalid family/module coverage")
        seen.add(family)
        ids=e["source_ids"]
        if not ids or len(set(ids))!=len(ids) or not set(ids)<=refs.keys():
            raise ValueError("missing or invalid source reference")
        if not any(refs[i]["repository"]=="c2melendez/Academia_Play" for i in ids):
            raise ValueError("missing local contract")
        if e["decision"] not in ("ADAPT","REUSE_LOCAL") or e["certification_transfer"] is not False or not e["limits"].strip():
            raise ValueError("unapproved transfer or missing limits")
        if e["decision"]=="REUSE_LOCAL" and any(refs[i]["repository"]!="c2melendez/Academia_Play" for i in ids):
            raise ValueError("external reuse requires adaptation review")
    if seen!=FAMILIES:
        raise ValueError("incomplete family coverage")
    _interfaces(data)
    return sorted(seen)

def summarize(data):
    families=validate(data)
    return {"families":families,"certification_transfer":False,
            "interface_versions":_interfaces(data),
            "license_statuses":{r:v["status"] for r,v in _license_review(data).items()},
            "redistribution_authorized":False}
if __name__=="__main__":
    print(json.dumps(summarize(json.loads(INVENTORY.read_text(encoding="utf-8")))))
