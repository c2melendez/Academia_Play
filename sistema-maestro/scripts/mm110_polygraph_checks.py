"""M7 bounded exact polynomial/rational graph contracts, independent of bank keys."""
from fractions import Fraction as Q
from math import gcd,lcm
import re
from mm110_f01_oracle import normalize,add,mul,clean,Invalid,Budget,Verdict
from mm110_rational_checks import _divisors,_synthetic,rational_roots
from mm110_equation_checks import verify_quadratic
from mm110_sign_checks import at,sign_regions,factor_proof
from mm110_interval_checks import Interval,parse,canonical,intersection,complement
from mm110_cartesian_checks import q,vec,Limit
from mm110_function_checks import finite,singleton,includes
ONE={0:Q(1)}
R=(Interval(None,None),)
def degree(p):return max(p,default=-1)
def poly(s):
    p=normalize(s)
    if degree(p)>8:raise Budget("M7 degree")
    return p
def factors(s):
    fs=s.split(";")
    if not 1<=len(fs)<=9:raise Budget("factor count")
    p=ONE
    for f in fs:p=mul(p,poly(f))
    if not p or degree(p)>8:raise Budget("nonzero bounded polynomial")
    roots=factor_proof(p,s)
    if roots is None:raise Invalid("factor proof")
    counts={}
    for root in roots:
        rest=p;n=0
        while degree(rest)>0:
            nextp,rem=_synthetic(rest,root)
            if rem:break
            n+=1;rest=nextp
        counts[root]=n
    return p,counts
def factor_value(p,x,n):
    for _ in range(n):
        p,rem=_synthetic(p,x)
        if rem:raise Invalid("factor order")
    return at(p,x)
def orders(s):
    if s.strip()=="vacio":return {}
    parts=s.split(";")
    if len(parts)>8:raise Budget("order count")
    out={}
    for part in parts:
        root,n=part.split(":");root=q(root);n=q(n)
        if root in out or n.denominator!=1 or not 1<=n<=8:raise Invalid("multiplicity")
        out[root]=n
    return out
def rational(s):
    n,d=s.split("|");p,nr=factors(n);v,dr=factors(d)
    return p,v,nr,dr
def exclusions(dr):return complement(tuple(singleton(x) for x in sorted(dr)))
def division(p,d):
    if not d:raise Invalid("zero divisor")
    rest=dict(p);quo={}
    while rest and degree(rest)>=degree(d):
        k=degree(rest)-degree(d);c=rest[degree(rest)]/d[degree(d)]
        quo[k]=c;rest=add(rest,mul(d,{k:c}),-1)
    return clean(quo),rest
def holes(p,d,nr,dr):
    result={}
    for x,k in dr.items():
        n=nr.get(x,0)
        if n>=k:
            result[x]=Q(0) if n>k else factor_value(p,x,n)/factor_value(d,x,k)
    return result
def pairs(s):
    if s.strip()=="vacio":return {}
    out={}
    for part in s.split(";"):
        x,y=vec(part,2)
        if x in out:raise Invalid("duplicate point")
        out[x]=y
    return out
def sides(p,d,nr,dr):
    out={}
    for x,k in dr.items():
        n=nr.get(x,0)
        if n>=k:continue
        sign="+" if factor_value(p,x,n)/factor_value(d,x,k)>0 else "-"
        left=sign if (k-n)%2==0 else ("-" if sign=="+" else "+")
        out[x]=left+sign
    return out
def side_claim(s):
    if s.strip()=="vacio":return {}
    out={}
    for part in s.split(";"):
        x,sign=part.split(":");x=q(x)
        if x in out or sign not in ("++","+-","-+","--"):raise Invalid("side signs")
        out[x]=sign
    return out
def end_behavior(p):
    n=degree(p)
    if n<1:raise Budget("nonconstant")
    right="+" if p[n]>0 else "-"
    left=right if n%2==0 else ("-" if right=="+" else "+")
    return left+right
def vertex(p):
    if degree(p)!=2:raise Budget("quadratic")
    a=p[2];h=-p.get(1,Q(0))/(2*a);return a,h,at(p,h)
def square_form(s,p):
    # Explicit completed-square form, not a copy of the expanded original.
    normalized = poly(s)
    t=re.sub(r"\s+","",s).replace("−","-").replace("²","^2")
    m=re.fullmatch(r"([+-]?(?:\d+(?:/\d+)?)?\*?)(?:\(([^()]+)\)|(x))\^2([+-]\d+(?:/\d+)?)?",t)
    if not m:return False
    prefix=m.group(1).removesuffix("*")
    scale=Q(-1) if prefix=="-" else Q(1) if prefix in ("","+") else q(prefix)
    inner=poly(m.group(2) or m.group(3))
    a,h,k=vertex(p)
    return degree(inner)==1 and inner.get(1)==1 and inner.get(0,Q(0))==-h and scale==a and q(m.group(4) or "0")==k and normalized==p
def quad_range(p,d):
    a,h,k=vertex(p);out=[]
    for half,reverse in ((Interval(None,h,False,True),a>0),(Interval(h,None,True,False),a<0)):
        for i in intersection(d,(half,)):
            l=None if i.lo is None else at(p,i.lo);u=None if i.hi is None else at(p,i.hi)
            out.append(Interval(u,l,i.hc,i.lc) if reverse else Interval(l,u,i.lc,i.hc))
    return canonical(out)
def candidates(p):
    if degree(p)<1:raise Budget("nonconstant")
    zero=0 not in p
    shift=min(p);p={k-shift:v for k,v in p.items()}
    if degree(p)==0:return {Q(0)} if zero else set()
    scale=lcm(*(v.denominator for v in p.values()))
    if scale.bit_length()>256:raise Budget("scale")
    ints=[int(v*scale) for v in p.values()];g=gcd(*ints)
    a=_divisors(abs(int(p[0]*scale)//g));b=_divisors(abs(int(p[degree(p)]*scale)//g))
    if len(a)*len(b)*2>4096:raise Budget("candidate count")
    return {Q(s*n,d) for s in (-1,1) for n in a for d in b}|({Q(0)} if zero else set())
def verdict(ok):return Verdict("VERIFIED","EXACT_POLY_GRAPH") if ok else Verdict("REJECTED","POLY_GRAPH_MISMATCH")
def verify(op,stim,step,sol):
    try:
        if not all(isinstance(x,str) for x in (op,stim,step,sol)):raise Invalid("strings")
        if any(len(x)>256 for x in (op,stim,step,sol)):raise Budget("length")
        p,z=step.strip(),sol.strip()
        if op in ("residue", "ivt") and z not in ("si", "no"):
            raise Invalid("polynomial decision format")
        if op=="construct_poly":
            r,m,s,n,y0=vec(stim,5)
            if not r<s or not r*s or not y0 or any(t.denominator!=1 or t<1 for t in (m,n)) or m+n>8:raise Budget("bounded factored model")
            A=y0/((-r)**int(m)*(-s)**int(n))
            ca,cr,cm,cs,cn=vec(z,5)
            f={0:A}
            for root,count in ((r,m),(s,n)):
                for _ in range(int(count)):f=mul(f,{1:Q(1),0:-root})
            end,pos,neg=p.split("|")
            positive,negative=parse(pos),parse(neg)
            if end not in ("++","+-","-+","--"):raise Invalid("end signs")
            return verdict((ca,cr,cm,cs,cn)==(A,r,m,s,n) and end==end_behavior(f)
                and positive==sign_regions(f,ONE,(r,s),(),">")
                and negative==sign_regions(f,ONE,(r,s),(),"<"))
        if op=="construct_rational":
            A,zr,pole,h=vec(stim,4)
            if not A or len({zr,pole,h})!=3:raise Budget("distinct zero pole hole")
            claimed=vec(z,4)
            # Original factors, including the removable exclusion, are kept.
            num=mul({0:A},mul({1:Q(1),0:-zr},{1:Q(1),0:-h}))
            den=mul({1:Q(1),0:-pole},{1:Q(1),0:-h})
            nr={zr:1,h:1};dr={pole:1,h:1}
            ds,hy,lateral,pos,neg=p.split("|")
            domain,hole=(parse(ds),q(hy))
            positive,negative=parse(pos),parse(neg)
            if lateral not in ("++","+-","-+","--"):raise Invalid("side signs")
            return verdict(claimed==(A,zr,pole,h) and domain==exclusions(dr)
                and hole==holes(num,den,nr,dr)[h] and lateral==sides(num,den,nr,dr)[pole]
                and positive==sign_regions(num,den,nr,dr,">")
                and negative==sign_regions(num,den,nr,dr,"<"))
        if op=="construct_quadratic":
            target=poly(stim)
            vertex(target)  # reject nonquadratic target
            a,h,k=vec(z,3)
            ds,rs=p.split("|")
            domain,range_claim=parse(ds),parse(rs)
            # Exact coefficient identity of the student's entire quadratic,
            # not just equality of a vertex or several sampled points.
            claimed=clean({2:a,1:-2*a*h,0:a*h*h+k})
            return verdict(claimed==target and domain==R and range_claim==quad_range(target,R))
        if op=="vertex":
            f=poly(stim);a,h,k=vertex(f)
            v,axis,rng=z.split("|")
            claimed_vertex, claimed_axis, claimed_range = vec(v, 2), q(axis), parse(rng)
            return verdict(square_form(p,f) and claimed_vertex==(h,k)
                           and claimed_axis==h and claimed_range==quad_range(f,R))
        if op=="quad_zeros":
            # Existing radical oracle verifies complete real root set.
            f=poly(stim);a,h,k=vertex(f)
            b=f.get(1,Q(0));c=f.get(0,Q(0));delta=b*b-4*a*c
            claimed_delta=q(p)
            v=verify_quadratic(stim+"=0","formula",";".join(map(str,(a,b,c,delta))),z)
            if v.reason=="INVALID_FORMAT_OR_DOMAIN":return v
            if v.status=="INCONCLUSIVE":return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
            return verdict(claimed_delta==delta and v.status=="VERIFIED")
        if op=="quad_interval":
            f,ds=stim.split("|");f=poly(f);a,h,k=vertex(f)
            claimed_vertex, claimed_range = vec(p, 2), parse(z)
            return verdict(claimed_vertex==(h,k) and claimed_range==quad_range(f,parse(ds)))
        if op=="end":
            f=poly(stim);n=degree(f)
            if n<1:raise Budget("nonconstant")
            degree_claim, coefficient_claim = vec(p, 2)
            if not re.fullmatch(r"[+-]{2}\|[+-]?\d+", z):
                raise Invalid("end signs or turn count")
            return verdict((degree_claim, coefficient_claim)==(n,f[n])
                           and z==end_behavior(f)+"|"+str(n-1))
        if op=="constant":
            f=poly(stim)
            if degree(f)>0:raise Budget("constant only")
            if p != "indefinido":
                q(p)
            claimed_value = q(z)
            return verdict(p==("indefinido" if not f else "0") and claimed_value==f.get(0,Q(0)))
        if op=="multiplicity":
            f,fs=stim.split("|");target=poly(f);prod,counts=factors(fs)
            claimed_product, claimed_orders = poly(p), orders(z)
            return verdict(claimed_product==target==prod and claimed_orders==counts)
        if op=="candidates":
            f=poly(stim);cs=candidates(f)
            claimed_candidates, claimed_roots = finite(p), finite(z)
            return verdict(claimed_candidates==cs and claimed_roots=={x for x in cs if at(f,x)==0})
        if op=="residue":
            f,x=stim.split("|");f=poly(f);x=q(x);val=at(f,x)
            return verdict(q(p)==val and z==("si" if not val else "no"))
        if op=="poly_sign":
            f,roots=factors(stim);pos,neg=z.split("|")
            claimed_orders = orders(p)
            claimed_positive, claimed_negative = parse(pos), parse(neg)
            return verdict(claimed_orders==roots and claimed_positive==sign_regions(f,ONE,roots,(),">")
                and claimed_negative==sign_regions(f,ONE,roots,(),"<"))
        if op=="ivt":
            f,xs=stim.split("|");f=poly(f);x,y=vec(xs,2)
            if x>=y:raise Invalid("ordered endpoints")
            u,v=at(f,x),at(f,y)
            return verdict(vec(p,2)==(u,v) and z==("si" if u*v<0 else "no"))
        if op=="rational_structure":
            n,d,nr,dr=rational(stim);hs,ps,zeros,cut=z.split("|")
            claimed_domain, claimed_holes = parse(p), pairs(hs)
            claimed_poles, claimed_zeros = finite(ps), finite(zeros)
            claimed_cut = None if cut=="fuera" else q(cut)
            cut_at_zero = None if Q(0) in dr else at(n,Q(0))/at(d,Q(0))
            return verdict(claimed_domain==exclusions(dr) and claimed_holes==holes(n,d,nr,dr)
                and claimed_poles==set(sides(n,d,nr,dr)) and claimed_zeros==set(nr)-set(dr)
                and claimed_cut==cut_at_zero)
        if op=="asymptote":
            n,d,nr,dr=rational(stim);quo,rem=division(n,d)
            a,b=p.split("|");horizontal,side=z.split("|")
            claimed_quotient, claimed_remainder = poly(a), poly(b)
            claimed_line = None if horizontal=="ninguna" else poly(horizontal)
            claimed_sides = side_claim(side)
            line = None if degree(quo)>1 else quo
            return verdict(claimed_quotient==quo and claimed_remainder==rem
                and claimed_line==line and claimed_sides==sides(n,d,nr,dr))
        if op=="rational_sign":
            n,d,nr,dr=rational(stim);pos,neg=z.split("|")
            claimed_domain = parse(p)
            claimed_positive, claimed_negative = parse(pos), parse(neg)
            return verdict(claimed_domain==exclusions(dr) and claimed_positive==sign_regions(n,d,nr,dr,">")
                and claimed_negative==sign_regions(n,d,nr,dr,"<"))
        if op=="crossing":
            n,d,nr,dr=rational(stim);quo,rem=division(n,d)
            if degree(quo)>1:raise Budget("line asymptote only")
            claimed_quotient, claimed_remainder = map(poly, p.split("|"))
            claimed_crossings = parse(z)
            matching_division = (claimed_quotient, claimed_remainder) == (quo, rem)
            if not rem:return verdict(matching_division and claimed_crossings == exclusions(dr))
            if degree(rem)==2 and rem.get(1,Q(0))**2-4*rem[2]*rem.get(0,Q(0))<0:roots=set()
            else:roots=rational_roots(rem)
            crossings = canonical([singleton(x) for x in roots if x not in dr])
            return verdict(matching_division and claimed_crossings == crossings)
        if op=="cost":
            fixed,variable,ds,ux,uy=stim.split("|");fixed,variable=q(fixed),q(variable);d=finite(ds)
            if fixed<=0 or variable<0 or not d or any(x<=0 or x.denominator!=1 for x in d):raise Budget("positive integer lots")
            model,inputs,unitx,unity=p.split("|")
            # Exact model identity: numerator over n with original n!=0.
            n,dn=model.split("/")
            numerator = poly(n.strip().removeprefix("(").removesuffix(")"))
            denominator, claimed_inputs = poly(dn), finite(inputs)
            x=max(d);count,cost=vec(z,2)
            expected_numerator = {k:v for k,v in [(0,fixed),(1,variable)] if v}
            return verdict(numerator==expected_numerator and denominator=={1:Q(1)}
                and claimed_inputs==d and unitx==ux and unity==uy and (count,cost)==(x,fixed/x+variable))
        if op=="area":
            f,ds,ux,uy=stim.split("|");f=poly(f);a,h,k=vertex(f);d=parse(ds)
            model,domain,unitx,unity=p.split("|");rng=quad_range(f,d)
            if not rng or a>=0:raise Budget("concave area")
            hi=rng[-1].hi
            if hi is None:raise Budget("bounded area")
            claimed_model, claimed_domain = poly(model), parse(domain)
            optimum = None if z=="ninguno" else vec(z,2)
            good = optimum is None if not rng[-1].hc else (
                optimum is not None and includes(d,optimum[0]) and optimum[1]==hi==at(f,optimum[0])
            )
            return verdict(claimed_model==f and claimed_domain==d and unitx==ux and unity==uy and good)
        return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Budget,Limit):return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Invalid,ValueError,TypeError,IndexError,ZeroDivisionError):return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")
