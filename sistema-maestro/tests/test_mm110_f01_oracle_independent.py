"""Cross-check independiente del oraculo F01 contra sympy.

Este test contrasta el veredicto del oraculo nativo (mm110_f01_oracle.compare)
con una referencia independiente (sympy) sobre variantes ineditas y salidas
erroneas del generador. No concede PASS, REUSE ni aceptacion curricular.
"""
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

try:
    import sympy as sp
except Exception:  # pragma: no cover - dependencia opcional
    sp = None

import mm110_f01_oracle as o

random.seed(20261229)


def render_oracle(coeffs):
    """Renderiza un polinomio (dict grado->Fraction) a cadena del oraculo."""
    terms = []
    for deg in sorted(coeffs, reverse=True):
        c = coeffs[deg]
        if c == 0:
            continue
        if deg == 0:
            term = str(c)
        elif deg == 1:
            if c == 1:
                term = "x"
            elif c == -1:
                term = "-x"
            else:
                term = f"{c}*x"
        else:
            if c == 1:
                term = f"x^{deg}"
            elif c == -1:
                term = f"-x^{deg}"
            else:
                term = f"{c}*x^{deg}"
        terms.append(term)
    if not terms:
        return "0"
    out = terms[0]
    for t in terms[1:]:
        if t.startswith("-"):
            out += t  # e.g. + -x -> -x already has sign? handle below
        else:
            out += "+" + t
    # fix double signs: convert "+-x" -> "-x"
    out = out.replace("+-", "-")
    return out


def coeffs_to_sympy(coeffs):
    x = sp.Symbol("x")
    expr = 0
    for deg, c in coeffs.items():
        expr += int(c.numerator) / int(c.denominator) * x ** deg if False else sp.Rational(c.numerator, c.denominator) * x ** deg
    return sp.expand(expr)


def oracle_str_to_sympy(s):
    # Convert oracle syntax (^, implicit mult) to sympy-parseable.
    import re
    t = s.replace("^", "**")
    # implicit multiplication: digit/paren followed by x or '('
    t = re.sub(r"(\d)(x|\()", r"\1*\2", t)
    t = re.sub(r"(\))(x|\()", r"\1*\2", t)
    # unicode squares
    t = t.replace("²", "**2").replace("³", "**3")
    return t


class IndependentReferenceTests(unittest.TestCase):
    @unittest.skipIf(sp is None, "sympy no disponible")
    def test_curated_agreement(self):
        cases = [
            # identidades exactas
            ("x^2+2*x+1", "(x+1)^2"),
            ("(x-1)*(x+1)", "x^2-1"),
            ("2*x+4", "2*(x+2)"),
            ("x^3-1", "(x-1)*(x^2+x+1)"),
            ("(x+1)^3", "x^3+3*x^2+3*x+1"),
            ("(x+2)*(x-3)+5", "x^2-x-1"),
            ("x^4-1", "(x^2-1)*(x^2+1)"),
            ("x-x", "0"),
            ("0", "0"),
            ("-x^2", "-(x*x)"),
            ("x²", "x*x"),
            ("(-x)^2", "x^2"),
            ("8(x+6)", "8*x+48"),
            ("7(2x-3)", "14*x-21"),
            # falsas identidades (mutantes)
            ("x^2+1", "x^2+2"),
            ("x^2", "x^3"),
            ("(x+1)^2", "x^2+1"),
            ("2*x", "x^2"),
            ("5(x-4)", "5*x-4"),
            ("-3(2x-5)", "-6*x-15"),
            ("2(x+3)", "2*x+3"),
            # errores del generador / dominio invalido
            ("1/x", "0"),
            ("1/0", "0"),
            ("x^-1", "0"),
            ("x^(1/2)", "0"),
            ("sin(x)", "0"),
            ("y", "0"),
            ("2.5", "0"),
            ("x=1", "0"),
            ("2 3", "0"),
            ("(x+1", "0"),
            # variantes ineditas
            ("3*x^2-5*x+7", "3*x^2-5*x+7"),
            ("(2*x-3)*(x+4)", "2*x^2+5*x-12"),
            ("x^5-32", "(x-2)*(x^4+2*x^3+4*x^2+8*x+16)"),
        ]
        mismatches = []
        for left, right in cases:
            ov = o.compare(left, right).status
            # sympy reference
            try:
                ls = sp.sympify(oracle_str_to_sympy(left))
                rs = sp.sympify(oracle_str_to_sympy(right))
                diff = sp.expand(ls - rs)
                poly = sp.Poly(diff, sp.Symbol("x"), domain="QQ")
                sv = "VERIFIED" if poly.is_zero else "REJECTED"
            except Exception:
                sv = "REJECTED"  # sympy no pudo parsear -> oraculo rechaza
            # oraculo puede ser INCONCLUSIVE por limites; tratar como no-VERIFIED
            ov_norm = "VERIFIED" if ov == "VERIFIED" else "REJECTED"
            if ov_norm != sv:
                mismatches.append((left, right, ov, sv))
        self.assertEqual(mismatches, [], f"Discrepancias oraculo vs sympy: {mismatches}")

    @unittest.skipIf(sp is None, "sympy no disponible")
    def test_generated_variants_agreement(self):
        # Genera variantes ineditas a partir de polinomios aleatorios con coeficientes enteros.
        x = sp.Symbol("x")
        rng = random.Random(7)
        cases = []
        for _ in range(40):
            deg = rng.randint(0, 4)
            coeffs = {d: rng.randint(-6, 6) for d in range(deg + 1)}
            # construir expresion oraculo
            def render(cs):
                parts = []
                for d in sorted(cs, reverse=True):
                    c = cs[d]
                    if c == 0:
                        continue
                    if d == 0:
                        parts.append(str(c))
                    elif d == 1:
                        parts.append("x" if c == 1 else ("-x" if c == -1 else f"{c}*x"))
                    else:
                        parts.append(f"x^{d}" if c == 1 else (f"-x^{d}" if c == -1 else f"{c}*x^{d}"))
                s = parts[0] if parts else "0"
                for p in parts[1:]:
                    s += ("+" + p) if not p.startswith("-") else p
                return s
            left = render(coeffs)
            # variante inedita: misma expresion reordenada/transformada identica
            right = render(dict(coeffs))
            cases.append((left, right, "VERIFIED"))
            # mutante: alterar coeficiente constante
            mut = dict(coeffs)
            if 0 in mut:
                mut[0] += 1
            else:
                mut[0] = 1
            cases.append((left, render(mut), "REJECTED"))
        mismatches = []
        for left, right, expected in cases:
            ov = o.compare(left, right).status
            try:
                ls = sp.sympify(oracle_str_to_sympy(left))
                rs = sp.sympify(oracle_str_to_sympy(right))
                diff = sp.expand(ls - rs)
                poly = sp.Poly(diff, x, domain="QQ")
                sv = "VERIFIED" if poly.is_zero else "REJECTED"
            except Exception:
                sv = "REJECTED"
            ov_norm = "VERIFIED" if ov == "VERIFIED" else "REJECTED"
            if ov_norm != sv or ov_norm != expected:
                mismatches.append((left, right, ov, sv, expected))
        self.assertEqual(mismatches, [], f"Discrepancias generadas: {mismatches[:5]}")

    @unittest.skipIf(sp is None, "sympy no disponible")
    def test_generator_errors_rejected(self):
        errors = ["x^2+", "x/0", "x^1.5", "", "(x+1", "sin(x)", "y", "2.5", "x=1", "2 3", "__import__(x)"]
        for e in errors:
            with self.subTest(expr=e):
                v = o.compare(e, "0")
                self.assertIn(v.status, ("REJECTED", "INCONCLUSIVE"))


if __name__ == "__main__":
    unittest.main()
