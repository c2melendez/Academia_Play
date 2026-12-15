"""Bounded formative P19 experiments; exact native oracle, no evidence credit."""
from collections import Counter
from fractions import Fraction as Q
from math import sqrt
import mm110_expansion_oracle as e

AUTHORITY = "FORMATIVE_ONLY_NO_CREDIT"


def integer(v, lo=-12, hi=12):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError("integer parameter bounds")
    return v


def vector(v, n):
    if type(v) is not list or len(v) != n:
        raise ValueError("vector shape")
    return [integer(x) for x in v]


def wire(v):
    return [wire(x) for x in v] if isinstance(v, (list, tuple)) else str(v) if isinstance(v, Q) else v


def require_verified(ok):
    if not ok:
        raise ValueError("native contrast did not verify")


def root_spec(z):
    a,b,d=z
    return [str(a),str(b),d] if b else str(a)


def root_text(z):
    a,b,d=z
    if not b:return str(a)
    unit = "i" if d == -1 else "sqrt("+str(abs(d))+")"+("*i" if d<0 else "")
    term = ("" if abs(b)==1 else str(abs(b))+"*")+unit
    return (str(a) if a else "")+("-" if b<0 else "+" if a else "")+term


def roots(a,b,c,real_only=False):
    if not a:raise ValueError("quadratic leading coefficient")
    D=b*b-4*a*c;center=Q(-b,2*a)
    if D==0:return [(center,Q(0),0)]
    if D<0 and real_only:return []
    return [e.normalize(center,Q(s,2*abs(a)),D) for s in (-1,1)]


def plot_root(z):
    a,b,d=z
    return [float(a)+(float(b)*sqrt(d) if d>0 else 0),float(b)*sqrt(-d) if d<0 else 0,root_text(z)]


def rref(rows,n):
    a=[list(map(Q,row)) for row in rows];pivots=[];steps=[]
    for j in range(n):
        i=len(pivots)
        p=next((k for k in range(i,n) if a[k][j]),None)
        if p is None:continue
        if p!=i:
            a[i],a[p]=a[p],a[i];steps.append(f"F{i+1} ↔ F{p+1}")
        v=a[i][j]
        if v!=1:
            a[i]=[x/v for x in a[i]];steps.append(f"F{i+1} ÷ ({v})")
        for k in range(n):
            if k==i:continue
            v=a[k][j]
            if v:
                a[k]=[x-v*y for x,y in zip(a[k],a[i])];steps.append(f"F{k+1} ← F{k+1} − ({v})·F{i+1}")
        pivots.append(j)
    require_verified(e.row_equivalence(rows,wire(a),n))
    rank=e.rank([row[:-1] for row in a],n);aug=e.rank(a,n+1)
    if rank!=aug:
        claim={"kind":"empty"};category="empty"
    else:
        free=[j for j in range(n) if j not in pivots]
        point=[Q(0)]*n
        for i,j in enumerate(pivots):point[j]=a[i][-1]
        basis=[]
        for f in free:
            v=[Q(0)]*n;v[f]=Q(1)
            for i,j in enumerate(pivots):v[j]=-a[i][f]
            basis.append(v)
        claim={"kind":"affine","point":wire(point),"basis":wire(basis)}
        category="unique" if not free else "infinite"
    require_verified(e.linear_check(rows,claim,n))
    return wire(a),steps,rank,aug,claim,category


def explore(data):
    if type(data) is not dict or set(data)!={"mode","parameters","prediction"}:
        raise ValueError("model fields")
    mode,p,pred=data["mode"],data["parameters"],data["prediction"]
    fields={"complex":{"a","b","c","d","operation"},"quadratic":{"a","b","c"},"factor":{"a","b","r","m"},
            "linear2":{"rows"},"linear3":{"rows"},"intersection":{"a","b","c","u","v","w"},"region":{"rows","point"}}
    if type(mode) is not str or mode not in fields or type(p) is not dict or set(p)!=fields[mode] or type(pred) is not str or not 0<len(pred)<=100:
        raise ValueError("model fields")
    out={"authority":AUTHORITY,"mode":mode};v=lambda k:integer(p[k]);plot=[]
    if mode=="complex":
        a,b,c,d=(v(k) for k in ("a","b","c","d"));op=p["operation"]
        ops={"add":"+","sub":"-","mul":"*","div":"/"}
        if type(op) is not str or op not in ops:raise ValueError("operation")
        left=[a,b];right=[c,d];norm=c*c+d*d
        rows=[["z",f"({a}; {b})"],["w",f"({c}; {d})"],["Conjugado de w",f"({c}; {-d})"],["w·conj(w)",str(norm)]]
        plot=[plot_root((Q(a),Q(b),-1)),plot_root((Q(c),Q(d),-1)),plot_root((Q(c),Q(-d),-1))]
        if op=="div" and not norm:
            require_verified(e.complex_defined(right,"undefined"));result="no definido";matches=pred.strip().lower()==result
        else:
            x,y=e.complex_value(f"({a}+({b})*i){ops[op]}({c}+({d})*i)")
            require_verified(e.complex_check({"op":op,"left":left,"right":right},wire([x,y])))
            result=root_text((x,y,-1));plot.append(plot_root((x,y,-1)))
            matches=False if pred.strip().lower()=="no definido" else tuple(map(e.rational,pred.split(";")))==(x,y)
            if op=="mul":rows.extend([["Productos reales",f"{a*c}; {-b*d}"],["Productos imaginarios",f"{a*d}; {b*c}"]])
            if op=="div":rows.extend([["Numerador real",str(a*c+b*d)],["Numerador imaginario",str(b*c-a*d)],["Divisor real",str(norm)]])
            rows.extend([["Parte real",str(x)],["Parte imaginaria",str(y)]])
        reason="i² = −1. Las operaciones son exactas en pares racionales; dividir exige un divisor no nulo. El plano separa las partes real e imaginaria."
    elif mode=="quadratic":
        a,b,c=(v(k) for k in ("a","b","c"));zs=roots(a,b,c);D=b*b-4*a*c
        claim=[{"root":root_spec(z),"multiplicity":2 if D==0 else 1} for z in zs]
        require_verified(e.quadratic_check([a,b,c],claim))
        real_count=0 if D<0 else len(zs)
        result="; ".join(root_text(z) for z in zs);matches=pred==str(real_count)
        rows=[["Discriminante",str(D)],["Raíces reales distintas",str(real_count)],["Raíces distintas en C",str(len(zs))]]+[[root_text(z),"multiplicidad "+str(claim[i]["multiplicity"])] for i,z in enumerate(zs)]
        plot=[plot_root(z) for z in zs];reason="D negativo produce dos raíces complejas conjugadas. D cero da una raíz distinta de multiplicidad dos. En C la suma de multiplicidades es dos."
    elif mode=="factor":
        a,b,r=v("a"),v("b"),v("r");m=integer(p["m"],0,2)
        coeff=[1,-2*a,a*a+b*b];mult=Counter([e.normalize(Q(a),Q(b),-1),e.normalize(Q(a),Q(-b),-1)])
        if m:mult[(Q(r),Q(0),0)]+=m
        for _ in range(m):coeff=[x+y for x,y in zip(coeff+[0],[0]+[-r*x for x in coeff])]
        claim=[{"root":root_spec(z),"multiplicity":k} for z,k in mult.items()]
        require_verified(e.polynomial_check(coeff,claim))
        result="; ".join(f"{root_text(z)} (m={k})" for z,k in mult.items());matches=pred.strip()==f"{m+2};{len(mult)}"
        rows=[["Factor del par conjugado",f"x² + ({-2*a})x + ({a*a+b*b})"],["Coeficientes descendentes",", ".join(map(str,coeff))],["Grado",str(m+2)],["Raíces distintas",str(len(mult))]]+[[root_text(z),"multiplicidad "+str(k)] for z,k in mult.items()]
        plot=[plot_root(z) for z in mult];reason="El producto de factores conjugados tiene coeficientes reales. Si las raíces coinciden, suma sus multiplicidades sin duplicar el conjunto."
    elif mode in ("linear2","linear3"):
        n=int(mode[-1]);raw=p["rows"]
        if type(raw) is not list or len(raw)!=n:raise ValueError("matrix shape")
        matrix=[vector(row,n+1) for row in raw];reduced,steps,rank,aug,claim,category=rref(matrix,n)
        names={"empty":"sin solución","unique":"solución única","infinite":"infinitas soluciones"};result=names[category];matches=pred==category
        rows=[["Rango A",str(rank)],["Rango ampliado",str(aug)]]+[[f"Fila {i+1} original",", ".join(map(str,row))] for i,row in enumerate(matrix)]+[[f"Operación {i+1}",step] for i,step in enumerate(steps)]+[[f"Fila {i+1} reducida",", ".join(row)] for i,row in enumerate(reduced)]
        if category!="empty":
            rows.extend([["Punto particular","("+", ".join(claim["point"])+")"],["Dimensión",str(n-rank)]])
            rows.extend([[f"Dirección libre {i+1}","("+", ".join(row)+")"] for i,row in enumerate(claim["basis"])])
        reason="Intercambiar filas, multiplicar por un escalar no nulo o sumar un múltiplo de otra fila conserva las soluciones. Una fila nula no significa incompatibilidad; compara ambos rangos."
    elif mode=="intersection":
        a,b,c,u,w,vv=(v(k) for k in ("a","b","c","u","w","v"))
        if not a or not (u or vv):raise ValueError("parabola or line")
        if not vv:
            x=Q(w,u);pairs=[((x,Q(0),0),(a*x*x+b*x+c,Q(0),0))];delta="recta vertical"
        else:
            A,B,C=vv*a,vv*b+u,vv*c-w
            zs=roots(A,B,C,True);pairs=[(z,e.normalize((Q(w)-u*z[0])/vv,-Q(u)*z[1]/vv,z[2])) for z in zs];delta=str(B*B-4*A*C)
        require_verified(e.intersection_check({"parabola":[a,b,c],"line":[u,vv,w]},[[root_spec(x),root_spec(y)] for x,y in pairs]))
        result="; ".join(f"({root_text(x)}, {root_text(y)})" for x,y in pairs) or "vacío";matches=pred==str(len(pairs))
        rows=[["Discriminante de la ecuación reducida",delta],["Pares reales distintos",str(len(pairs))]]+[[root_text(x),root_text(y)] for x,y in pairs]
        out["intersection"]={"parabola":[a,b,c],"line":[u,vv,w],"points":[[plot_root(x)[0],plot_root(y)[0],f"({root_text(x)}, {root_text(y)})"] for x,y in pairs]}
        reason="La ecuación reducida da abscisas candidatas; recupera y y verifica ambas relaciones. La tangencia cuenta un solo par. Una recta vertical fija x directamente."
    else:
        raw=p["rows"]
        if type(raw) is not list or not 2<=len(raw)<=4:raise ValueError("halfplane shape")
        constraints=[]
        for row in raw:
            if type(row) is not list or len(row)!=4 or row[3] not in ("<","<=",">",">="):raise ValueError("halfplane row")
            constraints.append(vector(row[:3],3)+[row[3]])
        point=vector(p["point"],2)
        category=next(k for k in ("empty","bounded","unbounded") if e.region_class(constraints,k))
        belongs=e.region_membership(constraints,[{"point":point,"belongs":True}])
        require_verified(e.region_membership(constraints,[{"point":point,"belongs":belongs}]))
        result={"empty":"región vacía","bounded":"región acotada","unbounded":"región no acotada"}[category];matches=pred==category+";"+("yes" if belongs else "no")
        rows=[["Punto testigo",str(point)]]
        for a,b,c,op in constraints:
            actual=a*point[0]+b*point[1];ok={"<":actual<c,"<=":actual<=c,">":actual>c,">=":actual>=c}[op]
            rows.append([f"{a}x + ({b})y {op} {c}",f"{actual} {op} {c}: "+("sí" if ok else "no")])
        rows.extend([["Intersección",result],["Pertenencia del punto","sí" if belongs else "no"]])
        out["region"]={"rows":constraints,"point":point,"belongs":belongs,"category":category}
        reason="Todas las restricciones deben cumplirse a la vez. La frontera estricta excluye igualdad. La clasificación usa factibilidad exacta, no la ventana gráfica ni una muestra de puntos."
    out.update(result=result,rows=rows,prediction_matches=matches,reason=reason)
    if plot:out["plot"]=plot
    return out
