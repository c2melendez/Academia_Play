"""Bounded M2 formative models; retain original domains, no assessment credit."""
from collections import Counter
from fractions import Fraction as Q
from math import isqrt
from mm110_f01_oracle import add, mul
from mm110_lab_algebra import AUTHORITY, expression, evaluate, rational
from mm110_radical_checks import _factor


def integer(data, key, lo=-24, hi=24):
    v = data[key]
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError("integer parameter bounds")
    return v


def factors(roots):
    p = {0: Q(1)}
    for r in roots:
        p = mul(p, {1: Q(1), 0: Q(-r)})
    return p


def divide_linear(p, r):
    if not p:
        return {}
    if max(p) == 0:
        raise ValueError("not divisible")
    v = p[max(p)]
    out = {max(p)-1: v}
    for k in range(max(p)-1, 0, -1):
        v = p.get(k, Q(0)) + r*v
        out[k-1] = v
    if p.get(0, Q(0)) + r*v:
        raise ValueError("not divisible")
    return {k: c for k, c in out.items() if c}


def fraction(p, d):
    return expression(p) if d == {0: Q(1)} else "("+expression(p)+")/("+expression(d)+")"


def reduce_known(p, roots):
    keep, removed = [], []
    for r in sorted(roots):
        if evaluate(p, Q(r)) == 0:
            p = divide_linear(p, Q(r))
            removed.append(r)
        else:
            keep.append(r)
    return p, factors(keep), removed


def domain_prediction(s):
    if not isinstance(s, str) or len(s) > 100:
        raise ValueError("prediction")
    if s.strip().lower() == "ninguna":
        return set()
    parts = s.split(";")
    if not 1 <= len(parts) <= 3:
        raise ValueError("exclusions")
    return {rational(v) for v in parts}


def test_point(value):
    x = rational(value)
    if abs(x) > 48:
        raise ValueError("point bounds")
    return x


def root_parts(n, index):
    if index == 2 and n < 0:
        return None
    if n == 0:
        return 0, 1
    outside, inside = (-1 if n < 0 else 1), 1
    for p, e in _factor(abs(n)).items():
        a, b = divmod(e, index)
        outside *= p**a
        inside *= p**b
    return outside, inside


def root_text(outside, inside, index):
    if inside == 1 or not outside:
        return str(outside)
    prefix = "" if outside == 1 else "-" if outside == -1 else str(outside)+"*"
    return prefix + ("sqrt" if index == 2 else "cbrt") + "("+str(inside)+")"


def explore(data):
    if not isinstance(data, dict):
        raise ValueError("model fields")
    mode = data.get("mode")
    fields = {
        "cancel": {"r", "s", "t", "operation", "point"},
        "sum": {"r", "s", "m", "n", "a", "b", "operation", "point"},
        "complex": {"r", "a", "b", "point"},
        "root": {"n", "index"},
        "domain": {"a", "b", "index", "point"},
        "conjugate": {"a", "b", "n"},
    }
    if not isinstance(mode, str) or mode not in fields or set(data) != fields[mode] | {"mode", "prediction"}:
        raise ValueError("model fields")
    pred = data["prediction"]
    if not isinstance(pred, str) or not 0 < len(pred) <= 100:
        raise ValueError("prediction")
    result = {"authority": AUTHORITY, "mode": mode}
    if mode in ("cancel", "sum", "complex"):
        r = integer(data, "r")
        if mode == "cancel":
            s, t = integer(data, "s"), integer(data, "t")
            operation = data["operation"]
            if operation == "reduce":
                p, roots, exclusions = factors([r,s]), [r,t], {r,t}
                original = fraction(p, factors(roots))
            elif operation == "multiply":
                p, roots, exclusions = factors([r,s]), [s,t], {s,t}
                original = fraction(factors([r]),factors([s]))+" * "+fraction(factors([s]),factors([t]))
            elif operation == "divide":
                p, roots, exclusions = factors([r,t]), [s,r], {r,s,t}
                original = "("+fraction(factors([r]),factors([s]))+") / ("+fraction(factors([r]),factors([t]))+")"
            else:
                raise ValueError("operation")
            rows = [["Numerador combinado", expression(p)], ["Denominador combinado", expression(factors(roots))]]
        elif mode == "sum":
            s, a, b = integer(data,"s"), integer(data,"a"), integer(data,"b")
            m, n = integer(data,"m",1,3), integer(data,"n",1,3)
            if data["operation"] not in ("add", "subtract"):
                raise ValueError("operation")
            sign = 1 if data["operation"] == "add" else -1
            left, right = Counter([r]*m), Counter([s]*n)
            lcd = left | right
            roots = list(lcd.elements())
            l = mul({0:Q(a)}, factors((lcd-left).elements()))
            h = mul({0:Q(sign*b)}, factors((lcd-right).elements()))
            p = add(l,h)
            exclusions = {r,s}
            original = fraction({0:Q(a)} if a else {},factors(left.elements()))+ (" + " if sign == 1 else " - ")+fraction({0:Q(b)} if b else {},factors(right.elements()))
            rows = [["Multiplicidades del MCD", "; ".join(str(k)+": "+str(v) for k,v in sorted(lcd.items()))], ["Mínimo común denominador", expression(factors(roots))], ["Primer numerador equivalente",expression(l)], ["Segundo numerador con signo",expression(h)], ["Numerador combinado",expression(p)]]
        else:
            a,b = integer(data,"a"),integer(data,"b")
            p, roots, exclusions = {1:Q(1), **({0:Q(a-r)} if a != r else {})}, [r-b], {r,r-b}
            original = "(1+"+fraction({0:Q(a)} if a else {},factors([r]))+") / (1+"+fraction({0:Q(b)} if b else {},factors([r]))+")"
            rows = [["Restricción interna", "x ≠ "+str(r)], ["Cero del divisor combinado",str(r-b)], ["Numerador combinado",expression(p)], ["Denominador combinado",expression(factors(roots))]]
        reduced, den, removed = reduce_known(p, roots)
        x = test_point(data["point"])
        defined = x not in exclusions
        value = str(evaluate(reduced,x)/evaluate(den,x)) if defined else "no definido"
        result.update(original=original, result=fraction(reduced,den), excluded=[str(v) for v in sorted(exclusions)], point=str(x), defined=defined, value=value, prediction_matches=domain_prediction(pred)==exclusions, rows=rows+[["Factores cancelados (raíces)", "; ".join(map(str,removed)) or "ninguno"],["Dominio original", "R excepto "+"; ".join(map(str,sorted(exclusions)))]], reason="Cancelar factores o combinar denominadores no restaura puntos excluidos. En un cociente también se excluyen los ceros del divisor original.")
    elif mode == "root":
        n,index=integer(data,"n",-1728,1728),integer(data,"index",2,3)
        parts=root_parts(n,index)
        target="no real" if parts is None else root_text(*parts,index)
        if pred.strip().lower()=="no real":
            matches=parts is None
        else:
            a,b=pred.split(";")
            matches=parts==(rational(a),rational(b))
        rows=[["Índice",str(index)],["Radicando",str(n)],["Factor exterior",str(parts[0]) if parts else "no real"],["Radicando residual",str(parts[1]) if parts else "no real"]]
        result.update(original=("sqrt" if index==2 else "cbrt")+"("+str(n)+")",result=target,rows=rows,prediction_matches=matches,reason="La raíz principal de índice par exige radicando no negativo; la raíz cúbica conserva el signo. Extrae potencias completas y deja dentro solo el residuo.")
    elif mode == "domain":
        a,b,index=integer(data,"a"),integer(data,"b"),integer(data,"index",2,3)
        if pred not in ("yes","no"):
            raise ValueError("prediction")
        x=test_point(data["point"])
        v=a*x+b
        defined=index==3 or v>=0
        if index==3 or a==0 and b>=0:domain="R"
        elif a==0:domain="vacío"
        else:domain="x ≥ "+str(Q(-b,a)) if a>0 else "x ≤ "+str(Q(-b,a))
        result.update(original=("sqrt" if index==2 else "cbrt")+"("+expression({k:c for k,c in ((1,Q(a)),(0,Q(b))) if c})+")",result=domain,point=str(x),defined=defined,value="radicando "+str(v),rows=[["Radicando en x",str(v)],["Dominio real",domain]],prediction_matches=(pred=="yes")==defined,reason="Para raíz cuadrada exige ax+b≥0; al dividir por a negativo se invierte la desigualdad. La raíz cúbica admite todo radicando real.")
    else:
        a,b,n=integer(data,"a"),integer(data,"b"),integer(data,"n",0,144)
        k=isqrt(n)
        if k*k==n:
            d=b+k
            target=str(Q(a,d)) if d else "no definido"
            rows=[["Raíz exacta",str(k)],["Denominador directo",str(d)]]
        else:
            d=b*b-n
            c,t=root_parts(n,2)
            real,coef=Q(a*b,d),Q(-a*c,d)
            target=str(real)+("+" if coef>0 else "")+root_text(coef,t,2) if coef else str(real)
            rows=[["Conjugado",str(b)+"-sqrt("+str(n)+")"],["Producto de conjugados",str(d)],["Parte racional",str(real)],["Coeficiente del radical reducido",str(coef)],["Radicando residual",str(t)]]
        matches=pred.strip().lower()=="no definido" if d==0 else pred.strip().lower()!="no definido" and rational(pred)==d
        result.update(original=str(a)+"/("+str(b)+"+sqrt("+str(n)+"))",result=target,rows=rows,prediction_matches=matches,reason="Si la raíz es racional, reduce el denominador directamente. Si no, multiplica por el conjugado no nulo y conserva la equivalencia. Un denominador original cero permanece indefinido.")
    return result
