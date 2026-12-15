"""Bounded formative algebra exploration; no assessment or learner-state authority."""
from fractions import Fraction as Q
from mm110_cartesian_checks import q
from mm110_f01_oracle import add, mul

AUTHORITY = "FORMATIVE_ONLY_NO_CREDIT"


def rational(value, parameter=False, *, prediction_denominator=144):
    try:
        x = q(value)
    except (ValueError, ZeroDivisionError, TypeError):
        raise ValueError("rational coefficient") from None
    if parameter:
        if abs(x.numerator) > 48 or 12 % x.denominator:
            raise ValueError("model coefficient bounds")
    elif abs(x.numerator) > 1000000 or x.denominator > prediction_denominator:
        raise ValueError("prediction coefficient bounds")
    return x


def polynomial(values, limit, parameter=False, *, prediction_denominator=144):
    if not isinstance(values, list) or not 1 <= len(values) <= limit:
        raise ValueError("coefficient vector")
    p = {k: rational(v, parameter, prediction_denominator=prediction_denominator) for k, v in enumerate(values)}
    return {k: v for k, v in p.items() if v}


def degree(p):
    return max(p) if p else None


def expression(p):
    parts = []
    for k, v in sorted(p.items(), reverse=True):
        a = abs(v)
        term = (str(a) if k == 0 or a != 1 else "") + ("*" if k and a != 1 else "") + ("x" if k else "") + ("^" + str(k) if k > 1 else "")
        parts.append(("-" if v < 0 else "+" if parts else "") + term)
    return "".join(parts) or "0"


def rows(*polys):
    top = max((k for p in polys for k in p), default=0)
    return [[k, *(str(p.get(k, Q(0))) for p in polys)] for k in range(top, -1, -1)]


def grid(a, b):
    aa = [(k, a.get(k, Q(0))) for k in range(max(a, default=0), -1, -1)]
    bb = [(k, b.get(k, Q(0))) for k in range(max(b, default=0), -1, -1)]
    def term(k, c): return expression({k: c} if c else {})
    return {"columns": [term(k, c) for k, c in bb], "rows": [term(k, c) for k, c in aa],
            "cells": [[term(k+j, c*d) for j, d in bb] for k, c in aa]}


def evaluate(p, x):
    return sum((c*x**k for k, c in p.items()), Q(0))


def distribution(data):
    """F01: predict expansion or reconstruct the inner expression exactly."""
    if set(data) != {"mode","a","b","direction","prediction"}:
        raise ValueError("model fields")
    scalar = polynomial(data["a"],1,True)
    k = scalar.get(0,Q(0))
    direction = data["direction"]
    if direction == "expand":
        given = polynomial(data["b"],2,True)
        inner, expanded = given, mul(scalar,given)
        target = expanded
    elif direction == "recover":
        if not k:
            raise ValueError("inverse distribution requires nonzero scalar")
        expanded = polynomial(data["b"],2)
        if any(abs(c.numerator)>2304 or 144 % c.denominator for c in expanded.values()):
            raise ValueError("expanded coefficient bounds")
        inner = {i:c/k for i,c in expanded.items()}
        if mul(scalar,inner) != expanded:
            raise ValueError("inverse identity")
        target = inner
    else:
        raise ValueError("direction")
    prediction = polynomial(data["prediction"],2,prediction_denominator=6912)
    return {"authority":AUTHORITY,"mode":"distribution","direction":direction,
            "result":expression(target),"degree":degree(target),
            "columns":["Expresión interior","Expresión desarrollada"],
            "rows":rows(inner,expanded),"product_grid":grid(scalar,inner),
            "distribution_identity":str(k)+"*("+expression(inner)+") = "+expression(expanded),
            "prediction_matches":prediction==target,
            "reason":"El factor exterior multiplica cada término, incluso si es negativo o fraccionario. Para recuperar la expresión interior, divide todos los coeficientes por el mismo factor no nulo. Con factor cero, no se puede recuperar una expresión interior única."}


def explore(data):
    if not isinstance(data, dict):
        raise ValueError("model fields")
    mode = data.get("mode")
    if mode == "distribution":
        return distribution(data)
    common = {"mode", "a", "b", "prediction"}
    extra = {"sum": {"operation"}, "product": {"point"}, "factor": {"target", "point"},
             "division": {"target", "remainder"}}
    if not isinstance(mode, str) or mode not in extra or set(data) != common | extra[mode]:
        raise ValueError("model fields")
    a = polynomial(data["a"], 5 if mode == "sum" else 3, True)
    b = polynomial(data["b"], 5 if mode in ("sum", "division") else 3, True)
    result = {"authority": AUTHORITY, "mode": mode}
    if mode == "sum":
        if data["operation"] not in ("add", "subtract"):
            raise ValueError("operation")
        signed = b if data["operation"] == "add" else {k: -c for k, c in b.items()}
        total = add(a, signed)
        result.update(result=expression(total), degree=degree(total),
                      columns=["A", "Contribución de B", "Resultado"], rows=rows(a, signed, total),
                      prediction_matches=polynomial(data["prediction"], 5) == total,
                      reason="Agrupa solo términos con el mismo exponente. En una resta cambia el signo de cada término del segundo polinomio. El cero no tiene grado definido.")
    else:
        product = mul(a, b)
        result["product_grid"] = grid(a, b)
        if mode == "product":
            result.update(result=expression(product), degree=degree(product), columns=["Producto reducido"], rows=rows(product),
                          prediction_matches=polynomial(data["prediction"], 5) == product,
                          reason="Distribuye cada término por todos los del otro factor; multiplica coeficientes, suma exponentes y reúne potencias iguales.")
        else:
            target = polynomial(data["target"], 7 if mode == "division" else 5)
            if data["prediction"] not in ("yes", "no"):
                raise ValueError("prediction")
            if mode == "factor":
                if not target or not a or not b:
                    raise ValueError("zero target or factor")
                actual = target == product
                result.update(result=expression(product), columns=["Objetivo", "Producto construido", "Diferencia"],
                              rows=rows(target, product, add(target, product, -1)), identity_matches=actual,
                              reason="La igualdad de todos los coeficientes demuestra identidad. Este contraste no certifica irreducibilidad ni factorización completa.")
            else:
                if not a:
                    raise ValueError("zero divisor")
                remainder = polynomial(data["remainder"], 5)
                reconstructed = add(product, remainder)
                identity = target == reconstructed
                smaller = not remainder or max(remainder) < max(a)
                actual = identity and smaller
                result.update(result=expression(reconstructed), columns=["Dividendo", "D·Q+R", "Diferencia"],
                              rows=rows(target, reconstructed, add(target, reconstructed, -1)),
                              identity_matches=identity, remainder_degree_valid=smaller,
                              reason="La división exige simultáneamente P=D·Q+R y R=0 o grado(R)<grado(D). Una identidad por sí sola no basta.")
            result["prediction_matches"] = (data["prediction"] == "yes") == actual
        if mode in ("product", "factor"):
            x = rational(data["point"], True)
            u, v = evaluate(a, x), evaluate(b, x)
            result["sample"] = {"x": str(x), "a": str(u), "b": str(v), "product": str(u*v),
                                "physical_area": u > 0 and v > 0}
    return result
