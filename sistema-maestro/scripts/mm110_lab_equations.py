"""Exact bounded formative M3 experiments; no assessment or state authority."""
from fractions import Fraction as Q
from mm110_f01_oracle import add, mul
from mm110_equation_checks import _solutions
from mm110_lab_algebra import AUTHORITY, expression, evaluate
from mm110_lab_rationals import integer, factors, root_parts, root_text


def poly(*values):
    return {i: Q(v) for i,v in enumerate(values) if v}


def affine(a,b,c,d):
    kind,x = _solutions(poly(b,a),poly(d,c))
    return ("all",[]) if kind == "R" else ("0",[]) if kind == "EMPTY" else ("1",[x])


def label(count, roots, excluded=None):
    if count == "all":
        return "R"
    if count == "restricted":
        return "R excepto " + str(excluded)
    return "; ".join(map(str, roots)) if roots else "vacío"


def square_root(n):
    a,b = root_parts(n,2)
    return root_text(a,b,2)


def quadratic_roots(a,b,c):
    delta = b*b-4*a*c
    h = Q(-b,2*a)
    if delta < 0:
        return [],delta
    if delta == 0:
        return [str(h)],delta
    outside,inside = root_parts(delta,2)
    coefficient = Q(outside,2*abs(a))
    if inside == 1:
        return [str(h-coefficient),str(h+coefficient)],delta
    term = root_text(coefficient,inside,2)
    center = str(h) if h else ""
    return [center+"-"+term,center+("+" if center else "")+term],delta


FIELDS = {
    "linear": {"a","b","c","d","k","operation"},
    "quadratic": {"a","b","c"},
    "rational": {"r","s","a","b"},
    "higher": {"r","s"},
    "radical": {"r","s","t"},
    "absolute": {"a","b","k"},
    "context": {"fixed","rate","budget"},
}
PREDICTIONS = {"0","1","2","3","4","all","restricted"}


def explore(data):
    if not isinstance(data,dict):
        raise ValueError("model fields")
    mode = data.get("mode")
    if not isinstance(mode,str) or mode not in FIELDS or set(data) != FIELDS[mode] | {"mode","prediction"}:
        raise ValueError("model fields")
    prediction = data["prediction"]
    if not isinstance(prediction,str) or prediction not in PREDICTIONS:
        raise ValueError("prediction category")
    v = lambda key: integer(data,key)
    result = {"authority":AUTHORITY,"mode":mode}
    excluded = None
    if mode == "linear":
        a,b,c,d,k = (v(key) for key in ("a","b","c","d","k"))
        count,roots = affine(a,b,c,d)
        op = data["operation"]
        if op == "add":
            aa,bb,cc,dd = a,b+k,c,d+k
            reversible = True
        elif op == "scale":
            aa,bb,cc,dd = a*k,b*k,c*k,d*k
            reversible = k != 0
        else:
            raise ValueError("operation")
        after,after_roots = affine(aa,bb,cc,dd)
        original = expression(poly(b,a))+" = "+expression(poly(d,c))
        step = expression(poly(bb,aa))+" = "+expression(poly(dd,cc))
        rows = [["Igualdad original",original],["Aplicar a ambos miembros",("Sumar " if op=="add" else "Multiplicar por ")+str(k)],
                ["Igualdad transformada",step],["Operación reversible","sí" if reversible else "no"],
                ["Soluciones antes",label(count,roots)],["Soluciones después",label(after,after_roots)],
                ["Mismo conjunto","sí" if (count,roots)==(after,after_roots) else "no"]]
        result["balance"] = [expression(poly(b,a)),expression(poly(d,c)),expression(poly(bb,aa)),expression(poly(dd,cc))]
        reason = "Sumar la misma cantidad o multiplicar por un número no nulo conserva la igualdad. Multiplicar por cero no es reversible, aunque algún caso particular conserve accidentalmente su conjunto solución."
    elif mode == "quadratic":
        a,b,c = (v(key) for key in ("a","b","c"))
        if not a:
            raise ValueError("quadratic leading coefficient")
        roots,delta = quadratic_roots(a,b,c)
        count = str(len(roots))
        original = expression(poly(c,b,a))+" = 0"
        rows = [["Dividir por a",expression(poly(Q(c,a),Q(b,a),1))+" = 0"],
                ["Mitad del coeficiente lineal",str(Q(b,2*a))],
                ["Completar cuadrado","(x + ("+str(Q(b,2*a))+"))^2 = "+str(Q(delta,4*a*a))],
                ["Discriminante b²−4ac",str(delta)],["Raíces reales distintas",count]]
        reason = "Completar cuadrados y la fórmula describen el mismo conjunto: discriminante negativo, cero o positivo produce cero, una o dos raíces reales distintas. No se aproxima la raíz irracional."
    elif mode == "rational":
        r,s,a,b = (v(key) for key in ("r","s","a","b"))
        excluded = r
        original = "("+expression(factors([r,s]))+")/("+expression(factors([r]))+") = "+expression(poly(b,a))
        reduced = poly(-s-b,1-a)
        cleared = mul(factors([r]),reduced)
        raw_count,extra = affine(1,-s,a,b)
        if raw_count == "all":
            count,roots,candidates = "restricted",[],"R"
        else:
            candidate_set = {Q(r),*extra}
            roots = sorted(candidate_set-{Q(r)})
            count,candidates = str(len(roots)),label(str(len(candidate_set)),sorted(candidate_set))
        rows = [["Dominio original","x ≠ "+str(r)],["Denominador común",expression(factors([r]))],
                ["Ecuación sin denominador",expression(cleared)+" = 0"],["Candidatos algebraicos",candidates],
                ["Filtro del dominio","Excluir "+str(r)]]
        reason = "Eliminar un denominador exige conservar las restricciones originales. Una identidad después de simplificar significa todos los valores admitidos, no necesariamente R."
    elif mode == "higher":
        r,s = v("r"),v("s")
        us = sorted({r,s})
        roots=[]
        for u in us:
            if u==0:roots.append("0")
            elif u>0:
                z=square_root(u)
                roots.extend(["-"+z,z])
        count = str(len(roots))
        original = expression(mul(poly(-r,0,1),poly(-s,0,1)))+" = 0"
        rows = [["Sustitución","u = x²"],["Ecuación en u",expression(factors([r,s])) .replace("x","u")+" = 0"],
                ["Valores distintos de u",label(str(len(us)),us)]]
        rows.extend([["u = "+str(u),"sin raíz real" if u<0 else "x = 0" if u==0 else "x = ±"+square_root(u)] for u in us])
        reason = "Con u=x², los valores negativos de u no tienen preimagen real; u=0 aporta una y u positivo aporta dos. No dividir por una variable y perder x=0."
    elif mode == "radical":
        r,s,t = (v(key) for key in ("r","s","t"))
        rhs = factors([t]); difference=factors([r,s]); radicand=add(difference,mul(rhs,rhs))
        original = "sqrt("+expression(radicand)+") = "+expression(rhs)
        candidates = sorted({r,s})
        roots = [x for x in candidates if x>=t]
        count = str(len(roots))
        rows = [["Al cuadrar",expression(difference)+" = 0"],["Condición de raíz principal","x ≥ "+str(t)]]
        for x in candidates:
            p,q=evaluate(radicand,Q(x)),evaluate(rhs,Q(x))
            rows.append(["Candidato "+str(x),"radicando="+str(p)+"; otro miembro="+str(q)+"; "+("admitido" if x in roots else "rechazado por signo")])
        reason = "Elevar al cuadrado puede introducir raíces extrañas. Verifica radicando no negativo, miembro derecho no negativo e igualdad en la ecuación original."
    elif mode == "absolute":
        a,b,k = (v(key) for key in ("a","b","k"))
        if not a:
            raise ValueError("absolute affine coefficient")
        roots = sorted({Q(k-b,a),Q(-k-b,a)}) if k>=0 else []
        count = str(len(roots))
        original = "abs("+expression(poly(b,a))+") = "+str(k)
        rows = [["Centro",str(Q(-b,a))],["Distancia en x",str(Q(k,abs(a))) if k>=0 else "imposible"]]
        if k>=0:
            rows.extend([["Rama positiva",expression(poly(b-k,a))+" = 0"],["Rama negativa",expression(poly(b+k,a))+" = 0"]])
        result["distance"] = {"center":str(Q(-b,a)),"roots":[str(x) for x in roots]}
        reason = "El valor absoluto mide una distancia. Si el umbral es negativo no hay solución, si es cero ambas ramas coinciden y si es positivo hay dos soluciones."
    else:
        fixed=integer(data,"fixed",0,24);rate=integer(data,"rate",1,24);budget=integer(data,"budget",0,144)
        x=Q(budget-fixed,rate)
        roots=[x] if x>=0 and x.denominator==1 else []
        count=str(len(roots))
        original=expression(poly(fixed,rate))+" = "+str(budget)
        rows=[["Costo fijo (u.m.)",str(fixed)],["Costo por artículo (u.m./artículo)",str(rate)],
              ["Presupuesto exacto (u.m.)",str(budget)],["Candidato algebraico (artículos)",str(x)],
              ["Restricción","x entero y x ≥ 0"],["Costo reconstruido",str(fixed+rate*x)]]
        reason="La igualdad algebraica no garantiza un modelo factible: una cantidad de artículos debe ser un entero no negativo, con unidades coherentes."
    result.update(original=original,result=label(count,roots,excluded),count=count,rows=rows,
                  prediction_matches=prediction==count,reason=reason)
    return result
