"""Exact, bounded MM110 stimulus screen. Candidates, never academic acceptance.

Compares mathematical inputs, not stored answers. Equal reduced expressions
are not necessarily equal instructional tasks (e.g. polynomial zero).
Unsupported grammars are explicitly unresolved; no sampling or eval.
"""
import re
from collections import defaultdict,Counter
from fractions import Fraction
from mm110_f01_oracle import normalize, add, mul, Invalid, Budget
from mm110_rational_checks import rational_normalize, _remainder
from mm110_interval_checks import parse as interval

def polynomial(p):
    return tuple(sorted(p.items()))

def quotient(a,b):
    if not b:raise ValueError("zero polynomial divisor")
    a=dict(a);q={}
    while a and max(a)>=max(b):
        d=max(a)-max(b);k=a[max(a)]/b[max(b)]
        q[d]=k
        a=add(a,mul(b,{d:k}),-1)
    if a:raise ValueError("nonexact quotient")
    return q

def rational_key(expr):
    # Exact original-domain exclusions are mandatory, including removable holes.
    # Reuse the restricted negative monomial syntax in classification.
    expr=expr.replace("−","-").replace("²","^2").replace("³","^3")
    negative=re.fullmatch(r"x\^-([1-9][0-9]*)",re.sub(r"\s+","",expr))
    if negative:
        expr="1/(x^"+negative.group(1)+")"
    r=rational_normalize(expr)
    u,v=r.numerator,r.denominator
    while v:u,v=v,_remainder(u,v)
    p,q=quotient(r.numerator,u),quotient(r.denominator,u)
    scale=q[max(q)]
    return (polynomial({k:x/scale for k,x in p.items()}),
            polynomial({k:x/scale for k,x in q.items()}),
            tuple(sorted(r.excluded)))

def fraction_tuple(text):
    return tuple(Fraction(x.strip()) for x in text.split(","))

def signature(module,i):
    fid=i["id"].split("-")[1] if module!="M0" else "f01"
    if module=="M1":
        # Preserve operation, exponent and dividend/divisor order.
        args=tuple(rational_key(x) if isinstance(x,str) else x for x in i["arguments"])
        return (i["operation"],args)
    if module=="M2" and fid in ("f08","f09","f10","f11"):
        lcd=tuple(rational_key(x) for x in i.get("lcd_inputs",[]))
        return (fid,rational_key(i["expression"]),lcd)
    if module=="M3" and not i.get("spec"):
        sides=i["expression"].split("=")
        if len(sides)!=2:raise ValueError("equation grammar")
        return (fid,i.get("method","linear"),tuple(rational_key(s) for s in sides))
    if module=="M4" and i["operation"] in ("union","intersection","complement","equivalence"):
        op=i["operation"];left=interval(i["left"])
        if op in ("union","intersection"):
            right=interval(i["right"])
            return (op,frozenset((left,right)))
        return (op,left)
    if module=="M5" and i["operation"] in ("distance","midpoint","slope","line_points","relation","intersection"):
        op=i["operation"];parts=tuple(fraction_tuple(s) for s in i["stimulus"].split("|"))
        # Signed displacement/determinant is part of the required proof.
        # Only midpoint is order-independent in both answer and proof.
        return (op,frozenset(parts) if op=="midpoint" else parts)
    if module=="M6" and i["operation"]=="relation":
        d,p=i["stimulus"].split("|")
        return ("relation",frozenset(fraction_tuple(d)),frozenset(fraction_tuple(x) for x in p.split(";")))
    if module=="M7" and i["operation"] in ("vertex","quad_zeros","end","constant","candidates","construct_quadratic"):
        return (i["operation"],rational_key(i["stimulus"]))
    if module=="M8" and i["operation"] in ("inject_table","inverse_pairs"):
        return (i["operation"],frozenset(fraction_tuple(x) for x in i["stimulus"].split(";")))
    if module=="M8" and i["operation"] in ("chain","compose"):
        parts=i["stimulus"].split("|")
        return (i["operation"],rational_key(parts[0]),rational_key(parts[1]),tuple(Fraction(x) for x in parts[2:]))
    if module=="M9" and i["operation"] in ("power","base_valid","sequence"):
        return (i["operation"],fraction_tuple(i["stimulus"]))
    raise ValueError("unsupported stimulus contract")

def screen(banks):
    groups=defaultdict(list);shared=defaultdict(list);counts=defaultdict(Counter);unresolved=[]
    for module,pool in banks:
        for i in pool:
            counts[module]["registered"]+=1
            if i.get("retired_from_new_attempts"):
                counts[module]["historical"]+=1
                continue
            counts[module]["active"]+=1
            row={"id":i["id"],"module":module,"stage":i["stage"]}
            # Separate mathematical input reuse across families from task equality.
            expr=i.get("arguments",[i.get("expression")])[0]
            if module in ("M1","M2") and isinstance(expr,str):
                try:shared[rational_key(expr)].append(row)
                except (Invalid,Budget,ValueError,ArithmeticError):pass
            try:key=signature(module,i)
            except (Invalid,Budget,ValueError,ArithmeticError,TypeError,IndexError,KeyError):
                counts[module]["unresolved"]+=1;unresolved.append(i["id"]);continue
            counts[module]["normalized"]+=1;groups[(module,key)].append(row)
    collisions=[g for g in groups.values() if len(g)>1]
    reuse=[g for g in shared.values() if len({x["module"] for x in g})>1]
    return {"modules":{k:dict(v) for k,v in counts.items()},
            "same_operation_candidates":collisions,
            "cross_role_candidates":[g for g in collisions if any(x["stage"]=="E" for x in g) and any(x["stage"]!="E" for x in g)],
            "cross_module_input_reuse":reuse,"unresolved_ids":unresolved,
            "authority":"SCREEN_ONLY_NO_ACADEMIC_PASS"}
