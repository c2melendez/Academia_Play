"""Formative parameter exploration of F27; no learner writes or assessment authority."""
from fractions import Fraction
from operator import lt, le, gt, ge
from mm110_guided_bridges import exact, answer_text
from mm110_interval_checks import canonical, intersection, complement, Interval

RELATIONS = {"<":lt,"<=":le,">":gt,">=":ge}
REGIONS = {"interior","exterior","point","punctured","all","empty"}

def explore(data):
    if isinstance(data,dict) and "mode" in data:
        return explore_extended(data)
    if not isinstance(data,dict) or set(data)!={"a","b","k","relation","n","d","prediction"}:
        raise ValueError("model fields")
    a,b,k,n,d=(data[q] for q in ("a","b","k","n","d"))
    if any(type(v) is not int for v in (a,b,k,n,d)):
        raise ValueError("integer parameters")
    if not (0<abs(a)<=12 and abs(b)<=24 and abs(k)<=24 and abs(n)<=144 and 1<=d<=12):
        raise ValueError("model bounds")
    rel,pred=data["relation"],data["prediction"]
    if not isinstance(rel,str) or rel not in RELATIONS or not isinstance(pred,str) or pred not in REGIONS:
        raise ValueError("relation or prediction")
    # Reuse the existing exact formative evaluator; no change to assessment oracle.
    intervals=exact(["absolute_inequality",a,b,k,rel])
    center=Fraction(-b,a)
    radius=Fraction(k,abs(a)) if k>=0 else None
    x=Fraction(n,d)
    distance=abs(a*x+b)
    if not intervals: region="empty"
    elif len(intervals)==1 and intervals[0].lo is None and intervals[0].hi is None:region="all"
    elif len(intervals)==1 and intervals[0].lo==intervals[0].hi:region="point"
    elif len(intervals)==2 and intervals[0].hi==intervals[1].lo:region="punctured"
    elif len(intervals)==2:region="exterior"
    else:region="interior"
    if k<0:reason="Un valor absoluto nunca es negativo: compara con un umbral negativo antes de construir ramas."
    elif k==0:reason="Con umbral cero, distingue la igualdad en el centro de los puntos cuya distancia es positiva."
    else:reason="La distancia interior combina ambas condiciones con Y; la exterior, con O. El signo de a no cambia la distancia; al dividir una desigualdad por un negativo se invierte el orden."
    return {"authority":"FORMATIVE_ONLY_NO_CREDIT","center":str(center),
            "radius":None if radius is None else str(radius),"solution":answer_text(intervals),
            "region":region,"prediction_matches":pred==region,"reason":reason,
            "point":str(x),"distance":str(distance),"point_satisfies":RELATIONS[rel](distance,k),
            "intervals":[{"lo":None if i.lo is None else str(i.lo),"hi":None if i.hi is None else str(i.hi),"lc":i.lc,"hc":i.hc} for i in intervals]}

def _ints(data, keys, bound):
    values=[data[k] for k in keys]
    if any(type(v) is not int or abs(v)>bound for v in values):
        raise ValueError("bounded integer parameters")
    return values

def _intervals(parts):
    return [{"lo":None if i.lo is None else str(i.lo),"hi":None if i.hi is None else str(i.hi),"lc":i.lc,"hc":i.hc} for i in parts]

def explore_extended(data):
    mode=data.get("mode")
    common={"mode","n","d","prediction"}
    if mode=="compound": required=common|{"a","b","c","e","relation","relation2","connector"}
    elif mode=="sign": required=common|{"r","s","t","m","q","leading","relation"}
    else: raise ValueError("unknown model")
    if set(data)!=required:raise ValueError("model fields")
    n,d=_ints(data,("n","d"),144)
    if not 1<=d<=12:raise ValueError("denominator")
    x=Fraction(n,d)
    pred=data["prediction"]
    if not isinstance(pred,str) or pred not in ("yes","no","undefined"):raise ValueError("prediction")
    rel=data["relation"]
    if not isinstance(rel,str) or rel not in RELATIONS:raise ValueError("relation")
    if mode=="compound":
        a,b,c,e=_ints(data,("a","b","c","e"),24)
        other,connector=data["relation2"],data["connector"]
        if not isinstance(other,str) or other not in RELATIONS or connector not in ("and","or"):raise ValueError("compound")
        A=exact(["affine",a,b,rel]);B=exact(["affine",c,e,other])
        parts=intersection(A,B) if connector=="and" else canonical(A+B)
        v,w=RELATIONS[rel](a*x+b,0),RELATIONS[other](c*x+e,0)
        actual="yes" if (v and w if connector=="and" else v or w) else "no"
        rows=[("A",A),("B",B)]
        details=f"A: valor {a*x+b} ({'verdadera' if v else 'falsa'}); B: valor {c*x+e} ({'verdadera' if w else 'falsa'})."
        reason="Y exige ambas condiciones (intersección); O exige al menos una (unión). Al dividir por un coeficiente negativo se invierte la comparación. Una condición constante puede ser verdadera o falsa para todo real."
    else:
        r,s,t,m,q,leading=_ints(data,("r","s","t","m","q","leading"),12)
        if m not in (1,2) or q not in (0,1,2) or leading not in (-1,1):raise ValueError("factor powers")
        # F25/F26: factored original expression, retaining even canceled exclusions.
        factors={}
        for root,num,den in ((r,m,0),(s,1,0),(t,0,q)):
            if num or den:
                N,D=factors.get(root,(0,0));factors[root]=(N+num,D+den)
        excluded=canonical([Interval(Fraction(t),Fraction(t),True,True)]) if q else ()
        parts=exact(["sign_regions",[[str(z),N,D] for z,(N,D) in sorted(factors.items())],leading,rel])
        parts=intersection(parts,complement(excluded))
        numerator=leading*(x-r)**m*(x-s)
        if q and x==t:
            actual="undefined";details="El denominador original es cero. El punto está excluido aunque un factor se cancele."
        else:
            value=numerator/(x-t)**q if q else numerator
            actual="yes" if RELATIONS[rel](value,0) else "no"
            details=f"Valor exacto en x={x}: {value}."
        zeros=canonical([Interval(Fraction(z),Fraction(z),True,True) for z,(N,D) in factors.items() if N and not D])
        rows=[("Dominio original",complement(excluded)),("Ceros admisibles",zeros)]
        reason="Las multiplicidades impares cambian el signo; las pares lo conservan. Solo se incluyen ceros admisibles en comparaciones no estrictas; los ceros del denominador original se excluyen siempre."
    return {"authority":"FORMATIVE_ONLY_NO_CREDIT","point":str(x),"actual":actual,
            "prediction_matches":pred==actual,"solution":answer_text(parts),"intervals":_intervals(parts),
            "rows":[{"label":name,"solution":answer_text(p),"intervals":_intervals(p)} for name,p in rows],
            "details":details,"reason":reason}
