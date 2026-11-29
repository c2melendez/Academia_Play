"""Exact bounded rational expressions over Q[x] with original-domain tracking.

Supported denominators split into rational linear factors. Failure to establish
all roots exactly is INCONCLUSIVE, not evidence of an unrestricted domain.
No evaluation by sampling. Student traffic must use the isolated worker.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import gcd, lcm, isqrt
from mm110_f01_oracle import (
    Parser, Invalid, Budget, Verdict, clean, add, mul, normalize,
    MAX_DEGREE, MAX_DEPTH, MAX_LENGTH, MAX_BITS,
)

ONE = {0: Fraction(1)}
MAX_ROOT_INTEGER = 10**6
MAX_ROOT_CANDIDATES = 4096

def _divisors(n):
    if not 0 < n <= MAX_ROOT_INTEGER:
        raise Budget("root coefficient limit")
    result = set()
    for d in range(1, isqrt(n)+1):
        if n % d == 0:
            result.update((d,n//d))
    return result

def _synthetic(p, root):
    degree = max(p)
    carry = p[degree]
    q = {degree-1:carry}
    for k in range(degree-1,0,-1):
        carry = p.get(k,Fraction(0)) + root*carry
        q[k-1] = carry
    remainder = p.get(0,Fraction(0)) + root*carry
    return clean(q), remainder

def rational_roots(p):
    """All distinct real roots, only when a complete rational split is proved."""
    if not p:
        raise Invalid("identically zero divisor")
    p = dict(p)
    roots = set()
    budget = MAX_ROOT_CANDIDATES
    while max(p)>0:
        degree = max(p)
        if not p.get(0):
            roots.add(Fraction(0))
            p = {k-1:v for k,v in p.items()}
            continue
        if degree == 1:
            roots.add(-p[0]/p[1])
            break
        scale = 1
        for v in p.values():
            scale = lcm(scale,v.denominator)
            if scale.bit_length()>MAX_BITS:
                raise Budget("root denominator limit")
        integer = {k:int(v*scale) for k,v in p.items()}
        content = 0
        for v in integer.values():
            content = gcd(content,abs(v))
        leading, constant = abs(integer[degree]//content), abs(integer[0]//content)
        a,b = _divisors(constant),_divisors(leading)
        if 2*len(a)*len(b)>budget:
            raise Budget("root candidate limit")
        candidates = sorted({Fraction(sign*n,d) for n in a for d in b for sign in (-1,1)})
        for root in candidates:
            budget -= 1
            q,r = _synthetic(p,root)
            if not r:
                roots.add(root)
                p = q
                break
        else:
            raise Budget("unsupported complete rational factorization")
    return frozenset(roots)

@dataclass(frozen=True)
class Rational:
    numerator: dict
    denominator: dict
    excluded: frozenset

def _poly(p):
    return Rational(p,ONE,frozenset())

def _sum(a,b,sign=1):
    return Rational(add(mul(a.numerator,b.denominator),mul(b.numerator,a.denominator),sign),
                    mul(a.denominator,b.denominator),a.excluded|b.excluded)

def _product(a,b):
    return Rational(mul(a.numerator,b.numerator),mul(a.denominator,b.denominator),
                    a.excluded|b.excluded)

def _divide(a,b):
    roots = rational_roots(b.numerator)
    return Rational(mul(a.numerator,b.denominator),mul(a.denominator,b.numerator),
                    a.excluded|b.excluded|roots)

class RationalParser(Parser):
    def expr(self,depth=0):
        if depth>MAX_DEPTH:
            raise Budget("nesting limit")
        a=self.term(depth)
        while self.peek() in ("+","-"):
            op=self.take()
            a=_sum(a,self.term(depth),1 if op=="+" else -1)
        return a

    def term(self,depth):
        a=self.unary(depth)
        while True:
            t=self.peek()
            if t in ("*","/"):
                self.take()
                b=self.unary(depth)
                a=_product(a,b) if t=="*" else _divide(a,b)
            elif t in ("x","("):
                a=_product(a,self.unary(depth))
            else:
                return a

    def unary(self,depth):
        if depth>MAX_DEPTH:
            raise Budget("nesting limit")
        if self.peek() in ("+","-"):
            op=self.take()
            a=self.unary(depth+1)
            return a if op=="+" else Rational({k:-v for k,v in a.numerator.items()},a.denominator,a.excluded)
        a=self.atom(depth)
        if self.peek()=="^":
            self.take()
            exponent=self.take()
            if not exponent.isascii() or not exponent.isdigit():
                raise Invalid("nonnegative integer exponent required")
            n=int(exponent)
            if n>MAX_DEGREE:
                raise Budget("exponent limit")
            if not n and not a.numerator:
                raise Invalid("zero to zero outside scope")
            r=Rational(ONE,ONE,a.excluded)
            for _ in range(n):
                r=_product(r,a)
            return r
        return a

    def atom(self,depth):
        t=self.take()
        if t=="x":
            return _poly({1:Fraction(1)})
        if t.isascii() and t.isdigit():
            return _poly(clean({0:Fraction(int(t))}))
        if t=="(":
            a=self.expr(depth+1)
            if self.take()!=")":
                raise Invalid("missing closing parenthesis")
            return a
        raise Invalid("unsupported token")

def rational_normalize(text):
    p=RationalParser(text)
    value=p.expr()
    if p.peek() is not None:
        raise Invalid("unexpected token")
    return value

def _excluded(values):
    if not isinstance(values,(list,tuple)) or len(values)>MAX_DEGREE:
        raise Invalid("bounded exclusion list required")
    result=set()
    for value in values:
        if not isinstance(value,str) or "x" in value:
            raise Invalid("exact constant required")
        p=normalize(value)
        if any(k!=0 for k in p):
            raise Invalid("constant required")
        result.add(p.get(0,Fraction(0)))
    return frozenset(result)

def _guard(fn):
    try:
        return fn()
    except Invalid:
        return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")
    except Budget:
        return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except Exception:
        return Verdict("INCONCLUSIVE","INTERNAL_FAILURE")

def verify_domain(expression, exclusions):
    def run():
        actual=rational_normalize(expression).excluded
        return Verdict("VERIFIED","EXACT_DOMAIN") if actual==_excluded(exclusions) else Verdict("REJECTED","DOMAIN_MISMATCH")
    return _guard(run)

def verify_rational_equivalence(original, answer, exclusions):
    """Answer may declare additional exclusions; it may not silently add holes."""
    def run():
        a,b=map(rational_normalize,(original,answer))
        declared=_excluded(exclusions)
        if a.excluded != (b.excluded|declared):
            return Verdict("REJECTED","DOMAIN_MISMATCH")
        if mul(a.numerator,b.denominator)!=mul(b.numerator,a.denominator):
            return Verdict("REJECTED","RATIONAL_IDENTITY")
        return Verdict("VERIFIED","EXACT_RATIONAL_EQUIVALENCE")
    return _guard(run)


def _remainder(a,b):
    """Euclidean remainder over Q[x], bounded by the existing polynomial budget."""
    a=dict(a)
    while a and max(a)>=max(b):
        shift=max(a)-max(b)
        coefficient=a[max(a)]/b[max(b)]
        a=add(a,mul(b,{shift:coefficient}),-1)
    return a

def verify_reduced_rational(original,numerator,denominator,exclusions):
    """Separate polynomial fields, exact identity, full exclusions and coprimality."""
    def run():
        a=rational_normalize(original)
        p,q=map(normalize,(numerator,denominator))
        if not q:
            raise Invalid("zero denominator")
        if a.excluded!=_excluded(exclusions):
            return Verdict("REJECTED","DOMAIN_MISMATCH")
        if not rational_roots(q).issubset(a.excluded):
            return Verdict("REJECTED","DOMAIN_MISMATCH")
        if mul(a.numerator,q)!=mul(p,a.denominator):
            return Verdict("REJECTED","RATIONAL_IDENTITY")
        u,v=p,q
        while v:
            u,v=v,_remainder(u,v)
        if max(u)>0:
            return Verdict("REJECTED","COMMON_FACTOR")
        return Verdict("VERIFIED","EXACT_REDUCED_RATIONAL")
    return _guard(run)

def verify_lcd(left,right,claimed):
    """Monic least common denominator in Q[x]."""
    def run():
        a,b,d=map(normalize,(left,right,claimed))
        if not a or not b or not d:
            raise Invalid("zero denominator")
        if d[max(d)]!=1 or _remainder(d,a) or _remainder(d,b):
            return Verdict("REJECTED","NOT_MONIC_COMMON_DENOMINATOR")
        u,v=a,b
        while v:
            u,v=v,_remainder(u,v)
        if max(d)!=max(a)+max(b)-max(u):
            return Verdict("REJECTED","NONMINIMAL_DENOMINATOR")
        return Verdict("VERIFIED","EXACT_LCD")
    return _guard(run)
