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


# Exact real roots in the existing radical basis, no numeric approximation.
from mm110_f01_oracle import mul
from mm110_radical_checks import parse as radical_parse,_r,_power,_add,_mul

def _key(value):
    if any(any(e!=3 for _,e in k) for k in value):
        raise Invalid("square-root basis required")
    return tuple(sorted(value.items()))

def _number(text):
    if "x" in text:raise Invalid("constant required")
    return constant(normalize(text))

def _root_set(answer):
    if answer.strip().lower() in ("vacio","vacío","∅","sin solución","sin solucion"):
        return set()
    terms=answer.split(";")
    if not 1<=len(terms)<=8 or any(not s.strip() for s in terms):raise Invalid("root list")
    return {_key(radical_parse(s)) for s in terms}

def verify_quadratic(original,method,proof,answer):
    def run():
        if original.count("=")!=1:raise Invalid("one equation")
        p,q=map(normalize,original.split("="))
        d=add(p,q,-1)
        if max(d,default=0)!=2:raise Budget("quadratic only")
        a,b,c=d[2],d.get(1,Fraction(0)),d.get(0,Fraction(0))
        delta=b*b-4*a*c
        center=-b/(2*a)
        target=set()
        if delta>=0:
            rad=_mul(_r(1/(2*a)),_power(_r(delta),Fraction(1,2)))
            target={_key(_add(_r(center),rad)),_key(_add(_r(center),rad,-1))}
        roots_claim = _root_set(answer)
        fields = proof.split(";")
        if method=="factor":
            if len(fields)!=2:raise Invalid("two linear factors")
            u,v=map(normalize,fields)
            proof_matches = max(u,default=0)==1 and max(v,default=0)==1 and mul(u,v)==d
            proof_error = "QUADRATIC_FACTOR_MISMATCH"
        elif method=="square":
            if len(fields)!=2:raise Invalid("h;k required for (x+h)^2=k")
            h,k=map(_number,fields)
            proof_matches = (h,k)==(b/(2*a),delta/(4*a*a))
            proof_error = "QUADRATIC_SQUARE_MISMATCH"
        elif method=="formula":
            if len(fields)!=4:raise Invalid("a;b;c;D required")
            proof_matches = tuple(map(_number,fields))==(a,b,c,delta)
            proof_error = "QUADRATIC_DISCRIMINANT_MISMATCH"
        else:raise Invalid("method")
        if roots_claim!=target:return Verdict("REJECTED","QUADRATIC_ROOT_SET_MISMATCH")
        if not proof_matches:return Verdict("REJECTED",proof_error)
        return Verdict("VERIFIED","EXACT_QUADRATIC_METHOD_AND_SET")
    return _guard(run)


from mm110_rational_checks import Rational,RationalParser,rational_roots,_excluded,_remainder
from mm110_f01_oracle import MAX_DEPTH

def _difference(original,parser=normalize):
    if original.count("=")!=1:raise Invalid("one equation required")
    return tuple(map(parser,original.split("=")))

def _poly_roots(p):
    if not p:raise Invalid("zero polynomial has all roots")
    n=max(p)
    if n==0:return set()
    if n==1:return {_key(_r(-p.get(0,Fraction(0))/p[1]))}
    if n>2:return {_key(_r(x)) for x in rational_roots(p)}
    a,b,c=p[2],p.get(1,Fraction(0)),p.get(0,Fraction(0))
    delta=b*b-4*a*c
    if delta<0:return set()
    center=_r(-b/(2*a))
    rad=_mul(_r(1/(2*a)),_power(_r(delta),Fraction(1,2)))
    return {_key(_add(center,rad)),_key(_add(center,rad,-1))}

def _quotient(a,b):
    if not b:raise Invalid("zero divisor")
    a=dict(a);q={}
    while a and max(a)>=max(b):
        k=max(a)-max(b);v=a[max(a)]/b[max(b)]
        q[k]=v
        a=add(a,mul(b,{k:v}),-1)
    if a:raise Invalid("not divisible")
    return clean(q)

def _monic_lcd(a,b):
    u,v=a,b
    while v:u,v=v,_remainder(u,v)
    m=mul(_quotient(a,u),b)
    return clean({k:v/m[max(m)] for k,v in m.items()})

class EquationRationalParser(RationalParser):
    """Keep original holes and unreduced denominators; add using their LCM,
    not a product that artificially duplicates a shared factor."""
    def expr(self,depth=0):
        if depth>MAX_DEPTH:raise Budget("nesting limit")
        a=self.term(depth)
        while self.peek() in ("+","-"):
            sign=1 if self.take()=="+" else -1
            b=self.term(depth)
            m=_monic_lcd(a.denominator,b.denominator)
            a=Rational(add(mul(a.numerator,_quotient(m,a.denominator)),
                           mul(b.numerator,_quotient(m,b.denominator)),sign),
                       m,a.excluded|b.excluded)
        return a

def _equation_rational(text):
    p=EquationRationalParser(text)
    r=p.expr()
    if p.peek() is not None:raise Invalid("unexpected token")
    return r

def verify_rational_equation(original,proof,answer):
    """Proof: exclusions | monic LCD | cleared polynomial (equal to zero).
    Identity solution R means R minus the explicitly declared exclusions.
    """
    def run():
        a,b=_difference(original,_equation_rational)
        fields=proof.split("|")
        if len(fields)!=3:raise Invalid("exclusions | LCD | polynomial")
        ex,lcd,cleared=map(str.strip,fields)
        declared=_excluded([] if ex.lower() in ("ninguno","ninguna","vacio","vacío") else ex.split(";"))
        m=normalize(lcd)
        cleared_claim=normalize(cleared)
        identity=answer.strip().lower() in ("r","reales","todos","ℝ")
        root_claim=None if identity else _root_set(answer)
        actual=a.excluded|b.excluded
        if declared!=actual:return Verdict("REJECTED","EQUATION_DOMAIN_MISMATCH")
        if not m or m[max(m)]!=1: return Verdict("REJECTED","EQUATION_LCD_MISMATCH")
        # Verify monic LCM of the normalized denominators by exact divisibility
        # and degree via polynomial Euclid. Preserve original holes separately.
        if m!=_monic_lcd(a.denominator,b.denominator) or not rational_roots(m).issubset(actual):
            return Verdict("REJECTED","EQUATION_LCD_MISMATCH")
        d=add(mul(a.numerator,_quotient(m,a.denominator)),
              mul(b.numerator,_quotient(m,b.denominator)),-1)
        if cleared_claim!=d:return Verdict("REJECTED","EQUATION_CLEARED_MISMATCH")
        if not d:
            return Verdict("VERIFIED","EXACT_RATIONAL_EQUATION") if identity else Verdict("REJECTED","EQUATION_ROOT_SET_MISMATCH")
        if identity:return Verdict("REJECTED","EQUATION_ROOT_SET_MISMATCH")
        target=_poly_roots(d)-{_key(_r(x)) for x in actual}
        return Verdict("VERIFIED","EXACT_RATIONAL_EQUATION") if root_claim==target else Verdict("REJECTED","EQUATION_ROOT_SET_MISMATCH")
    return _guard(run)

def verify_higher_equation(original,method,proof,answer):
    def run():
        a,b=_difference(original)
        d=add(a,b,-1)
        if not d or not 3<=max(d)<=8:raise Budget("degree 3 to 8")
        root_claim=_root_set(answer)
        if method=="poly-factor":
            fields=proof.split(";")
            if not 2<=len(fields)<=8:raise Invalid("complete factor list")
            factors=[normalize(x) for x in fields]
            if any(not f or not 1<=max(f)<=2 for f in factors):
                return Verdict("REJECTED","HIGHER_FACTOR_MISMATCH")
            product={0:Fraction(1)}
            for f in factors:product=mul(product,f)
            if product!=d:return Verdict("REJECTED","HIGHER_FACTOR_MISMATCH")
            target=set()
            for f in factors:target|=_poly_roots(f)
        elif method=="substitution":
            if max(d)!=4 or any(k%2 for k in d):raise Budget("biquadratic only")
            u={k//2:v for k,v in d.items()}
            if normalize(proof)!=u:return Verdict("REJECTED","HIGHER_SUBSTITUTION_MISMATCH")
            # Complete rational split is required for u. Negative u has no
            # real x, zero gives one, positive u gives both exact square roots.
            target=set()
            for r in rational_roots(u):
                if r>=0:
                    z=_power(_r(r),Fraction(1,2))
                    target|={_key(z),_key(_mul(_r(-1),z))}
        else:raise Invalid("method")
        return Verdict("VERIFIED","EXACT_HIGHER_EQUATION") if root_claim==target else Verdict("REJECTED","HIGHER_ROOT_SET_MISMATCH")
    return _guard(run)


def _isolated_function(original,name):
    if original.count("=")!=1:raise Invalid("one equation required")
    left,right=map(str.strip,original.split("="))
    if not left.startswith(name+"(") or not left.endswith(")"):
        raise Budget("isolated function required")
    return normalize(left[len(name)+1:-1]),normalize(right)

def _at(p,x):
    return sum((v*x**k for k,v in p.items()),Fraction(0))

def verify_radical_equation(original,proof,answer):
    """sqrt(P)=Q; exact rational candidates, then original principal-root filter."""
    def run():
        p,q=_isolated_function(original,"sqrt")
        if max(p,default=0)>2 or max(q,default=0)>1:raise Budget("degree limit")
        d=add(p,mul(q,q),-1)
        if not d:raise Budget("identity after squaring requires interval analysis")
        parts=proof.split("|")
        if len(parts)!=2:raise Invalid("polynomial | candidates")
        squared_claim=normalize(parts[0])
        candidate_claim=_root_set(parts[1])
        root_claim=_root_set(answer)
        if squared_claim!=d:return Verdict("REJECTED","RADICAL_SQUARED_MISMATCH")
        candidates=_poly_roots(d)
        rational=[]
        for k in candidates:
            if any(basis for basis,_ in k):raise Budget("nonrational candidate")
            rational.append(dict(k).get((),Fraction(0)))
        if candidate_claim!=candidates:return Verdict("REJECTED","RADICAL_CANDIDATE_MISMATCH")
        # P=Q² is already proved for these candidates; Q>=0 is essential.
        target={_key(_r(x)) for x in rational if _at(p,x)>=0 and _at(q,x)>=0 and _at(p,x)==_at(q,x)**2}
        return Verdict("VERIFIED","EXACT_RADICAL_EQUATION") if root_claim==target else Verdict("REJECTED","RADICAL_SOLUTION_MISMATCH")
    return _guard(run)

def verify_absolute_equation(original,proof,answer):
    """abs(ax+b)=c; exact branch polynomials or explicit impossibility."""
    def run():
        p,q=_isolated_function(original,"abs")
        if max(p,default=0)!=1 or max(q,default=0)>0:raise Budget("affine absolute value and constant required")
        v=q.get(0,Fraction(0))
        root_claim=_root_set(answer)
        if v<0:
            if proof.strip().lower()!="imposible":return Verdict("REJECTED","ABSOLUTE_BRANCH_MISMATCH")
            target=set()
        else:
            fields=proof.split(";")
            if len(fields)!=2:raise Invalid("two branch polynomials")
            branches=(add(p,q,-1),add(p,q))
            claimed=tuple(map(normalize,fields))
            if claimed!=branches and claimed!=branches[::-1]:return Verdict("REJECTED","ABSOLUTE_BRANCH_MISMATCH")
            target=set()
            for f in branches:target|=_poly_roots(f)
        return Verdict("VERIFIED","EXACT_ABSOLUTE_EQUATION") if root_claim==target else Verdict("REJECTED","ABSOLUTE_SOLUTION_MISMATCH")
    return _guard(run)


def verify_model(spec,proof,answer):
    """Structured independent scenario parameters; no natural language inference."""
    import json
    def run():
        data=json.loads(spec)
        if not isinstance(data,list) or len(data)!=4:raise Invalid("scenario")
        kind,*raw=data
        if not all(type(x) is int and 0<x<=10000 for x in raw):raise Invalid("scenario parameters")
        a,b,t=map(Fraction,raw)
        # A: fixed plus unit rate; B: comparison of two positive rates
        # with a fixed offset; C: rectangle perimeter; D: rectangle area;
        # E: constant speed times time, expressed as two travel legs.
        if kind=="cost":left={1:b,0:a};right={0:t};unit="unidades";domain="entero>=0"
        elif kind=="plans":
            if a<=b:raise Invalid("rates")
            left={1:a};right={1:b,0:t};unit="unidades";domain="entero>=0"
        elif kind=="perimeter":left={1:Fraction(4),0:2*a};right={0:t};unit="m";domain="real>0"
        elif kind=="area":left={2:Fraction(1),1:a};right={0:t};unit="m";domain="real>0"
        elif kind=="travel":left={1:a+b};right={0:t};unit="h";domain="real>=0"
        else:raise Invalid("scenario type")
        p=add(left,right,-1)
        fields=proof.split("|")
        if len(fields)!=3:raise Invalid("equation | unit | domain")
        eq,un,dom=map(str.strip,fields)
        l,r=_difference(eq)
        root_claim=_root_set(answer)
        if un!=unit:return Verdict("REJECTED","MODEL_UNIT_MISMATCH")
        if dom!=domain:return Verdict("REJECTED","MODEL_DOMAIN_MISMATCH")
        if (l,r)!=(left,right) and (l,r)!=(right,left):return Verdict("REJECTED","MODEL_EQUATION_MISMATCH")
        target=set()
        for key in _poly_roots(p):
            if any(basis for basis,_ in key):raise Budget("nonrational context root")
            x=dict(key).get((),Fraction(0))
            if (domain=="real>0" and x>0 or domain=="real>=0" and x>=0 or domain=="entero>=0" and x>=0 and x.denominator==1):
                target.add(key)
        return Verdict("VERIFIED","EXACT_CONTEXT_MODEL") if root_claim==target else Verdict("REJECTED","MODEL_SOLUTION_MISMATCH")
    return _guard(run)
