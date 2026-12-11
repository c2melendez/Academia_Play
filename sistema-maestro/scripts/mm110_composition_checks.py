"""M8 exact, bounded composition/inverse contracts. No bank keys or sampled proofs."""
from fractions import Fraction as Q
from math import isqrt
from mm110_f01_oracle import Verdict,Invalid,Budget,add,mul,clean
from mm110_polygraph_checks import poly,degree,vertex,quad_range
from mm110_sign_checks import at
from mm110_cartesian_checks import q,vec,Limit
from mm110_function_checks import R,affine,finite,singleton,includes,graph,domain as graph_domain,conflicts,same_graph,endpoint_graph
from mm110_interval_checks import Interval,parse,canonical,intersection,complement
def compose(f,g):
    result={}
    for i in range(degree(f),-1,-1):
        result=add(mul(result,g),{0:f.get(i,Q(0))})
        if degree(result)>8:raise Budget("composition degree")
    return result
def rows(s):
    if s=="vacio":return {}
    out={}
    for part in s.split(";"):
        x,y=vec(part,2)
        if x in out and out[x]!=y:raise Invalid("not a function")
        out[x]=y
    if len(out)>32:raise Budget("table")
    return out
def pairs(s):
    if s=="vacio":return set()
    result={vec(t,2) for t in s.split(";")}
    if len(result)>32:raise Budget("pairs")
    return result
def value_claim(s,x):
    return s=="fuera" if x is None else q(s)==x
def chain(f,g,x):
    mid=g.get(x)
    return mid,f.get(mid) if mid is not None else None
def aff_pre(a,b,d):
    if a==0:return R if includes(d,b) else ()
    return affine(d,1/a,-b/a)
def sqrt_q(x):
    if x<0:raise Invalid("negative radical")
    a,b=isqrt(x.numerator),isqrt(x.denominator)
    if a*a!=x.numerator or b*b!=x.denominator:raise Budget("irrational endpoint outside interval contract")
    return Q(a,b)
def square_pre(d):
    # Preimage of an arbitrary rational interval union under t^2.
    pos=intersection(d,(Interval(Q(0),None,True,False),))
    right=canonical([Interval(sqrt_q(i.lo),None if i.hi is None else sqrt_q(i.hi),i.lc,i.hc) for i in pos])
    return canonical(right+affine(right,-1,0))
def square_image(d):
    left=intersection(d,(Interval(None,Q(0),False,True),))
    right=intersection(d,(Interval(Q(0),None,True,False),))
    return canonical([Interval(i.hi**2,None if i.lo is None else i.lo**2,i.hc,i.lc) for i in left]+
        [Interval(i.lo**2,None if i.hi is None else i.hi**2,i.lc,i.hc) for i in right])
def quad_pre(a,h,k,d):
    if not a:raise Budget("quadratic scale")
    return affine(square_pre(affine(d,1/a,-k/a)),1,h)
def quad_image(a,h,k,d):
    if not a:raise Budget("quadratic scale")
    return affine(square_image(affine(d,1,-h)),a,k)
def noninjective_quad(h,d):
    reflected=affine(d,-1,2*h)
    return intersection(intersection(d,reflected),complement((singleton(h),)))
def quad_witness(a,h,k,d,s):
    bad=noninjective_quad(h,d)
    if not bad:return s=="vacio"
    u,v=vec(s,2)
    return u!=v and includes(d,u) and includes(d,v) and a*(u-h)**2+k==a*(v-h)**2+k
def mobius_image(a,b,c,d,domain):
    if not c or a*d==b*c:raise Budget("nondegenerate Mobius")
    pole=-d/c
    if includes(domain,pole):raise Invalid("domain includes pole")
    def endpoint(x):return a/c if x is None else None if x==pole else (a*x+b)/(c*x+d)
    increasing=a*d-b*c>0
    out=[]
    for i in domain:
        l,u=endpoint(i.lo),endpoint(i.hi)
        out.append(Interval(l,u,i.lc and l is not None,i.hc and u is not None) if increasing
            else Interval(u,l,i.hc and u is not None,i.lc and l is not None))
    return canonical(out)
def matrix(s):
    a,b,c,d=vec(s,4)
    if a*d==b*c:raise Budget("singular map")
    return a,b,c,d
def matmul(f,g):
    a,b,c,d=f;e,h,i,j=g
    return a*e+b*i,a*h+b*j,c*e+d*i,c*h+d*j
def ident(m):return m[1]==m[2]==0 and m[0]==m[3]!=0
def inverse_matrix(m):
    a,b,c,d=m
    return d,-b,-c,a
def natural(m):
    a,b,c,d=m
    return complement((singleton(-d/c),)) if c else R
def map_image(m,d):
    a,b,c,e=m
    if not c:return affine(d,a/e,b/e)
    return mobius_image(a,b,c,e,d)
def verdict(ok):return Verdict("VERIFIED","EXACT_COMPOSITION") if ok else Verdict("REJECTED","COMPOSITION_MISMATCH")
def verify(op,stim,step,sol):
    try:
        if not all(isinstance(v,str) for v in (op,stim,step,sol)):raise Invalid("strings")
        if any(len(v)>256 for v in (op,stim,step,sol)):raise Budget("length")
        p,z=step.strip(),sol.strip()
        if op=="chain":
            f,g,x=stim.split("|");f,g,x=poly(f),poly(g),q(x)
            return verdict(vec(p,2)==(at(g,x),at(f,x)) and vec(z,2)==(at(f,at(g,x)),at(g,at(f,x))))
        if op=="table_chain":
            f,g,x=stim.split("|");f,g,x=rows(f),rows(g),q(x)
            m,n=chain(f,g,x);u,v=chain(g,f,x)
            a,b=p.split(",");c,d=z.split(",")
            return verdict(value_claim(a,m) and value_claim(b,u) and value_claim(c,n) and value_claim(d,v))
        if op=="compose":
            f,g=map(poly,stim.split("|"))
            return verdict(poly(p)==compose(f,g) and poly(z)==compose(g,f))
        if op=="decompose":
            expr,ds=stim.split("|");target=poly(expr);d=parse(ds)
            f,g,fd,gd=p.split("|");f,g=poly(f),poly(g)
            # nontrivial decomposition into two nonconstant nonidentity maps.
            if degree(f)<1 or degree(g)<1 or f=={1:Q(1)} or g=={1:Q(1)}:return verdict(False)
            # For polynomial components require unrestricted outer function
            # or affine inner with exact interval preimage.
            df,dg=parse(fd),parse(gd)
            if df==R:actual=dg
            elif degree(g)==1:actual=intersection(dg,aff_pre(g[1],g.get(0,Q(0)),df))
            else:raise Budget("non-affine domain preimage")
            claimed,domain=z.split("|")
            return verdict(compose(f,g)==target==poly(claimed) and actual==d==parse(domain))
        if op=="affine_domain":
            ab,gd,fd=stim.split("|");a,b=vec(ab,2);pre=aff_pre(a,b,parse(fd))
            return verdict(parse(p)==pre and parse(z)==intersection(parse(gd),pre))
        if op=="sqrt_domain":
            ab,excluded,ctx=stim.split("|");a,b=vec(ab,2);e=q(excluded)
            root=aff_pre(a,b,(Interval(Q(0),None,True,False),))
            bad=aff_pre(a,b,(singleton(e*e),)) if e>=0 else ()
            return verdict(parse(p)==root and parse(z)==intersection(intersection(root,complement(bad)),parse(ctx)))
        if op=="reciprocal_domain":
            c,gd,fd=stim.split("|");c=q(c);m=(Q(0),Q(1),Q(1),-c)
            outer=intersection(parse(fd),natural(inverse_matrix(m)))
            pre=map_image(inverse_matrix(m),outer)
            return verdict(parse(p)==pre and parse(z)==intersection(intersection(pre,natural(m)),parse(gd)))
        if op=="quad_domain":
            ahk,gd,fd=stim.split("|");a,h,k=vec(ahk,3);pre=quad_pre(a,h,k,parse(fd))
            return verdict(parse(p)==pre and parse(z)==intersection(parse(gd),pre))
        if op=="table_domain":
            f,g=map(rows,stim.split("|"));target={x for x,y in g.items() if y in f}
            return verdict(finite(p)==set(g) and finite(z)==target)
        if op=="inject_table":
            t=rows(stim);bad={y for y in t.values() if sum(v==y for v in t.values())>1}
            return verdict(finite(p)==bad and z==("no" if bad else "si"))
        if op=="inject_quad":
            ahk,ds=stim.split("|");a,h,k=vec(ahk,3);d=parse(ds)
            if not a:raise Budget("quadratic")
            bad=noninjective_quad(h,d)
            return verdict(quad_witness(a,h,k,d,p) and z==("no" if bad else "si"))
        if op=="inject_affine":
            ab,ds=stim.split("|");a,b=vec(ab,2);d=parse(ds)
            single=not d or len(d)==1 and d[0].lo is not None and d[0].lo==d[0].hi
            ok=bool(a) or single
            return verdict(q(p)==a and z==("si" if ok else "no"))
        if op=="inject_mobius":
            coeff,ds=stim.split("|");a,b,c,d=vec(coeff,4);dom=parse(ds)
            if not c or includes(dom,-d/c):raise Budget("valid Mobius domain")
            det=a*d-b*c
            single=not dom or len(dom)==1 and dom[0].lo is not None and dom[0].lo==dom[0].hi
            return verdict(q(p)==det and z==("si" if det or single else "no"))
        if op=="inverse_pairs":
            t=rows(stim);rev={(y,x) for x,y in t.items()}
            ok=len(set(t.values()))==len(t)
            return verdict(pairs(p)==rev and z==("si" if ok else "no"))
        if op=="construct_inverse":
            source=graph(stim);inverse=[]
            for d,m,b in source:
                for i in d:
                    if i.lo is None or i.hi is None:raise Budget("finite reflection")
                    if i.lo==i.hi:
                        inverse.append(((singleton(m*i.lo+b),),Q(0),i.lo))
                    elif not m:raise Budget("noninjective constant segment")
                    else:inverse.append((affine((i,),m,b),1/m,-b/m))
            if conflicts(inverse):raise Budget("noninjective graph")
            ds,rs=p.split("|")
            return verdict(parse(ds)==graph_domain(inverse) and parse(rs)==graph_domain(source)
                and same_graph(inverse,endpoint_graph(z)))
        if op=="inverse_sets":
            ab,ds=stim.split("|");a,b=vec(ab,2);d=parse(ds)
            if not a:raise Budget("nonconstant")
            return verdict(parse(p)==affine(d,a,b) and parse(z)==d)
        if op=="inverse_point":
            xy,ab=stim.split("|");x,y=vec(xy,2);a,b=vec(ab,2)
            if not a or y!=a*x+b:raise Invalid("point stimulus")
            return verdict(vec(p,2)==(y,x) and q(z)==(y-b)/a)
        if op=="inverse_matrix":
            mat,ds=stim.split("|");m=matrix(mat);d=parse(ds)
            if intersection(d,natural(m))!=d:raise Invalid("original domain")
            claim,domain=z.split("|");inv=matrix(claim)
            # Step is actual swap and solve coefficients, up to nonzero scale.
            proof=matrix(p)
            return verdict(ident(matmul(m,proof)) and ident(matmul(proof,m)) and ident(matmul(m,inv)) and ident(matmul(inv,m)) and parse(domain)==map_image(m,d))
        if op=="inverse_quad":
            ahk,ds=stim.split("|");a,h,k=vec(ahk,3);d=parse(ds)
            if not a or not d:raise Budget("quadratic branch")
            right=intersection(d,(Interval(h,None,True,False),))==d
            left=intersection(d,(Interval(None,h,False,True),))==d
            if not (right or left):raise Budget("restricted branch required")
            branch,hh,kk,aa,domain=z.split("|")
            return verdict(vec(p,3)==(a,h,k) and (branch=="+" and right or branch=="-" and left) and (q(hh),q(kk),q(aa))==(h,k,a) and parse(domain)==quad_image(a,h,k,d))
        if op=="verify_inverse":
            if z not in ("si", "algebra", "dominio"):
                raise Invalid("inverse decision format")
            first_claim, second_claim = p.split("|")
            claimed_fg, claimed_gf = vec(first_claim, 4), vec(second_claim, 4)
            fs,gs,fd,gd=stim.split("|");f,g=matrix(fs),matrix(gs);df,dg=parse(fd),parse(gd)
            if intersection(df,natural(f))!=df or intersection(dg,natural(g))!=dg:raise Invalid("domain")
            fg,gf=matmul(f,g),matmul(g,f)
            # Check claimed matrices of both compositions up to nonzero scale.
            def proportional(m,n):
                j=next(i for i,x in enumerate(n) if x)
                return m[j]!=0 and all(x*n[j]==y*m[j] for x,y in zip(m,n))
            algebra=ident(fg) and ident(gf)
            domains=map_image(f,df)==dg and map_image(g,dg)==df
            target="si" if algebra and domains else "dominio" if algebra else "algebra"
            return verdict(proportional(claimed_fg,fg) and proportional(claimed_gf,gf) and z==target)
        if op=="verify_branch":
            if p not in ("x-h>=0", "x-h<=0") or z not in ("si", "rama", "dominio"):
                raise Invalid("inverse branch condition or decision format")
            ahk,ds,branch,ids=stim.split("|");a,h,k=vec(ahk,3);d=parse(ds);inv=parse(ids)
            if not a or not d or branch not in ("+","-"):raise Budget("branch")
            side=intersection(d,(Interval(h,None,True,False),) if branch=="+" else (Interval(None,h,False,True),))==d
            domain=quad_image(a,h,k,d)==inv
            return verdict(p==("x-h>=0" if branch=="+" else "x-h<=0") and z==("si" if side and domain else "rama" if not side else "dominio"))
        if op=="calibrate":
            coeff,ds,ys,units=stim.split("|");a,b,c,d=vec(coeff,4);domain=parse(ds);y=q(ys)
            if not a*c:raise Budget("nonzero chain")
            m,n=a*c,c*b+d;model,rg,ux,uy=p.split("|")
            expected=affine(domain,m,n);x=(y-n)/m
            return verdict(poly(model)==clean({1:m,0:n}) and parse(rg)==expected and ux+","+uy==units and value_claim(z,x if includes(domain,x) else None))
        if op=="recover_quad":
            ahk,ds,ys,units=stim.split("|");a,h,k=vec(ahk,3);d=parse(ds);y=q(ys)
            target=intersection(d,quad_pre(a,h,k,(singleton(y),)))
            model,rg,ux,uy=p.split("|")
            f=clean({2:a,1:-2*a*h,0:a*h*h+k})
            return verdict(poly(model)==f and parse(rg)==quad_image(a,h,k,d) and ux+","+uy==units and parse(z)==target)
        if op=="recover_discrete":
            coeff,ds,ys,units=stim.split("|");a,b=vec(coeff,2);d=finite(ds);y=q(ys)
            model,rg,ux,uy=p.split("|")
            return verdict(poly(model)==clean({1:a,0:b}) and finite(rg)=={a*x+b for x in d} and ux+","+uy==units and finite(z)=={x for x in d if a*x+b==y})
        return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Budget,Limit):return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Invalid,ValueError,TypeError,IndexError,ZeroDivisionError):return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")
