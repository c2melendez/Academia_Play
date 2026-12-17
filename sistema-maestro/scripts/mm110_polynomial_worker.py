"""Resource-bounded adapter for generic exact polynomial checks.

Internal component; does not publish activities or change approved F01.
"""
import json
import subprocess
import sys
from pathlib import Path

WORKER = Path(__file__).resolve()
if __name__ == "__main__":
    sys.path.insert(0, str(WORKER.parent))

from mm110_f01_oracle import Verdict, MAX_LENGTH, MAX_DEGREE
from mm110_f01_oracle_worker import TIMEOUT_SECONDS, MEMORY_BYTES, CPU_SECONDS

OPERATIONS = {"exp_log":4,"composition":4,"polygraph":4,"function":4,"cartesian":4,"context_inequality":3,"absolute_inequality":3,"polynomial_sign":3,"rational_sign":3,"compound_branches":5,"affine_inequality_reason":4,"affine_inequality":3,"compound_inequality":4,"interval_set":4,"degree":2, "coefficient":3, "division":4, "factor_product":2, "classification":2, "constant_factor":3,"domain":2,"rational_equivalence":3,"reduced_rational":4,"lcd":3,"radical_value":2,"radical_abs":2,"radical_domain":2,"rationalized":4,"linear_step":4,"quadratic":4,"rational_equation":3,"higher_equation":4,"radical_equation":3,"absolute_equation":3,"context_model":3}
VALID = {
    "exp_log": {("VERIFIED","EXACT_EXP_LOG"),("REJECTED","EXP_LOG_MISMATCH")},
    "composition": {("VERIFIED","EXACT_COMPOSITION"),("REJECTED","COMPOSITION_MISMATCH")},
    "polygraph": {("VERIFIED","EXACT_POLY_GRAPH"),("REJECTED","POLY_GRAPH_MISMATCH")},
    "function": {("VERIFIED","EXACT_FUNCTION"),("REJECTED","FUNCTION_MISMATCH")},
    "cartesian": {("VERIFIED","EXACT_CARTESIAN"),("REJECTED","CARTESIAN_MISMATCH")},
    "context_inequality": {("VERIFIED","EXACT_CONTEXT_INEQUALITY"),("REJECTED","CONTEXT_UNIT_MISMATCH"),("REJECTED","CONTEXT_DOMAIN_MISMATCH"),("REJECTED","CONTEXT_MODEL_MISMATCH"),("REJECTED","CONTEXT_SOLUTION_MISMATCH")},
    "absolute_inequality": {("VERIFIED","EXACT_ABSOLUTE_INEQUALITY"),("REJECTED","ABS_THRESHOLD_MISMATCH"),("REJECTED","ABS_BRANCH_SET_MISMATCH"),("REJECTED","INEQUALITY_SET_MISMATCH")},
    "polynomial_sign": {("VERIFIED","EXACT_POLYNOMIAL_SIGN_SET"),("REJECTED","SIGN_FACTOR_MISMATCH"),("REJECTED","INEQUALITY_SET_MISMATCH")},
    "rational_sign": {("VERIFIED","EXACT_RATIONAL_SIGN_SET"),("REJECTED","SIGN_FACTOR_MISMATCH"),("REJECTED","SIGN_DOMAIN_MISMATCH"),("REJECTED","INEQUALITY_SET_MISMATCH")},
    "compound_branches": {("VERIFIED","EXACT_COMPOUND_BRANCHES"),("REJECTED","COMPOUND_LEFT_MISMATCH"),("REJECTED","COMPOUND_RIGHT_MISMATCH"),("REJECTED","INEQUALITY_SET_MISMATCH")},
    "affine_inequality_reason": {("VERIFIED","EXACT_AFFINE_INEQUALITY"),("REJECTED","INEQUALITY_SET_MISMATCH"),("REJECTED","INEQUALITY_STEP_INVALID"),("REJECTED","INEQUALITY_STEP_UNCHANGED"),("REJECTED","INEQUALITY_REASON_STEP_MISMATCH")},
    "affine_inequality": {("VERIFIED","EXACT_AFFINE_INEQUALITY"),("REJECTED","INEQUALITY_SET_MISMATCH"),("REJECTED","INEQUALITY_STEP_INVALID"),("REJECTED","INEQUALITY_STEP_UNCHANGED")},
    "compound_inequality": {("VERIFIED","EXACT_COMPOUND_INEQUALITY"),("REJECTED","INEQUALITY_SET_MISMATCH")},
    "interval_set": {("VERIFIED","EXACT_INTERVAL_SET"),("REJECTED","INTERVAL_SET_MISMATCH")},
    "context_model": {("VERIFIED","EXACT_CONTEXT_MODEL"),("REJECTED","MODEL_EQUATION_MISMATCH"),("REJECTED","MODEL_UNIT_MISMATCH"),("REJECTED","MODEL_DOMAIN_MISMATCH"),("REJECTED","MODEL_SOLUTION_MISMATCH")},
    "radical_equation": {("VERIFIED","EXACT_RADICAL_EQUATION"),("REJECTED","RADICAL_SQUARED_MISMATCH"),("REJECTED","RADICAL_CANDIDATE_MISMATCH"),("REJECTED","RADICAL_SOLUTION_MISMATCH")},
    "absolute_equation": {("VERIFIED","EXACT_ABSOLUTE_EQUATION"),("REJECTED","ABSOLUTE_BRANCH_MISMATCH"),("REJECTED","ABSOLUTE_SOLUTION_MISMATCH")},
    "rational_equation": {("VERIFIED","EXACT_RATIONAL_EQUATION"),("REJECTED","EQUATION_DOMAIN_MISMATCH"),("REJECTED","EQUATION_LCD_MISMATCH"),("REJECTED","EQUATION_CLEARED_MISMATCH"),("REJECTED","EQUATION_ROOT_SET_MISMATCH")},
    "higher_equation": {("VERIFIED","EXACT_HIGHER_EQUATION"),("REJECTED","HIGHER_FACTOR_MISMATCH"),("REJECTED","HIGHER_SUBSTITUTION_MISMATCH"),("REJECTED","HIGHER_ROOT_SET_MISMATCH")},
    "quadratic": {("VERIFIED","EXACT_QUADRATIC_METHOD_AND_SET"),("REJECTED","QUADRATIC_ROOT_SET_MISMATCH"),("REJECTED","QUADRATIC_FACTOR_MISMATCH"),("REJECTED","QUADRATIC_SQUARE_MISMATCH"),("REJECTED","QUADRATIC_DISCRIMINANT_MISMATCH")},
    "linear_step": {("VERIFIED","EXACT_LINEAR_STEP_AND_SET"),("REJECTED","SOLUTION_SET_MISMATCH"),("REJECTED","STEP_NOT_EQUIVALENT"),("REJECTED","STEP_NOT_CHANGED"),("REJECTED","STEP_NOT_REVERSIBLE_OPERATION"),("REJECTED","STEP_REASON_MISMATCH")},
    "radical_value": {("VERIFIED","EXACT_RADICAL"),("VERIFIED","EXACT_NONREAL"),("REJECTED","RADICAL_MISMATCH")},
    "radical_abs": {("VERIFIED","EXACT_ABSOLUTE"),("REJECTED","RADICAL_MISMATCH")},
    "radical_domain": {("VERIFIED","EXACT_ROOT_DOMAIN"),("REJECTED","RADICAL_MISMATCH")},
    "rationalized": {("VERIFIED","EXACT_RATIONALIZED"),("REJECTED","RADICAL_MISMATCH"),("REJECTED","IRRATIONAL_DENOMINATOR")},
    "lcd": {("VERIFIED","EXACT_LCD"),("REJECTED","NOT_MONIC_COMMON_DENOMINATOR"),("REJECTED","NONMINIMAL_DENOMINATOR")},
    "reduced_rational": {("VERIFIED","EXACT_REDUCED_RATIONAL"),("REJECTED","DOMAIN_MISMATCH"),("REJECTED","RATIONAL_IDENTITY"),("REJECTED","COMMON_FACTOR")},
    "domain": {("VERIFIED","EXACT_DOMAIN"),("REJECTED","DOMAIN_MISMATCH")},
    "rational_equivalence": {("VERIFIED","EXACT_RATIONAL_EQUIVALENCE"),("REJECTED","DOMAIN_MISMATCH"),("REJECTED","RATIONAL_IDENTITY")},
    "constant_factor": {("VERIFIED","EXACT_NUMERIC_CONTENT"),("REJECTED","INCORRECT_NUMERIC_CONTENT"),("REJECTED","FACTOR_IDENTITY")},
    "classification": {("VERIFIED","EXACT_CLASSIFICATION"),("REJECTED","INCORRECT_CLASSIFICATION"),("INCONCLUSIVE","UNSUPPORTED_CLASSIFICATION")},
    "degree": {("VERIFIED","EXACT_DEGREE"),("REJECTED","INCORRECT_DEGREE")},
    "coefficient": {("VERIFIED","EXACT_COEFFICIENT"),("REJECTED","INCORRECT_COEFFICIENT")},
    "division": {("VERIFIED","EXACT_DIVISION"),("REJECTED","REMAINDER_DEGREE"),("REJECTED","DIVISION_IDENTITY")},
    "factor_product": {("VERIFIED","EXACT_FACTOR_PRODUCT"),("REJECTED","TRIVIAL_FACTORIZATION"),("REJECTED","FACTOR_IDENTITY")},
}
COMMON = {("REJECTED","INVALID_FORMAT_OR_DOMAIN"),("INCONCLUSIVE","COMPUTATION_LIMIT"),
          ("INCONCLUSIVE","INTERNAL_FAILURE")}
MAX_PAYLOAD = 65536

def _invalid():
    return Verdict("REJECTED","INVALID_FORMAT_OR_DOMAIN")

def _budget():
    return Verdict("INCONCLUSIVE","COMPUTATION_LIMIT")

def _failure():
    return Verdict("INCONCLUSIVE","WORKER_FAILURE")

def _validate(operation,args):
    if not isinstance(operation,str) or operation not in OPERATIONS or len(args)!=OPERATIONS[operation]:
        return _invalid()
    if operation in ("domain","rational_equivalence","reduced_rational"):
        exclusions=args[-1]
        if not isinstance(exclusions,(list,tuple)) or len(exclusions)>MAX_DEGREE:
            return _invalid()
        expressions=[*args[:-1],*exclusions]
    elif operation=="degree":
        expression, claimed = args
        if claimed is not None and (type(claimed) is not int or claimed<0):
            return _invalid()
        if claimed is not None and claimed>MAX_DEGREE:
            return _budget()
        expressions = [expression]
    elif operation=="coefficient":
        expression, exponent, claimed = args
        if type(exponent) is not int or exponent<0:
            return _invalid()
        if exponent>MAX_DEGREE:
            return _budget()
        expressions = [expression,claimed]
    elif operation in ("exp_log","composition","polygraph","function","cartesian","context_inequality","absolute_inequality","polynomial_sign","rational_sign","compound_branches","affine_inequality_reason","affine_inequality","compound_inequality","interval_set","division","classification","constant_factor","lcd","radical_value","radical_abs","radical_domain","rationalized","linear_step","quadratic","rational_equation","higher_equation","radical_equation","absolute_equation","context_model"):
        expressions = args
    else:
        expression,factors = args
        if not isinstance(factors,(list,tuple)) or not 2<=len(factors)<=MAX_DEGREE:
            return _invalid()
        expressions = [expression,*factors]
    if not all(isinstance(x,str) for x in expressions):
        return _invalid()
    if any(len(x)>MAX_LENGTH for x in expressions):
        return _budget()
    return None

def verify_isolated(operation,*args):
    rejected = _validate(operation,args)
    if rejected is not None:
        return rejected
    try:
        request = json.dumps([operation,*args],ensure_ascii=True)
        if len(request)>MAX_PAYLOAD:
            return _budget()
        result = subprocess.run(
            [sys.executable,"-I",str(WORKER)],
            input=request,text=True,capture_output=True,
            timeout=TIMEOUT_SECONDS,check=False,
        )
        if result.returncode!=0 or len(result.stdout)>256:
            return _failure()
        payload = json.loads(result.stdout)
        if (not isinstance(payload,list) or len(payload)!=2 or
                not all(isinstance(v,str) for v in payload) or
                tuple(payload) not in VALID[operation]|COMMON):
            return _failure()
        return Verdict(*payload)
    except subprocess.TimeoutExpired:
        return _budget()
    except Exception:
        return _failure()

def main():
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(CPU_SECONDS,CPU_SECONDS))
        resource.setrlimit(resource.RLIMIT_AS,(MEMORY_BYTES,MEMORY_BYTES))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    except (ImportError, ValueError, OSError):
        pass
    from mm110_polynomial_checks import verify_degree,verify_coefficient,verify_division,verify_factor_product,verify_classification,verify_constant_factor
    from mm110_rational_checks import verify_domain,verify_rational_equivalence,verify_reduced_rational,verify_lcd
    from mm110_radical_checks import verify_radical_value,verify_radical_abs,verify_radical_domain,verify_rationalized
    from mm110_equation_checks import verify_linear_step,verify_quadratic,verify_rational_equation,verify_higher_equation,verify_radical_equation,verify_absolute_equation,verify_model
    from mm110_interval_checks import verify as verify_interval
    def interval_set(*args):
        return Verdict("VERIFIED","EXACT_INTERVAL_SET") if verify_interval(*args) else Verdict("REJECTED","INTERVAL_SET_MISMATCH")
    from mm110_inequality_checks import verify_affine, verify_compound, verify_compound_branches, verify_absolute_inequality
    from mm110_sign_checks import verify_polynomial, verify_rational
    from mm110_context_inequality import verify_context_inequality
    from mm110_cartesian_checks import verify as verify_cartesian
    from mm110_function_checks import verify as verify_function
    from mm110_polygraph_checks import verify as verify_polygraph
    from mm110_composition_checks import verify as verify_composition
    from mm110_exp_log_checks import verify as verify_exp_log
    dispatch = {"exp_log":verify_exp_log,"composition":verify_composition,"polygraph":verify_polygraph,"function":verify_function,"cartesian":verify_cartesian,"context_inequality":verify_context_inequality,"absolute_inequality":verify_absolute_inequality,"polynomial_sign":verify_polynomial,"rational_sign":verify_rational,"compound_branches":verify_compound_branches,"affine_inequality_reason":verify_affine,"affine_inequality":verify_affine,"compound_inequality":verify_compound,"interval_set":interval_set,"context_model":verify_model,"radical_equation":verify_radical_equation,"absolute_equation":verify_absolute_equation,"rational_equation":verify_rational_equation,"higher_equation":verify_higher_equation,"quadratic":verify_quadratic,"linear_step":verify_linear_step,"radical_value":verify_radical_value,"radical_abs":verify_radical_abs,"radical_domain":verify_radical_domain,"rationalized":verify_rationalized,"lcd":verify_lcd,"reduced_rational":verify_reduced_rational,"domain":verify_domain,"rational_equivalence":verify_rational_equivalence,"degree":verify_degree,"coefficient":verify_coefficient,
                "division":verify_division,"factor_product":verify_factor_product,"classification":verify_classification,"constant_factor":verify_constant_factor}
    raw = sys.stdin.read(MAX_PAYLOAD+1)
    if len(raw)>MAX_PAYLOAD:
        verdict = _budget()
    else:
        data = json.loads(raw)
        if not isinstance(data,list) or not data:
            verdict = _invalid()
        else:
            operation,*args = data
            rejected = _validate(operation,args)
            verdict = rejected if rejected is not None else dispatch[operation](*args)
    print(json.dumps([verdict.status,verdict.reason]))

if __name__=="__main__":
    main()
