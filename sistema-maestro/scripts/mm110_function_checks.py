"""M6 exact, bounded mathematical kernel; no bank keys, eval or sampled proofs.

Graph contract: finite list of affine rules on rational intervals (singletons
allowed), with explicit open/closed boundaries. A vertical segment with two
distinct y values is represented by the separate vertical relation operation.
Unsupported non-affine graphs are not silently approximated.
"""
from fractions import Fraction as Q
from math import isqrt
from mm110_f01_oracle import Verdict
from mm110_cartesian_checks import q,vec,Limit
from mm110_interval_checks import Interval,parse,canonical,intersection,complement

R=(Interval(None,None),)
def singleton(x):return Interval(x,x,True,True)
def includes(d,x):return bool(intersection(d,(singleton(x),)))
def affine(d,a,b):
    if not a:
        return (singleton(b),) if d else ()
    def endpoint(x):return None if x is None else a*x+b
    return canonical([Interval(endpoint(i.lo),endpoint(i.hi),i.lc,i.hc) if a>0
        else Interval(endpoint(i.hi),endpoint(i.lo),i.hc,i.lc) for i in d])
def finite(s):
    if s.strip()=="vacio":return set()
    parts=s.split(",")
    if len(parts)>32:raise Limit("set")
    return {q(x) for x in parts}
def rules(s):
    parts=s.split(";")
    if len(parts)>12:raise Limit("rules")
    out=[]
    for part in parts:
        d,m,b=part.split("|")
        domain=parse(d)
        if not domain:raise ValueError("empty rule")
        out.append((domain,q(m),q(b)))
    return out
def conflicts(rs):
    for i,(d,m,b) in enumerate(rs):
        for e,n,c in rs[:i]:
            overlap=intersection(d,e)
            if not overlap or (m,b)==(n,c):continue
            if m==n:return True
            same=(c-b)/(m-n)
            if overlap!=(singleton(same),):return True
    return False
def graph(s):
    rs=rules(s)
    if conflicts(rs):raise Limit("not a function")
    return rs
def domain(rs):return canonical([i for d,_,_ in rs for i in d])
def image(rs):return canonical([i for d,m,b in rs for i in affine(d,m,b)])
def values(rs,x):return {m*x+b for d,m,b in rs if includes(d,x)}
def preimages(rs,y):
    out=[]
    for d,m,b in rs:
        if m:
            x=(y-b)/m
            if includes(d,x):out.append(singleton(x))
        elif b==y:out.extend(d)
    return canonical(out)
def pointset(s):
    return tuple(singleton(x) for x in sorted(finite(s)))
def endpoint_graph(text):
    """Parse learner-produced finite segments, exact rationals, explicit endpoints."""
    parts=text.split(";")
    if len(parts)>12:raise Limit("segments")
    rs=[]
    for part in parts:
        x,y,z,w,lc,hc=part.split(",")
        x,y,z,w=q(x),q(y),q(z),q(w)
        if lc not in ("open","closed") or hc not in ("open","closed"):
            raise ValueError("endpoint state")
        if z<x or (x==z and (y!=w or lc!="closed" or hc!="closed")):
            raise ValueError("nonfunction or empty segment")
        d=(Interval(x,z,lc=="closed",hc=="closed"),)
        m=(w-y)/(z-x) if x!=z else Q(0)
        rs.append((d,m,y-m*x))
    return rs

def same_graph(expected,claimed):
    """Exact equality of functions; partition, ordering and redundant overlaps do not matter."""
    if conflicts(claimed) or domain(expected)!=domain(claimed):return False
    for d,m,b in expected:
        for e,n,c in claimed:
            overlap=intersection(d,e)
            if not overlap or (m,b)==(n,c):continue
            # Unequal affine expressions agree at at most one abscissa.
            if m==n or overlap!=(singleton((c-b)/(m-n)),):return False
    return True

def verdict(ok):return Verdict("VERIFIED","EXACT_FUNCTION") if ok else Verdict("REJECTED","FUNCTION_MISMATCH")

def verify(op,stim,step,sol):
    try:
        if not all(isinstance(v,str) for v in (op,stim,step,sol)):raise ValueError("input")
        if any(len(v)>256 for v in (op,stim,step,sol)):raise Limit("length")
        p,z=step.strip(),sol.strip()
        if op in ("relation", "relation_graph", "vertical") and z not in ("si", "no"):
            raise ValueError("function decision format")
        if op=="relation":
            declared,pairs=stim.split("|");d=finite(declared)
            rows=[vec(t,2) for t in pairs.split(";")] if pairs else []
            if len(rows)>32:raise Limit("pairs")
            missing=d-{x for x,y in rows};extra={x for x,y in rows}-d
            multiple={x for x in d if len({y for a,y in rows if a==x})>1}
            bad=missing|extra|multiple
            # All offending inputs, not a yes/no label alone.
            return verdict(finite(p)==bad and z==("no" if bad else "si"))
        if op=="relation_graph":
            if p not in ("ninguno", "cobertura", "conflicto", "cobertura_y_conflicto"):
                raise ValueError("coverage and uniqueness format")
            ds,rs=stim.split("#");d=parse(ds);rr=rules(rs)
            uncovered=domain(rr)!=d; clash=conflicts(rr)
            expected="cobertura_y_conflicto" if uncovered and clash else "cobertura" if uncovered else "conflicto" if clash else "ninguno"
            return verdict(p==expected and z==("no" if uncovered or clash else "si"))
        if op=="vertical":
            x,y1,y2=vec(stim,3)
            return verdict(q(p)==x and z==("si" if y1==y2 else "no"))
        if op=="evaluate":
            # Polynomial coefficients in ascending order, rational argument.
            cs,x=stim.split("|");coeff=[q(v) for v in cs.split(",")];x=q(x)
            if not 1<=len(coeff)<=9:raise Limit("degree")
            terms=tuple(c*x**i for i,c in enumerate(coeff))
            claimed_terms, claimed_value = vec(p,len(terms)), q(z)
            return verdict(claimed_terms==terms and claimed_value==sum(terms))
        if op=="shift_evaluate":
            cs,a,h=stim.split("|");coeff=[q(v) for v in cs.split(",")];x=q(a)+q(h)
            if not 1<=len(coeff)<=9:raise Limit("degree")
            claimed_input, claimed_value = q(p), q(z)
            return verdict(claimed_input==x and claimed_value==sum(c*x**i for i,c in enumerate(coeff)))
        if op=="preimage":
            rs,ys=stim.split("#");rr=graph(rs);y=q(ys)
            claimed_domain, claimed_preimage = parse(p), parse(z)
            return verdict(claimed_domain==domain(rr) and claimed_preimage==preimages(rr,y))
        if op=="restricted_domain":
            # sqrt(a*x+b)/(x-c), intersect with explicit contextual domain.
            a,b,c,ctx=stim.split("|");a,b,c=q(a),q(b),q(c)
            rad=R if a==0 and b>=0 else () if a==0 else (Interval(-b/a,None,True,False),) if a>0 else (Interval(None,-b/a,False,True),)
            restricted=intersection(intersection(rad,complement((singleton(c),))),parse(ctx))
            domain_claim,result_claim=parse(p),parse(z)
            return verdict(domain_claim==rad and result_claim==restricted)
        if op=="discrete_domain":
            a,b,c,ds=stim.split("|");a,b,c=q(a),q(b),q(c);d=finite(ds)
            root_ok={x for x in d if a*x+b>=0}
            root_claim,result_claim=finite(p),finite(z)
            return verdict(root_claim==root_ok and result_claim==root_ok-{c})
        if op=="hole_domain":
            excluded,ctx=stim.split("|");c=q(excluded)
            exclusion_claim,domain_claim=q(p),parse(z)
            return verdict(exclusion_claim==c and domain_claim==intersection(complement((singleton(c),)),parse(ctx)))
        if op=="construct_piecewise":
            rr=graph(stim);claimed=endpoint_graph(z)
            return verdict(parse(p)==domain(rr) and same_graph(rr,claimed))
        if op=="projection":
            rr=graph(stim)
            domain_claim,image_claim=parse(p),parse(z)
            return verdict(domain_claim==domain(rr) and image_claim==image(rr))
        if op=="graph_read":
            rs,xs=stim.split("#");rr=graph(rs);x=q(xs);v=values(rr,x)
            zeros_claim=parse(p)
            value_claim=None if z=="fuera" else q(z)
            return verdict(zeros_claim==preimages(rr,Q(0)) and value_claim==(next(iter(v)) if v else None))
        if op=="rate":
            rs,xs=stim.split("#");rr=graph(rs);a,b=vec(xs,2)
            if a==b:raise Limit("same abscissa")
            va,vb=values(rr,a),values(rr,b)
            if not va or not vb:raise Limit("outside domain")
            dy=next(iter(vb))-next(iter(va));dx=b-a
            claimed_differences, claimed_rate = vec(p,2), q(z)
            return verdict(claimed_differences==(dx,dy) and claimed_rate==dy/dx)
        if op=="variation":
            # One affine piece: classification on its stated non-singleton interval.
            rr=graph(stim)
            if len(rr)!=1:raise Limit("piece scope")
            d,m,b=rr[0]
            if len(d)!=1 or d[0].lo==d[0].hi and d[0].lo is not None:raise Limit("singleton")
            return verdict(parse(p)==d and z==("creciente" if m>0 else "decreciente" if m<0 else "constante"))
        if op=="variation_segments":
            rr=graph(stim)
            if any(len(d)!=1 or d[0].lo is not None and d[0].lo==d[0].hi for d,m,b in rr):raise Limit("nondegenerate pieces")
            # Classification is for each supplied piece in stated order,
            # not a claim of maximal monotonic intervals across jumps.
            given=p.split(";");classes=z.split(";")
            return verdict(len(given)==len(rr)==len(classes) and all(
                parse(ds)==d and kind==("creciente" if m>0 else "decreciente" if m<0 else "constante")
                for ds,kind,(d,m,b) in zip(given,classes,rr)))
        if op=="extrema":
            rr=graph(stim);im=image(rr)
            if not im:raise Limit("empty graph")
            lo,hi=im[0].lo,im[-1].hi
            # Report attained absolute minimum and maximum VALUES; step is location sets.
            minimum=lo if im[0].lc else None;maximum=hi if im[-1].hc else None
            low,high=z.split(";");loc1,loc2=p.split(";")
            claimed_min, claimed_max = (None if v=="ninguno" else q(v) for v in (low,high))
            claimed_min_locations, claimed_max_locations = parse(loc1), parse(loc2)
            return verdict(claimed_min==minimum and claimed_max==maximum and
                claimed_min_locations==(() if minimum is None else preimages(rr,minimum)) and
                claimed_max_locations==(() if maximum is None else preimages(rr,maximum)))
        if op=="local_extremum":
            rs,xs=stim.split("#");rr=graph(rs);x=q(xs);vv=values(rr,x)
            if not vv:raise Limit("point outside domain")
            v=next(iter(vv));minimum=maximum=True
            # Relative-domain, non-strict local extrema. On each side only
            # intervals accumulating at x matter; isolated points satisfy both.
            for d,m,b in rr:
                for i in d:
                    left=(i.lo is None or i.lo<x) and (i.hi is None or i.hi>=x)
                    right=(i.hi is None or i.hi>x) and (i.lo is None or i.lo<=x)
                    for direction,present in ((-1,left),(1,right)):
                        if not present:continue
                        gap=m*x+b-v
                        sign=gap if gap else direction*m
                        if sign<0:minimum=False
                        if sign>0:maximum=False
            target="ambos" if minimum and maximum else "minimo" if minimum else "maximo" if maximum else "ninguno"
            return verdict(q(p)==v and z==target)
        if op in ("generator","generator_match"):
            names={"x":"identidad","2":"constante_no_nula","abs(x)":"valor_absoluto","x^2":"cuadratica","x^3":"cubica","sqrt(x)":"raiz","1/x":"reciproca","0":"cero"}
            if op=="generator_match" and "#" in stim:
                formula,ds=stim.split("#")
                name=names.get(formula)
                if name is None:raise Limit("generator")
                family,claim=z.split("|")
                if family!=name:return verdict(False)
                return verify("generator_restricted",name+"#"+ds,p,claim)
            name=stim if op=="generator" else names.get(stim)
            catalog={
                "identidad":("r","r","impar"),
                "constante_no_nula":("r","[2,2]","par"),
                "valor_absoluto":("r","[0,inf)","par"),
                "cuadratica":("r","[0,inf)","par"),
                "cubica":("r","r","impar"),
                "raiz":("[0,inf)","[0,inf)","ninguna"),
                "reciproca":("(-inf,0) union (0,inf)","(-inf,0) union (0,inf)","impar"),
                "cero":("r","[0,0]","ambas")}
            if name not in catalog:raise Limit("generator")
            ds,rs,parity=catalog[name];d,r=p.split(";")
            if op=="generator_match":
                family,claim=z.split("|")
                return verdict(parse(d)==parse(ds) and parse(r)==parse(rs) and family==name and claim==parity)
            return verdict(parse(d)==parse(ds) and parse(r)==parse(rs) and z==parity)
        if op=="generator_restricted":
            name,ds=stim.split("#");d=parse(ds)
            if not d or any(i.lo is None or i.hi is None for i in d):raise Limit("bounded domain")
            if name not in ("cuadratica","cubica","valor_absoluto","identidad","constante_no_nula","cero","raiz","reciproca"):raise Limit("generator scope")
            if name=="cuadratica" or name=="valor_absoluto":
                left=intersection(d,(Interval(None,Q(0),False,True),))
                right=intersection(d,(Interval(Q(0),None,True,False),))
                fn=(lambda x:x*x) if name=="cuadratica" else abs
                result=canonical([Interval(fn(i.hi),fn(i.lo),i.hc,i.lc) for i in left]+
                                 [Interval(fn(i.lo),fn(i.hi),i.lc,i.hc) for i in right])
            elif name=="cubica":result=canonical([Interval(i.lo**3,i.hi**3,i.lc,i.hc) for i in d])
            elif name=="identidad":result=d
            elif name=="raiz":
                # Exact rational endpoints only; no approximation or rounding.
                def root(x):
                    if x<0:raise Limit("negative root domain")
                    a,b=isqrt(x.numerator),isqrt(x.denominator)
                    if a*a!=x.numerator or b*b!=x.denominator:raise Limit("irrational endpoint")
                    return Q(a,b)
                result=canonical([Interval(root(i.lo),root(i.hi),i.lc,i.hc) for i in d])
            elif name=="reciproca":
                # Each component must stay strictly on one side of zero.
                if any(i.lo<=0<=i.hi for i in d):raise Limit("reciprocal endpoint or pole")
                result=canonical([Interval(1/i.hi,1/i.lo,i.hc,i.lc) for i in d])
            else:result=(singleton(Q(0 if name=="cero" else 2)),)
            symmetric=d==affine(d,-1,0)
            only_zero=d==(singleton(Q(0)),)
            parity="ninguna" if not symmetric else "ambas" if name=="cero" or only_zero and name!="constante_no_nula" else "impar" if name in ("cubica","identidad","reciproca") else "par"
            ds_answer,rs_answer=p.split(";")
            domain_claim,range_claim=parse(ds_answer),parse(rs_answer)
            if z not in ("par","impar","ambas","ninguna"):raise ValueError("parity format")
            return verdict(domain_claim==d and range_claim==result and z==parity)
        if op=="transform_point":
            a,b,h,k,u,v=vec(stim,6)
            if not a or not b:raise Limit("nonzero scales only")
            claimed_abscissa, claimed_point = q(p), vec(z,2)
            return verdict(claimed_abscissa==u/b+h and claimed_point==(u/b+h,a*v+k))
        if op=="construct_transform":
            coeff,rs=stim.split("#");a,b,h,k=vec(coeff,4)
            if not a or not b:raise Limit("nonzero scales only")
            source=graph(rs)
            # u=b(x-h), so transform each entire affine piece, not just its endpoints.
            if any(i.lo is None or i.hi is None for d,m,c in source for i in d):raise Limit("finite construction only")
            transformed=[(affine(d,1/b,h),a*m*b,a*(c-m*b*h)+k) for d,m,c in source]
            claimed_domain, claimed_graph = parse(p), endpoint_graph(z)
            return verdict(claimed_domain==domain(transformed) and same_graph(transformed,claimed_graph))
        if op=="transform_sets":
            coeff,ds,rs=stim.split("#");a,b,h,k=vec(coeff,4)
            if not a or not b:raise Limit("nonzero scales only")
            claimed_domain, claimed_range = parse(p), parse(z)
            return verdict(claimed_domain==affine(parse(ds),1/b,h) and claimed_range==affine(parse(rs),a,k))
        if op=="discrete_piecewise":
            rs,ds,xs,ux,uy=stim.split("#");rr=rules(rs);d=finite(ds);x=q(xs)
            if not d or any(len(values(rr,t))!=1 for t in d):raise Limit("invalid discrete model")
            claimed,px,py=p.split("|")
            claimed_domain=finite(claimed)
            claimed_value=None if z=="fuera" else q(z)
            expected_value=next(iter(values(rr,x))) if x in d else None
            return verdict(claimed_domain==d and px==ux and py==uy and claimed_value==expected_value)
        if op=="piecewise":
            rs,xs,ux,uy=stim.split("#");rr=graph(rs);x=q(xs)
            d,px,py=p.split("|");v=values(rr,x)
            claimed_domain=parse(d)
            claimed_value=None if z=="fuera" else q(z)
            expected_value=next(iter(v)) if v else None
            return verdict(claimed_domain==domain(rr) and px==ux and py==uy and claimed_value==expected_value)
        return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except Limit:return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (ValueError,TypeError,IndexError,ZeroDivisionError):return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")
