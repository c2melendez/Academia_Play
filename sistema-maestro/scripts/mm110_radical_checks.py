"""Bounded exact radical arithmetic; no float, eval, or sample equality.
Basis: products of prime sixth roots, exponents 0..5, rational coefficients.
Only rational radicands, square/cube roots, bounded integer powers and monomial
division. Unsupported operations fail closed. Answers use simplified sums.
"""
import ast
import re
from fractions import Fraction
from mm110_f01_oracle import Invalid,Budget,Verdict,normalize,constant,MAX_BITS,MAX_LENGTH,MAX_DEPTH
from mm110_rational_checks import _guard

class NonReal(Invalid):
    pass

def _clean(a):
    a={k:v for k,v in a.items() if v}
    if len(a)>64 or any(max(v.numerator.bit_length(),v.denominator.bit_length())>MAX_BITS for v in a.values()):
        raise Budget("radical term budget")
    return a

def _r(q):
    return _clean({():Fraction(q)})

def _add(a,b,sign=1):
    out=dict(a)
    for k,v in b.items():
        out[k]=out.get(k,Fraction(0))+sign*v
    return _clean(out)

def _mul(a,b):
    out={}
    for ka,va in a.items():
        for kb,vb in b.items():
            e=dict(ka)
            for p,n in kb:e[p]=e.get(p,0)+n
            coef=va*vb
            for p,n in list(e.items()):
                whole,rem=divmod(n,6)
                coef*=Fraction(p)**whole
                e[p]=rem
            key=tuple(sorted((p,n) for p,n in e.items() if n))
            out[key]=out.get(key,Fraction(0))+coef
    return _clean(out)

def _inverse(a):
    if not a:raise Invalid("zero divisor")
    if len(a)!=1:raise Budget("nonmonomial division unsupported")
    (k,v),=a.items()
    e=[];coef=1/v
    for p,n in k:
        whole,rem=divmod(-n,6)
        coef*=Fraction(p)**whole
        if rem:e.append((p,rem))
    return _clean({tuple(e):coef})

def _constant(a):
    if any(k for k in a):raise Budget("nonrational radicand or exponent")
    return a.get((),Fraction(0))

def _factor(n):
    if not 1<=n<=10**6:raise Budget("radicand factorization bound")
    out={};p=2
    while p*p<=n:
        while n%p==0:
            out[p]=out.get(p,0)+1;n//=p
        p+=1 if p==2 else 2
    if n>1:out[n]=1
    return out

def _power(a,e):
    if abs(e.numerator)>16 or e.denominator>16:
        raise Budget("power bound")
    if e.denominator%2==0 and _constant(a)<0:
        raise NonReal("even root of negative")
    if e.denominator not in (1,2,3):
        raise Budget("unsupported numerical root index")
    if not a:
        if e<=0:raise Invalid("zero power undefined")
        return {}
    if e.denominator==1:
        n=e.numerator
        if n<0:a=_inverse(a);n=-n
        out=_r(1)
        for _ in range(n):out=_mul(out,a)
        return out
    base=_constant(a)
    if base<0 and e.denominator%2==0:raise NonReal("even root of negative")
    sign=-1 if base<0 and e.numerator%2 else 1
    base=abs(base)
    ex=_factor(base.numerator)
    for p,n in _factor(base.denominator).items():ex[p]=ex.get(p,0)-n
    key=[];coef=Fraction(sign)
    for p,n in sorted(ex.items()):
        whole,rem=divmod(n*e.numerator*(6//e.denominator),6)
        coef*=Fraction(p)**whole
        if rem:key.append((p,rem))
    return _clean({tuple(key):coef})

def parse(text):
    if not isinstance(text,str) or not text.strip():raise Invalid("expression required")
    if len(text)>MAX_LENGTH:raise Budget("length")
    try:tree=ast.parse(text.strip().replace("−","-").replace("^","**"),mode="eval")
    except (SyntaxError,ValueError):raise Invalid("syntax")
    if sum(1 for _ in ast.walk(tree))>128:raise Budget("node limit")
    def visit(n,depth=0):
        if depth>MAX_DEPTH:raise Budget("depth")
        def v(x):return visit(x,depth+1)
        if isinstance(n,ast.Constant) and type(n.value) is int:return _r(n.value)
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            a=v(n.operand);return a if isinstance(n.op,ast.UAdd) else _mul(_r(-1),a)
        if isinstance(n,ast.BinOp):
            a,b=v(n.left),v(n.right)
            if isinstance(n.op,ast.Add):return _add(a,b)
            if isinstance(n.op,ast.Sub):return _add(a,b,-1)
            if isinstance(n.op,ast.Mult):return _mul(a,b)
            if isinstance(n.op,ast.Div):return _mul(a,_inverse(b))
            if isinstance(n.op,ast.Pow):return _power(a,_constant(b))
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ("sqrt","cbrt") and len(n.args)==1 and not n.keywords:
            return _power(v(n.args[0]),Fraction(1,2 if n.func.id=="sqrt" else 3))
        raise Invalid("unsupported syntax")
    return visit(tree.body)

_TERM=re.compile(r"([+-]?)(?:(\d+(?:/\d+)?)\*?)?(sqrt|cbrt)\((\d+)\)|([+-]?\d+(?:/\d+)?)")

def simplified(text):
    """Single rational or sum of distinct power-free positive radical terms."""
    s=re.sub(r"\s+","",text.replace("−","-"))
    if not s:raise Invalid("answer required")
    out={};pos=0;seen=set()
    while pos<len(s):
        m=_TERM.match(s,pos)
        if not m or (pos and s[pos] not in "+-"):raise Invalid("simplified answer syntax")
        sign,coef,root,rad,num=m.groups()
        if num is not None:
            try:a=_r(Fraction(num))
            except (ValueError,ZeroDivisionError):raise Invalid("rational coefficient")
            key=()
        else:
            n=int(rad);idx=2 if root=="sqrt" else 3
            if n<2:raise Invalid("radical not simplified")
            factors=_factor(n)
            if any(e>=idx for e in factors.values()):raise Invalid("radical not simplified")
            try:q=Fraction(coef or "1")*(-1 if sign=="-" else 1)
            except (ValueError,ZeroDivisionError):raise Invalid("rational coefficient")
            if not q:raise Invalid("zero radical term")
            a=_mul(_r(q),_power(_r(n),Fraction(1,idx)))
            key=next(iter(a))
        if key in seen:raise Invalid("combine like terms")
        seen.add(key);out=_add(out,a);pos=m.end()
    return out

def _verdict(ok,reason="EXACT_RADICAL"):
    return Verdict("VERIFIED",reason) if ok else Verdict("REJECTED","RADICAL_MISMATCH")

def verify_radical_value(original,answer):
    def run():
        try:target=parse(original)
        except NonReal:return _verdict(answer.strip().lower() in ("no real","no_real"),"EXACT_NONREAL")
        if answer.strip().lower() in ("no real","no_real"):return _verdict(False)
        return _verdict(target==simplified(answer))
    return _guard(run)

def verify_radical_abs(inner,answer):
    def run():
        p=normalize(inner)
        if max(p,default=0)!=1:raise Budget("linear absolute value only")
        match=re.fullmatch(r"abs\((.*)\)",answer.strip())
        if not match:return _verdict(False)
        q=normalize(match[1])
        return _verdict(q==p or q=={k:-v for k,v in p.items()},"EXACT_ABSOLUTE")
    return _guard(run)

def verify_radical_domain(inner,answer):
    """Domain of principal sqrt(linear) with real x."""
    def run():
        p=normalize(inner)
        if max(p,default=0)!=1:raise Budget("linear radicand only")
        match=re.fullmatch(r"x\s*(>=|<=|≥|≤)\s*(.+)",answer.strip())
        if not match:return _verdict(False)
        direction=match[1].replace("≥",">=").replace("≤","<=")
        bound=constant(normalize(match[2]))
        return _verdict(direction==(">=" if p[1]>0 else "<=") and bound==-p.get(0,Fraction(0))/p[1],"EXACT_ROOT_DOMAIN")
    return _guard(run)

def verify_rationalized(n,d,p,q):
    def run():
        a,b=parse(n),parse(d)
        if not b:raise Invalid("zero original denominator")
        # The answer must explicitly have a rational denominator, not merely
        # an equivalent value after cancellation of radicals.
        if re.search(r"sqrt|cbrt",q):
            if not parse(q):raise Invalid("zero answer denominator")
            parse(p)
            return Verdict("REJECTED","IRRATIONAL_DENOMINATOR")
        if "x" in q:raise Invalid("numeric denominator required")
        k=constant(normalize(q))
        if not k:raise Invalid("zero answer denominator")
        return _verdict(_mul(a,_r(k))==_mul(simplified(p),b),"EXACT_RATIONALIZED")
    return _guard(run)
