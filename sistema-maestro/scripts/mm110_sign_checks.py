"""Exact sign regions after proving complete rational factorization.

No approximate roots or unproved sample-based solution. Each sign region is
bounded by all real zeros and original exclusions; continuity proves constancy.
"""
from fractions import Fraction
from mm110_f01_oracle import normalize, add, mul, Invalid, Budget, Verdict
from mm110_rational_checks import _guard, rational_normalize, _sum, _excluded
from mm110_interval_checks import Interval, canonical
from mm110_inequality_checks import RELATIONS, _claimed
import re

ONE={0:Fraction(1)}

def comparison(text,parser):
    fields=re.split(r"(<=|>=|<|>)",text.replace("≤","<=").replace("≥",">="))
    if len(fields)!=3 or not fields[0].strip() or not fields[2].strip():
        raise Invalid("one comparison required")
    return parser(fields[0]),fields[1],parser(fields[2])

def factor_proof(poly,text):
    """Complete product of constant, rational linear, or negative-discriminant quadratic factors."""
    if not poly:
        if normalize(text):return None
        return set()
    if max(poly)>8:raise Budget("degree limit")
    fields=text.split(";")
    if not 1<=len(fields)<=9 or any(not f.strip() for f in fields):
        raise Invalid("complete factor list")
    factors=[normalize(f) for f in fields]
    product=ONE
    roots=set()
    unsupported=False
    for f in factors:
        if not f:return None
        n=max(f)
        if n>2:unsupported=True
        elif n==2:
            a,b,c=f[2],f.get(1,Fraction(0)),f.get(0,Fraction(0))
            if b*b-4*a*c>=0:unsupported=True
        elif n==1:roots.add(-f.get(0,Fraction(0))/f[1])
        product=mul(product,f)
    if product!=poly:return None
    if unsupported:raise Budget("complete rational split or irreducible quadratic required")
    return roots

def at(p,x):
    return sum((v*x**k for k,v in p.items()),Fraction(0))

def sign_regions(numerator,denominator,roots,excluded,rel):
    cuts=sorted(set(roots)|set(excluded))
    bounds=[None,*cuts,None]
    out=[]
    for lo,hi in zip(bounds,bounds[1:]):
        sample=Fraction(0) if lo is None and hi is None else hi-1 if lo is None else lo+1 if hi is None else (lo+hi)/2
        den=at(denominator,sample)
        if not den:raise Budget("unproved denominator sign")
        if RELATIONS[rel](at(numerator,sample)/den,0):
            out.append(Interval(lo,hi))
    for x in cuts:
        if x not in excluded and at(denominator,x) and RELATIONS[rel](at(numerator,x)/at(denominator,x),0):
            out.append(Interval(x,x,True,True))
    return canonical(out)

def verify_polynomial(original,proof,answer):
    def run():
        p,rel,q=comparison(original,normalize)
        d=add(p,q,-1)
        if not d or not 1<=max(d)<=8:raise Budget("degree 1 to 8 required")
        claimed=_claimed(answer)
        roots=factor_proof(d,proof)
        if roots is None:return Verdict("REJECTED","SIGN_FACTOR_MISMATCH")
        target=sign_regions(d,ONE,roots,set(),rel)
        return Verdict("VERIFIED","EXACT_POLYNOMIAL_SIGN_SET") if claimed==target else Verdict("REJECTED","INEQUALITY_SET_MISMATCH")
    return _guard(run)

def verify_rational(original,proof,answer):
    """Proof: original exclusions | numerator factors | denominator factors.
    The factor lists reconstruct the actual normalized, unreduced difference.
    """
    def run():
        a,rel,b=comparison(original,rational_normalize)
        d=_sum(a,b,-1)
        fields=proof.split("|")
        if len(fields)!=3:raise Invalid("exclusions | numerator | denominator")
        ex,n,q=map(str.strip,fields)
        declared=_excluded([] if ex.lower() in ("ninguno","vacio","vacío") else ex.split(";"))
        claimed=_claimed(answer)
        nr=factor_proof(d.numerator,n)
        dr=factor_proof(d.denominator,q)
        if declared!=d.excluded:return Verdict("REJECTED","SIGN_DOMAIN_MISMATCH")
        if nr is None or dr is None:return Verdict("REJECTED","SIGN_FACTOR_MISMATCH")
        if not dr.issubset(declared):raise Budget("unproved original domain")
        target=sign_regions(d.numerator,d.denominator,nr|dr,declared,rel)
        return Verdict("VERIFIED","EXACT_RATIONAL_SIGN_SET") if claimed==target else Verdict("REJECTED","INEQUALITY_SET_MISMATCH")
    return _guard(run)
