"""Exact, bounded MM110 stimulus screen. Candidates, never academic acceptance.

Compares mathematical inputs, not stored answers. Equal reduced expressions
are not necessarily equal instructional tasks (e.g. polynomial zero).
Unsupported grammars are explicitly unresolved; no sampling or eval.
"""
import re,json,ast
from mm110_radical_checks import parse as radical_parse, NonReal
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

def atom(text):
    """Exact scalar or the explicitly supported Euler base; no arbitrary text."""
    return "e" if text=="e" else Fraction(text)

def typed(parts,kinds):
    if len(parts)!=len(kinds):raise ValueError("stimulus arity")
    def field(s,k):
        if k=="q":return Fraction(s)
        if k=="qs":return fraction_tuple(s)
        if k=="base":return atom(s)
        if k=="interval":return interval(s)
        if k=="poly":return rational_key(s)
        if k=="factors":return tuple(rational_key(t) for t in s.split(";"))
        if k=="pairs":return frozenset(fraction_tuple(t) for t in s.split(";"))
        if k=="rules":return tuple(typed(t.split("|"),("interval","q","q")) for t in s.split(";"))
        if k=="logterms":
            return tuple((Fraction(t.split(":",1)[0]),rational_key(t.split(":",1)[1])) for t in s.split(";"))
        if k=="label":
            if not s or len(s)>100:raise ValueError("label")
            return s
        raise ValueError("unknown field")
    return tuple(field(s,k) for s,k in zip(parts,kinds))

def side(s):
    # Distinguish a radical/absolute-value operation from its argument.
    # Keep order and branch restrictions; do not square equations.
    m=re.fullmatch(r"(sqrt|abs)\((.*)\)",s.strip())
    return (m[1],rational_key(m[2])) if m else ("rational",rational_key(s))

def relation(s):
    p=re.split(r"(<=|>=|≤|≥|<|>)",s)
    if len(p)!=3:raise ValueError("relation grammar")
    return (side(p[0]),p[1].replace("≤","<=").replace("≥",">="),side(p[2]))

def frozen(v):
    if isinstance(v,list):return tuple(frozen(x) for x in v)
    if isinstance(v,dict):return tuple((k,frozen(x)) for k,x in sorted(v.items()))
    if type(v) in (int,str,bool) or v is None:return v
    raise ValueError("unsupported model literal")

# Operation-specific field contracts; retain order where the submitted proof
# depends on it. Unit/branch labels are never silently discarded.
SCHEMAS={
"M5":{
 "locate":("qs",),"reflect":("qs","label"),"member":("qs","qs"),
 "endpoint":("qs","qs"),"line_cuts":("qs",),"line_slope":("qs","q"),
 "related_line":("qs","qs","label"),"linear_context":("qs","qs","qs","q","label","label")},
"M6":{
 "vertical":("qs",),"evaluate":("qs","q"),"shift_evaluate":("qs","q","q"),
 "restricted_domain":("q","q","q","interval"),"hole_domain":("q","interval"),
 "discrete_domain":("q","q","q","qs"),"transform_point":("qs",)},
"M7":{
 "construct_poly":("qs",),"construct_rational":("qs",),"quad_interval":("poly","interval"),"multiplicity":("poly","factors"),
 "residue":("poly","q"),"ivt":("poly","qs"),"poly_sign":("factors",),
 "rational_structure":("factors","factors"),"asymptote":("factors","factors"),
 "rational_sign":("factors","factors"),"crossing":("factors","factors"),
 "cost":("q","q","qs","label","label"),"area":("poly","interval","label","label")},
"M8":{
 "table_chain":("pairs","pairs","q"),"affine_domain":("qs","interval","interval"),
 "sqrt_domain":("qs","q","interval"),"quad_domain":("qs","interval","interval"),
 "table_domain":("pairs","pairs"),"reciprocal_domain":("q","interval","interval"),
 "inject_quad":("qs","interval"),"inject_affine":("qs","interval"),
 "inject_mobius":("qs","interval"),"inverse_sets":("qs","interval"),
 "inverse_point":("qs","qs"),"inverse_matrix":("qs","interval"),
 "inverse_quad":("qs","interval"),"verify_inverse":("qs","qs","interval","interval"),
 "verify_branch":("qs","interval","label","interval"),
 "calibrate":("qs","interval","q","label"),"recover_quad":("qs","interval","q","label"),
 "recover_discrete":("qs","qs","q","label")},
"M9":{
 "construct_exp":("qs",),"construct_log":("base","qs"),"exp_graph":("base","qs"),"exp_eval":("base","qs"),"exp_cut":("base","qs"),
 "log_value":("base","q"),"log_rounded":("base","q","q"),"exp_rounded":("base","qs","q"),"recover_rounded":("qs","interval","q","label","q"),"log_identity":("label","interval"),"log_graph":("base","qs"),
 "log_domain":("base","poly"),"log_laws":("base","logterms"),"log_square":("poly",),
 "change_base":("base","base","base"),"log_expand":("base","poly","poly","interval"),
 "exp_eq":("base","base","qs"),"exp_level":("base","qs"),"exp_level_rounded":("base","qs","q"),"log_eq":("base","q","logterms"),
 "model":("qs","interval","q","label"),"recover":("qs","interval","q","label"),
 "compound":("qs",),"continuous":("qs",),"effective":("qs",),
 "discrete_model":("qs","qs","q","label"),"discrete_recover":("qs","qs","q","label")}}
GRAPH_SCHEMA={
 "relation_graph":("interval","rules"),"preimage":("rules","q"),
 "graph_read":("rules","q"),"rate":("rules","qs"),"local_extremum":("rules","q"),
 "generator_restricted":("label","interval"),"transform_sets":("qs","interval","interval"),"construct_transform":("qs","rules"),
 "piecewise":("rules","q","label","label"),"discrete_piecewise":("rules","qs","q","label","label")}
GRAPH_ONLY={"projection","extrema","variation","variation_segments","construct_piecewise"}

# Reviewed transcription of the visible F01 task inputs; never read expected.
# A matching model is a review candidate, not identity of narrative/context.
M0_INPUTS={
    "f01-a-sign-positive": ("number","(-3)*(-5)"),
    "f01-a-fraction-negative": ("number","(-2/3)*(9/4)"),
    "f01-b-predict": ("expand","4*(x+3)"),
    "f01-b-group": ("number","4*(2+5)"),
    "f01-route-expand": ("expand","7*(2x-3)"),
    "f01-route-repair": ("repair","5*(x-4)","5x-4"),
    "f01-route-transfer": ("context","8*(x+6)"),
    "f01-transfer-perimeter": ("context","2*(x+5+3)"),
    "f01-transfer-discount": ("context","(3/4)*(x+12)"),
    "f01-transfer-balance": ("context","-3*(x+4)"),
    "f01-transfer-reserve-fuel": ("context","2*(x+1/2)"),
    "f01-transfer-reserve-temperature": ("context","-4*(x+2)"),
    "f01-transfer-reserve-scale": ("context","(10x+15)/5"),
    "f01-transfer-reserve-sharing": ("context","(6x-9)/3"),
    "f01-transfer-reserve-bundles": ("inverse","54x-66","6"),
    "f01-transfer-reserve-net": ("context","5*(4x+13)-3*(2x+9)"),
    "f01-tutor-inverse": ("inverse","18x-12","6"),
    "f01-c-expand-negative": ("expand","-4*(3x-5)"),
    "f01-c-expand-rational": ("expand","(2/3)*(9x+6)"),
    "f01-c-repair-sign": ("repair","-3*(2x-7)","-6x-21"),
    "f01-c-repair-rational": ("repair","(1/2)*(8x+8)","4x+8"),
    "f01-c-inverse-negative": ("inverse","-24x+18","6"),
    "f01-c-inverse-rational": ("inverse","9x-3","6"),
    "f01-c-expand-trinomial": ("expand","-2*(3x+5-8)"),
    "f01-c-repair-nested": ("repair","2*(3x-4)-5","6x-3"),
    "f01-c-inverse-combine": ("inverse","12x-18+6x","6"),
    "f01-exam-rational": ("expand","(-3/4)*(8x-12)"),
    "f01-exam-repair": ("repair","3*(4x-7)+2","12x-19"),
    "f01-exam-inverse": ("inverse","30x-42","6"),
    "f01-exam-context": ("context","5*(x+8)"),
    "f01-exam-combined": ("expand","-5*(2x-3)-4"),
    "f01-exam-rational-b": ("expand","(5/6)*(12x-18)"),
    "f01-exam-repair-b": ("repair","-2*(5x+4)+3","-10x+11"),
    "f01-exam-inverse-b": ("inverse","-42x+24","6"),
    "f01-exam-context-b": ("context","-3*(x+4)"),
    "f01-exam-context-c": ("context","-7*(x+5)"),
    "f01-exam-combined-b": ("expand","4*(2x-7)+9"),
    "f01-a-sign-recovery": ("number","(-4)*(-6)"),
    "f01-a-fraction-recovery": ("number","(5/6)*(-9/10)"),
    "f01-b-group-recovery": ("number","6*(3+4)"),
    "f01-b-predict-recovery": ("expand","3*(2x+5)"),
}

def radical_key(s):
    return tuple(sorted(radical_parse(s).items()))

def radical_value_key(s):
    try:return ("real",radical_key(s))
    except NonReal:
        # Different undefined expressions are not all the same task.
        return ("nonreal",ast.dump(ast.parse(s.replace("^","**"),mode="eval"),include_attributes=False))

def signature(module,i):
    fid=i["id"].split("-")[1] if module!="M0" else "f01"
    if module=="M0":
        op,*args=M0_INPUTS[i["id"]]
        return (op,tuple(rational_key(a) for a in args))
    if module=="M1":
        # Preserve operation, exponent and dividend/divisor order.
        args=tuple(rational_key(x) if isinstance(x,str) else x for x in i["arguments"])
        return (i["operation"],args)
    if module=="M2" and fid in ("f08","f09","f10","f11"):
        lcd=tuple(rational_key(x) for x in i.get("lcd_inputs",[]))
        return (fid,rational_key(i["expression"]),lcd)
    if module=="M2" and fid in ("f12","f13"):
        op=i["operation"];args=i["oracle_args"]
        if op=="radical_value":return (op,radical_value_key(args[0]))
        if op=="radical_abs":
            p=normalize(args[0]);return (op,polynomial(p if p[max(p)]>0 else {k:-v for k,v in p.items()}))
        if op=="radical_domain":return (op,rational_key(args[0]))
        if op=="rationalized":return (op,tuple(radical_key(a) for a in args))
        raise ValueError("radical operation")
    if module=="M3":
        if i.get("spec"):
            return (fid,i.get("method"),frozen(i["spec"]))
        sides=i["expression"].split("=")
        if len(sides)!=2:raise ValueError("equation grammar")
        return (fid,i.get("method","linear"),tuple(side(s) for s in sides))
    if module=="M4" and i["operation"] in ("union","intersection","complement","equivalence"):
        op=i["operation"];left=interval(i["left"])
        if op in ("union","intersection"):
            right=interval(i["right"])
            return (op,frozenset((left,right)))
        return (op,left)
    if module=="M4":
        op=i["operation"]
        if op=="compound_branches":
            return (op,i["connective"],relation(i["left"]),relation(i["right"]))
        if op=="context_inequality":
            model=json.loads(i["model"])
            return (op,model["kind"],model["unit"],model["connective"],interval(model["domain"]),
                    frozenset(relation(s) for s in model["constraints"]))
        if op in ("affine_inequality","polynomial_sign","rational_sign","absolute_inequality"):
            return (op,relation(i["expression"]))
    if module=="M5" and i["operation"] in ("distance","midpoint","slope","line_points","relation","intersection"):
        op=i["operation"];parts=tuple(fraction_tuple(s) for s in i["stimulus"].split("|"))
        # Signed displacement/determinant is part of the required proof.
        # Only midpoint is order-independent in both answer and proof.
        return (op,frozenset(parts) if op=="midpoint" else parts)
    if module=="M6" and i["operation"]=="generator":
        labels={"identidad":"x","raiz":"sqrt(x)"}
        return ("generator",side(labels[i["stimulus"]]))
    if module=="M6" and i["operation"]=="generator_match":
        if "#" in i["stimulus"]:
            formula,ds=i["stimulus"].split("#")
            return ("generator_match_restricted",side(formula),interval(ds))
        return ("generator_match",side(i["stimulus"]))
    if module=="M8" and i["operation"]=="decompose":
        return ("decompose",typed(i["stimulus"].split("|"),("poly","interval")))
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
    op=i.get("operation")
    if module=="M6" and op in GRAPH_SCHEMA:
        return (op,typed(i["stimulus"].split("#"),GRAPH_SCHEMA[op]))
    if module=="M8" and op in ("construct_inverse","construct_inverse_relation"):
        return (op,typed([i["stimulus"]],("rules",)))
    if module=="M6" and op in GRAPH_ONLY:
        return (op,typed([i["stimulus"]],("rules",)))
    if op in SCHEMAS.get(module,{}):
        return (op,typed(i["stimulus"].split("|"),SCHEMAS[module][op]))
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
