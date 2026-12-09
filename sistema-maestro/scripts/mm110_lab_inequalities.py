"""Formative parameter exploration of F27; no learner writes or assessment authority."""
from fractions import Fraction
from operator import lt, le, gt, ge
from mm110_guided_bridges import exact, answer_text

RELATIONS = {"<":lt,"<=":le,">":gt,">=":ge}
REGIONS = {"interior","exterior","point","punctured","all","empty"}

def explore(data):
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
