"""Exact affine inequalities and reversible order operations over Q[x]."""
from fractions import Fraction
import operator
import re
from mm110_f01_oracle import normalize, add, Invalid, Budget, Verdict
from mm110_rational_checks import _guard
from mm110_interval_checks import Interval, parse, intersection, canonical

RELATIONS={"<":operator.lt,"<=":operator.le,">":operator.gt,">=":operator.ge}
REVERSE={"<":">",">":"<","<=":">=",">=":"<="}

def sides(text):
    if not isinstance(text,str):raise Invalid("inequality required")
    fields=re.split(r"(<=|>=|<|>)",text.replace("≤","<=").replace("≥",">="))
    if len(fields)!=3 or not fields[0].strip() or not fields[2].strip():
        raise Invalid("one comparison required")
    p,q=normalize(fields[0]),normalize(fields[2])
    if max(p,default=0)>1 or max(q,default=0)>1:
        raise Budget("affine sides required")
    return p,fields[1],q

def solutions(p,rel,q):
    d=add(p,q,-1)
    a,b=d.get(1,Fraction(0)),d.get(0,Fraction(0))
    if not a:return (Interval(None,None),) if RELATIONS[rel](b,0) else ()
    if a<0:rel=REVERSE[rel]
    t=-b/a
    closed=rel in ("<=",">=")
    return (Interval(None,t,False,closed),) if rel.startswith("<") else (Interval(t,None,closed,False),)

def _common_scale(p,q,r,s):
    ratio=None
    for left,right in ((p,r),(q,s)):
        for k in set(left)|set(right):
            a,b=left.get(k,Fraction(0)),right.get(k,Fraction(0))
            if not a:
                if b:return None
                continue
            v=b/a
            if not v or (ratio is not None and v!=ratio):return None
            ratio=v
    return ratio

def _claimed(answer):
    try:return parse(answer)
    except (ValueError,ZeroDivisionError,TypeError) as exc:raise Invalid("interval syntax") from exc

def verify_affine(original,step,answer,reason_step=None):
    """Require one genuine common addition or nonzero scalar operation."""
    def run():
        p,rel,q=sides(original)
        r,new,s=sides(step)
        target=solutions(p,rel,q)
        if _claimed(answer)!=target:return Verdict("REJECTED","INEQUALITY_SET_MISMATCH")
        if (p,rel,q)==(r,new,s):return Verdict("REJECTED","INEQUALITY_STEP_UNCHANGED")
        translation=rel==new and add(r,p,-1)==add(s,q,-1)
        ratio=_common_scale(p,q,r,s)
        scaling=ratio is not None and ratio!=1 and new==(REVERSE[rel] if ratio<0 else rel)
        if not (translation or scaling):return Verdict("REJECTED","INEQUALITY_STEP_INVALID")
        if solutions(r,new,s)!=target:return Verdict("REJECTED","INEQUALITY_STEP_INVALID")
        if reason_step is not None and (r,new,s)!=sides(reason_step):
            return Verdict("REJECTED","INEQUALITY_REASON_STEP_MISMATCH")
        return Verdict("VERIFIED","EXACT_AFFINE_INEQUALITY")
    return _guard(run)

def verify_compound(left,right,connective,answer):
    """Structured AND/OR only; no ambiguous free-text parsing."""
    def run():
        if connective not in ("AND","OR"):raise Invalid("connective")
        a=solutions(*sides(left));b=solutions(*sides(right))
        target=intersection(a,b) if connective=="AND" else canonical(a+b)
        return Verdict("VERIFIED","EXACT_COMPOUND_INEQUALITY") if _claimed(answer)==target else Verdict("REJECTED","INEQUALITY_SET_MISMATCH")
    return _guard(run)

def verify_compound_branches(left,right,connective,proof,answer):
    """Verify both exact branch sets before accepting their combination.
    Proof is two interval expressions separated by one semicolon.
    A double inequality is represented as adjacent ordered comparisons.
    """
    def run():
        claimed=_claimed(answer)
        if connective not in ("AND","OR"):raise Invalid("connective")
        fields=proof.split(";")
        if len(fields)!=2:raise Invalid("two branch sets required")
        a=solutions(*sides(left));b=solutions(*sides(right))
        left_set,right_set=map(_claimed,fields)
        if left_set!=a:return Verdict("REJECTED","COMPOUND_LEFT_MISMATCH")
        if right_set!=b:return Verdict("REJECTED","COMPOUND_RIGHT_MISMATCH")
        target=intersection(a,b) if connective=="AND" else canonical(a+b)
        if claimed!=target:return Verdict("REJECTED","INEQUALITY_SET_MISMATCH")
        return Verdict("VERIFIED","EXACT_COMPOUND_BRANCHES")
    return _guard(run)

def absolute_sets(original):
    """Exact branches for |ax+b| rel c, with explicit negative threshold."""
    fields=re.split(r"(<=|>=|<|>)",original.replace("≤","<=").replace("≥",">="))
    if len(fields)!=3:raise Invalid("one comparison required")
    left,rel,right=map(str.strip,fields)
    if not left.startswith("abs(") or not left.endswith(")"):raise Budget("isolated absolute value required")
    p,q=normalize(left[4:-1]),normalize(right)
    if max(p,default=0)!=1 or max(q,default=0)>0:raise Budget("nonconstant affine argument and constant threshold required")
    c=q.get(0,Fraction(0))
    if c<0:return None,None,(Interval(None,None),) if rel.startswith(">") else ()
    # Less: p rel c AND -p rel c; greater: p rel c OR -p rel c.
    a=solutions(p,rel,q)
    b=solutions({k:-v for k,v in p.items()},rel,q)
    target=intersection(a,b) if rel.startswith("<") else canonical(a+b)
    return a,b,target

def verify_absolute_inequality(original,proof,answer):
    """Proof: exact sets for p rel c; -p rel c, in that order,
    or 'negativo' when threshold is negative. Zero uses both branches.
    """
    def run():
        claimed=_claimed(answer)
        a,b,target=absolute_sets(original)
        if a is None:
            if proof.strip().lower()!="negativo":return Verdict("REJECTED","ABS_THRESHOLD_MISMATCH")
        else:
            fields=proof.split(";")
            if len(fields)!=2:raise Invalid("two branch sets required")
            if tuple(map(_claimed,fields))!=(a,b):
                return Verdict("REJECTED","ABS_BRANCH_SET_MISMATCH")
        if claimed!=target:return Verdict("REJECTED","INEQUALITY_SET_MISMATCH")
        return Verdict("VERIFIED","EXACT_ABSOLUTE_INEQUALITY")
    return _guard(run)
