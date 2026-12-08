"""Exact bounded expansion kernel. Not a learner-facing route or evidence authority.

Structured rational/quadratic-surd representations; polynomial degree <=4.
No eval, approximate root tests, or sampling for region equivalence.
"""
import ast,json,re,subprocess,sys
from fractions import Fraction as Q
from pathlib import Path
from math import isqrt

class Unsupported(ValueError):pass
class Invalid(ValueError):pass

def require(ok):
    if not ok:raise Invalid("shape or domain")

def rational(v):
    if type(v) is int:
        require(abs(v)<=10**10);return Q(v)
    require(type(v) is str and len(v)<=32 and bool(re.fullmatch(r"[+-]?(?:[0-9]{1,10}(?:/[1-9][0-9]{0,9}|\.[0-9]{1,10})?|\.[0-9]{1,10})",v.strip())))
    return Q(v.strip())

def vector(v,n):
    require(type(v) is list and len(v)==n)
    return tuple(map(rational,v))

def complex_value(v):
    if type(v) is list:return vector(v,2)
    require(type(v) is str and 0<len(v)<=128)
    # Safe, finite grammar: rational literals, i, parentheses and + - * /.
    # Support standard 3i and 3 i notation, no function calls or exponentiation.
    s=re.sub(r"(?<=[0-9)])\s*i\b","*i",v.strip().replace("−","-"))
    try:tree=ast.parse(s,mode="eval")
    except SyntaxError as exc:raise Invalid("complex expression") from exc
    if sum(1 for _ in ast.walk(tree))>64:raise Unsupported("expression limit")
    def walk(n):
        if isinstance(n,ast.Name) and n.id=="i":return Q(0),Q(1)
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            return rational(ast.get_source_segment(s,n)),Q(0)
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            a,b=walk(n.operand);return (a,b) if isinstance(n.op,ast.UAdd) else (-a,-b)
        if isinstance(n,ast.BinOp):
            a,b=walk(n.left);c,d=walk(n.right)
            if isinstance(n.op,ast.Add):return a+c,b+d
            if isinstance(n.op,ast.Sub):return a-c,b-d
            if isinstance(n.op,ast.Mult):return a*c-b*d,a*d+b*c
            if isinstance(n.op,ast.Div):
                k=c*c+d*d;require(k!=0);return (a*c+b*d)/k,(b*c-a*d)/k
        raise Invalid("complex expression")
    return walk(tree.body)

def complex_check(stimulus,claim):
    require(type(stimulus) is dict and set(stimulus)=={"op","left","right"})
    a,b=complex_value(stimulus["left"]);c,d=complex_value(stimulus["right"])
    op=stimulus["op"]
    require(op in ("add","sub","mul","div"))
    if op=="add":wanted=(a+c,b+d)
    elif op=="sub":wanted=(a-c,b-d)
    elif op=="mul":wanted=(a*c-b*d,a*d+b*c)
    else:
        k=c*c+d*d;require(k!=0)
        wanted=((a*c+b*d)/k,(b*c-a*d)/k)
    return complex_value(claim)==wanted

def normalize(a,b,d):
    if b==0 or d==0:return a,Q(0),0
    sign=-1 if d<0 else 1
    n=abs(d);k=2
    while k*k<=n:
        while n%(k*k)==0:n//=k*k;b*=k
        k+=1
    if n==1 and sign==1:return a+b,Q(0),0
    return a,b,sign*n

def root(v):
    # a+b sqrt(d); d<0 means imaginary radical. Rational shorthand allowed.
    if type(v) is not list:return rational(v),Q(0),0
    require(len(v)==3 and type(v[2]) is int and abs(v[2])<=10**6)
    return normalize(rational(v[0]),rational(v[1]),v[2])

def field_product(x,y,d):
    a,b=x;c,e=y
    return a*c+b*e*d,a*e+b*c

def evaluate(coeff,z):
    a,b,d=z;r=(Q(0),Q(0))
    for c in coeff:
        x,y=field_product(r,(a,b),d);r=(x+c,y)
    return r

def derivative(coeff):
    return [c*(len(coeff)-1-i) for i,c in enumerate(coeff[:-1])]

def coefficients(v,minimum=2,maximum=5):
    require(type(v) is list and minimum<=len(v)<=maximum)
    c=list(map(rational,v));require(c[0]!=0);return c

def complete_roots(coeff,claim,real=False):
    require(type(claim) is list and len(claim)<=len(coeff)-1)
    roots={}
    for entry in claim:
        require(type(entry) is dict and set(entry)=={"root","multiplicity"})
        z=root(entry["root"]);m=entry["multiplicity"]
        require(type(m) is int and 1<=m<len(coeff))
        if real and z[2]<0:return False
        if z in roots:return False
        roots[z]=m
    if sum(roots.values())!=len(coeff)-1:return False
    for z,m in roots.items():
        p=coeff[:]
        for _ in range(m):
            if evaluate(p,z)!=(0,0):return False
            p=derivative(p)
        if evaluate(p,z)==(0,0):return False
    return True

def quadratic_check(stimulus,claim):
    coeff=coefficients(stimulus,3,3)
    return complete_roots(coeff,claim)

def polynomial_check(stimulus,claim):
    return complete_roots(coefficients(stimulus),claim)

def polynomial_identity(stimulus,claim):
    # Coefficients in descending order; permit scalar multiples ONLY if
    # explicitly requested by the stimulus, never infer from roots alone.
    require(type(stimulus) is dict and set(stimulus)=={"coefficients","up_to_scale"} and type(stimulus["up_to_scale"]) is bool)
    a=coefficients(stimulus["coefficients"]);b=coefficients(claim)
    return len(a)==len(b) and (a==b or stimulus["up_to_scale"] and all(x*b[0]==y*a[0] for x,y in zip(a,b)))

def division_remainder(stimulus,claim):
    require(type(stimulus) is dict and set(stimulus)=={"dividend","divisor"})
    p=coefficients(stimulus["dividend"]);d=coefficients(stimulus["divisor"],3,3)
    require(len(p)>=len(d))
    for i in range(len(p)-len(d)+1):
        q=p[i]/d[0]
        for j,v in enumerate(d):p[i+j]-=q*v
    return tuple(p[-2:])==vector(claim,2)

def real_root_count(stimulus,claim):
    a,b,c=vector(stimulus,3);require(a!=0)
    D=b*b-4*a*c
    return rational(claim)==(0 if D<0 else 1 if D==0 else 2)

def rank(rows,n):
    a=[list(row) for row in rows];i=0
    for j in range(n):
        p=next((k for k in range(i,len(a)) if a[k][j]),None)
        if p is None:continue
        a[i],a[p]=a[p],a[i];v=a[i][j];a[i]=[x/v for x in a[i]]
        for k in range(i+1,len(a)):
            v=a[k][j];a[k]=[x-v*y for x,y in zip(a[k],a[i])]
        i+=1
        if i==len(a):break
    return i

def dot(a,b):return sum(x*y for x,y in zip(a,b))

def linear_check(stimulus,claim,n):
    require(type(stimulus) is list and len(stimulus)==n)
    rows=[vector(r,n+1) for r in stimulus];a=[r[:-1] for r in rows]
    r,s=rank(a,n),rank(rows,n+1)
    require(type(claim) is dict and claim.get("kind") in ("empty","affine"))
    if claim["kind"]=="empty":
        require(set(claim)=={"kind"});return r!=s
    require(set(claim)=={"kind","point","basis"} and type(claim["basis"]) is list and len(claim["basis"])<=n)
    p=vector(claim["point"],n);basis=[vector(v,n) for v in claim["basis"]]
    return (r==s and len(basis)==n-r and rank(basis,n)==n-r
            and all(dot(row,p)==full[-1] for row,full in zip(a,rows))
            and all(dot(row,v)==0 for row in a for v in basis))

def row_equivalence(stimulus,claim,n):
    require(type(stimulus) is list and type(claim) is list and len(stimulus)==len(claim)==n)
    a=[vector(v,n+1) for v in stimulus];b=[vector(v,n+1) for v in claim]
    return rank(a,n+1)==rank(b,n+1)==rank(a+b,n+1)

def row_steps(stimulus,claim):
    require(type(stimulus) is dict and set(stimulus)=={"rows","steps"})
    rows=stimulus["rows"];steps=stimulus["steps"]
    require(type(rows) is list and len(rows) in (2,3) and type(steps) is list and 1<=len(steps)<=3)
    n=len(rows);a=[vector(row,n+1) for row in rows]
    require(type(claim) is list and len(claim)==n)
    for step in steps:
        require(type(step) is list and len(step)==3)
        target,source,factor=step
        require(type(target) is int and type(source) is int and 0<=target<n and 0<=source<n and target!=source)
        q=rational(factor)
        a[target]=tuple(x+q*y for x,y in zip(a[target],a[source]))
    return a==[vector(row,n+1) for row in claim]

def discriminant_check(stimulus,claim):
    a,b,c=vector(stimulus,3);require(a!=0)
    return rational(claim)==b*b-4*a*c

def difference_coefficients(stimulus,claim):
    require(type(stimulus) is dict and set(stimulus)=={"parabola","line"})
    a,b,c=vector(stimulus["parabola"],3);require(a!=0)
    m,k=vector(stimulus["line"],2)
    return vector(claim,3)==(a,b-m,c-k)

def intersection_check(stimulus,claim):
    require(type(stimulus) is dict and set(stimulus)=={"parabola","line"})
    a,b,c=vector(stimulus["parabola"],3);require(a!=0)
    u,v,w=vector(stimulus["line"],3);require(u!=0 or v!=0)
    require(type(claim) is list and len(claim)<=2)
    if v==0:
        x=w/u;y=a*x*x+b*x+c
        return len(claim)==1 and type(claim[0]) is list and len(claim[0])==2 and root(claim[0][0])==(x,Q(0),0) and root(claim[0][1])==(y,Q(0),0)
    m=-u/v;k=w/v;d=(b-m)**2-4*a*(c-k)
    count=0 if d<0 else 1 if d==0 else 2
    if len(claim)!=count:return False
    seen=set()
    for pair in claim:
        require(type(pair) is list and len(pair)==2)
        x,y=map(root,pair)
        if x[2]<0 or y[2]<0 or x in seen:return False
        seen.add(x)
        if evaluate([a,b-m,c-k],x)!=(0,0):return False
        if normalize(m*x[0]+k,m*x[1],x[2])!=y:return False
    return True

def sign_surd(a,b,d):
    # Exact sign of a+b*sqrt(d), including rational d in internal root count.
    require(d>=0)
    if b==0 or d==0:return (a>0)-(a<0)
    if a==0:return (b>0)-(b<0)
    if (a>0)==(b>0):return 1 if a>0 else -1
    diff=a*a-b*b*d
    return ((diff>0)-(diff<0))*(1 if a>0 else -1)

def intersection_interval(stimulus,claim):
    require(type(stimulus) is dict and set(stimulus)=={"parabola","line","interval"})
    a,b,c=vector(stimulus["parabola"],3);require(a!=0)
    u,v,w=vector(stimulus["line"],3);require(v!=0)
    interval=stimulus["interval"]
    require(type(interval) is list and len(interval)==4 and type(interval[2]) is bool and type(interval[3]) is bool)
    lo,hi=map(rational,interval[:2]);require(lo<=hi)
    def inside(lower,upper):
        return (lower>0 or lower==0 and interval[2]) and (upper<0 or upper==0 and interval[3])
    m=-u/v;k=w/v;D=(b-m)**2-4*a*(c-k)
    # Count exactly the mathematical roots that satisfy the physical domain.
    # Root comparison uses sign of (m-b +/- sqrt(D) - 2*a*bound)/(2*a).
    orientation=1 if a>0 else -1
    count=0
    for s in ([] if D<0 else [0] if D==0 else [-1,1]):
        lower=orientation*sign_surd(m-b-2*a*lo,Q(s),D)
        upper=orientation*sign_surd(m-b-2*a*hi,Q(s),D)
        count+=int(inside(lower,upper))
    require(type(claim) is list and len(claim)<=2)
    if len(claim)!=count:return False
    seen=set()
    for pair in claim:
        require(type(pair) is list and len(pair)==2)
        x,y=map(root,pair)
        if x[2]<0 or y[2]<0 or x in seen:return False
        seen.add(x)
        if not inside(sign_surd(x[0]-lo,x[1],x[2]),sign_surd(x[0]-hi,x[1],x[2])):return False
        if evaluate([a,b-m,c-k],x)!=(0,0):return False
        if normalize(m*x[0]+k,m*x[1],x[2])!=y:return False
    return True

def halfplanes(rows):
    require(type(rows) is list and 1<=len(rows)<=4)
    result=[]
    for row in rows:
        require(type(row) is list and len(row)==4 and row[3] in ("<","<=",">",">="))
        a,b,c=vector(row[:3],3);op=row[3]
        if op in (">",">="):a,b,c=-a,-b,-c
        result.append(((a,b),c,op in ("<",">")))
    return result

def feasible(rows):
    # Fourier-Motzkin elimination: strict iff either combined bound is strict.
    # Fixed dimension 2, at most five constraints for implication.
    rows=list(rows)
    for _ in range(2):
        pos=[r for r in rows if r[0][0]>0]
        neg=[r for r in rows if r[0][0]<0]
        out=[(v[1:],c,s) for v,c,s in rows if v[0]==0]
        for v,c,s in pos:
            for w,d,t in neg:
                p=-w[0];q=v[0]
                out.append((tuple(p*x+q*y for x,y in zip(v[1:],w[1:])),p*c+q*d,s or t))
        rows=out
    return all(c>0 or c==0 and not s for _,c,s in rows)

def negate(row):
    v,c,s=row;return tuple(-x for x in v),-c,not s

def region_check(stimulus,claim):
    a=halfplanes(stimulus);b=halfplanes(claim)
    return all(not feasible(a+[negate(row)]) for row in b) and all(not feasible(b+[negate(row)]) for row in a)

def region_class(stimulus,claim):
    a=halfplanes(stimulus)
    require(claim in ("empty","bounded","unbounded"))
    if not feasible(a):return claim=="empty"
    # Nonempty polyhedron unbounded iff its recession cone has nonzero direction.
    cone=[(v,Q(0),False) for v,_,_ in a]
    unbounded=any(feasible(cone+[(v,Q(-1),False)]) for v in ((Q(1),Q(0)),(-Q(1),Q(0)),(Q(0),Q(1)),(Q(0),-Q(1))))
    return claim==("unbounded" if unbounded else "bounded")

def region_membership(stimulus,claim,union=False):
    a=halfplanes(stimulus)
    require(type(claim) is list and 1<=len(claim)<=8)
    for entry in claim:
        require(type(entry) is dict and set(entry)=={"point","belongs"} and type(entry["belongs"]) is bool)
        p=vector(entry["point"],2)
        actual=(any if union else all)(dot(v,p)<c if s else dot(v,p)<=c for v,c,s in a)
        if actual!=entry["belongs"]:return False
    return True

def complex_defined(stimulus,claim):
    a,b=vector(stimulus,2)
    require(claim in ("defined","undefined"))
    return claim==("defined" if a*a+b*b!=0 else "undefined")

OPS={"division_remainder":division_remainder,"real_root_count":real_root_count,"union_membership":lambda s,c:region_membership(s,c,True),"row_steps":row_steps,"discriminant":discriminant_check,"difference_coefficients":difference_coefficients,"rational_equal":lambda s,c:rational(s)==rational(c),"complex":complex_check,"complex_defined":complex_defined,"quadratic":quadratic_check,"polynomial":polynomial_check,
     "polynomial_identity":polynomial_identity,"linear2":lambda s,c:linear_check(s,c,2),
     "linear3":lambda s,c:linear_check(s,c,3),"rows2":lambda s,c:row_equivalence(s,c,2),
     "rows3":lambda s,c:row_equivalence(s,c,3),"row4_exact":lambda s,c:vector(s,4)==vector(c,4),"intersection":intersection_check,"intersection_interval":intersection_interval,
     "region":region_check,"region_class":region_class,"membership":region_membership}
VALID={("VERIFIED","EXACT_EQUIVALENCE"),("REJECTED","MATHEMATICAL_MISMATCH"),
       ("REJECTED","INVALID_FORMAT_OR_DOMAIN"),("INCONCLUSIVE","UNSUPPORTED_OR_LIMIT"),
       ("INCONCLUSIVE","WORKER_FAILURE")}

def direct(op,stimulus,claim):
    try:
        require(type(op) is str and op in OPS)
        return ("VERIFIED","EXACT_EQUIVALENCE") if OPS[op](stimulus,claim) else ("REJECTED","MATHEMATICAL_MISMATCH")
    except Unsupported:return "INCONCLUSIVE","UNSUPPORTED_OR_LIMIT"
    except (Invalid,ValueError,TypeError,KeyError,ZeroDivisionError,OverflowError,RecursionError):return "REJECTED","INVALID_FORMAT_OR_DOMAIN"

def verify(op,stimulus,claim):
    if type(op) is not str or op not in OPS:return "REJECTED","INVALID_FORMAT_OR_DOMAIN"
    try:
        payload=json.dumps([op,stimulus,claim],allow_nan=False)
        if len(payload)>4096:return "INCONCLUSIVE","UNSUPPORTED_OR_LIMIT"
        p=subprocess.run([sys.executable,"-I",str(Path(__file__).resolve())],input=payload,text=True,capture_output=True,timeout=3,check=False)
        if p.returncode or len(p.stdout)>256:return "INCONCLUSIVE","WORKER_FAILURE"
        answer=json.loads(p.stdout)
        if type(answer) is not list or len(answer)!=2 or not all(type(v) is str for v in answer) or tuple(answer) not in VALID:return "INCONCLUSIVE","WORKER_FAILURE"
        return tuple(answer)
    except subprocess.TimeoutExpired:return "INCONCLUSIVE","UNSUPPORTED_OR_LIMIT"
    except (OSError,ValueError,TypeError,RecursionError):return "INCONCLUSIVE","WORKER_FAILURE"

if __name__=="__main__":
    import resource
    resource.setrlimit(resource.RLIMIT_CPU,(1,1))
    resource.setrlimit(resource.RLIMIT_AS,(128*1024*1024,128*1024*1024))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    print(json.dumps(direct(*json.loads(sys.stdin.read(4097)))))
