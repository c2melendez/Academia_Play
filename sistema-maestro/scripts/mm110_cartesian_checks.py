"""Exact bounded analytic geometry oracle. No bank keys or floating point."""
import re
from fractions import Fraction as Q
from mm110_f01_oracle import Verdict

class Limit(ValueError):pass

def q(x):
    if not isinstance(x,str) or not re.fullmatch(r"[+-]?\d+(?:/[+-]?\d+)?",x.strip()):raise ValueError("rational")
    if len(x)>32:raise Limit("number size")
    a=Q(x.strip())
    if max(abs(a.numerator),a.denominator)>10**9:raise Limit("rational limit")
    return a

def vec(s,n):
    raw=s.strip()
    if raw.startswith("(")!=raw.endswith(")"):raise ValueError("unbalanced pair")
    v=raw.removeprefix("(").removesuffix(")").split(",")
    if len(v)!=n:raise ValueError("arity")
    return tuple(q(x) for x in v)

def line(s):
    a,b,c=vec(s,3)
    if a==b==0:raise ValueError("degenerate line")
    return a,b,c

def same(a,b):
    return all(a[i]*b[j]==a[j]*b[i] for i,j in ((0,1),(0,2),(1,2)))

def delta(a,b):return tuple(y-x for x,y in zip(a,b))
def val(l,p):return l[0]*p[0]+l[1]*p[1]

REGIONS = {"I", "II", "III", "IV", "eje x", "eje y", "origen"}

def category(answer, options):
    if answer not in options:
        raise ValueError("unrecognized category")
    return answer

def quad(p):
    x,y=p
    return "origen" if x==y==0 else "eje y" if x==0 else "eje x" if y==0 else "I" if x>0 and y>0 else "II" if y>0 else "III" if x<0 else "IV"

def rel(a,b):
    det=a[0]*b[1]-a[1]*b[0];dot=a[0]*b[0]+a[1]*b[1]
    return ("coincidentes" if same(a,b) else "paralelas") if det==0 else "perpendiculares" if dot==0 else "secantes"

def intercept(l,axis):
    a,b,c=l
    coeff=a if axis=="x" else b
    return c/coeff if coeff else "todo" if c==0 else "ninguno"

def verify(op,stim,step,sol):
    try:
        if any(len(x)>256 for x in (op,stim,step,sol)):raise Limit("size")
        parts=stim.split("|");p=step.strip();z=sol.strip()
        if op=="locate":
            point=vec(parts[0],2)
            claimed_point, claimed_region = vec(p,2), category(z,REGIONS)
            ok=claimed_point==point and claimed_region==quad(point)
        elif op=="reflect":
            point=vec(parts[0],2);axis=parts[1];x,y=point
            if axis not in ("x","y","origen"):raise ValueError("axis")
            target=(x,-y) if axis=="x" else (-x,y) if axis=="y" else (-x,-y)
            claimed_region, claimed_image = category(p,REGIONS), vec(z,2)
            ok=claimed_region==quad(point) and claimed_image==target
        elif op=="member":
            point=vec(parts[0],2);l=line(parts[1]);v=val(l,point)
            claimed_value, claimed_membership = q(p), category(z,{"si","no"})
            ok=claimed_value==v and claimed_membership==("si" if v==l[2] else "no")
        elif op=="distance":
            a,b=map(lambda x:vec(x,2),parts);dx,dy=delta(a,b);sq=dx*dx+dy*dy
            radical=re.fullmatch(r"(?:(\d+(?:/\d+)?)\*?)?sqrt\(([^()]+)\)",z)
            if radical:
                factor=q(radical.group(1)) if radical.group(1) else Q(1)
                radicand=q(radical.group(2))
                correct=radicand>=0 and factor*factor*radicand==sq
            else:
                dist=q(z);correct=dist>=0 and dist*dist==sq
            ok=vec(p,3)==(dx,dy,sq) and correct
        elif op in ("midpoint","endpoint"):
            a,b=map(lambda x:vec(x,2),parts)
            proof=tuple(x+y for x,y in zip(a,b)) if op=="midpoint" else delta(a,b)
            target=tuple(x/2 for x in proof) if op=="midpoint" else tuple(y+x for x,y in zip(proof,b))
            proof_claim,point_claim=vec(p,2),vec(z,2)
            ok=proof_claim==proof and point_claim==target
        elif op=="slope":
            a,b=map(lambda x:vec(x,2),parts);dx,dy=delta(a,b)
            claimed_change = vec(p,2)
            claimed_slope = z if z in {"indeterminada","vertical"} else q(z)
            expected_slope = "indeterminada" if dx==dy==0 else "vertical" if dx==0 else dy/dx
            ok=claimed_change==(dx,dy) and claimed_slope==expected_slope
        elif op=="line_points":
            a,b=map(lambda x:vec(x,2),parts);dx,dy=delta(a,b)
            if dx==dy==0:raise Limit("coincident stimulus")
            l=line(z);ok=vec(p,2)==(dx,dy) and val(l,a)==val(l,b)==l[2]
        elif op=="line_slope":
            point=vec(parts[0],2);m=q(parts[1]);l=line(z)
            ok=q(p)==m*point[0] and l[1]!=0 and -l[0]/l[1]==m and val(l,point)==l[2]
        elif op=="line_cuts":
            l=line(parts[0]);sx,sy=intercept(l,"x"),intercept(l,"y")
            a,b=z.split(";")
            x_claim=a if a in ("todo","ninguno") else q(a)
            y_claim=b if b in ("todo","ninguno") else q(b)
            ok=same(line(p),l) and x_claim==sx and y_claim==sy
        elif op=="relation":
            a,b=map(line,parts);det=a[0]*b[1]-a[1]*b[0];dot=a[0]*b[0]+a[1]*b[1]
            claimed_invariants = vec(p,2)
            claimed_relation = category(z,{"coincidentes","paralelas","perpendiculares","secantes"})
            ok=claimed_invariants==(det,dot) and claimed_relation==rel(a,b)
        elif op=="related_line":
            l=line(parts[0]);point=vec(parts[1],2);wanted=parts[2];answer=line(z)
            if wanted not in ("paralelas","perpendiculares"):raise ValueError("relation")
            invariant=l[0]*answer[1]-l[1]*answer[0] if wanted=="paralelas" else l[0]*answer[0]+l[1]*answer[1]
            ok=q(p)==invariant==0 and val(answer,point)==answer[2] and rel(l,answer)==wanted
        elif op=="intersection":
            a,b=map(line,parts);det=a[0]*b[1]-a[1]*b[0]
            if det==0:raise Limit("not a unique intersection")
            point=vec(z,2);ok=q(p)==det and val(a,point)==a[2] and val(b,point)==b[2]
        elif op=="linear_context":
            a,b=map(lambda x:vec(x,2),parts[:2]);lo,hi=vec(parts[2],2);ask=q(parts[3])
            if a[0]==b[0] or lo>hi or not(lo<=a[0]<=hi and lo<=b[0]<=hi):raise Limit("stimulus domain")
            m=(b[1]-a[1])/(b[0]-a[0]);bias=a[1]-m*a[0]
            coeff,domain,ux,uy=p.split("|")
            claimed_coefficients, claimed_domain = vec(coeff,2), vec(domain,2)
            claimed_prediction = None if z=="fuera" else q(z)
            prediction = m*ask+bias if lo<=ask<=hi else None
            proof=claimed_coefficients==(m,bias) and claimed_domain==(lo,hi) and ux==parts[4] and uy==parts[5]
            ok=proof and claimed_prediction==prediction
        else:return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
        return Verdict("VERIFIED","EXACT_CARTESIAN") if ok else Verdict("REJECTED","CARTESIAN_MISMATCH")
    except Limit:return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")
    except (ValueError,IndexError,ZeroDivisionError,TypeError):return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")
