"""Exact affine equation solution and one reversible step over Q[x]."""
from fractions import Fraction
from mm110_f01_oracle import normalize,add,constant,clean,Invalid,Budget,Verdict
from mm110_rational_checks import _guard

def _sides(eq):
    if eq.count("=")!=1:raise Invalid("one equality required")
    p,q=map(normalize,eq.split("="))
    if max(p,default=0)>1 or max(q,default=0)>1:raise Budget("affine equations only")
    return p,q

def _solutions(p,q):
    d=add(p,q,-1);a=d.get(1,Fraction(0));b=d.get(0,Fraction(0))
    if not a:return ("R",None) if not b else ("EMPTY",None)
    return ("ONE",-b/a)

def _answer(text):
    t=text.strip().lower()
    if t in ("r","reales","todos","ℝ"):return "R",None
    if t in ("vacio","vacío","∅","sin solución","sin solucion"):return "EMPTY",None
    # One rational solution; no variable-dependent constant or decimal approximation.
    if "x" in t:raise Invalid("rational number required")
    return "ONE",constant(normalize(t))

def _scale(p,q,r,s):
    # A single common nonzero scalar multiplying both sides.
    pairs=[(a.get(k,Fraction(0)),b.get(k,Fraction(0))) for a,b in ((p,r),(q,s)) for k in set(a)|set(b)]
    ratio=None
    for a,b in pairs:
        if not a:
            if b:return False
        else:
            x=b/a
            if not x:return False
            if ratio is not None and ratio!=x:return False
            ratio=x
    return ratio is not None and ratio!=1

def verify_linear_step(original,step,answer,reason_step):
    def run():
        p,q=_sides(original);r,s=_sides(step)
        target=_solutions(p,q)
        if _answer(answer)!=target:return Verdict("REJECTED","SOLUTION_SET_MISMATCH")
        if _solutions(r,s)!=target:return Verdict("REJECTED","STEP_NOT_EQUIVALENT")
        # Exact addition/subtraction of same affine expression, or common
        # nonzero rational scale. Reject cosmetic rewriting and arbitrary
        # same-solution equations that do not constitute a single operation.
        if (p,q)==(r,s):return Verdict("REJECTED","STEP_NOT_CHANGED")
        if add(r,p,-1)!=add(s,q,-1) and not _scale(p,q,r,s):
            return Verdict("REJECTED","STEP_NOT_REVERSIBLE_OPERATION")
        if (r,s)!=_sides(reason_step):return Verdict("REJECTED","STEP_REASON_MISMATCH")
        return Verdict("VERIFIED","EXACT_LINEAR_STEP_AND_SET")
    return _guard(run)
