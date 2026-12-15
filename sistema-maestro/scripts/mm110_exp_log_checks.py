"""M9 bounded exact exponential/logarithmic contracts. No bank keys, eval or float scoring."""
from fractions import Fraction as Q
from math import isqrt
import re
from mm110_f01_oracle import Verdict,Invalid,Budget,add,mul
from mm110_cartesian_checks import q,vec,Limit
from mm110_polygraph_checks import poly,degree,ONE
from mm110_radical_checks import parse as radical, _factor
from mm110_rational_checks import rational_roots
from mm110_sign_checks import at,sign_regions
from mm110_function_checks import R,finite,includes,singleton
from mm110_interval_checks import Interval,parse,canonical,intersection
from mm110_composition_checks import aff_pre
def base(s):
    if s=="e":return s
    a=q(s)
    if a<=0 or a==1:raise Invalid("base")
    return a
def power(a,n):
    if abs(n)>64 or max(a.numerator.bit_length(),a.denominator.bit_length())*max(1,abs(n))>2048:raise Budget("power")
    return a**n
def valpow(a,r):
    if a=="e":
        if not r:return "1"
        return "e^("+str(r)+")"
    if abs(r.numerator)>16 or r.denominator not in (1,2,3):raise Budget("power scope")
    return "("+str(a)+")^("+str(r)+")"
def exact_value(a,r,s):
    if a=="e":return s.replace(" ","")==valpow(a,r)
    return radical(s)==radical(valpow(a,r))
def logs(a):
    if a<=0:raise Invalid("positive log argument")
    d={p:Q(n) for p,n in _factor(a.numerator).items()}
    for p,n in _factor(a.denominator).items():d[p]=d.get(p,0)-n
    return {p:v for p,v in d.items() if v}
def scale(v,k):return {p:n*k for p,n in v.items() if n*k}
def plus(v,w,k=1):
    d=dict(v)
    for p,n in w.items():d[p]=d.get(p,0)+k*n
    return {p:n for p,n in d.items() if n}
def ratio(v,w):
    if not w:raise Invalid("zero log denominator")
    p=next(iter(w));r=v.get(p,Q(0))/w[p]
    return r if scale(w,r)==v else None
def logclaim(n,d,s):
    """Exact rational or structured ln(n)/ln(d); proportional log vectors accepted."""
    r=ratio(n,d)
    if r is not None:
        try:return q(s)==r
        except (ValueError,Limit):pass
    # User form n|d denotes ln(n)/ln(d), not ordinary division.
    parts=s.split("|")
    if len(parts)!=2:return False
    a,b=map(q,parts);u,v=logs(a),logs(b)
    if not v:return False
    c=ratio(v,d)
    return c is not None and c!=0 and scale(n,c)==u
def logval(a,y,s):
    if y<=0:raise Invalid("log argument")
    if a=="e":return s=="0" if y==1 else s.replace(" ","")=="ln("+str(y)+")"
    return logclaim(logs(y),logs(a),s)
def validate_log_value_form(base_value, claim):
    """Distinguish malformed submissions from incorrect exact values."""
    if base_value == "e":
        natural_claim = claim.replace(" ", "")
        if natural_claim.startswith("ln(") and natural_claim.endswith(")"):
            q(natural_claim[3:-1])
            return
        q(claim)
        return
    terms = claim.split("|")
    if len(terms) > 2:
        raise Invalid("log quotient format")
    for term in terms:
        q(term)


def _ln_series(a):
    # 1 <= a <= 2: ln(a)=2*atanh((a-1)/(a+1)).
    u=(a-1)/(a+1);u2=u*u;term=u;total=Q(0)
    for k in range(24):
        total+=2*term/(2*k+1)
        term*=u2
    return total,total+2*term/(49*(1-u2))
def ln_bounds(a):
    if a<=0:raise Invalid("positive log argument")
    if max(a.numerator.bit_length(),a.denominator.bit_length())>32:raise Budget("rounded log size")
    k=0
    while a<1:a*=2;k-=1
    while a>=2:a/=2;k+=1
    lo,hi=_ln_series(a);l2,h2=_ln_series(Q(2))
    return lo+min(k*l2,k*h2),hi+max(k*l2,k*h2)
def rounded_decimal(digits,z):
    if digits not in ("2","3","4"):raise Invalid("decimal places")
    n=int(digits)
    if not re.fullmatch(r"-?[0-9]+[.,][0-9]{"+str(n)+r"}",z):raise Invalid("rounded decimal format")
    return Q(z.replace(",","."))
def rounded_interval(lo,hi,digits,z):
    claim=rounded_decimal(digits,z)
    scale10=10**int(digits)
    lower,upper=round(lo*scale10),round(hi*scale10)
    if lower!=upper:raise Budget("rounding unresolved")
    return claim==Q(lower,scale10)
def log_bounds(a,y):
    if y<=0:raise Invalid("positive log argument")
    if a=="e":return ln_bounds(y)
    l,h=ln_bounds(y);d,e=ln_bounds(a)
    if d<=0<=e:raise Budget("log denominator interval")
    exact=ratio(logs(y),logs(a))
    if exact is not None:return exact,exact
    corners=(l/d,l/e,h/d,h/e)
    return min(corners),max(corners)
def rounded_log(a,y,digits,z):
    return rounded_interval(*log_bounds(a,y),digits,z)
def exp_bounds(x):
    # Taylor positive series on [0,1], then exact interval squaring.
    if abs(x)>16:raise Budget("rounded exponential range")
    # Cap denominator growth before series arithmetic.
    scale2=2**48
    low=Q(x*scale2//1,scale2)
    high=low if low==x else low+Q(1,scale2)
    def positive(t):
        k=0
        while t>1:t/=2;k+=1
        total=term=Q(1)
        for n in range(1,25):
            term=term*t/n;total+=term
        tail=term*t/25
        lo,hi=total,total+tail/(1-t/26)
        for _ in range(k):
            lo,hi=lo*lo,hi*hi
        return lo,hi
    def point(t):
        if t>=0:return positive(t)
        lo,hi=positive(-t)
        return 1/hi,1/lo
    return point(low)[0],point(high)[1]
def power_bounds(a,r):
    if r==0:return Q(1),Q(1)
    if a!="e" and r.denominator==1:
        v=power(a,int(r));return v,v
    if a=="e":lo=hi=r
    else:
        l,h=ln_bounds(a);lo,hi=sorted((r*l,r*h))
    return exp_bounds(lo)[0],exp_bounds(hi)[1]
def rounded_recovery(A,b,T,d,y,digits,z):
    if A<=0 or b<=0 or T<=0:raise Budget("valid model")
    if y<=0:return z=="fuera"
    if b==1:return z==("todo" if y==A and d else "fuera")
    lo,hi=log_bounds(b,y/A);lo*=T;hi*=T
    if lo==hi:
        if not includes(d,lo):return z=="fuera"
    else:
        enclosed=(Interval(lo,hi,True,True),)
        overlap=intersection(d,enclosed)
        if not overlap:return z=="fuera"
        if overlap!=enclosed:raise Budget("recovery domain unresolved")
    return z not in ("fuera","todo") and rounded_interval(lo,hi,digits,z)


def parse_exp_level_form(base_value, claim):
    """Validate the offered exact forms and return the rational claim, if any."""
    if claim in ("R", "vacio"):
        return None
    if base_value == "e":
        natural = re.fullmatch(r"\(ln\(([^()]*)\)-([^()]*)\)/([^()]*)", claim.replace(" ", ""))
        if natural:
            argument, _, slope = map(q, natural.groups())
            if argument <= 0 or not slope:
                raise Invalid("logarithmic expression domain")
            return None
    elif "|" in claim:
        numerator, denominator = claim.split("|")
        q(numerator)
        q(denominator)
        return None
    return q(claim)


def increasing(a):return a=="e" or a>1
def pos_domain(p):
    if not p:return ()
    if degree(p)==0:return R if p[0]>0 else ()
    if degree(p)==2 and p.get(1,Q(0))**2-4*p[2]*p.get(0,Q(0))<0:return R if p[2]>0 else ()
    return sign_regions(p,ONE,rational_roots(p),(),">")
def roots(p):
    if not p:raise Budget("identity outside equation contract")
    if degree(p)==0:return set()
    if degree(p)==2:
        delta=p.get(1,Q(0))**2-4*p[2]*p.get(0,Q(0))
        if delta<0:return set()
    return set(rational_roots(p))
def product_terms(s):
    d=R;n=ONE;den=ONE
    for term in s.split(";"):
        exp,arg=term.split(":");e=q(exp);p=poly(arg)
        if e.denominator!=1 or not e or abs(e)>4:raise Budget("bounded integral log coefficient")
        d=intersection(d,pos_domain(p))
        for _ in range(abs(int(e))):
            if e>0:n=mul(n,p)
            else:den=mul(den,p)
    return n,den,d
def verdict(ok):return Verdict("VERIFIED","EXACT_EXP_LOG") if ok else Verdict("REJECTED","EXP_LOG_MISMATCH")
def verify(op,stim,step,sol):
    try:
        if not all(isinstance(v,str) for v in (op,stim,step,sol)):raise Invalid("strings")
        if any(len(v)>256 for v in (op,stim,step,sol)):raise Budget("length")
        p,z=step.strip(),sol.strip()
        if op=="power":
            a,r=vec(stim,2)
            if a<=0:raise Budget("positive base contract")
            return verdict(q(p)==power(a,r.numerator) and exact_value(a,r,z))
        if op=="base_valid":
            a=q(stim);return verdict(q(p)==a and z==("si" if a>0 and a!=1 else "no"))
        if op=="sequence":
            a,b,c,d=vec(stim,4);xs=[a,b,c,d]
            geo=all(xs[i]!=0 for i in range(3)) and b/a==c/b==d/c
            arith=b-a==c-b==d-c
            if geo and arith:kind="ambas"
            elif geo:kind="geometrica"
            elif arith:kind="aritmetica"
            else:kind="ninguna"
            rat,diff=p.split("|");k,v=z.split("|")
            ratio_claim=None if rat=="fuera" else q(rat)
            difference_claim=q(diff)
            term_claim=None if v=="fuera" else q(v)
            if k not in ("geometrica","aritmetica","ambas","ninguna"):raise Invalid("sequence kind")
            return verdict(ratio_claim==(b/a if a else None) and difference_claim==b-a
                and k==kind and term_claim==(None if kind=="ninguna" else d*b/a if geo else d+b-a))
        if op=="construct_exp":
            k,y0,y1=vec(stim,3);A=y0-k
            if not A:raise Budget("nonconstant exponential")
            a=(y1-k)/A
            if a<=0 or a==1:raise Budget("invalid construction stimulus")
            claimed_a,claimed_A,claimed_k=vec(z,3)
            ds,rs=p.split("|");target=(Interval(k,None),) if A>0 else (Interval(None,k),)
            claimed_domain, claimed_range = parse(ds), parse(rs)
            return verdict(claimed_domain==R and claimed_range==target and (claimed_a,claimed_A,claimed_k)==(a,A,k))
        if op=="construct_log":
            bs,landmarks=stim.split("|");a=base(bs);h,B,y1,ya=vec(landmarks,4)
            if B not in (-1,1) or y1==ya or a=="e":raise Budget("bounded canonical log construction")
            A=ya-y1;k=y1
            ca,cA,cB,ch,ck=vec(z,5)
            ds,rs=p.split("|");target=(Interval(h,None),) if B>0 else (Interval(None,h),)
            claimed_domain, claimed_range = parse(ds), parse(rs)
            return verdict(claimed_domain==target and claimed_range==R and (ca,cA,cB,ch,ck)==(a,A,B,h,k))
        if op=="exp_graph":
            a,params=stim.split("|");a=base(a);A,h,k=vec(params,3)
            if not A:raise Budget("nonconstant")
            dom,rg=p.split("|");direction,asym,anchor=z.split("|")
            target=(Interval(k,None),) if A>0 else (Interval(None,k),)
            claimed_domain, claimed_range = parse(dom), parse(rg)
            claimed_asymptote, claimed_anchor = q(asym), q(anchor)
            return verdict(claimed_domain==R and claimed_range==target
                and direction==("crece" if (A>0)==increasing(a) else "decrece")
                and claimed_asymptote==k and claimed_anchor==A+k)
        if op=="exp_rounded":
            a,params,digits=stim.split("|");a=base(a);A,h,k,x=vec(params,4)
            if q(p)!=x-h:return verdict(False)
            lo,hi=power_bounds(a,x-h)
            lo,hi=sorted((A*lo+k,A*hi+k))
            return verdict(rounded_interval(lo,hi,digits,z))
        if op=="exp_eval":
            a,params=stim.split("|");a=base(a);A,h,k,x=vec(params,4)
            if a=="e":
                if not x-h:return verdict(q(p)==0 and q(z)==A+k)
                return verdict(q(p)==x-h and z.replace(" ","")==str(A)+"*e^("+str(x-h)+")+"+str(k))
            return verdict(q(p)==x-h and radical(z)==radical(str(A)+"*"+valpow(a,x-h)+"+"+str(k)))
        if op=="exp_cut":
            a,params=stim.split("|");a=base(a);A,h,k=vec(params,3)
            if not A:raise Budget("nonconstant")
            t=-k/A
            if q(p)!=t:return verdict(False)
            if t<=0:return verdict(z=="vacio")
            if a=="e":return verdict(z.replace(" ","")==str(h)+"+ln("+str(t)+")")
            return verdict(logclaim(plus(logs(t),logs(a),h),logs(a),z))
        if op=="log_rounded":
            a,y,digits=stim.split("|");a=base(a);y=q(y)
            return verdict(logval(a,y,p) and rounded_log(a,y,digits,z))
        if op=="log_value":
            a,y=stim.split("|");a=base(a);y=q(y)
            # Check both fields before comparing either exact value.
            validate_log_value_form(a, p)
            validate_log_value_form(a, z)
            return verdict(logval(a,y,p) and logval(a,y,z))
        if op=="log_identity":
            if z not in ("si", "no"):
                raise Invalid("logarithm identity decision format")
            kind,ds=stim.split("|");d=parse(ds)
            if kind not in ("ln_exp","exp_ln"):raise Invalid("identity kind")
            target=R if kind=="ln_exp" else (Interval(Q(0),None),)
            return verdict(parse(p)==target and z==("si" if d==intersection(d,target) else "no"))
        if op=="log_graph":
            a,params=stim.split("|");a=base(a);A,B,h,k=vec(params,4)
            if not A or not B:raise Budget("nonconstant")
            dom,rg=p.split("|");direction,asym,cut=z.split("|")
            d=(Interval(h,None),) if B>0 else (Interval(None,h),)
            if a=="e" and k:raise Budget("symbolic cut outside rational contract")
            v=h+Q(1)/B if not k else h+power(a,int(-k/A))/B if (-k/A).denominator==1 else None
            if v is None:raise Budget("irrational cut")
            claimed_domain, claimed_range = parse(dom), parse(rg)
            claimed_asymptote, claimed_cut = q(asym), q(cut)
            return verdict(claimed_domain==d and claimed_range==R and direction==("crece" if (A*B>0)==increasing(a) else "decrece") and claimed_asymptote==h and claimed_cut==v)
        if op=="log_domain":
            a,expr=stim.split("|");base(a);f=poly(expr)
            claimed_argument, claimed_domain = poly(p), parse(z)
            return verdict(claimed_argument==f and claimed_domain==pos_domain(f))
        if op=="log_laws":
            a,terms=stim.split("|");base(a);n,d,domain=product_terms(terms)
            pn,pd=p.split("|")
            claimed_numerator, claimed_denominator = poly(pn), poly(pd)
            claimed_domain = parse(z)
            return verdict(claimed_numerator==n and claimed_denominator==d and claimed_domain==domain)
        if op=="log_expand":
            a,ns,ds,domain=stim.split("|");base(a);n,d=poly(ns),poly(ds)
            pn,pd,actual=product_terms(p)
            claimed_domain = parse(z)
            return verdict(mul(pn,d)==mul(n,pd) and actual==parse(domain)==claimed_domain)
        if op=="change_base":
            a,b,c=map(q,stim.split("|"));base(str(a));base(str(c))
            if b<=0:raise Invalid("positive argument")
            # Compare exact rational values, not the spelling of fractions.
            # Preserve argument, original base and requested target base in order.
            argument, original_base, target_base = map(q, p.split("|"))
            if "|" in z:
                numerator, denominator = map(q, z.split("|"))
                if numerator <= 0 or denominator <= 0:
                    raise Invalid("logarithmic quotient domain")
            else:
                q(z)
            return verdict((argument, original_base, target_base) == (b, a, c) and logval(a, b, z))
        if op=="log_square":
            expr=stim;f=poly(expr);nz=canonical([singleton(x) for x in roots(f)])
            from mm110_interval_checks import complement
            return verdict(parse(p)==pos_domain(f) and parse(z)==complement(nz))
        if op=="exp_eq":
            a,b,coef=stim.split("|");a,b=base(a),base(b);m,n,u,v=vec(coef,4)
            if a=="e" or b=="e":
                if a!=b:raise Budget("mixed e")
                D,N=m-u,v-n
                return verdict(vec(p,4)==(m,n,u,v) and (z==("R" if not N else "vacio") if not D else q(z)==N/D))
            D=plus(scale(logs(a),m),scale(logs(b),u),-1);N=plus(scale(logs(b),v),scale(logs(a),n),-1)
            # Proof: original four affine exponent coefficients.
            if vec(p,4)!=(m,n,u,v):return verdict(False)
            if not D:return verdict(z==("R" if not N else "vacio"))
            return verdict(logclaim(N,D,z))
        if op=="exp_level_rounded":
            a,coef,digits=stim.split("|");a=base(a);A,m,n,c=vec(coef,4)
            if not A or not m:raise Budget("nonconstant level contract")
            if digits not in ("2","3","4"):raise Invalid("decimal places")
            t=c/A
            if q(p)!=t:return verdict(False)
            if t<=0:return verdict(z=="vacio")
            lo,hi=log_bounds(a,t)
            lo,hi=sorted(((lo-n)/m,(hi-n)/m))
            return verdict(rounded_interval(lo,hi,digits,z))
        if op=="exp_level":
            a,coef=stim.split("|");a=base(a);A,m,n,c=vec(coef,4)
            if not A:raise Budget("nonzero amplitude")
            t=c/A
            rational_claim = parse_exp_level_form(a, z)
            if q(p)!=t:return verdict(False)
            if t<=0:return verdict(z=="vacio")
            if not m:
                if a=="e" and n:raise Budget("constant e")
                if a=="e":ok=t==1
                else:ok=radical(str(t))==radical(valpow(a,n))
                return verdict(z==("R" if ok else "vacio"))
            if a=="e":return verdict(rational_claim==-n/m) if t==1 else verdict(z.replace(" ","")=="(ln("+str(t)+")-"+str(n)+")/"+str(m))
            N=plus(logs(t),logs(a),-n);D=scale(logs(a),m)
            return verdict(logclaim(N,D,z))
        if op=="log_eq":
            a,r,terms=stim.split("|");a=base(a);r=q(r)
            if a=="e" or r.denominator!=1:raise Budget("rational equation level")
            n,d,domain=product_terms(terms);f=add(n,mul({0:power(a,int(r))},d),-1)
            cand=roots(f);good={x for x in cand if includes(domain,x)}
            ds,expr,cs=p.split("|")
            claimed_domain, claimed_polynomial = parse(ds), poly(expr)
            claimed_candidates, claimed_solutions = finite(cs), finite(z)
            return verdict(claimed_domain==domain and claimed_polynomial==f
                and claimed_candidates==cand and claimed_solutions==good)
        if op=="model":
            params,ds,t,units=stim.split("|");A,b,T=vec(params,3);d=parse(ds);t=q(t)
            if A<=0 or b<=0 or T<=0:raise Budget("valid model")
            model,dom,ux,uy=p.split("|")
            model_claim,domain_claim=vec(model,3),parse(dom)
            answer_claim=None if z=="fuera" else radical(z)
            if model_claim!=(A,b,T) or domain_claim!=d or ux+","+uy!=units:return verdict(False)
            expected=radical(str(A)+"*"+valpow(b,t/T)) if includes(d,t) else None
            return verdict(answer_claim==expected)
        if op=="recover_rounded":
            params,ds,y,units,digits=stim.split("|");A,b,T=vec(params,3);d=parse(ds);y=q(y)
            model,dom,ux,uy=p.split("|")
            model_claim,domain_claim=vec(model,3),parse(dom)
            if digits not in ("2","3","4"):raise Invalid("decimal places")
            if z not in ("fuera","todo"):rounded_decimal(digits,z)
            if model_claim!=(A,b,T) or domain_claim!=d or ux+","+uy!=units:return verdict(False)
            return verdict(rounded_recovery(A,b,T,d,y,digits,z))
        if op=="recover":
            params,ds,y,units=stim.split("|");A,b,T=vec(params,3);d=parse(ds);y=q(y)
            if A<=0 or b<=0 or T<=0:raise Budget("valid model")
            model,dom,ux,uy=p.split("|")
            model_claim,domain_claim=vec(model,3),parse(dom)
            recovery_claim=z if z in ("fuera","todo") else q(z)
            if model_claim!=(A,b,T) or domain_claim!=d or ux+","+uy!=units:return verdict(False)
            if y<=0:return verdict(recovery_claim=="fuera")
            if b==1:return verdict(recovery_claim==("todo" if y==A and d else "fuera"))
            rr=ratio(logs(y/A),logs(b))
            if rr is None:raise Budget("irrational recovery domain")
            x=rr*T
            return verdict(recovery_claim==(x if includes(d,x) else "fuera"))
        if op in ("discrete_model","discrete_recover"):
            params,ds,target,units=stim.split("|");A,b,T=vec(params,3);d=finite(ds);target=q(target)
            if A<=0 or b<=0 or T<=0 or any(t<0 or (t/T).denominator!=1 for t in d):raise Budget("discrete periods")
            model,dom,ux,uy=p.split("|")
            model_claim,domain_claim=vec(model,3),finite(dom)
            output_claim=(None if z=="fuera" else q(z)) if op=="discrete_model" else finite(z)
            if model_claim!=(A,b,T) or domain_claim!=d or ux+","+uy!=units:return verdict(False)
            if op=="discrete_model":return verdict(output_claim==(A*power(b,int(target/T)) if target in d else None))
            found={t for t in d if A*power(b,int(t/T))==target}
            return verdict(output_claim==found)
        if op=="compound":
            P,r,n,t=vec(stim,4)
            if P<=0 or n<=0 or n.denominator!=1 or (n*t).denominator!=1 or t<0 or 1+r/n<=0:raise Budget("capitalization contract")
            factor,periods=vec(p,2)
            amount=q(z)
            return verdict((factor,periods)==(1+r/n,n*t) and amount==P*power(factor,int(periods)))
        if op=="continuous":
            P,r,t=vec(stim,3)
            if P<=0 or t<0:raise Budget("positive principal")
            return verdict(q(p)==r*t and z.replace(" ","")==str(P)+"*e^("+str(r*t)+")")
        if op=="effective":
            r,n=vec(stim,2)
            if n<=0 or n.denominator!=1 or 1+r/n<=0:raise Budget("capitalization")
            factor,rate=q(p),q(z)
            return verdict(factor==1+r/n and rate==power(1+r/n,int(n))-1)
        return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Budget,Limit):return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (Invalid,ValueError,TypeError,IndexError,ZeroDivisionError):return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")
