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


def table_claim_pair(claim):
    first, second = claim.split(",")
    return tuple(None if cell == "fuera" else q(cell) for cell in (first, second))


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
def quad_witness(a, h, k, domain, claim, has_collision):
    if claim == "vacio":
        return not has_collision
    u, v = vec(claim, 2)
    return (has_collision and u != v and includes(domain, u) and includes(domain, v)
            and a * (u - h)**2 + k == a * (v - h)**2 + k)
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
        if op in ("inject_table", "inject_quad", "inject_affine", "inject_mobius") and z not in ("si", "no"):
            raise Invalid("injectivity decision format")
        if op=="chain":
            f,g,x=stim.split("|");f,g,x=poly(f),poly(g),q(x)
            intermediate,final=vec(p,2),vec(z,2)
            gx,fx=at(g,x),at(f,x)
            return verdict(intermediate==(gx,fx) and final==(at(f,gx),at(g,fx)))
        if op=="table_chain":
            f,g,x=stim.split("|");f,g,x=rows(f),rows(g),q(x)
            m,n=chain(f,g,x);u,v=chain(g,f,x)
            intermediate, final = table_claim_pair(p), table_claim_pair(z)
            return verdict(intermediate == (m, u) and final == (n, v))
        if op=="compose":
            f,g=map(poly,stim.split("|"))
            forward, reverse = poly(p), poly(z)
            return verdict(forward==compose(f,g) and reverse==compose(g,f))
        if op=="decompose":
            expr,ds=stim.split("|");target=poly(expr);d=parse(ds)
            f,g,fd,gd=p.split("|");f,g=poly(f),poly(g)
            df,dg=parse(fd),parse(gd)
            claimed,domain=z.split("|")
            claimed_model, claimed_domain = poly(claimed), parse(domain)
            # nontrivial decomposition into two nonconstant nonidentity maps.
            if degree(f)<1 or degree(g)<1 or f=={1:Q(1)} or g=={1:Q(1)}:return verdict(False)
            # For polynomial components require unrestricted outer function
            # or affine inner with exact interval preimage.
            if df==R:actual=dg
            elif degree(g)==1:actual=intersection(dg,aff_pre(g[1],g.get(0,Q(0)),df))
            else:raise Budget("non-affine domain preimage")
            return verdict(compose(f,g)==target==claimed_model and actual==d==claimed_domain)
        if op=="affine_domain":
            ab,gd,fd=stim.split("|");a,b=vec(ab,2);pre=aff_pre(a,b,parse(fd))
            claimed_preimage, claimed_domain = parse(p), parse(z)
            return verdict(claimed_preimage==pre and claimed_domain==intersection(parse(gd),pre))
        if op=="sqrt_domain":
            ab,excluded,ctx=stim.split("|");a,b=vec(ab,2);e=q(excluded)
            root=aff_pre(a,b,(Interval(Q(0),None,True,False),))
            bad=aff_pre(a,b,(singleton(e*e),)) if e>=0 else ()
            claimed_root, claimed_domain = parse(p), parse(z)
            return verdict(claimed_root==root and claimed_domain==intersection(intersection(root,complement(bad)),parse(ctx)))
        if op=="reciprocal_domain":
            c,gd,fd=stim.split("|");c=q(c);m=(Q(0),Q(1),Q(1),-c)
            outer=intersection(parse(fd),natural(inverse_matrix(m)))
            pre=map_image(inverse_matrix(m),outer)
            claimed_preimage, claimed_domain = parse(p), parse(z)
            return verdict(claimed_preimage==pre and claimed_domain==intersection(intersection(pre,natural(m)),parse(gd)))
        if op=="quad_domain":
            ahk,gd,fd=stim.split("|");a,h,k=vec(ahk,3);pre=quad_pre(a,h,k,parse(fd))
            claimed_preimage, claimed_domain = parse(p), parse(z)
            return verdict(claimed_preimage==pre and claimed_domain==intersection(parse(gd),pre))
        if op=="table_domain":
            f,g=map(rows,stim.split("|"));target={x for x,y in g.items() if y in f}
            claimed_inputs, claimed_domain = finite(p), finite(z)
            return verdict(claimed_inputs==set(g) and claimed_domain==target)
        if op=="inject_table":
            t=rows(stim);bad={y for y in t.values() if sum(v==y for v in t.values())>1}
            return verdict(finite(p)==bad and z==("no" if bad else "si"))
        if op=="inject_quad":
            ahk,ds=stim.split("|");a,h,k=vec(ahk,3);d=parse(ds)
            if not a:raise Budget("quadratic")
            bad = bool(noninjective_quad(h, d))
            return verdict(quad_witness(a, h, k, d, p, bad) and z == ("no" if bad else "si"))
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
        if op=="construct_inverse_relation":return verify_inverse_relation(stim,p,z)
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
            claimed_domain, claimed_range = parse(ds), parse(rs)
            claimed_graph = endpoint_graph(z)
            return verdict(claimed_domain==graph_domain(inverse) and claimed_range==graph_domain(source)
                and same_graph(inverse,claimed_graph))
        if op=="inverse_sets":
            ab,ds=stim.split("|");a,b=vec(ab,2);d=parse(ds)
            if not a:raise Budget("nonconstant")
            claimed_domain, claimed_range = parse(p), parse(z)
            return verdict(claimed_domain==affine(d,a,b) and claimed_range==d)
        if op=="inverse_point":
            xy,ab=stim.split("|");x,y=vec(xy,2);a,b=vec(ab,2)
            if not a or y!=a*x+b:raise Invalid("point stimulus")
            claimed_point, claimed_preimage = vec(p,2), q(z)
            return verdict(claimed_point==(y,x) and claimed_preimage==(y-b)/a)
        if op=="inverse_matrix":
            mat,ds=stim.split("|");m=matrix(mat);d=parse(ds)
            if intersection(d,natural(m))!=d:raise Invalid("original domain")
            claim,domain=z.split("|");inv=matrix(claim)
            # Step is actual swap and solve coefficients, up to nonzero scale.
            proof=matrix(p)
            claimed_domain = parse(domain)
            return verdict(ident(matmul(m,proof)) and ident(matmul(proof,m)) and ident(matmul(m,inv)) and ident(matmul(inv,m)) and claimed_domain==map_image(m,d))
        if op=="inverse_quad":
            ahk,ds=stim.split("|");a,h,k=vec(ahk,3);d=parse(ds)
            if not a or not d:raise Budget("quadratic branch")
            right=intersection(d,(Interval(h,None,True,False),))==d
            left=intersection(d,(Interval(None,h,False,True),))==d
            if not (right or left):raise Budget("restricted branch required")
            branch,hh,kk,aa,domain=z.split("|")
            if branch not in ("+", "-"):
                raise Invalid("quadratic inverse branch")
            proof = vec(p,3)
            vertex_and_scale = (q(hh),q(kk),q(aa))
            claimed_domain = parse(domain)
            return verdict(proof==(a,h,k) and (branch=="+" and right or branch=="-" and left)
                and vertex_and_scale==(h,k,a) and claimed_domain==quad_image(a,h,k,d))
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
            model, rg, ux, uy = p.split("|")
            claimed_model = poly(model)
            claimed_range = parse(rg)
            claimed_input = None if z == "fuera" else q(z)
            m, n = a * c, c * b + d
            x = (y - n) / m
            expected_input = x if includes(domain, x) else None
            return verdict(claimed_model == clean({1: m, 0: n})
                           and claimed_range == affine(domain, m, n)
                           and f"{ux},{uy}" == units and claimed_input == expected_input)
        if op=="recover_quad":
            ahk,ds,ys,units=stim.split("|");a,h,k=vec(ahk,3);d=parse(ds);y=q(ys)
            target=intersection(d,quad_pre(a,h,k,(singleton(y),)))
            model,rg,ux,uy=p.split("|")
            f=clean({2:a,1:-2*a*h,0:a*h*h+k})
            claimed_model, claimed_range, claimed_solution = poly(model), parse(rg), parse(z)
            return verdict(claimed_model==f and claimed_range==quad_image(a,h,k,d)
                and ux+","+uy==units and claimed_solution==target)
        if op=="recover_discrete":
            coeff,ds,ys,units=stim.split("|");a,b=vec(coeff,2);d=finite(ds);y=q(ys)
            model,rg,ux,uy=p.split("|")
            claimed_model, claimed_range, claimed_solution = poly(model), finite(rg), finite(z)
            return verdict(claimed_model==clean({1:a,0:b}) and claimed_range=={a*x+b for x in d}
                and ux+","+uy==units and claimed_solution=={x for x in d if a*x+b==y})
        return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Budget,Limit):return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Invalid,ValueError,TypeError,IndexError,ZeroDivisionError):return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")


# F56: equality of relations allows several images at one abscissa.
def _relation_included(left,right):
    """Exact inclusion of finite nonvertical rational segments, branch by branch."""
    for d,m,b in left:
        covered=[]
        for e,n,c in right:
            overlap=intersection(d,e)
            if (m,b)==(n,c):
                covered.extend(overlap)
            elif m!=n:
                covered.extend(intersection(overlap,(singleton((c-b)/(m-n)),)))
        if canonical(covered)!=d:return False
    return True

def verify_inverse_relation(stim,step,sol):
    """Full reflected relation, its sets, no-function decision and collision witness.

    step = domain|range|no|x1,x2,y; sol = finite segment endpoint grammar.
    Scope excludes unbounded or non-singleton horizontal source segments.
    An unsupported source is INCONCLUSIVE, never a student error or a PASS.
    """
    try:
        if not all(isinstance(v,str) for v in (stim,step,sol)):raise Invalid("strings")
        if any(len(v)>256 for v in (stim,step,sol)):raise Budget("length")
        source=graph(stim);inverse=[]
        for d,m,b in source:
            for i in d:
                if len(inverse)>=12:raise Budget("reflection segment limit")
                if i.lo is None or i.hi is None:raise Budget("finite reflection")
                if i.lo==i.hi:
                    inverse.append(((singleton(m*i.lo+b),),Q(0),i.lo))
                elif not m:raise Budget("vertical reflected segment")
                else:inverse.append((affine((i,),m,b),1/m,-b/m))
        if not conflicts(inverse):raise Budget("not a nonfunctional inverse relation")
        ds,rs,decision,witness=step.strip().split("|")
        decision=decision.strip().casefold()
        if decision not in ("si","sí","no"):raise Invalid("function decision")
        claimed_domain,claimed_range=parse(ds),parse(rs)
        claimed_graph=endpoint_graph(sol.strip())
        x1,x2,y=vec(witness,3)
        def hits(x):return any(includes(d,x) and m*x+b==y for d,m,b in source)
        return verdict(decision=="no" and x1!=x2 and hits(x1) and hits(x2)
            and claimed_domain==graph_domain(inverse) and claimed_range==graph_domain(source)
            and _relation_included(inverse,claimed_graph)
            and _relation_included(claimed_graph,inverse))
    except (Budget,Limit):return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Invalid,ValueError,TypeError,IndexError,ZeroDivisionError):return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")
