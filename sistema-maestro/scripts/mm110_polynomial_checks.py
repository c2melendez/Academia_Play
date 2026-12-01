"""Generic exact polynomial checks. Internal only; no curricular approval implied.

Reuse the bounded F01 grammar. Do not expose these functions to untrusted
student traffic before adding a resource-limited worker protocol.
"""
from fractions import Fraction
import re
from math import gcd
from mm110_f01_oracle import (
    normalize, add, mul, Verdict, Invalid, Budget, MAX_DEGREE, MAX_BITS,
)

def _guard(operation):
    try:
        return operation()
    except Invalid:
        return Verdict("REJECTED", "INVALID_FORMAT_OR_DOMAIN")
    except Budget:
        return Verdict("INCONCLUSIVE", "COMPUTATION_LIMIT")
    except Exception:
        return Verdict("INCONCLUSIVE", "INTERNAL_FAILURE")

def verify_degree(expression, claimed):
    """None represents the undefined degree of the zero polynomial."""
    def run():
        if claimed is not None and (type(claimed) is not int or claimed < 0):
            raise Invalid("degree must be a nonnegative integer or None")
        p = normalize(expression)
        actual = max(p) if p else None
        return (Verdict("VERIFIED", "EXACT_DEGREE") if claimed == actual
                else Verdict("REJECTED", "INCORRECT_DEGREE"))
    return _guard(run)

def verify_coefficient(expression, exponent, claimed):
    """Accept an exact constant expression, never a float or variable."""
    def run():
        if type(exponent) is not int or exponent < 0:
            raise Invalid("invalid exponent")
        if exponent > MAX_DEGREE:
            raise Budget("degree limit")
        p = normalize(expression)
        q = normalize(claimed)
        if any(k != 0 for k in q):
            raise Invalid("coefficient must be constant")
        return (Verdict("VERIFIED", "EXACT_COEFFICIENT")
                if p.get(exponent, Fraction(0)) == q.get(0, Fraction(0))
                else Verdict("REJECTED", "INCORRECT_COEFFICIENT"))
    return _guard(run)

def verify_division(dividend, divisor, quotient, remainder):
    """Check Euclidean division in Q[x], not equality of rational functions."""
    def run():
        d, v, q, r = map(normalize, (dividend, divisor, quotient, remainder))
        if not v:
            raise Invalid("zero divisor")
        if r and max(r) >= max(v):
            return Verdict("REJECTED", "REMAINDER_DEGREE")
        if add(mul(v, q), r) != d:
            return Verdict("REJECTED", "DIVISION_IDENTITY")
        return Verdict("VERIFIED", "EXACT_DIVISION")
    return _guard(run)

def verify_factor_product(expression, factors):
    """Verify a nontrivial product supplied as separate factor expressions.

    This checks equivalence and at least two nonconstant factors, NOT
    irreducibility, completeness, or the syntactic form of a single answer.
    """
    def run():
        if not isinstance(factors, (tuple, list)) or not 2 <= len(factors) <= MAX_DEGREE:
            raise Invalid("bounded factor sequence required")
        target = normalize(expression)
        if not target:
            raise Invalid("zero polynomial")
        polys = [normalize(f) for f in factors]
        if any(not p for p in polys):
            raise Invalid("zero factor")
        if sum(max(p) > 0 for p in polys) < 2:
            return Verdict("REJECTED", "TRIVIAL_FACTORIZATION")
        product = {0: Fraction(1)}
        for p in polys:
            product = mul(product, p)
        return (Verdict("VERIFIED", "EXACT_FACTOR_PRODUCT") if product == target
                else Verdict("REJECTED", "FACTOR_IDENTITY"))
    return _guard(run)

def verify_classification(expression, claimed):
    """Limited classification of displayed expressions on all R.
    A successful exact polynomial parse is positive evidence. A small, explicit
    set of valid rational/negative-power forms has a real excluded point.
    Unsupported syntax or resource exhaustion is not evidence of nonpolynomiality.
    """
    def run():
        if not isinstance(claimed,str):
            raise Invalid("classification required")
        claim=claimed.strip().casefold()
        if claim in ("sí","si","polinomio"):
            positive=True
        elif claim in ("no","no polinomio"):
            positive=False
        else:
            raise Invalid("classification required")
        if not isinstance(expression,str):
            raise Invalid("expression required")
        try:
            normalize(expression)
            actual=True
        except Invalid:
            compact=re.sub(r"\s+","",expression)
            # These are deliberately narrow, mathematically justified negative
            # fixtures, not a general rational-function or radical parser.
            if (re.fullmatch(r"x\^-[1-9][0-9]*",compact)
                    or re.fullmatch(r"1/\(x[+-][0-9]+\)",compact)
                    or compact=="x/x"):
                actual=False
            else:
                # Prove exclusion from the ORIGINAL expression, not failure of
                # the polynomial parser or the reduced expression's appearance.
                from mm110_rational_checks import rational_normalize
                try:
                    rational=rational_normalize(expression)
                except Invalid:
                    return Verdict("INCONCLUSIVE","UNSUPPORTED_CLASSIFICATION")
                if not rational.excluded:
                    return Verdict("INCONCLUSIVE","UNSUPPORTED_CLASSIFICATION")
                actual=False
        return Verdict("VERIFIED","EXACT_CLASSIFICATION") if actual==positive else Verdict("REJECTED","INCORRECT_CLASSIFICATION")
    return _guard(run)

def verify_constant_factor(expression, factor, quotient):
    """Greatest positive integer content of a nonzero integer polynomial.
    This is a specified numeric common factor, not irreducibility over Q.
    """
    def run():
        p=normalize(expression)
        if not p or any(c.denominator!=1 for c in p.values()):
            raise Invalid("nonzero integer polynomial required")
        f=normalize(factor)
        q=normalize(quotient)
        if any(k!=0 for k in f):
            raise Invalid("constant factor required")
        content=0
        for coefficient in p.values():
            content=gcd(content,abs(coefficient.numerator))
        if f.get(0,Fraction(0))!=content:
            return Verdict("REJECTED","INCORRECT_NUMERIC_CONTENT")
        if mul(f,q)!=p:
            return Verdict("REJECTED","FACTOR_IDENTITY")
        return Verdict("VERIFIED","EXACT_NUMERIC_CONTENT")
    return _guard(run)
