"""Independent exact M9 fixtures, bank keys, worker fault paths."""
import sys,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m9_assess import POOLS,ALL_INDEX,assess
from mm110_exp_log_checks import verify
from mm110_polynomial_worker import verify_isolated
CASES=[
("power","1/4,-3/2","64","8","VERIFIED"),
("power","2,-1/2","1/2","-sqrt(2)/2","REJECTED"),
("power","3,1/5","3","3","INCONCLUSIVE"),
("base_valid","0","0","no","VERIFIED"),
("sequence","20,30,45,135/2","3/2|10","geometrica|405/4","VERIFIED"),
("exp_graph","1/2|-3,1,4","R|(-inf,4)","crece|4|1","VERIFIED"),
("exp_graph","1/2|-3,1,4","R|(-inf,4]","crece|4|1","REJECTED"),
("exp_cut","3|2,1,-18","9","3","VERIFIED"),
("exp_cut","3|2,1,0","0","vacio","VERIFIED"),
("log_value","1/3|27","-3","-3","VERIFIED"),
("log_value","1|5","0","0","REJECTED"),
("log_value","2|-5","0","0","REJECTED"),
("log_value","2|7","49|4","7|2","VERIFIED"),
("log_identity","exp_ln|R","(0,inf)","no","VERIFIED"),
("log_graph","1/2|1,-1,3,0","(-inf,3)|R","crece|3|2","VERIFIED"),
("log_domain","e|x^2+9","x^2+9","R","VERIFIED"),
("log_domain","2|x^2-2","x^2-2","R","INCONCLUSIVE"),
("log_laws","2|1:x-1;1:x+1","x^2-1|1","(1,inf)","VERIFIED"),
("log_laws","2|1:x-1;1:x+1","x^2-1|1","(-inf,-1) union (1,inf)","REJECTED"),
("log_expand","2|x^2|1|(0,inf)","2:x","(0,inf)","VERIFIED"),
("log_expand","2|x^2|1|(-inf,0) union (0,inf)","2:x","(-inf,0) union (0,inf)","REJECTED"),
("change_base","3|8|2","8|3|2","8|3","VERIFIED"),
("exp_eq","9|27|1,-1,2,1","1,-1,2,1","-5/4","VERIFIED"),
("exp_eq","4|2|1,0,2,0","1,0,2,0","R","VERIFIED"),
("exp_eq","4|2|1,1,2,0","1,1,2,0","vacio","VERIFIED"),
("exp_eq","2|3|1,0,1,1","1,0,1,1","3|2/3","VERIFIED"),
("exp_level","3|1,2,0,7","7","7|9","VERIFIED"),
("exp_level","2|1,0,2,4","4","R","VERIFIED"),
("exp_level","2|-1,1,0,0","0","vacio","VERIFIED"),
("log_eq","2|2|1:x-2;1:x+1","(2,inf)|x^2-x-6|-2,3","3","VERIFIED"),
("log_eq","2|2|1:x-2;1:x+1","(2,inf)|x^2-x-6|-2,3","-2,3","REJECTED"),
("log_eq","2|4|1:x;1:4-x","(0,4)|-x^2+4*x-16|vacio","vacio","VERIFIED"),
("model","120,1/2,4|[0,20]|12|h,g","120,1/2,4|[0,20]|h|g","15","VERIFIED"),
("recover","120,1/2,4|[0,20]|30|h,g","120,1/2,4|[0,20]|h|g","8","VERIFIED"),
("recover","120,1/2,4|[0,8)|30|h,g","120,1/2,4|[0,8)|h|g","fuera","VERIFIED"),
("discrete_model","8,2,2|0,2,4|1|h,g","8,2,2|0,2,4|h|g","fuera","VERIFIED"),
("discrete_recover","8,1,2|0,2,4|8|h,g","8,1,2|0,2,4|h|g","0,2,4","VERIFIED"),
("compound","100,1/5,2,1","11/10,2","121","VERIFIED"),
("continuous","50,1/10,2","1/5","50*e^(1/5)","VERIFIED"),
("effective","1/5,2","11/10","21/100","VERIFIED"),
]
class ExpLogOracle(unittest.TestCase):
    def test_p1412_contextual_transfer_independent_fixtures(self):
        cases=[
            ("m9-f60-t-3","sequence","20,30,45,68","3/2|10","ninguna|fuera","3/2|15","geometrica|102"),
            ("m9-f61-t-5","construct_exp","-9,3,-5","R|(-9,inf)","1/3,12,-9","R|[-9,inf)","3,12,-9"),
            ("m9-f62-t-3","log_value","1/5|125","-3","-3","3","3"),
            ("m9-f63-t-5","construct_log","4|6,-1,7,-2","(-inf,6)|R","4,-9,-1,6,7","(-inf,6]|R","4,9,-1,6,7"),
            ("m9-f64-t-3","log_laws","3|1:30-x;-1:26-x","30-x|26-x","(-inf,26)","26-x|30-x","(-inf,26) union (30,inf)"),
            ("m9-f65-t-3","exp_level","3|-7,-2,1,-189","27","-1","-27","1"),
            ("m9-f66-t-5","log_eq","6|1|1:x-8;1:x-13","(13,inf)|x^2-21*x+98|7,14","14","R|x^2-21*x+98|7,14","7,14"),
            ("m9-f67-t-3","compound","2400,3/50,4,1/2","203/200,2","123627/50","53/50,2","2544"),
        ]
        for ident,op,stim,p,z,wrong_p,wrong_z in cases:
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual((op,stim,[p,z]),(item["operation"],item["stimulus"],item["expected"]))
                for step,solution,status in ((p,z,"VERIFIED"),(wrong_p,z,"REJECTED"),(p,wrong_z,"REJECTED")):
                    self.assertEqual(status,verify(op,stim,step,solution).status)
                    self.assertEqual(status,verify_isolated("exp_log",op,stim,step,solution).status)
    def test_p152_diversity_independent_fixtures(self):
        cases=[
            ("m9-f65-t-4","exp_eq","27|9|2,-1,1,2","2,-1,1,2","7/4","2,1,1,2","3"),
            ("m9-f66-t-6","log_eq","5|1|1:x-20;1:26-x","(20,26)|-x^2+46*x-525|21,25","21,25","(20,26)|-x^2+46*x-525|25","25"),
        ]
        for ident,op,stim,p,z,wrong_p,wrong_z in cases:
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                self.assertEqual((op,stim,[p,z]),(item["operation"],item["stimulus"],item["expected"]))
                for step,solution,status in ((p,z,"VERIFIED"),(wrong_p,z,"REJECTED"),(p,wrong_z,"REJECTED")):
                    self.assertEqual(status,verify(op,stim,step,solution).status)
                    self.assertEqual(status,verify_isolated("exp_log",op,stim,step,solution).status)
    def test_independent_boundaries(self):
        for op,stim,p,z,wanted in CASES:
            with self.subTest(op=op,stim=stim,p=p,z=z):
                self.assertEqual(wanted,verify(op,stim,p,z).status)
                self.assertEqual(wanted,verify_isolated("exp_log",op,stim,p,z).status)
    def test_construct_curves_exact_and_landmarks(self):
        cases=[
            ("construct_exp","4,1,-5","R|(-inf,4)","3,-3,4","VERIFIED"),
            ("construct_exp","4,1,-5","R|(-inf,4)","2,-3,4","REJECTED"),
            ("construct_exp","4,1,-5","R|(-inf,4]","3,-3,4","REJECTED"),
            ("construct_exp","-2,6,2","R|(-2,inf)","1/2,8,-2","VERIFIED"),
            ("construct_log","2|3,-1,5,2","(-inf,3)|R","2,-3,-1,3,5","VERIFIED"),
            ("construct_log","2|3,-1,5,2","(3,inf)|R","2,-3,1,3,5","REJECTED"),
            ("construct_log","2|3,-1,5,2","(-inf,3)|R","2,3,-1,3,5","REJECTED"),
            ("construct_log","1/3|-2,1,-4,-1","(-2,inf)|R","1/3,3,1,-2,-4","VERIFIED")]
        for op,stim,p,z,want in cases:
            self.assertEqual(want,verify(op,stim,p,z).status)
            self.assertEqual(want,verify_isolated("exp_log",op,stim,p,z).status)
    def test_bank_and_negative_submissions(self):
        self.assertEqual(172,len(ALL_INDEX));self.assertEqual(8,len(POOLS))
        for f,pool in POOLS.items():
            skills={}
            for i in pool:
                p,z=i["expected"]
                with self.subTest(id=i["id"]):
                    v=assess(i["id"],z,0,p)
                    self.assertTrue(v.get("accepted"),v)
                    if i.get("coverage_only"):self.assertFalse(v["eligible_evidence"])
                    self.assertFalse(assess(i["id"],z,1,p).get("accepted",False))
                    self.assertFalse(assess(i["id"],"invalid",0,p).get("accepted",False))
                if i["subskill"]:skills.setdefault(i["subskill"],set()).add((i["operation"],i["stimulus"]))
            self.assertTrue(all(len(x)>=2 for x in skills.values()))
            self.assertEqual(3,sum(i["stage"]=="E" and not i.get("retired_from_new_attempts") for i in pool))
            self.assertEqual(len(pool),len({(i["operation"],i["stimulus"]) for i in pool}))
        self.assertEqual(40,len({(f,i["subskill"]) for f,pool in POOLS.items() for i in pool if i["subskill"]}))
    def test_fault_injection(self):
        with patch("mm110_polynomial_worker.subprocess.run",side_effect=subprocess.TimeoutExpired("worker",1)):
            self.assertEqual("INCONCLUSIVE",verify_isolated("exp_log","power","4,3/2","64","8").status)
            self.assertEqual({"status":"RETRY"},assess("m9-f60-a-1","8",0,"64"))
        with patch("mm110_polynomial_worker.subprocess.run",return_value=subprocess.CompletedProcess([],0,'["VERIFIED","BOGUS"]','')):
            self.assertEqual("INCONCLUSIVE",verify_isolated("exp_log","power","4,3/2","64","8").status)

    def test_p07_residual_independent_transfer_fixtures(self):
        cases=[
            ["sequence","5,15,45,135","3|10","geometrica|405","VERIFIED"],
            ["sequence","5,15,45,135","3|10","aritmetica|145","REJECTED"],
            ["log_value","1/4|64","-3","-3","VERIFIED"],
            ["log_value","1/4|64","-3","3","REJECTED"],
            ["change_base","16|8|2","8|16|2","3/4","VERIFIED"],
            ["change_base","16|8|2","8|16|2","4/3","REJECTED"],
            ["log_eq","2|5|1:x+1;1:x-3","(3,inf)|x^2-2*x-35|-5,7","7","VERIFIED"],
            ["log_eq","2|5|1:x+1;1:x-3","(3,inf)|x^2-2*x-35|-5,7","-5,7","REJECTED"],
            ["recover","128,1/2,3|[0,10]|8|h,g","128,1/2,3|[0,10]|h|g","fuera","VERIFIED"],
            ["recover","128,1/2,3|[0,10]|8|h,g","128,1/2,3|[0,10]|h|g","12","REJECTED"],
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log",op,stim,p,z).status)

    def test_p08_full_curve_transfer_exact_fixtures(self):
        cases=[
            ["construct_exp","7,2,5","R|(-inf,7)","2/5,-5,7","VERIFIED"],
            ["construct_exp","7,2,5","R|(-inf,7)","2/5,5,7","REJECTED"],
            ["construct_exp","-6,-2,10","R|(-6,inf)","4,4,-6","VERIFIED"],
            ["construct_exp","-6,-2,10","R|(-6,inf)","1/4,4,-6","REJECTED"],
            ["construct_log","3|-4,1,2,-6","(-4,inf)|R","3,-8,1,-4,2","VERIFIED"],
            ["construct_log","3|-4,1,2,-6","(-4,inf)|R","3,8,1,-4,2","REJECTED"],
            ["construct_log","1/2|5,-1,-3,1","(-inf,5)|R","1/2,4,-1,5,-3","VERIFIED"],
            ["construct_log","1/2|5,-1,-3,1","(-inf,5)|R","1/2,4,1,5,-3","REJECTED"],
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log",op,stim,p,z).status)

    def test_p07_cross_family_input_replacement_fixtures(self):
        for op,stim,p,z,want in [
            ["log_domain","2|(x-5)*(x+4)","(x-5)*(x+4)","(-inf,-4) union (5,inf)","VERIFIED"],
            ["log_domain","2|(x-5)*(x+4)","(x-5)*(x+4)","(-inf,-4] union [5,inf)","REJECTED"],
            ["log_domain","2|(2*x-7)^2","(2*x-7)^2","(-inf,7/2) union (7/2,inf)","VERIFIED"],
            ["log_domain","2|(2*x-7)^2","(2*x-7)^2","(7/2,inf)","REJECTED"],
        ]:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log",op,stim,p,z).status)

    def test_p07_residual_model_candidates(self):
        for op,stim,p,z,want in [
            ["log_laws","2|2:x-11;-1:x+13","(x-11)^2|x+13","(11,inf)","VERIFIED"],
            ["log_laws","2|2:x-11;-1:x+13","(x-11)^2|x+13","(-13,inf)","REJECTED"],
            ["log_eq","2|1|1:x+15;-1:x-10","(10,inf)|35-x|35","35","VERIFIED"],
            ["log_eq","2|1|1:x+15;-1:x-10","(10,inf)|35-x|35","vacio","REJECTED"],
            ["log_eq","3|0|1:x+16;-1:x+18","(-16,inf)|-2|vacio","vacio","VERIFIED"],
            ["log_eq","3|0|1:x+16;-1:x+18","(-16,inf)|-2|vacio","0","REJECTED"],
            ["log_eq","2|3|1:17-x","(-inf,17)|9-x|9","9","VERIFIED"],
            ["log_eq","2|3|1:17-x","(-inf,17)|9-x|9","17","REJECTED"],
            ["log_eq","3|1|1:x+14;-1:x-9","(9,inf)|41-2*x|41/2","41/2","VERIFIED"],
            ["log_eq","3|1|1:x+14;-1:x-9","(9,inf)|41-2*x|41/2","9","REJECTED"],
            ["log_eq","2|0|1:x+12;-1:8-x","(-12,8)|2*x+4|-2","-2","VERIFIED"],
            ["log_eq","2|0|1:x+12;-1:8-x","(-12,8)|2*x+4|-2","2","REJECTED"],
        ]:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log",op,stim,p,z).status)

    def test_p07_last_logarithmic_and_rate_components(self):
        for op,stim,p,z,want in [
            ["log_expand","2|(x+19)^2|x-21|(21,inf)","2:x+19;-1:x-21","(21,inf)","VERIFIED"],
            ["log_expand","2|(x+19)^2|x-21|(21,inf)","2:x+19;-1:x-21","(-19,inf)","REJECTED"],
            ["effective","2/5,2","6/5","11/25","VERIFIED"],
            ["effective","2/5,2","6/5","2/5","REJECTED"],
            ["effective","3/8,1","11/8","3/8","VERIFIED"],
            ["effective","3/8,1","11/8","11/8","REJECTED"],
        ]:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log",op,stim,p,z).status)

    def test_rounded_log_interval_contract(self):
        cases=[
            ("2|7|2","7|2","2.81","VERIFIED"),
            ("2|7|2","7|2","2.80","REJECTED"),
            ("1/2|7|3","7|1/2","-2,807","VERIFIED"),
            ("e|2|4","ln(2)","0.6931","VERIFIED"),
            ("e|1/2|4","ln(1/2)","-0.6931","VERIFIED"),
            ("2|1|2","0","0.00","VERIFIED"),
            ("2|7|2","2.81","2.81","REJECTED"),
            ("2|7|2","7|2","2.807","REJECTED"),
            ("1|7|2","7|1","0.00","REJECTED"),
            ("2|0|2","0","0.00","REJECTED"),
            ("2|7|5","7|2","2.80735","REJECTED"),
            ("2|7|2","7|2","2.8","REJECTED"),
        ]
        for stim,p,z,want in cases:
            with self.subTest(stim=stim,p=p,z=z):
                self.assertEqual(want,verify("log_rounded",stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log","log_rounded",stim,p,z).status)
        # The legacy exact operation must still reject decimal approximations.
        self.assertEqual("REJECTED",verify("log_value","2|7","7|2","2.81").status)

    def test_rounded_exponential_and_recovery(self):
        cases=[
            ("exp_rounded","e|1,0,0,1|4","1","2.7183","VERIFIED"),
            ("exp_rounded","e|1,0,0,-1|4","-1","0.3679","VERIFIED"),
            ("exp_rounded","2|1,0,0,1/2|3","1/2","1.414","VERIFIED"),
            ("exp_rounded","2|-2,0,3,1/2|4","1/2","0.1716","VERIFIED"),
            ("exp_rounded","2|1,0,0,1/2|3","1/2","1.415","REJECTED"),
            ("exp_rounded","2|1,0,0,1/2|3","1","1.414","REJECTED"),
            ("exp_rounded","2|1,0,0,1|2","1","2.00","VERIFIED"),
            ("exp_rounded","2|1,0,0,0|2","0","1.00","VERIFIED"),
            ("exp_rounded","e|1,0,0,17|2","17","0.00","INCONCLUSIVE"),
            ("recover_rounded","100,2,3|[0,10]|300|h,g|3","100,2,3|[0,10]|h|g","4.755","VERIFIED"),
            ("recover_rounded","100,2,3|[0,4]|300|h,g|3","100,2,3|[0,4]|h|g","fuera","VERIFIED"),
            ("recover_rounded","100,2,3|[0,4]|300|h,g|3","100,2,3|[0,4]|h|g","4.755","REJECTED"),
            ("recover_rounded","100,1/2,3|[0,10]|30|h,g|3","100,1/2,3|[0,10]|h|g","5.211","VERIFIED"),
            ("recover_rounded","100,2,3|[0,3)|200|h,g|2","100,2,3|[0,3)|h|g","fuera","VERIFIED"),
            ("recover_rounded","100,2,3|[0,3]|200|h,g|2","100,2,3|[0,3]|h|g","3.00","VERIFIED"),
            ("recover_rounded","100,1,3|[0,3]|100|h,g|2","100,1,3|[0,3]|h|g","todo","VERIFIED"),
            ("recover_rounded","100,2,3|[0,10]|300|h,g|3","100,2,3|[0,10]|min|g","4.755","REJECTED"),
        ]
        for op,stim,p,z,want in cases:
            with self.subTest(op=op,stim=stim,z=z):
                self.assertEqual(want,verify(op,stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log",op,stim,p,z).status)

    def test_rounded_level_cases(self):
        cases=[("5|3,2,-1,33|3","11","1.245","VERIFIED"),("5|3,2,-1,33|3","11","1.244","REJECTED"),("e|-4,-3,2,-28|4","7","0.0180","VERIFIED"),("e|-4,-3,2,-28|4","7","-0.0180","REJECTED"),("2|3,1,0,-6|2","-2","vacio","VERIFIED"),("2|3,1,0,0|2","0","vacio","VERIFIED"),("2|3,0,0,6|2","2","1.00","INCONCLUSIVE"),("1|3,1,0,6|2","2","1.00","REJECTED"),("2|3,1,0,6|5","2","1.00000","REJECTED"),("2|3,1,0,6|2","3","1.00","REJECTED")]
        for stim,p,z,want in cases:
            with self.subTest(stim=stim,p=p,z=z):
                self.assertEqual(want,verify("exp_level_rounded",stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log","exp_level_rounded",stim,p,z).status)

    def test_f62_exact_nonrational_exponent(self):
        from fractions import Fraction as Q
        # Independent prime-factor obstruction: 7 divides the numerator of
        # the argument, but neither numerator nor denominator of the base.
        base,arg=Q(3,4),Q(7,2)
        self.assertTrue(0<base<1<arg)
        self.assertNotEqual(base.numerator%7,0)
        self.assertNotEqual(base.denominator%7,0)
        self.assertEqual(arg.numerator%7,0)
        self.assertEqual(arg**2,Q(49,4))
        self.assertEqual(base**2,Q(9,16))
        stim="3/4|7/2";p="7/2|3/4"
        for step,z,want in ((p,p,"VERIFIED"),("49/4|9/16",p,"VERIFIED"),
            (p,"49/4|9/16","VERIFIED"),(p,"2/7|4/3","VERIFIED"),
            (p,"3/4|7/2","REJECTED"),(p,"7/2|4/3","REJECTED"),
            (p,"14/3","REJECTED"),(p,"-4","REJECTED"),
            ("7/2|4/3",p,"REJECTED"),(p,"7/2|1","REJECTED")):
            with self.subTest(step=step,z=z):
                self.assertEqual(want,verify("log_value",stim,step,z).status)
                self.assertEqual(want,verify_isolated("exp_log","log_value",stim,step,z).status)

    def test_f62_log_value_validates_both_fields_before_math(self):
        cases = (
            ("2|8", "3", "@@@", "INVALID_FORMAT_OR_DOMAIN"),
            ("2|8", "2", "@@@", "INVALID_FORMAT_OR_DOMAIN"),
            ("2|8", "@@@", "3", "INVALID_FORMAT_OR_DOMAIN"),
            ("2|8", "3", "8|2|1", "INVALID_FORMAT_OR_DOMAIN"),
            ("2|8", "3", "1/0", "INVALID_FORMAT_OR_DOMAIN"),
            ("2|8", "3", "2", "EXP_LOG_MISMATCH"),
            ("2|8", "3", "8|2", "EXACT_EXP_LOG"),
            ("2|7", "7|2", "3", "EXP_LOG_MISMATCH"),
            ("e|2", "ln(2)", "ln()", "INVALID_FORMAT_OR_DOMAIN"),
            ("e|2", "ln(2)", "ln(3)", "EXP_LOG_MISMATCH"),
            ("e|2", "ln(2)", "ln( 2 )", "EXACT_EXP_LOG"),
        )
        for stimulus, step, answer, expected_reason in cases:
            with self.subTest(stimulus=stimulus, step=step, answer=answer):
                self.assertEqual(expected_reason, verify("log_value", stimulus, step, answer).reason)
                self.assertEqual(
                    expected_reason, verify_isolated("exp_log", "log_value", stimulus, step, answer).reason
                )

    def test_f64_expand_preserving_calibrated_domain(self):
        from fractions import Fraction as Q
        from mm110_interval_checks import parse
        from mm110_function_checks import includes
        def quotient(x):return (x-31)**2*(37-x)/(x-29)**3
        dom="(31,37)"
        for x in map(Q,(28,29,30,31,32,34,36,37,38)):
            allowed=x>31 and x<37 and x>29
            self.assertEqual(allowed,includes(parse(dom),x))
            if allowed:self.assertGreater(quotient(x),0)
        self.assertGreater(quotient(Q(30)),0)
        self.assertFalse(includes(parse(dom),Q(30)))
        stim="5|(x-31)^2*(37-x)|(x-29)^3|"+dom
        p="2:x-31;1:37-x;-3:x-29"
        for step,z,want in ((p,dom,"VERIFIED"),
            ("-3:x-29;1:37-x;2:x-31",dom,"VERIFIED"),
            ("1:x-31;1:x-31;1:37-x;-3:x-29",dom,"VERIFIED"),
            (p,"(29,31) union (31,37)","REJECTED"),
            (p,"[31,37)","REJECTED"),(p,"(31,37]","REJECTED"),
            ("2:x-31;1:37-x;3:x-29",dom,"REJECTED"),
            ("1:x-31;1:37-x;-3:x-29",dom,"REJECTED"),
            ("2:x-31;-3:x-29",dom,"REJECTED")):
            with self.subTest(step=step,z=z):
                self.assertEqual(want,verify("log_expand",stim,step,z).status)
                self.assertEqual(want,verify_isolated("exp_log","log_expand",stim,step,z).status)

    def test_f65_signed_level_final_rounding(self):
        from decimal import Decimal as D,localcontext
        with localcontext() as ctx:
            ctx.prec=60
            x=(D(3)-D(7).ln()/(D(2)/3).ln())/2
            self.assertTrue(D("3.8995")<x<D("3.9005"))
            self.assertEqual(D("3.900"),x.quantize(D(".001")))
            self.assertLess(abs(-6*((D(2)/3).ln()*(-2*x+3)).exp()+42),D("1e-55"))
        stim="2/3|-6,-2,3,-42|3"
        for p,z,want in (("7","3.900","VERIFIED"),("14/2","3,900","VERIFIED"),
            ("-7","3.900","REJECTED"),("7","3.899","REJECTED"),("7","3.901","REJECTED"),
            ("7","3.90","REJECTED"),("7","vacio","REJECTED"),("7","-3.900","REJECTED")):
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("exp_level_rounded",stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log","exp_level_rounded",stim,p,z).status)

    def test_f67_constant_recovery_explains_all_or_none_without_log_base_one(self):
        ident="m9-f67-t-1"
        item=ALL_INDEX[ident]
        proof="12,1,1|[0,8]|h|g"
        key=item["correct_reason"]
        self.assertEqual([proof,"todo"],item["expected"])
        self.assertIn("todos los tiempos",item["feedback"])
        self.assertIn("ln(1)=0",item["feedback"])
        self.assertIn("no habría solución",item["feedback"])
        self.assertTrue(assess(ident,"todo",key,proof)["accepted"])
        self.assertFalse(assess(ident,"fuera",key,proof)["accepted"])
        self.assertFalse(assess(ident,"4",key,proof)["accepted"])
        self.assertFalse(assess(ident,"todo",(key+1)%3,proof)["accepted"])

    def test_f67_exact_admissibility_before_rounding(self):
        from decimal import Decimal as D,localcontext
        with localcontext() as ctx:
            ctx.prec=60
            x=5*(D(47)/150).ln()/(D(1)/2).ln()
            self.assertTrue(D("8.37")<x<D("8.375"))
            self.assertEqual(D("8.37"),x.quantize(D(".01")))
            self.assertLess(abs(150*((D(1)/2).ln()*x/5).exp()-47),D("1e-55"))
        stim="150,1/2,5|(837/100,9]|47|h,g|2"
        p="150,1/2,5|(837/100,9]|h|g"
        for step,z,want in ((p,"8.37","VERIFIED"),(p,"8,37","VERIFIED"),
            (p,"fuera","REJECTED"),(p,"8.38","REJECTED"),(p,"8.371","REJECTED"),
            (p.replace("|h|g","|min|g"),"8.37","REJECTED"),
            (p.replace("(837/100,9]","[837/100,9]"),"8.37","REJECTED"),
            (p.replace("150,1/2,5","150,1/2,4"),"8.37","REJECTED")):
            with self.subTest(step=step,z=z):
                self.assertEqual(want,verify("recover_rounded",stim,step,z).status)
                self.assertEqual(want,verify_isolated("exp_log","recover_rounded",stim,step,z).status)
        # Same model, but a narrower window genuinely excludes the exact time.
        other="150,1/2,5|(8372/1000,9]|47|h,g|2"
        step="150,1/2,5|(8372/1000,9]|h|g"
        self.assertEqual("VERIFIED",verify("recover_rounded",other,step,"fuera").status)
        self.assertEqual("VERIFIED",verify_isolated("exp_log","recover_rounded",other,step,"fuera").status)

    def test_f60_exact_reciprocal_radical_transfer(self):
        from fractions import Fraction as Q
        square=Q(4,5)**3
        self.assertEqual(Q(64,125),square)
        self.assertEqual(square,Q(8,25)**2*5)
        self.assertTrue(0<square<1)
        stim="5/4,-3/2"
        for p,z,want in (
            ("64/125","8*sqrt(5)/25","VERIFIED"),
            ("64/125","sqrt(64/125)","VERIFIED"),
            ("64/125","-8*sqrt(5)/25","REJECTED"),
            ("125/64","8*sqrt(5)/25","REJECTED"),
            ("64/125","64/125","REJECTED"),
            ("64/125","32/125","REJECTED"),
            ("64/125","0.716","REJECTED")):
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("power",stim,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log","power",stim,p,z).status)

    def test_f66_all_candidates_invalid_negative_log_level(self):
        from fractions import Fraction as Q
        x=Q(92,3)
        self.assertEqual(Q(0),Q(3,4)*x-23)
        self.assertEqual((Q(-4,3),Q(-16,3)),(x-32,x-36))
        self.assertEqual(Q(1,4),(x-32)/(x-36))
        self.assertLess(x,36)
        for t in (Q(37),Q(73,2),Q(100)):
            self.assertEqual(1+4/(t-36),(t-32)/(t-36))
            self.assertGreater((t-32)/(t-36),1)
        model="4|-1|1:x-32;-1:x-36"
        p="(36,inf)|3/4*x-23|92/3"
        for proof,z,want in (
            (p,"vacio","VERIFIED"),
            ("(36,inf)|x-32-(x-36)/4|92/3","vacio","VERIFIED"),
            (p,"92/3","REJECTED"),
            (p,"36","REJECTED"),
            ("R|3/4*x-23|92/3","vacio","REJECTED"),
            ("(-inf,32) union (36,inf)|3/4*x-23|92/3","vacio","REJECTED"),
            ("[36,inf)|3/4*x-23|92/3","vacio","REJECTED"),
            ("(36,inf)|3/4*x-23|vacio","vacio","REJECTED"),
            ("(36,inf)|3/4*x-23|92/3,36","vacio","REJECTED"),
            ("(36,inf)|3/4*x-22|92/3","vacio","REJECTED"),
        ):
            with self.subTest(proof=proof,z=z):
                self.assertEqual(want,verify("log_eq",model,proof,z).status)
                self.assertEqual(want,verify_isolated("exp_log","log_eq",model,proof,z).status)

    def test_f64_transfer_withholds_change_of_base_formula(self):
        item=ALL_INDEX["m9-f64-t-2"]
        reason=item["choices"][item["correct_reason"]]
        self.assertNotIn("log_c(argumento)/log_c(base)",reason)
        self.assertIn("igualdad exponencial",reason)
        self.assertIn("log_c(argumento)/log_c(base)",item["feedback"])
        self.assertTrue(assess(item["id"],"-1/2",0,"1/3|9|3").get("accepted"))
        self.assertFalse(assess(item["id"],"1/2",0,"1/3|9|3").get("accepted",False))
        self.assertFalse(assess(item["id"],"-1/2",1,"1/3|9|3").get("accepted",False))

    def test_f64_change_base_equivalent_rational_parameters(self):
        from fractions import Fraction as Q
        self.assertEqual((Q(1,3),Q(9),Q(3)),tuple(map(Q,("2/6","18/2","6/2"))))
        self.assertEqual(Q(1,3)**2,Q(1,9))
        model="9|1/3|3"
        for p,z,want in (
            ("1/3|9|3","-1/2","VERIFIED"),
            ("2/6|18/2|6/2","-2/4","VERIFIED"),
            (" 1/3 | 9 | 3 ","-1/2","VERIFIED"),
            ("2/6|18/2|6/2","1/2","REJECTED"),
            ("9|1/3|3","-1/2","REJECTED"),
            ("2/6|18/2|2","-1/2","REJECTED"),
            ("2/6|18/2|1","-1/2","REJECTED"),
            ("-2/6|18/2|6/2","-1/2","REJECTED"),
            ("1/0|9|3","-1/2","REJECTED"),
            ("1/3|9","-1/2","REJECTED"),
            ("1/3|9|3|3","-1/2","REJECTED"),
        ):
            with self.subTest(p=p,z=z):
                self.assertEqual(want,verify("change_base",model,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log","change_base",model,p,z).status)

    def test_f62_identity_domain_and_unknown_kind(self):
        for model,p,z,want in (
            ("ln_exp|[-3,-1] union (2,4]","R","si","VERIFIED"),
            ("exp_ln|(1,3] union [5,7]","(0,inf)","si","VERIFIED"),
            ("exp_ln|[-3,-1] union (2,4]","(0,inf)","no","VERIFIED"),
            ("exp_ln|[0,5]","(0,inf)","no","VERIFIED"),
            ("exp_ln|[0,5]","[0,inf)","si","REJECTED"),
            ("exp_ln|[-3,-1] union (2,4]","(0,inf)","si","REJECTED"),
            ("ln_exp|[-3,-1] union (2,4]","(0,inf)","si","REJECTED"),
            ("unknown|(1,9]","(0,inf)","si","REJECTED"),
        ):
            with self.subTest(model=model,p=p,z=z):
                self.assertEqual(want,verify("log_identity",model,p,z).status)
                self.assertEqual(want,verify_isolated("exp_log","log_identity",model,p,z).status)
