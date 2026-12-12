"""F28: exact contextual inequality models, independent of answer keys.

The authored stimulus supplies structured constraints, physical domain and unit.
The learner must reconstruct the model, not merely return the same feasible set.
Integer answers are inclusive ranges a:b separated by ';', or 'vacio'.
"""
import json
import re
from fractions import Fraction
from math import ceil, floor
from mm110_f01_oracle import Invalid, Budget, Verdict, normalize
from mm110_rational_checks import _guard
from mm110_interval_checks import parse, intersection, canonical
from mm110_inequality_checks import sides, solutions, absolute_sets

FIELDS={"constraints","connective","domain","kind","unit"}

def intervals(text):
    try:
        return parse(text)
    except (ValueError,TypeError,ZeroDivisionError) as exc:
        raise Invalid("interval syntax") from exc

def specification(raw):
    try:
        data=json.loads(raw)
    except (ValueError,TypeError) as exc:
        raise Invalid("structured model required") from exc
    if not isinstance(data,dict) or set(data)!=FIELDS:
        raise Invalid("model fields")
    cs=data["constraints"]
    if not isinstance(cs,list) or not 1<=len(cs)<=2 or not all(isinstance(c,str) for c in cs):
        raise Invalid("one or two constraints")
    if data["connective"] not in ("AND","OR") or data["kind"] not in ("integer","real"):
        raise Invalid("model kind or connective")
    if not isinstance(data["unit"],str) or not 1<=len(data["unit"])<=40:
        raise Invalid("unit required")
    domain=intervals(data["domain"])
    if len(domain)!=1:
        raise Invalid("one contextual interval required")
    if data["kind"]=="integer" and (domain[0].lo is None or domain[0].hi is None):
        raise Budget("bounded integer domain required")
    return data,domain

def constraint(text):
    if text.strip().startswith("abs("):
        # Reuse F27 exact branch derivation; preserve the authored comparison.
        fields=re.split(r"(<=|>=|<|>)",text.replace("≤","<=").replace("≥",">="))
        if len(fields)!=3:
            raise Invalid("absolute comparison")
        left,rel,right=map(str.strip,fields)
        if not left.endswith(")"):
            raise Invalid("absolute comparison")
        p,q=normalize(left[4:-1]),normalize(right)
        # |p| = |-p|, but matching the solved set alone is insufficient.
        sig=(tuple(sorted(p.items())),tuple(sorted(q.items())))
        neg=(tuple(sorted((k,-v) for k,v in p.items())),sig[1])
        return ("abs",rel,min(sig,neg)),absolute_sets(text.strip())[2]
    p,rel,q=sides(text)
    return ("affine",rel,tuple(sorted(p.items())),tuple(sorted(q.items()))),solutions(p,rel,q)

def integer_ranges(parts):
    out=[]
    for i in parts:
        if i.lo is None or i.hi is None:
            raise Budget("bounded integer solution required")
        lo=ceil(i.lo) if i.lc else floor(i.lo)+1
        hi=floor(i.hi) if i.hc else ceil(i.hi)-1
        if lo>hi:
            continue
        if out and lo<=out[-1][1]+1:
            out[-1]=(out[-1][0],max(hi,out[-1][1]))
        else:
            out.append((lo,hi))
    return tuple(out)

def claimed_integers(raw):
    if not isinstance(raw,str) or len(raw)>1024:
        raise Invalid("bounded integer ranges")
    if raw.strip().lower() in ("vacio","vacío","∅"):
        return ()
    result=[]
    for part in raw.split(";"):
        if not re.fullmatch(r"\s*[+-]?\d{1,12}\s*:\s*[+-]?\d{1,12}\s*",part):
            raise Invalid("inclusive integer range a:b required")
        lo,hi=map(int,part.split(":"))
        if lo>hi:
            raise Invalid("reversed integer range")
        result.append((lo,hi))
    if len(result)>16:
        raise Budget("integer range limit")
    out=[]
    for lo,hi in sorted(result):
        if out and lo<=out[-1][1]+1:
            out[-1]=(out[-1][0],max(hi,out[-1][1]))
        else:
            out.append((lo,hi))
    return tuple(out)

def verify_context_inequality(original,proof,answer):
    """Exact model, contextual domain, units and feasible set, all required."""
    def run():
        expected,domain=specification(original)
        learner,claimed_domain=specification(proof)
        submitted=[constraint(c) for c in learner["constraints"]]
        # A well-formed answer in either domain still exposes a domain error.
        readers={"integer":claimed_integers,"real":intervals}
        try:
            claimed=readers[expected["kind"]](answer)
        except Invalid:
            if learner["kind"]==expected["kind"]:raise
            claimed=readers[learner["kind"]](answer)
        if learner["unit"]!=expected["unit"]:
            return Verdict("REJECTED","CONTEXT_UNIT_MISMATCH")
        if learner["kind"]!=expected["kind"] or claimed_domain!=domain:
            return Verdict("REJECTED","CONTEXT_DOMAIN_MISMATCH")
        target=[constraint(c) for c in expected["constraints"]]
        if learner["connective"]!=expected["connective"] or sorted(x[0] for x in target)!=sorted(x[0] for x in submitted):
            return Verdict("REJECTED","CONTEXT_MODEL_MISMATCH")
        feasible=target[0][1]
        if len(target)==2:
            feasible=intersection(feasible,target[1][1]) if expected["connective"]=="AND" else canonical(feasible+target[1][1])
        feasible=intersection(feasible,domain)
        matches=claimed==(integer_ranges(feasible) if expected["kind"]=="integer" else feasible)
        return Verdict("VERIFIED","EXACT_CONTEXT_INEQUALITY") if matches else Verdict("REJECTED","CONTEXT_SOLUTION_MISMATCH")
    return _guard(run)
