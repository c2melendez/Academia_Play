"""STEM-08: read-only pace diagnosis from reviewed local ledger projections.
No claim of authenticating source logs, authorizing REUSE or granting PASS.
Input: {"windows":[...]} with nonoverlapping observations per member/scope.
"""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from statistics import median

MEMBERS = {
    "SCI": ("c2melendez/precision-lab-lite", "c2melendez/precision-lab-plus"),
    "ADM": ("c2melendez/desafio-gramatical", "c2melendez/academia-paa-phuma"),
    "UNI": ("c2melendez/Academia_Play",),
}
HEX = re.compile(r"[0-9a-f]{64}")
SHA = re.compile(r"[0-9a-f]{40}")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def when(value):
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(d.tzinfo is not None, "timezone required")
    return d

def ids(values):
    require(isinstance(values, list) and all(isinstance(x, str) and x.strip() for x in values), "invalid IDs")
    require(len(set(values)) == len(values), "duplicate IDs")
    return set(values)

def normalize(w):
    line, repo = w["line"], w["repository"]
    require(repo in MEMBERS.get(line, ()), "unknown member")
    for field in ("scope", "criterion", "evidence_ref"):
        require(isinstance(w[field], str) and bool(w[field].strip()), "missing " + field)
    for field in ("before_sha", "after_sha"):
        require(bool(SHA.fullmatch(w[field])), "invalid checkout SHA")
    require(bool(HEX.fullmatch(w["cohort_sha256"])), "invalid cohort hash")
    require(w["source_kind"] == "REVIEWED_LOCAL_LEDGER", "not a reviewed ledger projection")
    require(type(w["denominator"]) is int and w["denominator"] > 0, "invalid denominator")
    before, after = ids(w["accepted_before"]), ids(w["accepted_after"])
    require(len(before | after) <= w["denominator"], "IDs exceed fixed cohort")
    start, end = when(w["start"]), when(w["end"])
    hours = (end - start).total_seconds() / 3600
    require(hours > 0, "invalid interval")
    active = w.get("active_hours")
    require(active is None or (type(active) in (float, int) and 0 < active <= hours), "invalid active time")
    added, revoked = len(after - before), len(before - after)
    return {**w, "_start": start, "_end": end, "_before": before, "_after": after,
            "wall_hours": hours, "added": added, "revoked": revoked, "net": added - revoked,
            "rate_wall": (added - revoked) / hours, "rate_active": None if active is None else (added - revoked)/active,
            "coverage": len(after)/w["denominator"]}

def summarize(data):
    require(isinstance(data.get("windows"), list), "missing windows")
    groups = {}
    for raw in data["windows"]:
        w = normalize(raw)
        groups.setdefault((w["line"], w["scope"], w["repository"], w["criterion"]), []).append(w)
    reports, latest = [], {}
    for (line, scope, repo, criterion), rows in sorted(groups.items()):
        rows.sort(key=lambda w: w["_start"])
        # Fixed cohort identity must remain consistent across observation gaps.
        cohort_members = {}
        for row in rows:
            digest = row["cohort_sha256"]
            denominator, members = cohort_members.setdefault(
                digest, (row["denominator"], set()))
            require(denominator == row["denominator"], "contradictory fixed cohort denominator")
            members.update(row["_before"] | row["_after"])
            require(len(members) <= denominator, "observed IDs exceed fixed cohort across windows")
        for a, b in zip(rows, rows[1:]):
            require(a["_end"] <= b["_start"], "overlapping windows")
            if (a["cohort_sha256"], a["denominator"]) == (b["cohort_sha256"], b["denominator"]) and a["_end"] == b["_start"]:
                require(a["_after"] == b["_before"], "discontinuous ledger projection")
                require(a["after_sha"] == b["before_sha"], "contradictory boundary checkout")
        last = rows[-1]
        # Only adjacent authenticated observations form a comparison chain.
        # A gap may conceal accepted/revoked IDs; it is not a zero-progress window.
        comparable = [last]
        history_boundary = "START_OF_HISTORY"
        for row in reversed(rows[:-1]):
            newer = comparable[-1]
            if (row["cohort_sha256"], row["denominator"]) != (last["cohort_sha256"], last["denominator"]):
                history_boundary = "COHORT_CHANGED"
                break
            if row["_end"] != newer["_start"]:
                history_boundary = "UNOBSERVED_INTERVAL"
                break
            comparable.append(row)
        comparable.reverse()
        # Select the last three positive windows within the same uninterrupted
        # cohort. A zero/negative window is a diagnostic signal, not a reason
        # to erase the historical positive baseline. Never cross a gap.
        prior = [r for r in comparable[:-1] if r["net"] > 0][-3:]
        rate_key = "rate_active" if all(r["rate_active"] is not None for r in [*prior, last]) else "rate_wall"
        basis = median([r[rate_key] for r in prior]) if len(prior) == 3 else None
        signals = []
        if len(comparable)>=2 and all(r["net"]<=0 for r in comparable[-2:]) and last["coverage"]<1:
            signals.append("STALLED")
        if basis is not None and last[rate_key] < .7*basis and last["coverage"]<1:
            signals.append("BELOW_BASELINE")
        if last["revoked"]>0:
            signals.append("REVOCATION")
        decision = "DIAGNOSE" if signals else "COMPLETE_COHORT" if last["coverage"]==1 else "MEASURE" if basis is None else "CONTINUE"
        report = {k:last[k] for k in ("line","scope","repository","criterion","cohort_sha256","denominator","before_sha","after_sha","start","end","evidence_ref","added","revoked","net","coverage","wall_hours","rate_wall","rate_active")}
        report.update(baseline=basis, rate_basis=rate_key, signals=signals, decision=decision,
                      comparable_windows=len(comparable), history_boundary=history_boundary,
                      accepted_count=len(last["_after"]),
                      remaining_in_cohort=last["denominator"]-len(last["_after"]))
        reports.append(report)
        latest[(line,scope,criterion,repo)] = last
    pairs = []
    for line,scope,criterion in sorted({k[:3] for k in latest if k[0]!="UNI"}):
        members = MEMBERS[line]
        w = [latest.get((line,scope,criterion,r)) for r in members]
        if any(x is None for x in w):
            pairs.append({"line":line,"scope":scope,"criterion":criterion,"decision":"MEASURE_MISSING_MEMBER"})
            continue
        # Scope/criterion and shared map are explicitly reviewed by the caller.
        if not (w[0].get("mapping_sha256") and w[0].get("mapping_sha256")==w[1].get("mapping_sha256")
                and HEX.fullmatch(w[0]["mapping_sha256"])
                and w[0]["_end"]==w[1]["_end"]):
            pairs.append({"line":line,"scope":scope,"criterion":criterion,"decision":"REVIEW_MAPPING_OR_TIME"})
            continue
        gap=abs(w[0]["coverage"]-w[1]["coverage"])
        pairs.append({"line":line,"scope":scope,"criterion":criterion,"coverage_floor":min(x["coverage"] for x in w),
                      "gap":gap,"decision":"PRIORITIZE_LAGGING" if gap>.2+1e-12 else "CONTINUE_PAIR",
                      "lagging":min(w,key=lambda x:x["coverage"])["repository"] if gap>.2+1e-12 else None})
    return {"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE", "members":reports,"pairs":pairs,
            "decision":"MEASURE" if not reports else "REVIEW_SIGNALS",
            "sac":sac_from_pace(reports,pairs,data.get("causal_projections",[]))}


# SAC is a stateless recommendation on reviewed inputs, not an adjudicator or dispatcher.
def sac_action(case):
    require(isinstance(case, dict), "invalid SAC case")
    require(case.get("source_kind") == "REVIEWED_CAUSAL_PROJECTION", "unreviewed SAC projection")
    require(isinstance(case.get("scope"), str) and case["scope"].strip(), "missing scope")
    def flag(k):
        require(type(case.get(k)) is bool, "missing boolean " + k)
        return case[k]
    material = flag("material_insufficiency")
    independent = flag("independent_work")
    auth = flag("authorized")
    cause = case.get("cause_state")
    states = {"UNKNOWN","NEW","DETECTADA","ABIERTA","CORREGIDA_CANDIDATA","INTEGRADA",
              "VERIFICADA_EN_ALCANCE","MITIGADA","SUPERADA","RECURRENTE"}
    require(cause in states, "invalid cause state")
    # Even a nonmaterial reviewed projection cannot introduce a fabricated
    # outcome token and silently obtain CONTINUE.
    allowed_outcomes={"NOT_EXECUTED","PENDING","REGRESSION","INSUFFICIENT","FAVORABLE"}
    if "outcome" in case:
        require(case["outcome"] in allowed_outcomes, "invalid outcome")
    def result(action):
        return {"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
                "scope":case["scope"],"action":action,"continue_independent":independent}
    # A reviewed regression is itself material; a false shortfall flag
    # must not erase it before authority and evidence checks.
    if not material and case.get("outcome") != "REGRESSION":
        return result("CONTINUE")
    def ref(k):
        return isinstance(case.get(k),str) and bool(case[k].strip())
    if not flag("reviewed_cause_evidence") or not ref("cause_evidence_ref"):
        return result("INVESTIGATE")
    if cause == "SUPERADA":
        return result("REOPEN_AND_INVESTIGATE")
    if not auth:
        return result("ESCALATE_RESERVED_DECISION" if ref("owner_decision_ref") else "REVIEW_AUTHORITY")
    # Preserve the existing exclusive-writer obligation before considering
    # regression dispatch; an active equivalent intervention is recovered.
    if flag("active_equivalent_intervention"):
        return result("RECOVER_EXISTING")
    if cause in {"CORREGIDA_CANDIDATA", "INTEGRADA"} and case.get("outcome") == "REGRESSION":
        return result("REVERT_AND_DIAGNOSE")
    if cause == "CORREGIDA_CANDIDATA":
        return result("VERIFY_CANDIDATE")
    if cause == "INTEGRADA":
        return result("VERIFY_CONSUMPTION")
    if cause == "UNKNOWN":
        return result("INVESTIGATE")
    outcome=case.get("outcome")
    require(outcome in {"NOT_EXECUTED","PENDING","REGRESSION","INSUFFICIENT","FAVORABLE"}, "invalid outcome")
    if outcome == "REGRESSION":
        return result("REVERT_AND_DIAGNOSE")
    if outcome == "PENDING":
        return result("VERIFY_OUTCOME")
    if outcome == "FAVORABLE":
        if not (flag("no_regression_verified") and flag("comparison_verified")
                and ref("comparison_ref") and ref("regression_ref")):
            return result("VERIFY_OUTCOME")
        if not flag("feedback_consumed") or not ref("feedback_ref"):
            return result("APPLY_FEEDBACK")
        return result("CONTINUE")
    if flag("alternatives_exhausted"):
        # An assertion of exhaustion is insufficient: a reviewed residual,
        # alternatives and actual attempt receipts must be available.
        refs=case.get("attempt_refs",[])
        require(isinstance(refs,list) and all(isinstance(x,str) and x.strip() for x in refs)
                and len(set(refs))==len(refs), "invalid attempt references")
        if (outcome=="INSUFFICIENT" and refs and flag("alternatives_reviewed")
                and flag("residual_verified") and flag("owner_decision_identified")
                and ref("alternatives_ref") and ref("residual_ref") and ref("owner_decision_ref")):
            return result("ESCALATE_EXHAUSTED")
        return result("INVESTIGATE_ALTERNATIVES")
    return result("INTERVENE" if outcome=="NOT_EXECUTED" else "CHANGE_METHOD")


def sac_from_pace(reports, pairs, projections):
    """Bind advisory causal decisions to exact latest observed scope.
    Never authenticate an asserted reference or authorize a dispatch.
    A stale or missing causal projection cannot silence a measured signal.
    """
    require(isinstance(projections,list), "invalid causal projections")
    fields=("line","repository","scope","criterion","cohort_sha256","before_sha","after_sha","start","end","evidence_ref")
    def key(row):
        require(isinstance(row,dict) and all(isinstance(row.get(k),str) and row[k].strip() for k in fields),
                "incomplete causal projection identity")
        return tuple(row[k] for k in fields)
    index={}
    for projection in projections:
        identity=key(projection)
        require(identity not in index,"duplicate causal projection")
        index[identity]=projection
    rows=[]
    identities={key(report) for report in reports}
    require(len(identities)==len(reports),"duplicate measured report identity")
    require(set(index)<=identities,"stale or unmatched causal projection")
    for report in reports:
        identity=key(report)
        case=index.get(identity)
        signals=list(report["signals"])
        if any(p.get("decision")=="PRIORITIZE_LAGGING" and p.get("lagging")==report["repository"]
               and (p["line"],p["scope"],p["criterion"])==(report["line"],report["scope"],report["criterion"])
               for p in pairs):
            signals.append("BILATERAL_LAG")
        if case is None:
            action="INVESTIGATE" if signals else ("MEASURE_AND_CONTINUE" if report["decision"]=="MEASURE" else "CONTINUE")
            independent=None  # eligibility must be recovered from native state
        else:
            # A projection may expose an operational shortfall before the
            # statistical threshold; it may not suppress observed signals.
            require(type(case.get("material_insufficiency")) is bool,"missing boolean material_insufficiency")
            projected={**case,"material_insufficiency":bool(signals) or case["material_insufficiency"]}
            decision=sac_action(projected)
            action=decision["action"]
            independent=decision["continue_independent"]
            if signals and action=="CONTINUE":
                action="REOPEN_AND_INVESTIGATE"
            elif action=="CONTINUE" and report["decision"]=="MEASURE":
                action="MEASURE_AND_CONTINUE"
        rows.append({**dict(zip(fields,identity)),"signals":signals,"action":action,
                     "continue_independent":independent,
                     "authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"})
    return rows

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations",type=Path)
    parser.add_argument("--sac",action="store_true",help="reviewed causal projection, diagnostic only")
    args=parser.parse_args()
    data=json.loads(args.observations.read_text(encoding="utf-8"))
    print(json.dumps(sac_action(data) if args.sac else summarize(data),indent=2))
