"""Advisory recovery from independently observed skills, not access or mastery.
Mapping is a candidate operationalization of approved foundation/bridge clauses.
No inferred learner deficit from a missing observation; no exam disclosure.
"""
import json
from urllib.parse import quote
from pathlib import Path
SPEC=json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_PREREQUISITE_SUPPORT.json").read_text(encoding="utf8"))
TARGETS=SPEC["targets"]
MODULES={t["target"]:t["module_id"] for t in TARGETS}

def recommendation(edge,views,foundation_options,probes=None):
    if edge.get("probe_group"):
        group=edge["probe_group"]
        report=(probes or {}).get(group)
        state=report["state"] if report else "DIRECT_EVIDENCE_UNAVAILABLE"
        action="NONE" if state=="OBSERVED" else "DIRECT_PROBE" if state in ("NOT_OBSERVED","REVIEW_AFTER_ATTEMPT") else "REVIEW_ONLY"
        return {**edge,"state":state,"action":action,"href":None if action=="NONE" else "/diagnostico#"+group,
                "components":report["components"] if report else []}
    source,skill=edge["source"],edge["skill"]
    view=views.get(source,{})
    c=view.get("coverage",view.get("subskill_coverage",{}))
    href="/f01" if source=="F01" else "/m1#"+source if MODULES[source]=="M1" else "/"+MODULES[source].lower()+"-"+source.lower()
    if skill is None or skill not in c.get("required",[]):
        state="DIRECT_EVIDENCE_UNAVAILABLE"
    elif skill in c.get("observed",[]):
        state="OBSERVED"
    elif skill in c.get("exhausted",[]):
        state="EXHAUSTED"
    elif skill in c.get("review_after_attempt",[]):
        state="REVIEW_AFTER_ATTEMPT"
    else:
        state="NOT_OBSERVED"
    action="NONE" if state=="OBSERVED" else "REVIEW_ONLY" if state in ("EXHAUSTED","DIRECT_EVIDENCE_UNAVAILABLE") else "PRACTICE"
    if action!="NONE":
        if source=="F01" and skill in foundation_options:
            item=foundation_options[skill]
            if item and action=="PRACTICE":
                href+="#"+item
            else:
                action="REVIEW_ONLY"
        elif source=="F01":
            action="REVIEW_ONLY"
            href+="#tutor" if skill=="inverse" else ""
        elif state=="DIRECT_EVIDENCE_UNAVAILABLE":
            action="REVIEW_ONLY"
        elif view.get("status") not in ("COMPLETE","EVIDENCE_COLLECTED") and action=="PRACTICE":
            action="REVIEW_THEN_ROUTE"
        else:
            if action=="PRACTICE":
                action="TARGETED_COVERAGE"
                href+=("/" if int(source[1:])<8 else "#")+quote(skill,safe="")
    return {**edge,"state":state,"action":action,"href":href if action!="NONE" else None}

def dependency_map(targets):
    """Project the approved advisory support links, not access requirements.
    Self-support and local direct probes are not inter-family dependencies.
    Multiple subskills between the same families form one graph edge.
    """
    ids={t["target"] for t in targets}
    if len(ids)!=len(targets):raise ValueError("duplicate family")
    incoming={f:set() for f in ids}
    outgoing={f:set() for f in ids}
    for t in targets:
        family=t["target"]
        for e in t["supports"]:
            source=e["source"]
            if source not in ids:raise ValueError("unknown support family")
            if source==family or e.get("probe_group"):continue
            incoming[family].add(source)
            outgoing[source].add(family)
    def reach(start,graph):
        seen=set();pending=list(graph[start])
        while pending:
            node=pending.pop()
            if node==start:raise ValueError("circular advisory dependency")
            if node not in seen:
                seen.add(node);pending.extend(graph[node])
        return sorted(seen)
    return {"authority":"ADVISORY_ONLY","families":len(ids),
            "unique_links":sum(len(v) for v in outgoing.values()),
            "by_family":{f:{"direct_foundations":sorted(incoming[f]),
                            "direct_dependents":sorted(outgoing[f]),
                            "reachable_foundations":reach(f,incoming),
                            "reachable_dependents":reach(f,outgoing)}
                         for f in sorted(ids)}}

def review_priorities(targets,graph):
    """Deduplicate the same observed support across target families.
    Separate actual review-after-attempt from unobserved checks and review-only
    options. Reach is structural context, not evidence of downstream deficits.
    """
    groups={"REVIEW_AFTER_ATTEMPT":[],"CHECK_NOT_OBSERVED":[],"REVIEW_ONLY":[]}
    unique={}
    for t in targets:
        for e in t["supports"]:
            if e["state"]=="OBSERVED" or not e["href"]:continue
            key=(e["source"],e["skill"],e.get("probe_group"))
            candidate={"source":e["source"],"skill":e["skill"],"probe_group":e.get("probe_group"),
                       "state":e["state"],"action":e["action"],"href":e["href"]}
            if key not in unique:unique[key]=(candidate,set())
            entry,related=unique[key]
            if entry!=candidate:raise ValueError("inconsistent support observation")
            related.add(t["target"])
    for entry,related in unique.values():
        state=entry["state"]
        if entry["action"]=="REVIEW_ONLY":bucket="REVIEW_ONLY"
        elif state=="REVIEW_AFTER_ATTEMPT":bucket="REVIEW_AFTER_ATTEMPT"
        elif state=="NOT_OBSERVED":bucket="CHECK_NOT_OBSERVED"
        else:continue
        entry={**entry,"targets":sorted(related),"target_count":len(related),
               "family_reach":len(graph["by_family"][entry["source"]]["reachable_dependents"])}
        groups[bucket].append(entry)
    for rows in groups.values():
        rows.sort(key=lambda e:(-e["target_count"],-e["family_reach"],e["source"],
                                e["skill"] or "",e["probe_group"] or ""))
    return {"authority":"ADVISORY_ONLY","groups":groups}

def recovery_plan(views,foundation_options,probes=None):
    graph=dependency_map(TARGETS)
    targets=[{"target":t["target"],"module_id":t["module_id"],"title":t["title"],
              "supports":[recommendation(e,views,foundation_options,probes)
                          for e in t["supports"]]} for t in TARGETS]
    return {"scope":SPEC["scope"],"authority":"ADVISORY_ONLY",
            "dependency_map":graph,"targets":targets,
            "review_priorities":review_priorities(targets,graph)}
